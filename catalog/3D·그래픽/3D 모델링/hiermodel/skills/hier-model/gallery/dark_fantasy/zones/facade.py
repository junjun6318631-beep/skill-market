"""Zone: facade - ruined Gothic front gable: pointed portal with stepped orders, broken rose
window, two saint niches, corner buttresses with crocketed pinnacles, cross, rusted gate leaf."""
import math
from mathutils import Vector, Matrix
from hmlib import detail as D

HS = 1.1            # clear half span of the portal
WALL_Y0, WALL_Y1 = -2.0, -1.15   # wall front / back
EAVE, APEX = 5.7, 6.85
XW = 2.85           # wall outer face
CUT = 1.56          # outer jamb x of the outermost order


def eul(M):
    return tuple(math.degrees(a) for a in M.to_euler("XYZ"))


def sector(cx, cz, rin, rout, ta, tb, s=1, n=3, crown=None):
    """Annular sector polygon in the (x, z) plane. x = cx + s*r*cos t, z = cz + r*sin t.
    crown=(cx_clip): clip both arcs at x == 0 (used for the last block of a pointed arch)."""
    def arc(r, t0, t1):
        if crown is not None:
            tm = math.acos(max(-1, min(1, -s * cx / r)))
            t1 = min(t1, tm)
        return [(cx + s * r * math.cos(t0 + (t1 - t0) * k / n), cz + r * math.sin(t0 + (t1 - t0) * k / n))
                for k in range(n + 1)]
    inner = arc(rin, ta, tb)
    outer = arc(rout, ta, tb)[::-1]
    return inner + outer


def build(ctx):
    rng = ctx.rng
    R = rng.uniform

    # ---------- heights read from the ground zone ----------
    zt = []
    for x in (-0.9, -0.4, 0.0, 0.4, 0.9):
        h = ctx.surface_top(x, -1.8)
        if h:
            zt.append(h[0][2])
    Z0 = max(zt) if zt else 0.33
    apex_in = Z0 + 4.5
    zs = apex_in - math.sqrt((2 * HS) ** 2 - HS ** 2)      # springing height
    wy = (WALL_Y0 + WALL_Y1) / 2

    # ---------- generic helpers ----------
    def block(poly, yf, yb, mat="primary", slip=0.0, tilt=0.0, spin=0.0, shrink=0.965, name="stone"):
        cx = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        prof = [((p[0] - cx) * shrink, (p[1] - cz) * shrink) for p in poly]
        return ctx.prism((cx, (yf + yb) / 2 + slip, cz), prof, abs(yb - yf) * 0.98, mat=mat,
                         rot=(90 + tilt, spin, 0), name=name)

    def pointed_arch(a, zsp, rin, rout, nblk, yf, yb, hide=(), slips=None, mats=None, name="voussoir"):
        """Voussoirs of a pointed arch with clear half span a, springing zsp, on both sides."""
        out = []
        tin = math.acos(a / rin)
        for s in (1, -1):
            cuts = [tin * k / nblk * (1 + R(-0.06, 0.06) * (0 < k < nblk)) for k in range(nblk + 1)]
            for k in range(nblk):
                if (s, k) in hide:
                    continue
                last = k == nblk - 1
                poly = sector(-s * a, zsp, rin, rout, cuts[k], cuts[k + 1] if not last else 9.0, s=s,
                              n=3, crown=0 if last else None)
                slip = (slips or {}).get((s, k), R(-0.012, 0.012))
                m = (mats or {}).get((s, k), "primary" if rng.random() > 0.15 else "dark")
                out.append(block(poly, yf, yb, mat=m, slip=slip, tilt=R(-0.8, 0.8) + (6 if slip > 0.04 else 0),
                                 spin=R(-0.8, 0.8), name=name))
        return out

    # ================= 1. PRIMARY FORMS: wall =================
    # central body: spandrel above the portal, rose hole, gable (one polygon)
    r0 = 2.66
    tmax0 = math.acos(HS / r0)
    pts = [(-XW, EAVE), (-CUT, EAVE), (-CUT, zs)]
    N = 10
    left = [(HS - r0 * math.cos(tmax0 * k / N), zs + r0 * math.sin(tmax0 * k / N)) for k in range(1, N)]
    pts += left
    zA = zs + r0 * math.sin(tmax0)
    ROSE_Z, RH = 6.1, 0.40
    zb = ROSE_Z - RH
    pts += [(-0.006, zA), (-0.006, zb)]
    for k in range(16):             # hole, clockwise from the bottom
        a = -math.pi / 2 - 2 * math.pi * k / 16
        pts.append((RH * math.cos(a) * 0.9999, ROSE_Z + RH * math.sin(a)))
    pts += [(0.006, zb), (0.006, zA)]
    pts += [(-x, z) for x, z in left[::-1]]
    pts += [(CUT, zs), (CUT, EAVE), (XW, EAVE)]
    # broken right gable edge
    pts += [(2.45, 5.86), (2.1, 6.0), (1.95, 5.88), (1.72, 6.0), (1.5, 5.9), (1.3, 6.08), (1.12, 6.0), (0.9, 6.28),
            (0.55, 6.62)]
    pts += [(0, APEX), (-0.55, 6.62), (-XW, EAVE)][:-1]
    pts += [(-XW, EAVE)]
    # drop duplicate last point
    if abs(pts[-1][0] - pts[0][0]) < 1e-6 and abs(pts[-1][1] - pts[0][1]) < 1e-6:
        pts = pts[:-1]
    # left gable slope: add intermediate points so the line is straight
    body = ctx.prism((0, wy, 0), pts, WALL_Y1 - WALL_Y0, mat="primary", rot=(90, 0, 0), bevel=0.006, name="wall_gable")

    # lower wall slabs with coursed front (profile in y-z, extruded along x)
    def coursed_slab(x0, x1, ztop, seed):
        rr = rng
        prof = [(WALL_Y1, 0.2), (WALL_Y0, 0.2)]
        z = 0.2
        while True:
            z += rr.uniform(0.27, 0.42)
            if z > ztop - 0.15:
                break
            prof += [(WALL_Y0, z - 0.012), (WALL_Y0 + 0.028, z - 0.007), (WALL_Y0 + 0.028, z + 0.007), (WALL_Y0, z + 0.012)]
        prof += [(WALL_Y0, ztop), (WALL_Y1, ztop)]
        M = Matrix([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
        return ctx.prism(((x0 + x1) / 2, 0, 0), prof, x1 - x0, mat="primary", rot=eul(M), bevel=0.006, name="wall_courses")

    slabL = coursed_slab(-XW, -CUT, EAVE, 1)
    slabR = coursed_slab(CUT, XW, EAVE, 2)
    for p, st in ():
        try:
            ctx.displace(p, st, 0.55, kind="noise", keep_edges=True)
        except Exception:
            pass

    # ================= 2. PORTAL: stepped orders =================
    orders = [  # rin, rout, front y, arc blocks, jamb courses
        (2.2, 2.34, -1.76, 5, 4),
        (2.34, 2.48, -1.90, 6, 4),
        (2.48, 2.66, -2.06, 7, 5),
    ]
    hidden = {2: {(1, 5), (-1, 6)}, 1: {(1, 4)}, 0: set()}
    slips = {2: {(-1, 3): 0.05, (1, 2): -0.03}, 1: {(-1, 4): 0.04}, 0: {}}
    for oi, (rin, rout, yf, na, nj) in enumerate(orders):
        pointed_arch(HS, zs, rin, rout, na, yf, WALL_Y1, hide=hidden[oi], slips=slips[oi])
        # jamb courses
        for s in (1, -1):
            x0, x1 = rin - HS, rout - HS
            hs = [R(0.75, 1.25) for _ in range(nj)]
            tot = sum(hs)
            z = Z0
            for k, h in enumerate(hs):
                hh = (zs - Z0) * h / tot
                if oi == 2 and s == -1 and k == 0:
                    z += hh
                    continue            # lowest jamb stone of the outer order is gone
                ctx.box((s * (x0 + x1) / 2, (yf + WALL_Y1) / 2, z + hh / 2),
                        (x1 - x0 - 0.012, WALL_Y1 - yf, hh - 0.012), mat="primary" if rng.random() > 0.2 else "dark",
                        rot=(R(-0.5, 0.5), R(-0.6, 0.6), R(-0.5, 0.5)), name="jamb_stone")
                z += hh
    # abacus / impost blocks at the springing and base plinths
    for s in (1, -1):
        ctx.box((s * (CUT + 0.02 + HS) / 2 * 0 + s * 1.34, -1.62, zs - 0.07), (0.7, 0.9, 0.12), mat="primary",
                rot=(0, 0, R(-1, 1)), name="abacus")
        ctx.box((s * 1.34, -1.62, Z0 + 0.1), (0.62, 0.86, 0.2), mat="primary", rot=(0, 0, R(-1, 1)), name="jamb_base")
    # hood moulding with label stops
    rh = 2.74
    th = math.acos(HS / rh)
    prof = [(-0.05, -0.04), (0.05, -0.04), (0.05, 0.03), (0.0, 0.05), (-0.05, 0.03)]
    for s in (1, -1):
        path = [Vector((s * (rh * math.cos(th * k / 8) - HS), -2.05, zs + rh * math.sin(th * k / 8))) for k in range(9)]
        ctx.loft(path, prof, mat="primary", up=(0, -1, 0), samples=2, name="hood_mould")
    ctx.box((-1.66, -2.1, zs - 0.28), (0.18, 0.1, 0.16), mat="primary", rot=(0, 0, 14), name="label_stop")
    # sill with a worn dip
    ctx.box((0, -1.63, Z0 - 0.015), (2.2, 0.95, 0.07), mat="primary", rot=(0, 0, 0.5), name="sill")
    ctx.box((0.2, -1.78, Z0 + 0.024), (0.9, 0.5, 0.012), mat="dark", bevel=0, name="sill_wear")

    # ================= 3. ROSE WINDOW remnant =================
    yR = -2.02
    # frame ring (8 segments, 2 broken away, 1 slipped)
    for k in range(8):
        if k in (1, 2):
            continue
        a0, a1 = k * math.pi / 4, (k + 1) * math.pi / 4
        poly = sector(0, ROSE_Z, RH - 0.01, RH + 0.12, a0 + 0.01, a1 - 0.01, n=2)
        block(poly, yR - 0.06, -1.6, mat="primary" if k != 6 else "dark", slip=-0.04 if k == 4 else 0.0,
              tilt=R(-1, 1), name="rose_frame")
    # broken stubs where the frame is gone
    ctx.box((0.2, yR - 0.03, ROSE_Z + 0.37), (0.1, 0.1, 0.07), mat="primary", rot=(0, 0, 30), name="rose_stub")
    # inner tracery ring (6 of 8 segments)
    for k in range(8):
        if k in (0, 5):
            continue
        a0, a1 = k * math.pi / 4, (k + 1) * math.pi / 4
        poly = sector(0, ROSE_Z, 0.26, 0.31, a0 + 0.02, a1 - 0.02, n=2)
        block(poly, yR - 0.03, yR + 0.1, mat="primary", shrink=1.0, name="rose_ring")
    # hub and spokes
    ctx.tube((0, yR + 0.03, ROSE_Z), 0.085, 0.04, 0.12, mat="primary", dir=(0, -1, 0), name="rose_hub")
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        end = 0.27 if k not in (2, 3, 6) else R(0.12, 0.2)
        ctx.between((0.07 * math.cos(a), yR + 0.03, ROSE_Z + 0.07 * math.sin(a)),
                    (end * math.cos(a), yR + 0.03, ROSE_Z + end * math.sin(a)), 0.016, mat="primary", name="rose_spoke")
        if end > 0.25:
            ctx.between((0.33 * math.cos(a), yR + 0.03, ROSE_Z + 0.33 * math.sin(a)),
                        (0.38 * math.cos(a), yR + 0.03, ROSE_Z + 0.38 * math.sin(a)), 0.02, mat="primary", name="rose_tie")
    # cusps
    for k in (0, 1, 3, 4, 6):
        a = k * math.pi / 4 + math.pi / 8 + math.pi / 8
        c = (0.22 * math.cos(a), yR + 0.03, ROSE_Z + 0.22 * math.sin(a))
        ctx.prism(c, [(-0.04, 0), (0.04, 0), (0, 0.09)], 0.05, mat="primary", rot=(90, 0, 0), spin=math.degrees(a) - 90,
                  name="rose_cusp")
    # glass shards still in their lead
    for (a, rr, w) in ((200, 0.2, 0.09), (310, 0.34, 0.07), (70, 0.2, 0.06)):
        aa = math.radians(a)
        ctx.prism((rr * math.cos(aa), yR + 0.06, ROSE_Z + rr * math.sin(aa)),
                  [(-w, -w * 0.6), (w, -w * 0.4), (w * 0.4, w), (-w * 0.7, w * 0.5)], 0.012, mat="glass",
                  rot=(90, 0, 0), spin=a, bevel=0, name="rose_glass")
    # stem under the rose and a hanging pendant
    ctx.box((0, yR - 0.02, 5.6), (0.09, 0.08, 0.3), mat="primary", name="rose_stem")
    ctx.prism((0, yR - 0.03, 5.98), [(-0.1, 0), (0.1, 0), (0, -0.12)], 0.07, mat="primary", rot=(90, 0, 0), name="rose_drop")

    # ================= 4. SAINT NICHES =================
    def niche(s, headless_hand_missing):
        X = s * 2.02
        a, nzs = 0.27, 3.1
        yb, yf = WALL_Y0 - 0.005, WALL_Y0 - 0.2
        # back panel (pointed-arch recess)
        pr = 2 * a
        tm = math.acos(a / pr)
        prof = [(-a, 1.95), (a, 1.95), (a, nzs)]
        for k in range(1, 7):                     # right arc, centre at (-a, nzs)
            t = tm * k / 6
            prof.append((-a + pr * math.cos(t), nzs + pr * math.sin(t)))
        for k in range(5, 0, -1):                 # left arc, centre at (+a, nzs)
            t = tm * k / 6
            prof.append((a - pr * math.cos(t), nzs + pr * math.sin(t)))
        prof.append((-a, nzs))
        back = ctx.prism((X, WALL_Y0 - 0.03, 0), [(p[0], p[1]) for p in prof], 0.05, mat="dark", rot=(90, 0, 0),
                         bevel=0.004, name="niche_back")
        # jambs
        for t_ in (-1, 1):
            ctx.box((X + t_ * (a + 0.04), WALL_Y0 - 0.1, (1.8 + nzs) / 2), (0.08, 0.2, nzs - 1.8), mat="primary",
                    rot=(0, 0, R(-0.6, 0.6)), name="niche_jamb")
        # arch voussoirs (shifted to X)
        for ss in (1, -1):
            cuts = [tm * k / 3 for k in range(4)]
            for k in range(3):
                last = k == 2
                if headless_hand_missing and ss == 1 and k == 2 and s == 1:
                    continue
                # build with local x then offset by X
                loc = sector(-ss * a, nzs, pr, pr + 0.12, cuts[k], cuts[k + 1] if not last else 9.0, s=ss, n=2,
                             crown=0 if last else None)
                poly = [(p[0] + X, p[1]) for p in loc]
                block(poly, yf, yb, slip=R(-0.01, 0.01), tilt=R(-1, 1), name="niche_voussoir")
        # corbel
        ctx.box((X, WALL_Y0 - 0.11, 1.9), (0.62, 0.22, 0.1), mat="primary", rot=(0, 0, R(-1, 1)), name="corbel")
        ctx.box((X, WALL_Y0 - 0.09, 1.8), (0.46, 0.18, 0.1), mat="primary", taper=(0.7, 0.7), rot=(180, 0, 0), name="corbel_low")
        ctx.box((X, WALL_Y0 - 0.1, 1.97), (0.5, 0.2, 0.05), mat="dark", name="plinth")
        # gablet above
        ctx.prism((X, WALL_Y0 - 0.1, 3.66), [(-0.42, 0), (0.42, 0), (0.0, 0.5)], 0.14, mat="primary", rot=(90, 0, 0),
                  name="niche_gablet")
        ctx.cyl((X, WALL_Y0 - 0.1, 4.21), 0.035, 0.12, mat="primary", r2=0.01, verts=6, name="niche_finial")
        for t_ in (-1, 1):
            ctx.prism((X + t_ * 0.2, WALL_Y0 - 0.18, 3.86), [(-0.03, 0), (0.03, 0), (0, 0.08)], 0.04,
                      mat="primary", rot=(90, 0, 0), spin=t_ * -25, name="crocket")
        # the headless saint
        sy = WALL_Y0 - 0.1
        z0 = 2.02
        ctx.lathe((X, sy, z0), [(0, 0), (0.2, 0), (0.21, 0.05), (0.17, 0.4), (0.14, 0.75), (0.15, 0.98), (0.17, 1.14),
                                (0.1, 1.24), (0, 1.26)], mat="primary", verts=12, smooth=3, name="saint_robe")
        ctx.box((X, sy, z0 + 1.17), (0.36, 0.17, 0.09), mat="primary", rot=(0, 0, R(-3, 3)), name="saint_shoulders")
        ctx.cyl((X, sy, z0 + 1.27), 0.05, 0.1, mat="primary", verts=7, rot=(R(-6, 6), R(-6, 6), 0), name="saint_neck_stump")
        # arms and book
        for t_ in (-1, 1):
            e = Vector((X + t_ * 0.19, sy - 0.07, z0 + 0.88))
            sh = Vector((X + t_ * 0.18, sy, z0 + 1.15))
            h = Vector((X + t_ * 0.06, sy - 0.15, z0 + 0.95))
            if headless_hand_missing and t_ == 1:
                h = Vector((X + t_ * 0.1, sy - 0.12, z0 + 0.92))
            ctx.between(sh, e, 0.045, mat="primary", name="saint_arm")
            ctx.between(e, h, 0.04, mat="primary", name="saint_forearm")
        ctx.box((X - 0.01, sy - 0.17, z0 + 0.95), (0.17, 0.05, 0.22), mat="dark", rot=(-12, 0, 6), name="saint_book")
        ctx.torus((X, sy, z0 + 0.72), 0.17, 0.014, mat="secondary", verts=14, minor=4, rot=(R(-3, 3), 0, 0), name="saint_cord")
        for dx in (-0.1, 0.0, 0.09):
            ctx.prism((X + dx, sy - 0.15, z0 + 0.4), [(-0.014, 0), (0.014, 0), (0.02, -0.55), (-0.02, -0.55)], 0.03,
                      mat="dark", rot=(90, 0, 0), bevel=0, name="saint_fold")
        # fallen head at the foot of the wall
        hz = ctx.surface_top(X + 0.12 * s, -2.3)
        hz = hz[0][2] if hz else 0.1
        ctx.sphere((X + 0.12 * s, -2.3, hz + 0.075), 0.085, mat="primary", verts=8, rot=(R(0, 60), 0, R(0, 90)), name="saint_head")

    niche(-1, False)
    niche(1, True)

    # ================= 5. BUTTRESSES with pinnacles =================
    def buttress(s, snapped):
        def sx(x0, x1):
            return s * (x0 + x1) / 2, abs(x1 - x0)
        # stages: (x0, x1, yfront, ybk, zbot, ztop, courses)
        stages = [(2.4, 3.3, -2.4, -1.35, 0.2, 2.65, 3),
                  (2.5, 3.2, -2.3, -1.45, 2.8, 4.45, 2),
                  (2.58, 3.1, -2.2, -1.55, 4.6, 5.65, 2)]
        for si, (x0, x1, yf, yb, zb_, zt_, nc) in enumerate(stages):
            hs = [R(0.8, 1.25) for _ in range(nc)]
            tot = sum(hs)
            z = zb_
            for h in hs:
                hh = (zt_ - zb_) * h / tot
                xc, w = sx(x0, x1)
                ctx.box((xc + R(-0.012, 0.012), (yf + yb) / 2 + R(-0.01, 0.012), z + hh / 2), (w - 0.02, yb - yf - 0.015, hh - 0.012),
                        mat="primary" if rng.random() > 0.2 else "dark", rot=(R(-0.5, 0.5), R(-0.5, 0.5), R(-0.8, 0.8)),
                        name="buttress_stone")
                z += hh
            if si < 2:      # weathering above the stage
                nx0, nx1 = stages[si + 1][0], stages[si + 1][1]
                ny = stages[si + 1][2]
                xc, w = sx(x0 + 0.04, x1 - 0.04)
                ctx.box((xc, (yf + yb) / 2, zt_ + 0.075), (w, yb - yf - 0.03, 0.15), mat="primary",
                        taper=(0.86, 0.8), name="weathering")
        # base footing
        xc, w = sx(2.35, 3.3)
        ctx.box((xc, -1.92, 0.3), (w + 0.05, 1.05, 0.2), mat="dark", name="buttress_footing")
        # blind lancet on the front of stage 2
        a = 0.15
        pr = 0.3
        tm = math.acos(a / pr)
        pf = [(-a, 3.0), (a, 3.0), (a, 3.7)]
        for k in range(1, 5):
            t = tm * k / 5
            pf.append((-a + pr * math.cos(t), 3.7 + pr * math.sin(t)))
        for k in range(4, 0, -1):
            t = tm * k / 5
            pf.append((a - pr * math.cos(t), 3.7 + pr * math.sin(t)))
        pf.append((-a, 3.7))
        xc, w = sx(2.5, 3.2)
        ctx.prism((xc, -2.3, 0), pf, 0.04, mat="dark", rot=(90, 0, 0), bevel=0.004, name="blind_lancet")
        # cornice cap
        xc, w = sx(2.5, 3.18)
        ctx.box((xc, -1.95, 5.72), (w + 0.04, 0.78, 0.1), mat="primary", rot=(0, 0, R(-0.6, 0.6)), name="cornice")
        # pinnacle
        px, py = s * 2.84, -1.9
        ctx.box((px, py, 5.92), (0.5, 0.5, 0.3), mat="primary", bevel=0.008, taper=(0.92, 0.92), name="pinnacle_base")
        top_shaft = 6.45 if not snapped else 6.28
        ctx.box((px, py, (6.07 + top_shaft) / 2), (0.34, 0.34, top_shaft - 6.07), mat="primary", bevel=0.01, name="pinnacle_shaft")
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):      # gablets on the four faces
            if snapped and (dx, dy) == (1 * s, 0):
                continue
            ctx.prism((px + dx * 0.19, py + dy * 0.19, top_shaft - 0.2), [(-0.15, 0), (0.15, 0), (0, 0.3)], 0.05,
                      mat="primary", rot=(90, 0, 90 if dx else 0), name="pinnacle_gablet")
        if not snapped:
            ctx.cyl((px, py, top_shaft + 0.3), 0.2, 0.6, mat="primary", r2=0.025, verts=4, spin=45, bevel=0.004,
                    name="spire")
            for k in range(4):
                for j in (0, 1):
                    ang = math.radians(45 + 90 * k)
                    rr = 0.2 * (1 - (0.17 + 0.28 * j) / 0.6) + 0.0
                    ctx.prism((px + rr * math.cos(ang), py + rr * math.sin(ang), top_shaft + 0.17 + 0.2 * j),
                              [(-0.025, 0), (0.025, 0), (0.0, 0.07)], 0.025, mat="primary", rot=(90, 0, 0),
                              name="crocket")
            ctx.sphere((px, py, top_shaft + 0.63), 0.04, mat="primary", verts=6, name="finial")
        else:
            # snapped: jagged stump and a leaning broken piece
            ctx.prism((px, py, top_shaft + 0.04), [(-0.17, -0.17), (0.17, -0.17), (0.12, 0.0), (0.02, 0.17), (-0.15, 0.17), (-0.1, 0.0)],
                      0.12, mat="primary", rot=(R(-6, 6), R(-6, 6), 0), name="pinnacle_break")
            ctx.cyl((px + s * 0.34, py - 0.1, 5.82), 0.1, 0.34, mat="primary", r2=0.05, verts=4, rot=(80, 20 * s, 15), name="fallen_spire_piece")
            ctx.box((px + s * 0.12, py + 0.04, 6.4), (0.1, 0.06, 0.06), mat="dark", rot=(0, 0, 25), name="chip")

    buttress(1, False)
    buttress(-1, True)

    # ================= 6. GABLE TOP: coping and cracked cross =================
    ang = math.degrees(math.atan2(APEX - EAVE, XW))
    L = math.hypot(XW, APEX - EAVE)
    ctx.box((-XW / 2, wy, (APEX + EAVE) / 2 + 0.065), (L + 0.12, 0.98, 0.12), mat="primary", rot=(0, -ang, 0), name="coping_L")
    ctx.box((2.5, wy, 5.7 + 0.35 * 0.4035 + 0.065), (0.74, 0.98, 0.12), mat="primary", rot=(0, ang, 0), name="coping_R")
    ctx.box((1.2, -1.2, 0.33), (0.9, 0.3, 0.12), mat="primary", rot=(8, ang * 0 , 20), name="fallen_coping") if False else None
    ctx.box((0, wy, 6.88), (0.34, 0.5, 0.1), mat="primary", name="cross_plinth")
    ctx.box((0, wy, 7.04), (0.09, 0.09, 0.27), mat="primary", rot=(0, 0, 0), name="cross_stem")
    ctx.box((-0.07, wy, 7.1), (0.15, 0.09, 0.09), mat="primary", name="cross_arm_L")
    ctx.prism((0.1, wy, 7.1), [(-0.02, -0.045), (0.1, -0.03), (0.05, 0.045), (-0.02, 0.045)], 0.09, mat="primary", rot=(90, 0, 0), name="cross_arm_R")
    ctx.box((0.0, wy - 0.05, 7.09), (0.012, 0.005, 0.24), mat="dark", rot=(0, 15, 0), bevel=0, name="cross_crack")

    # ================= 7. GATE LEAF hanging on its top hinge =================
    phi, beta = 28.0, 8.0
    M = Matrix.Rotation(math.radians(phi), 3, "Z") @ Matrix.Rotation(math.radians(beta), 3, "Y")
    ex, ey, ez = M @ Vector((1, 0, 0)), M @ Vector((0, 1, 0)), M @ Vector((0, 0, 1))
    Hh = Vector((-1.04, -1.45, 2.78))
    W, HT = 1.0, 2.3
    EU = eul(M)

    def lp(u, w, v):
        return Hh + ex * u + ey * w + ez * v

    # rails and stiles
    for v in (-0.04, -0.75, -1.5, -HT + 0.05):
        ctx.box(lp(W / 2, 0, v), (W, 0.035, 0.06), mat="rust" if v < -1 else "metal", rot=EU, name="gate_rail")
    for u in (0.03, W - 0.03):
        ctx.box(lp(u, 0, -HT / 2), (0.06, 0.04, HT), mat="metal", rot=EU, name="gate_stile")
    for k in range(1, 7):
        u = 0.03 + k * (W - 0.06) / 7
        L_ = HT - 0.1 if k != 4 else 1.2     # one bar snapped
        ctx.cyl(lp(u, 0, -0.05 - L_ / 2 + (0.02 if k == 4 else 0)), 0.013, L_, mat="metal", verts=6, dir=ez, name="gate_bar")
        if k != 4:
            ctx.cyl(lp(u, 0, 0.03), 0.017, 0.07, mat="metal", r2=0.002, verts=5, dir=ez, name="gate_spike")
    # diagonal brace
    gam = math.atan2(HT - 0.3, W)
    M2 = M @ Matrix.Rotation(gam, 3, "Y")
    ctx.box(lp(W / 2, 0.02, -HT / 2), (math.hypot(W, HT - 0.3), 0.03, 0.045), mat="rust", rot=eul(M2), name="gate_brace")
    # hinge strap, torn lower strap, lock plate, ring
    ctx.box(lp(0.28, -0.025, -0.04), (0.56, 0.015, 0.09), mat="rust", rot=EU, name="gate_strap")
    ctx.box(lp(0.12, -0.03, -HT + 0.22), (0.2, 0.014, 0.08), mat="rust", rot=(EU[0] + 20, EU[1], EU[2] + 10), name="gate_strap_torn")
    ctx.box(lp(W - 0.15, -0.03, -1.1), (0.14, 0.014, 0.2), mat="dark", rot=EU, name="gate_lock")
    ctx.torus(lp(W - 0.15, -0.055, -1.2), 0.05, 0.008, mat="metal", verts=12, minor=4, rot=(EU[0] + 90, EU[1], EU[2]), name="gate_ring")
    ctx.kit.joint((Hh.x, Hh.y, Hh.z - 0.04), axis=(0, 0, 1), r=0.03, length=0.2)
    ctx.kit.joint((-1.07, -1.45, 0.95), axis=(0, 0, 1), r=0.028, length=0.18)       # empty lower pintle
    for (u, v) in ((0.15, -0.04), (0.4, -0.04), (0.08, -0.75), (W - 0.08, -0.75), (0.08, -1.5), (W - 0.08, -1.5),
                   (0.5, -0.75), (0.5, -1.5)):
        ctx.kit.fastener(lp(u, -0.03, v), -ey, size=0.016)

    # ================= 7b. LANTERN on a chain from the crown of the portal =================
    lx, ly = 0.0, -1.45
    for k in range(10):
        ctx.torus((lx, ly, 4.78 - 0.085 * k), 0.026, 0.0055, mat="metal" if k % 3 else "rust", verts=10, minor=4,
                  rot=(90, 0, 90 * (k % 2)), name="chain_link")
    lz = 3.86
    ctx.cyl((lx, ly, lz + 0.2), 0.11, 0.09, mat="rust", r2=0.025, verts=8, name="lantern_roof")
    ctx.cyl((lx, ly, lz + 0.14), 0.105, 0.03, mat="metal", verts=8, name="lantern_collar")
    ctx.cyl((lx, ly, lz - 0.17), 0.1, 0.03, mat="metal", verts=8, name="lantern_base")
    for k in range(6):
        a_ = math.radians(60 * k)
        ctx.cyl((lx + 0.095 * math.cos(a_), ly + 0.095 * math.sin(a_), lz - 0.015), 0.007, 0.3, mat="metal", verts=4,
                name="lantern_bar")
    ctx.cyl((lx, ly, lz - 0.07), 0.028, 0.16, mat="wax", verts=8, name="lantern_candle")
    ctx.kit.light((lx, ly, lz + 0.04), normal=(0, 0, 1), r=0.022)

    # ================= 7c. kit panels, emblems, gable coursing =================
    for s in (1, -1):
        try:
            f = ctx.frame((s * 2.85, -2.398, 1.45), dir=(0, -1, 0), w=0.62, h=1.3)
            ctx.kit.dress(f, mat="dark", edge="none", fasteners=False)
        except Exception as e:
            print("kit dress skipped", e)
    for z in (5.92, 6.2):
        for sg in (1, -1):
            x0 = 0.58
            x1 = (APEX - z) / 0.4035 - 0.18 if sg == -1 else min(2.2, (APEX - z) / 0.4035 - 0.18)
            if x1 - x0 < 0.2:
                continue
            ctx.box((sg * (x0 + x1) / 2, WALL_Y0 - 0.004, z), (x1 - x0, 0.012, 0.018), mat="dark", bevel=0,
                    rot=(0, 0, R(-0.6, 0.6)), name="course_line")

    # ================= 8. DECAY: cracks, missing stones, spalls, moss =================
    def crack(p0, p1, jag=0.05, n=6):
        path = []
        for k in range(n + 1):
            t = k / n
            path.append(Vector((p0[0] + (p1[0] - p0[0]) * t + (R(-jag, jag) if 0 < k < n else 0), WALL_Y0 - 0.004,
                                p0[1] + (p1[1] - p0[1]) * t)))
        sc = [1.0, 0.8, 0.9, 0.6, 0.7, 0.4, 0.2][:n + 1]
        ctx.loft(path, [(-0.008, -0.004), (0.008, -0.004), (0.008, 0.004), (-0.008, 0.004)], scales=sc, mat="dark",
                 up=(0, -1, 0), name="crack")
    crack((-2.4, 5.6), (-1.7, 3.2), 0.07)
    crack((2.2, 5.5), (1.8, 2.4), 0.06)
    crack((-1.9, 1.4), (-1.65, 0.4), 0.03, 4)
    crack((0.9, 6.4), (0.5, 5.7), 0.03, 3)
    crack((-0.45, 7.18 - 1.0), (-0.9, 5.9), 0.03, 3)
    for (x, z, w, h) in ((-2.2, 4.6, 0.55, 0.3), (2.15, 1.6, 0.4, 0.28), (-2.0, 0.9, 0.5, 0.25), (2.3, 3.8, 0.35, 0.3),
                         (-1.0, 5.55, 0.3, 0.2)):
        n_ = 6
        poly = [(math.cos(2 * math.pi * k / n_) * w * 0.5 * R(0.7, 1.0), math.sin(2 * math.pi * k / n_) * h * 0.5 * R(0.7, 1.0))
                for k in range(n_)]
        ctx.prism((x, WALL_Y0 - 0.006, z), poly, 0.012, mat="dark", rot=(90, 0, R(-4, 4)), bevel=0, name="missing_stone")
    # loose proud stones and spalls on the wall face
    for (x, z, w, h) in ((-2.1, 2.5, 0.5, 0.3), (2.3, 4.9, 0.45, 0.28), (1.95, 0.9, 0.4, 0.26), (-1.8, 4.2, 0.4, 0.26)):
        ctx.box((x, WALL_Y0 - 0.025, z), (w, 0.07, h), mat="primary", rot=(R(-1, 1), R(-1.5, 1.5), R(-3, 3)), name="proud_stone")
    # rubble and wedge-shaped debris on ledges
    for (x, y, z) in ((1.9, -1.9, 5.73), (-1.9, -1.85, 5.73), (0.0, -2.02, Z0 + 0.1), (-2.7, -2.05, 2.78), (2.75, -2.1, 4.48)):
        s_ = R(0.05, 0.1)
        ctx.prism((x, y, z + s_ * 0.3), [(s_, 0), (s_ * 0.3, s_ * 0.8), (-s_ * 0.8, s_ * 0.4), (-s_ * 0.5, -s_ * 0.7), (s_ * 0.4, -s_ * 0.8)],
                  s_ * 0.8, mat="primary", rot=(R(-20, 20), R(-20, 20), R(0, 360)), name="rubble")
    # moss tufts on ledges and the coping, one part
    pts_m = []
    for _ in range(26):
        x = R(-2.8, 2.8)
        pts_m.append(((x, wy + R(-0.35, 0.3), (EAVE + (APEX - EAVE) * (1 - abs(x) / XW)) + 0.12 + 0.0 if abs(x) > 0.2 else APEX + 0.1),
                      (0, 0, 1), (R(0.05, 0.1), 0.012), "moss"))
    for s in (1, -1):
        for _ in range(8):
            pts_m.append(((s * R(2.55, 3.15), R(-2.25, -1.6), 5.77), (0, 0, 1), (R(0.04, 0.09), 0.012), "moss"))
            pts_m.append(((s * R(2.45, 3.25), R(-2.3, -1.45), 2.72), (0, 0, 1), (R(0.04, 0.09), 0.012), "moss"))
        for _ in range(5):
            pts_m.append(((s * R(1.3, 1.4), R(-1.9, -1.4), zs - 0.01), (0, 0, 1), (R(0.04, 0.08), 0.012), "moss"))
    try:
        ctx.scatter(None, 0, shape="blade", size=(0.07, 0.012), mat="moss", align="normal", points=pts_m, name="moss_tufts")
    except Exception as e:
        print("moss skipped", e)
