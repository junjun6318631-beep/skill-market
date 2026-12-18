"""Zone: walls - ruined Gothic chapel side walls, back wall with lancet window, buttresses,
engaged columns, rib springers, chains, banners, ivy."""
import math
from mathutils import Vector
from hmlib import detail as D

XI, XO = 2.35, 2.85          # inner / outer wall faces (abs x)
Y0, Y1 = -1.2, 3.0
ZB = 0.19                    # wall foot
SILL = 2.0                   # side-wall window sill
SPRING = 4.0                 # side-wall arch spring line
WINS = [(-0.25, 0.65), (1.10, 2.0)]   # side-wall window openings (y)
YB_IN = 2.5                  # inner face of the back wall
BW = (-0.65, 0.65)           # back window opening (x)
BSILL, BSPRING = 1.8, 4.2


def arc_left(a, b, s, n):
    w = b - a
    return [(b + w * math.cos(math.radians(180 - 60.0 * i / n)),
             s + w * math.sin(math.radians(180 - 60.0 * i / n))) for i in range(n + 1)]


def arc_right(a, b, s, n):
    w = b - a
    return [(a + w * math.cos(math.radians(60 - 60.0 * i / n)),
             s + w * math.sin(math.radians(60 - 60.0 * i / n))) for i in range(n + 1)]


def notch(a, b, s, zs, n=5):
    """outline of a pointed-arch opening, left to right, from the sill line zs."""
    return [(a, zs), (a, s)] + arc_left(a, b, s, n)[1:] + arc_right(a, b, s, n)[1:] + [(b, zs)]


def build(ctx):
    rng = ctx.rng
    R = rng.uniform

    # ------------------------------------------------------------ helpers
    def poly(kind, c, pts, depth, mat="primary", **kw):
        if kind == "x":
            return ctx.prism((c, 0, 0), pts, depth, mat=mat, rot=(90, 0, 90), **kw)
        return ctx.prism((0, c, 0), pts, depth, mat=mat, rot=(90, 0, 0), **kw)

    def piece(kind, c, pts, depth, mat="primary", name="voussoir"):
        u0 = sum(p[0] for p in pts) / len(pts)
        z0 = sum(p[1] for p in pts) / len(pts)
        loc = [(p[0] - u0, p[1] - z0) for p in pts]
        if kind == "x":
            return ctx.prism((c, u0, z0), loc, depth, mat=mat, rot=(90, 0, 90), name=name)
        return ctx.prism((u0, c, z0), loc, depth, mat=mat, rot=(90, 0, 0), name=name)

    def bx(kind, c, u, z, wu, h, depth, mat="primary", name="block", rz=0.0, **kw):
        if kind == "x":
            return ctx.box((c, u, z), (depth, wu, h), mat=mat, name=name, rot=(rz, 0, 0), **kw)
        return ctx.box((u, c, z), (wu, depth, h), mat=mat, name=name, rot=(0, rz, 0), **kw)

    def ring(kind, face, out, a, b, s, mat="primary", t=0.16, depth=0.12, skip=(), jambs=True, zsill=None):
        """voussoir ring round a pointed opening (2 x 3 blocks + keystone + jamb strips)."""
        w = b - a
        n = 3
        c = face + out * depth / 2
        parts = []
        k = 0
        for i in range(n):
            t0, t1 = math.radians(180 - 60.0 * i / n), math.radians(180 - 60.0 * (i + 1) / n)
            q = [(b + w * math.cos(t0), s + w * math.sin(t0)), (b + (w + t) * math.cos(t0), s + (w + t) * math.sin(t0)),
                 (b + (w + t) * math.cos(t1), s + (w + t) * math.sin(t1)), (b + w * math.cos(t1), s + w * math.sin(t1))]
            if k not in skip:
                parts.append(piece(kind, c, q, depth, mat="dark" if k % 4 == 1 else mat))
            k += 1
        for i in range(n):
            t0, t1 = math.radians(60.0 * (n - i) / n), math.radians(60.0 * (n - i - 1) / n)
            q = [(a + w * math.cos(t0), s + w * math.sin(t0)), (a + (w + t) * math.cos(t0), s + (w + t) * math.sin(t0)),
                 (a + (w + t) * math.cos(t1), s + (w + t) * math.sin(t1)), (a + w * math.cos(t1), s + w * math.sin(t1))]
            if k not in skip:
                parts.append(piece(kind, c, q, depth, mat="dark" if k % 4 == 1 else mat))
            k += 1
        # keystone
        m = (a + b) / 2
        ap = s + w * 0.866
        if k not in skip:
            parts.append(piece(kind, c, [(m, ap), (m - t * 0.5, ap + t * 0.866 + 0.0), (m + t * 0.5, ap + t * 0.866)],
                               depth + 0.03))
        if jambs and zsill is not None:
            for ua in (a - t / 2, b + t / 2):
                parts.append(bx(kind, c, ua, (zsill + s) / 2, t, s - zsill, depth, mat=mat, name="jamb"))
        return parts

    def ashlar(kind, face, out, regions, depth=0.05, miss=0.1, ws=(0.62, 0.98), hs=(0.38, 0.52)):
        for (u0, u1, z0, z1) in regions:
            z = z0
            row = 0
            while z < z1 - 0.12:
                h = min(R(*hs), z1 - z)
                u = u0 - (0.0 if row % 2 == 0 else R(0.25, 0.5))
                while u < u1 - 0.06:
                    wd = R(*ws)
                    ua, ub = max(u, u0), min(u + wd, u1)
                    u += wd
                    if ub - ua < 0.2:
                        continue
                    if rng.random() < miss:
                        continue
                    bx(kind, face + out * depth / 2, (ua + ub) / 2, z + h / 2, ub - ua - 0.03, h - 0.03,
                       depth * R(0.7, 1.3), mat="dark" if rng.random() < 0.18 else "primary", name="ashlar")
                z += h
                row += 1

    def tracery_arch(kind, c, a, b, s, depth=0.16, t=0.07, mat="primary", upv=None, cut=None):
        pts = arc_left(a, b, s, 4) + arc_right(a, b, s, 4)[1:]
        if cut is not None:
            pts = pts[:cut]
        path = [Vector((c, u, z)) if kind == "x" else Vector((u, c, z)) for (u, z) in pts]
        prof = [(-t / 2, -depth / 2), (t / 2, -depth / 2), (t / 2, depth / 2), (-t / 2, depth / 2)]
        return ctx.loft(path, prof, up=upv, mat=mat, name="tracery")

    # ------------------------------------------------------------ 1. primary masses
    top_nx = [(-1.2, 5.35), (-0.9, 5.6), (-0.3, 5.5), (0.2, 5.62), (0.7, 5.45), (1.1, 5.6), (1.7, 5.35),
              (2.0, 5.55), (2.5, 5.62), (3.0, 5.3)]
    bot = [(Y0, SILL)] + notch(WINS[0][0], WINS[0][1], SPRING, SILL) + notch(WINS[1][0], WINS[1][1], SPRING, SILL) + [(Y1, SILL)]
    poly("x", -2.6, bot + list(reversed(top_nx)), 0.5, name="wall_L_core")
    ctx.box((-2.6, 0.9, (ZB + SILL) / 2), (0.5, 4.2, SILL - ZB), mat="primary", name="wall_L_sill")

    # +X wall: collapsed. P1 (front pier, jagged), P2 (rear piers around window 2, stepped down)
    p1_top = [(-1.2, 4.1), (-1.05, 4.55), (-0.8, 4.7), (-0.55, 4.3), (-0.45, 4.5), (-0.25, 4.0)]
    poly("x", 2.6, [(Y0, SILL), (-0.25, SILL)] + list(reversed(p1_top)), 0.5, name="wall_R_front")
    p2_top = [(0.65, 3.4), (0.8, 3.75), (0.95, 4.2), (1.12, 4.9), (1.55, 5.0), (1.9, 5.15), (2.2, 4.6),
              (2.45, 4.7), (2.75, 4.4), (3.0, 4.9)]
    poly("x", 2.6, [(0.65, SILL)] + notch(WINS[1][0], WINS[1][1], SPRING, SILL) + [(Y1, SILL)] + list(reversed(p2_top)),
         0.5, name="wall_R_rear")
    ctx.box((2.6, 0.9, (ZB + SILL) / 2), (0.5, 4.2, SILL - ZB), mat="primary", name="wall_R_sill")

    # back wall
    btop = [(-2.85, 5.4), (-2.45, 5.62), (-2.1, 5.7), (-1.55, 5.45), (-0.9, 5.8), (0.0, 5.72), (0.8, 5.78),
            (1.5, 5.45), (2.2, 5.62), (2.85, 5.1)]
    bbot = [(-2.85, BSPRING), (BW[0], BSPRING)] + arc_left(BW[0], BW[1], BSPRING, 5)[1:] + arc_right(BW[0], BW[1], BSPRING, 5)[1:] \
        + [(2.85, BSPRING)]
    back_upper = poly("y", 2.75, bbot + list(reversed(btop)), 0.5, name="wall_back_upper")
    for sx in (-1, 1):
        ctx.box((sx * 1.75, 2.75, (BSILL + BSPRING) / 2), (2.2, 0.5, BSPRING - BSILL), mat="primary", name="back_pier")
    ctx.box((0, 2.75, (ZB + BSILL) / 2), (5.7, 0.5, BSILL - ZB), mat="primary", name="back_sill")
    # wall feet (weathered base courses outside)
    ctx.box((-XO - 0.05, 0.9, 0.42), (0.1, 4.2, 0.5), mat="dark", name="foot_L")
    ctx.box((XO + 0.05, 0.9, 0.42), (0.1, 4.2, 0.5), mat="dark", name="foot_R")

    # ------------------------------------------------------------ 2. openings: rings, sills, tracery
    # -X wall (high, intact tracery): rings both faces
    for (a, b) in WINS:
        ring("x", -XI, +1, a, b, SPRING, zsill=SILL)
        ring("x", -XO, -1, a, b, SPRING, jambs=False)
        ctx.box((-XI + 0.09, (a + b) / 2, SILL + 0.04), (0.22, b - a + 0.34, 0.09), mat="primary", name="sill")
        ctx.box((-XO - 0.08, (a + b) / 2, SILL + 0.04), (0.18, b - a + 0.2, 0.08), mat="dark", name="sill_out",
                rot=(8, 0, 0))
    # tracery in -X windows: mullion, two sub-lancets, oculus (window 2 half broken)
    for wi, (a, b) in enumerate(WINS):
        m = (a + b) / 2
        top = SPRING + 0.35 if wi == 0 else SPRING - 0.55
        bx("x", -2.6, m, (SILL + top) / 2, 0.09, top - SILL, 0.2, mat="primary", name="mullion")
        tracery_arch("x", -2.6, a + 0.02, m, SPRING - 0.2, upv=(1, 0, 0))
        if wi == 0:
            tracery_arch("x", -2.6, m, b - 0.02, SPRING - 0.2, upv=(1, 0, 0))
            ctx.torus((-2.6, m, SPRING + 0.52), 0.11, 0.028, mat="primary", rot=(0, 90, 0), verts=14, name="oculus")
        else:
            tracery_arch("x", -2.6, m, b - 0.02, SPRING - 0.2, upv=(1, 0, 0), cut=4)
    # +X wall: window 2 ring on the inner face (blocks missing), outer ring, and a mullion stump
    ring("x", XI, -1, WINS[1][0], WINS[1][1], SPRING, zsill=SILL, skip=(2,))
    ring("x", XO, +1, WINS[1][0], WINS[1][1], SPRING, jambs=False, skip=(5,))
    ctx.box((XI - 0.09, 1.55, SILL + 0.04), (0.22, 1.24, 0.09), mat="primary", name="sill", rot=(0, 0, 0))
    bx("x", 2.6, 1.55, SILL + 0.45, 0.09, 0.9, 0.2, mat="primary", name="mullion_stump", rz=3)
    ctx.box((XI - 0.05, 0.1, SILL + 0.04), (0.2, 0.8, 0.09), mat="primary", rot=(0, 0, 0), name="sill_broken")
    # back window ring + lancet tracery (broken)
    ring("y", YB_IN, -1, BW[0], BW[1], BSPRING, zsill=BSILL, t=0.2, skip=(5,))
    ctx.box((0, YB_IN - 0.1, BSILL + 0.05), (1.9, 0.26, 0.11), mat="primary", name="back_sill_ledge")
    bx("y", 2.75, 0.0, (BSILL + 4.75) / 2, 0.1, 4.75 - BSILL, 0.22, name="mullion")
    tracery_arch("y", 2.75, BW[0] + 0.02, 0.0, 3.55, depth=0.2, t=0.08, upv=(0, -1, 0))
    tracery_arch("y", 2.75, 0.0, BW[1] - 0.02, 3.55, depth=0.2, t=0.08, upv=(0, -1, 0), cut=4)
    ctx.torus((0, 2.75, 4.78), 0.26, 0.04, mat="primary", rot=(90, 0, 0), verts=16, name="oculus_broken")
    for ang in (30, 150):
        ctx.box((0.26 * 0.5 * math.cos(math.radians(ang)), 2.75, 4.78 + 0.26 * 0.5 * math.sin(math.radians(ang))),
                (0.26, 0.16, 0.05), mat="primary", rot=(0, -ang, 0), name="oculus_spoke")

    # ------------------------------------------------------------ 3. buttresses (outside)
    def buttress(sx, y, wd, pin="full"):
        xo = sx * XO
        ctx.box((xo + sx * 0.2, y, 1.08), (0.4, wd, 1.9), mat="primary", name="butt_1")
        ctx.wedge((xo + sx * 0.36, y, 2.07), (wd * 0.92, 0.2, 0.2), mat="dark", rot=(0, 0, -90 * sx), name="butt_set1")
        ctx.box((xo + sx * 0.14, y, 2.75), (0.28, wd * 0.88, 1.5), mat="primary", name="butt_2")
        if pin == "stump":
            ctx.box((xo + sx * 0.1, y, 3.7), (0.2, wd * 0.8, 0.45), mat="primary", rot=(7, 4 * sx, 0), name="butt_3_broken")
            return
        ctx.wedge((xo + sx * 0.25, y, 3.58), (wd * 0.8, 0.14, 0.16), mat="dark", rot=(0, 0, -90 * sx), name="butt_set2")
        ctx.box((xo + sx * 0.1, y, 4.05), (0.2, wd * 0.78, 1.0), mat="primary", name="butt_3")
        if pin == "none":
            return
        if pin == "full":
            ctx.box((xo + sx * 0.1, y, 4.75), (0.25, 0.25, 0.5), mat="primary", name="pinnacle_shaft")
            ctx.cyl((xo + sx * 0.1, y, 5.3), 0.22, 0.62, r2=0.0, verts=4, spin=45, mat="primary", name="pinnacle_cone")
            ctx.sphere((xo + sx * 0.1, y, 5.66), 0.045, mat="dark", name="finial")
        ctx.box((xo + sx * 0.1, y, 4.58), (0.27, wd * 0.8, 0.1), mat="dark", name="butt_cap")

    for y, wd in ((-0.75, 0.62), (0.875, 0.44), (2.5, 0.62)):
        buttress(-1, y, wd, "full")
    buttress(1, -0.75, 0.62, "full")
    buttress(1, 0.875, 0.44, "stump")
    buttress(1, 2.5, 0.62, "none")
    # the fallen pinnacle (+X, outside) and fallen blocks
    ctx.box((3.0, 1.75, 0.27), (0.25, 0.25, 0.5), mat="primary", rot=(78, 8, 12), name="fallen_pinnacle_shaft")
    ctx.cyl((2.93, 1.3, 0.3), 0.17, 0.5, r2=0.0, verts=4, spin=45, mat="primary", rot=(-82, 12, 10), name="fallen_pinnacle_cone")
    for (x, y, sz, a) in [(3.05, -0.15, (0.5, 0.3, 0.3), 25), (3.05, 0.4, (0.4, 0.32, 0.25), -40), (3.0, 2.9, (0.5, 0.3, 0.3), 70),
                          (2.95, 1.1, (0.45, 0.35, 0.3), 12)]:
        z = (ctx.surface_top(x, y) or ((x, y, 0.1), None))[0][2]
        ctx.box((x, y, z + sz[2] / 2 - 0.03), sz, mat="primary", rot=(R(-8, 8), R(-8, 8), a), name="fallen_block")
    # fallen blocks inside under the collapse
    for (x, y, sz, a) in [(2.0, 0.2, (0.6, 0.35, 0.3), 30), (1.55, 0.8, (0.45, 0.3, 0.28), -25), (1.9, -0.45, (0.4, 0.3, 0.26), 70),
                          (-1.0, 2.1, (0.5, 0.3, 0.3), 10)]:
        z = (ctx.surface_top(x, y) or ((x, y, 0.3), None))[0][2]
        ctx.box((x, y, z + sz[2] / 2 - 0.02), sz, mat="dark" if a == 70 else "primary", rot=(R(-10, 10), R(-10, 10), a),
                name="vault_rubble")
    # fallen voussoirs from the broken arch
    for (x, y, a) in [(2.4, 0.1, 40), (0.7, 1.35, 100)]:
        z = (ctx.surface_top(x, y) or ((x, y, 0.3), None))[0][2]
        ctx.prism((x, y, z + 0.1), [(-0.2, -0.1), (0.2, -0.08), (0.17, 0.12), (-0.17, 0.1)], 0.22, mat="primary",
                  rot=(R(-5, 5), R(-5, 5), a), name="fallen_voussoir")

    # ------------------------------------------------------------ 4. engaged columns + rib springers
    ribs_end = {}

    def column(sx, y, h_top=4.0, broken=False):
        cx = sx * (XI - 0.12)
        ctx.box((cx, y, 0.44), (0.4, 0.4, 0.28), mat="primary", name="col_base")
        ctx.cyl((cx, y, 0.58 + (h_top - 0.58) / 2), 0.125, h_top - 0.58, verts=10, mat="primary", name="col_shaft")
        if broken:
            return
        ctx.cyl((cx, y, h_top + 0.12), 0.2, 0.24, r2=0.14, verts=10, mat="primary", name="col_capital")
        ctx.box((cx, y, h_top + 0.27), (0.4, 0.4, 0.07), mat="dark", name="col_abacus")

    bays = [0.06, 1.66]
    col_defs = [(-0.75, [bays[0]]), (0.875, [bays[0], bays[1]]), (2.45, [bays[1]])]
    rib_prof = [(-0.07, -0.1), (0.07, -0.1), (0.07, 0.07), (0.0, 0.12), (-0.07, 0.07)]

    def rib(sx, y, ty, rise, phimax):
        x0 = sx * (XI - 0.12)
        pts = []
        for i in range(6):
            ph = math.radians(phimax * i / 5.0)
            f = 1 - math.cos(ph)
            pts.append(Vector((x0 + (0 - x0) * f, y + (ty - y) * f, 4.32 + rise * math.sin(ph))))
        ctx.loft(pts, rib_prof, mat="primary", name="rib")
        return pts[-1]

    phis = {(-1, -0.75): (68, 52), (-1, 0.875): (44, 74), (-1, 2.45): (60, 38),
            (1, -0.75): (34, 22), (1, 0.875): (0, 0), (1, 2.45): (28, 46)}
    for sx in (-1, 1):
        for (y, tys) in col_defs:
            broken = (sx == 1 and y == 0.875)
            column(sx, y, h_top=3.15 if broken else 4.0, broken=broken)
            if broken:
                continue
            ph = phis[(sx, y)]
            ribs_end[(sx, y, "t")] = rib(sx, y, y, 1.35, ph[0])
            ribs_end[(sx, y, "d")] = rib(sx, y, tys[0 if y != 0.875 else (0 if sx < 0 else 1)], 1.65, ph[1])

    # ------------------------------------------------------------ 5. ashlar courses
    ashlar("x", -XO, -1, [(-0.38, 0.6, 0.3, 2.0), (1.15, 2.12, 0.3, 2.0), (-0.3, 2.1, 4.95, 5.5)], miss=0.08)
    ashlar("x", XI, -1, [(Y0, Y1, 0.35, 2.0), (Y0, -0.3, 2.0, 4.0), (0.68, 1.07, 2.0, 3.3), (2.05, 3.0, 2.0, 4.9)], miss=0.1)
    ashlar("y", YB_IN, -1, [(-2.35, 2.35, 0.35, 1.8), (0.7, 2.35, 1.8, 4.1), (-2.35, -0.7, 1.8, 4.1)], miss=0.1)
    ashlar("x", -XI, +1, [(Y0, Y1, 0.35, 2.0), (Y0, -0.3, 2.0, 3.6), (2.05, 3.0, 2.0, 3.2)], miss=0.1)

    ashlar("y", 3.0, +1, [(-2.85, 2.85, 0.3, 1.8), (0.85, 2.85, 1.8, 3.0)], miss=0.12,
           ws=(1.0, 1.5), hs=(0.55, 0.7))
    # ------------------------------------------------------------ 6. chains, banners
    def chain(top, length, sway, mat="metal"):
        pts = []
        for i in range(7):
            f = i / 6.0
            pts.append(Vector((top[0] + sway[0] * math.sin(f * 2.2), top[1] + sway[1] * math.sin(f * 2.2),
                               top[2] - length * f)))
        ctx.loft(pts, [(-0.018, -0.009), (0.018, -0.009), (0.018, 0.009), (-0.018, 0.009)], mat=mat, twist=2880,
                 up=(1, 0, 0), name="chain")
        ctx.torus(top, 0.055, 0.012, mat="metal", rot=(0, 90, 0), name="chain_ring")
        ctx.torus(pts[-1] + Vector((0, 0, -0.06)), 0.07, 0.015, mat="rust", rot=(90, 0, 0), name="shackle")

    for key in [(-1, 0.875, "t"), (-1, -0.75, "d"), (1, 2.45, "d")]:
        e = ribs_end[key]
        chain((e.x, e.y, e.z - 0.1), R(1.9, 2.6), (R(0.15, 0.3), R(-0.15, 0.15)))
    chain((-1.9, 2.3, 5.45), 1.8, (0.1, -0.12))
    ctx.kit.fastener((-1.9, 2.3, 5.55), (0, 0, 1))

    def banner(kind, pos, up, width, drop, tail, mat="cloth"):
        n = 8
        prof = [(-width / 2 + width * i / n, 0.035 * math.sin(i * 1.5)) for i in range(n + 1)]
        prof += [(width / 2 - width * i / n, 0.035 * math.sin((n - i) * 1.5) - 0.012) for i in range(n + 1)]
        path = [Vector(pos) - Vector((0, 0, drop * f)) + Vector(up) * (-0.03 * math.sin(f * 3)) for f in (0, 0.3, 0.6, 0.85, 1.0)]
        ctx.loft(path, prof, scales=[1, 1, 0.95, 0.85, tail], up=up, mat=mat, name="banner")
        ctx.cyl(Vector(pos) + Vector((0, 0, 0.06)), 0.02, width + 0.3, mat="dark",
                dir=(0, 1, 0) if kind == "x" else (1, 0, 0), name="banner_rod")

    banner("y", (1.75, YB_IN - 0.1, 3.95), (0, -1, 0), 0.8, 1.75, 0.5)
    banner("y", (-1.75, YB_IN - 0.1, 3.9), (0, -1, 0), 0.8, 1.0, 0.7)
    banner("x", (-XI + 0.1, -0.75, 3.35), (1, 0, 0), 0.7, 1.5, 0.55, mat="cloth")

    # ------------------------------------------------------------ 7. ivy, moss, cracks
    def vine(kind, face, out, u_start, z0, z1, amp, n_leaf, width=0.07):
        pts = []
        leaves = []
        N = 8
        for i in range(N + 1):
            f = i / N
            u = u_start + amp * math.sin(f * 5 + u_start * 3)
            z = z0 + (z1 - z0) * f
            if kind == "x":
                pts.append(Vector((face + out * 0.025, u, z)))
            else:
                pts.append(Vector((u, face + out * 0.025, z)))
        ctx.loft(pts, [(-0.012, -0.01), (0.012, -0.01), (0.012, 0.01), (-0.012, 0.01)], mat="secondary", samples=3,
                 up=(1, 0, 0) if kind == "y" else (0, 1, 0), name="vine")
        nrm = (out, 0, 0) if kind == "x" else (0, out, 0)
        for _ in range(n_leaf):
            f = R(0, 1)
            b = pts[min(int(f * N), N - 1)]
            jit = Vector((0, R(-0.18, 0.18), R(-0.1, 0.1))) if kind == "x" else Vector((R(-0.18, 0.18), 0, R(-0.1, 0.1)))
            leaves.append((b + jit, nrm, (width * R(0.8, 1.3), width * R(0.5, 0.8)),
                           "moss"))
        return leaves

    ivy = []
    ivy += vine("x", -XO, -1, 0.1, 0.3, 1.95, 0.12, 70)
    ivy += vine("x", -XO, -1, 1.65, 0.3, 1.9, 0.1, 55)
    ivy += vine("x", XI, -1, 0.0, 0.35, 3.2, 0.12, 90)
    ivy += vine("y", YB_IN, -1, 2.0, 0.35, 3.0, 0.15, 60)
    ivy += vine("y", YB_IN, -1, -2.0, 0.35, 2.4, 0.12, 40)
    leaves_x = [p for p in ivy]
    if leaves_x:
        ctx.scatter(back_upper, len(leaves_x), shape="flake", size=(0.07, 0.05), mat="moss", align="tangent", points=leaves_x)

    # broken stones lying on the cut sill gap and chips on jagged tops of the collapsed wall
    for (y, w, rz) in [(-0.05, 0.5, 8), (0.3, 0.4, -12), (0.55, 0.35, 20)]:
        ctx.box((2.6, y, SILL + 0.1 + R(0, 0.06)), (0.45, w, R(0.18, 0.3)), mat="primary", rot=(rz, R(-6, 6), R(-5, 5)), name="broken_course")
    for (y, z) in [(-0.8, 4.7), (1.9, 5.15), (2.45, 4.7)]:
        ctx.box((2.6 + R(-0.1, 0.1), y, z + 0.05), (R(0.25, 0.4), R(0.25, 0.4), R(0.12, 0.2)), mat="dark" if y > 2 else "primary",
                rot=(R(-12, 12), R(-12, 12), R(0, 40)), name="top_chip")
    # moss mats on the wall feet and on the sill
    mp = []
    for _ in range(40):
        side = rng.choice((-1, 1))
        yy = R(-1.1, 2.9)
        mp.append(((side * (XI - 0.02 if rng.random() < 0.5 else XO + 0.02), yy, R(0.3, 0.75)), (side * -1, 0, 0), (R(0.08, 0.16), R(0.06, 0.1)), "moss"))
    ctx.scatter(back_upper, len(mp), shape="flake", size=(0.12, 0.08), mat="moss", align="tangent", points=mp)

    # cracks and weathering seams on the cores
    for (kind, c, u, z, ln, a) in [("x", XI - 0.002, 1.5, 3.3, 0.9, 80), ("x", -XI + 0.002, 1.0, 3.2, 0.7, 70),
                                   ("y", YB_IN - 0.002, 1.0, 3.0, 0.8, 75), ("x", XI - 0.002, -0.7, 3.2, 0.9, 100)]:
        if kind == "x":
            ctx.box((c, u, z), (0.012, 0.02, ln), mat="dark", rot=(a - 90, 0, 0), bevel=0, name="crack")
        else:
            ctx.box((u, c, z), (0.02, 0.012, ln), mat="dark", rot=(0, a - 90, 0), bevel=0, name="crack")

    # kit: memorial plaque with an emblem on the back wall pier, bolted
    f = ctx.frame((1.75, YB_IN - 0.05, 2.35), dir=(0, -1, 0), w=0.7, h=0.5)
    ctx.kit.panel(f, mat="dark")
    for fx in (-0.28, 0.28):
        for fy in (-0.18, 0.18):
            ctx.kit.fastener(f.at(fx / 0.7 * 1.0, fy / 0.5, 0.03), (0, -1, 0))
    ctx.kit.emblem(ctx.frame((-1.75, YB_IN - 0.05, 2.5), dir=(0, -1, 0), w=0.5, h=0.5))
