"""Zone: roof - steep blue shingle roof, gables, ridge beam, dormer, chimney top, anvil sign."""
import math
from hmlib import detail as D

YC = 0.35                    # ridge line y
EYF, EYB = -1.5, 2.2         # eave edges
EZ = 3.28                    # slab top line at the eave edge
RZ = 4.78                    # slab top line at the ridge
DY = YC - EYF
DZ = RZ - EZ
L = math.hypot(DY, DZ)
COS, SIN = DY / L, DZ / L
HX = 2.5                     # slab half length
CHX, CHY = 1.99, 0.6         # chimney centre


def sag(x):
    return 0.12 * max(0.0, 1 - (x / 2.7) ** 2)


def top_z(y):
    return EZ + (y - EYF) * DZ / DY if y < YC else EZ + (EYB - y) * DZ / DY


def pt(side, s, x, off=0.0):
    """point on the slab top line at slope distance s, lifted off along the normal."""
    if side < 0:
        y, z, n = EYF + s * COS, EZ + s * SIN, (0, -SIN, COS)
    else:
        y, z, n = EYB - s * COS, EZ + s * SIN, (0, SIN, COS)
    return (x + 0.0, y + n[1] * off, z + n[2] * off - sag(x))


def nrm(side):
    return (0, -SIN * (1 if side < 0 else -1), COS)


def build(ctx):
    rng = ctx.rng
    kit = ctx.kit

    # ================= 1. primary forms ==================================
    # dark attic core filling between the wall plates and the roof slabs
    xr = 1.93
    prof = [(-(3.1), -0.95), (-(3.1), 1.85)]
    zf = top_z(-0.95) - 0.26
    zb = top_z(1.85) - 0.26
    poly = [(-3.1, -0.95), (-3.1, 1.85), (-zb, 1.85), (-(RZ - 0.3), YC), (-zf, -0.95)]
    ctx.prism((0, 0, 0), poly, 2 * xr, mat="dark", rot=(0, 90, 0), name="attic_core")

    # plastered gable triangles (+ timber) at both ends
    for s in (1, -1):
        gp = [(-3.1, -0.9), (-3.1, 1.8), (-(top_z(1.8) - 0.3), 1.8), (-(RZ - 0.32), YC),
              (-(top_z(-0.9) - 0.3), -0.9)]
        ctx.prism((s * 1.84, 0, 0), gp, 0.22, mat="secondary", rot=(0, 90, 0), name="gable")
        xo = s * 1.97
        # tie beam, king post, struts, collar
        ctx.box((xo, YC + 0.45, 3.2), (0.14, 2.8, 0.16), mat="darkwood", bevel=0.03, name="gable_tie")
        ctx.box((xo, YC, 3.95), (0.14, 0.2, 1.4), mat="wood", bevel=0.03, name="gable_post")
        ctx.box((xo, YC + 0.0, 4.2), (0.14, 1.5, 0.14), mat="darkwood", bevel=0.03, name="gable_collar")
        for q in (1, -1):
            ln = math.hypot(0.9, 0.9)
            ctx.box((xo, YC + q * 0.62, 3.65), (0.14, ln, 0.14), mat="darkwood", bevel=0.03,
                    rot=(q * 45, 0, 0), name="gable_strut")
        kit.fastener((xo + s * 0.07, YC, 4.3), (s, 0, 0))
        kit.fastener((xo + s * 0.07, YC, 3.6), (s, 0, 0))

    # underlayer slabs (3 sagging segments per slope)
    segs = (-1.7, 0.0, 1.7)
    for side in (-1, 1):
        for xc in segs:
            c = pt(side, L / 2, xc, off=-0.1)
            f = ctx.frame(c, dir=nrm(side), w=1.8, h=L + 0.04)
            ctx.box(c, (1.8, L + 0.04, 0.2), mat="roof", orient=f, bevel=0.03, name="slab")

    # ridge beam: sagging chunky segments, skipping the chimney
    rz0 = RZ + 0.07
    for (a, b) in ((-2.55, -1.15), (-1.15, 0.3), (0.3, 1.6), (2.4, 2.55)):
        xm = (a + b) / 2
        ctx.box((xm, YC, rz0 - sag(xm)), (b - a + 0.04, 0.4, 0.3), mat="wood", bevel=0.04, name="ridge_beam")
    # ridge cap saddles, finials
    cx_list = [-2.4, -1.95, -1.5, -1.05, -0.6, -0.15, 0.3, 0.75, 1.2]
    for x in cx_list:
        ctx.box((x, YC, rz0 + 0.16 - sag(x)), (0.42, 0.5, 0.1), mat="roof", bevel=0.03, name="ridge_cap",
                rot=(0, 0, rng.uniform(-3, 3)))
    for s in (1, -1):
        ctx.sphere((s * 2.52, YC, rz0 + 0.18), 0.1, mat="gold", verts=10, name="finial")
        ctx.cyl((s * 2.52, YC, rz0 + 0.06), 0.06, 0.16, mat="darkwood", verts=8, name="finial_base")

    # bargeboards (4) + eave fascia (2)
    for s in (1, -1):
        for side in (-1, 1):
            c = pt(side, L / 2, s * 2.56, off=-0.05)
            f = ctx.frame(c, dir=nrm(side), w=0.18, h=L + 0.2)
            ctx.box(c, (0.18, L + 0.2, 0.36), mat="wood", orient=f, bevel=0.035, name="bargeboard")
            # lighter painted edge strip on the board face
            c2 = pt(side, L / 2, s * 2.656, off=0.02)
            ctx.box(c2, (0.03, L + 0.14, 0.12), mat="cloth", orient=f, bevel=0.01, name="board_trim")
    for side, ey in ((-1, EYF), (1, EYB)):
        ctx.box((0, ey + (0.02 if side < 0 else -0.02), EZ - 0.1), (5.2, 0.16, 0.2), mat="darkwood",
                bevel=0.03, name="fascia")

    # ================= chimney through the roof ==========================
    ctx.box((CHX, CHY, 4.2), (0.5, 0.86, 1.8), mat="stone", bevel=0.05, name="shaft_core")
    ctx.box((CHX, CHY, 5.0), (0.5, 0.86, 0.6), mat="stone", bevel=0.05, name="shaft_top")
    # stone courses on the shaft
    for zi, z0 in enumerate((3.4, 3.88, 4.36, 4.84)):
        for (fx, fy, nx, ny) in ((1, 0, 1, 0), (-1, 0, 1, 0)):
            for yy in (0.28, 0.6, 0.92):
                if zi % 2:
                    yy += 0.1 if yy < 0.9 else -0.1
                ctx.box((CHX + fx * 0.25, yy, z0 + 0.22), (0.1, 0.3, 0.42), mat="stone", bevel=0.04,
                        name="shaft_stone", rot=(rng.uniform(-1, 1), 0, rng.uniform(-3, 3)))
        for xx in (CHX - 0.1, CHX + 0.1):
            for fy in (1, -1):
                ctx.box((xx, CHY + fy * 0.43, z0 + 0.22), (0.3, 0.1, 0.42), mat="stone", bevel=0.04,
                        name="shaft_stone", rot=(0, rng.uniform(-1, 1), rng.uniform(-3, 3)))
    # iron band + cap
    ctx.box((CHX, CHY, 4.62), (0.58, 0.94, 0.08), mat="metal", bevel=0.02, name="chimney_band")
    for yy in (0.3, 0.9):
        kit.fastener((CHX + 0.29, yy, 4.62), (1, 0, 0))
    ctx.box((CHX, CHY, 5.1), (0.7, 1.04, 0.12), mat="stone", bevel=0.04, name="chimney_cap")
    # smoke-blackened rim + flue
    for dx, dy, sx, sy in ((0, 0.4, 0.6, 0.14), (0, -0.4, 0.6, 0.14), (0.26, 0, 0.14, 0.7), (-0.26, 0, 0.14, 0.7)):
        ctx.box((CHX + dx, CHY + dy, 5.2), (sx, sy, 0.1), mat="dark", bevel=0.03, name="soot_rim")
    ctx.box((CHX, CHY, 5.17), (0.34, 0.62, 0.06), mat="rubber", bevel=0.01, name="flue")
    # lead flashing collar at the roof
    ctx.box((CHX, CHY, 4.62 - 1.32 + 0.0), (0.72, 1.08, 0.1), mat="metal", bevel=0.03, name="flashing")

    # ================= 2. shingles ======================================
    rows = [(0.30, 0.64), (0.78, 0.64), (1.26, 0.64), (1.74, 0.64), (2.12, 0.5)]
    DCX = -1.0

    def blocked(side, s, x, w, l):
        # chimney footprint
        y0 = pt(side, s - l / 2, x)[1]
        y1 = pt(side, s + l / 2, x)[1]
        ya, yb = min(y0, y1), max(y0, y1)
        if abs(x - CHX) < 0.25 + w / 2 + 0.03 and yb > CHY - 0.47 and ya < CHY + 0.47:
            return True
        if side < 0 and abs(x - DCX) < 0.55 + w / 2 and yb > -1.0 and ya < 0.05:
            return True
        return False

    for side in (-1, 1):
        for k, (s, l) in enumerate(rows):
            x = -HX - rng.uniform(0.0, 0.25) + (0.0 if k % 2 == 0 else 0.25)
            while x < HX:
                w = rng.uniform(0.42, 0.62)
                xc = x + w / 2
                if xc + w / 2 > HX + 0.1:
                    w = HX + 0.05 - x
                    xc = x + w / 2
                if w > 0.2 and not blocked(side, s, xc, w, l):
                    sj = s + rng.uniform(-0.04, 0.04)
                    off = 0.06 + 0.022 * k
                    c = pt(side, sj, xc, off=off)
                    f = ctx.frame(c, dir=nrm(side), w=w, h=l)
                    ch = 0.08
                    p = [(-w / 2, l / 2), (w / 2, l / 2), (w / 2, -l / 2 + ch), (w / 2 - ch, -l / 2),
                         (-w / 2 + ch, -l / 2), (-w / 2, -l / 2 + ch)]
                    mat = "accent" if rng.random() < 0.14 else "roof"
                    ctx.prism(c, p, 0.075, mat=mat, orient=f, spin=rng.uniform(-2.5, 2.5),
                              bevel=0.02, name="shingle")
                    if rng.random() < 0.34:
                        n = nrm(side)
                        hc = pt(side, sj - l / 2 + 0.05, xc, off=off + 0.045)
                        hf = ctx.frame(hc, dir=n, w=w, h=0.05)
                        ctx.box(hc, (w * 0.62, 0.05, 0.03), mat="accent" if mat == "roof" else "gold", orient=hf,
                                bevel=0.01, name="shingle_hl")
                x += w + rng.uniform(-0.01, 0.015)

    # ================= 3. dormer ========================================
    dy0 = -0.9
    ctx.box((DCX, dy0, 3.82), (1.0, 0.18, 0.76), mat="secondary", bevel=0.04, name="dormer_front")
    gpf = [(DCX - 0.5, 4.19), (DCX + 0.5, 4.19), (DCX, 4.78)]
    ctx.prism((0, dy0, 0), gpf, 0.18, mat="secondary", rot=(90, 0, 0), name="dormer_gable")
    for s in (1, -1):
        ctx.box((DCX + s * 0.52, -0.4, 3.9), (0.14, 1.0, 0.7), mat="secondary", bevel=0.03, name="dormer_cheek")
    # window with frame, shutters
    ctx.box((DCX, dy0 - 0.1, 3.85), (0.52, 0.04, 0.52), mat="glass", bevel=0.0, name="dormer_pane")
    for dz in (-0.3, 0.3):
        ctx.box((DCX, dy0 - 0.1, 3.85 + dz), (0.62, 0.08, 0.1), mat="darkwood", bevel=0.02, name="dormer_frame")
    for dx in (-0.31, 0.31):
        ctx.box((DCX + dx, dy0 - 0.1, 3.85), (0.1, 0.08, 0.7), mat="darkwood", bevel=0.02, name="dormer_frame")
    ctx.box((DCX, dy0 - 0.1, 3.85), (0.52, 0.06, 0.07), mat="darkwood", bevel=0.015, name="dormer_mullion")
    for s in (1, -1):
        ctx.box((DCX + s * 0.46, dy0 - 0.12, 3.85), (0.17, 0.05, 0.56), mat="cloth", bevel=0.02, name="dormer_shutter",
                rot=(0, 0, s * 2.5))
    ctx.box((DCX, dy0 - 0.17, 3.52), (0.8, 0.2, 0.09), mat="wood", bevel=0.025, name="dormer_sill")
    # small gabled roof: two slabs + shingles + ridge
    dang = math.degrees(math.atan2(0.62, 0.5))
    dl = math.hypot(0.5, 0.62) + 0.1
    for s in (1, -1):
        cxx = DCX + s * 0.27
        ctx.box((cxx, -0.45, 4.52), (dl, 1.05, 0.12), mat="darkwood", bevel=0.02, rot=(0, s * dang * 0 + (-s) * 0, 0) if False else (0, -s * 0 + 0, 0), name="dormer_slab") if False else None
    for s in (1, -1):
        ang = s * math.degrees(math.atan2(0.52, 0.6))
        cxx = DCX + s * 0.34
        czz = 4.46
        ctx.box((cxx, -0.42, czz), (0.9, 1.1, 0.12), mat="darkwood", bevel=0.02, rot=(0, ang, 0), name="dormer_slab")
        for r in range(3):
            for q in range(2):
                yy = -0.8 + r * 0.38
                u = 0.2 + q * 0.38
                px = DCX + s * (0.07 + u * math.cos(math.radians(ang)))
                pz = 4.72 - u * abs(math.sin(math.radians(ang))) + 0.08
                ctx.box((px, yy, pz + 0.0), (0.4, 0.46, 0.07), mat="roof" if (r + q) % 3 else "accent",
                        bevel=0.02, rot=(rng.uniform(-3, 3), ang, 0), name="dormer_shingle")
    ctx.box((DCX, -0.42, 4.84), (0.2, 1.2, 0.16), mat="wood", bevel=0.03, name="dormer_ridge")
    ctx.sphere((DCX, dy0 - 0.17, 4.82), 0.06, mat="gold", verts=8, name="dormer_finial")

    # ================= 4. anvil sign over the door ======================
    sy = -1.28
    ctx.box((0, -0.97, 3.0), (0.08, 0.14, 0.08), mat="metal", bevel=0.02, name="sign_mount")
    ctx.box((0, (-0.9 + sy) / 2 - 0.02, 3.0), (0.07, 0.5, 0.07), mat="metal", bevel=0.02, name="bracket_arm")
    ctx.box((0, -1.12, 2.82), (0.06, 0.07, 0.4), mat="metal", bevel=0.02, name="bracket_post_front", rot=(-45, 0, 0))
    ctx.torus((0, sy - 0.02, 3.0), 0.05, 0.015, mat="metal", verts=10, minor=5, rot=(0, 90, 0), name="bracket_curl")
    for dx in (-0.22, 0.22):
        ctx.box((dx, sy, 2.92), (0.03, 0.03, 0.14), mat="metal", bevel=0.008, name="chain")
        ctx.sphere((dx, sy, 3.0), 0.035, mat="metal", verts=8, name="chain_ring")
    sign = ctx.box((0, sy, 2.7), (0.66, 0.09, 0.44), mat="wood", bevel=0.035, name="sign_board", rot=(0, 0, 1.5))
    for dz in (-0.2, 0.2):
        ctx.box((0, sy - 0.02, 2.7 + dz), (0.7, 0.07, 0.07), mat="darkwood", bevel=0.02, name="sign_trim")
    for dx in (-0.31, 0.31):
        ctx.box((dx, sy - 0.02, 2.7), (0.07, 0.07, 0.38), mat="darkwood", bevel=0.02, name="sign_trim")
    anvil = [(-0.1, -0.11), (0.1, -0.11), (0.075, -0.06), (0.04, -0.045), (0.04, -0.005), (0.17, 0.005),
             (0.17, 0.05), (-0.1, 0.05), (-0.2, 0.0), (-0.1, -0.005), (-0.04, -0.005), (-0.04, -0.045),
             (-0.075, -0.06)]
    ctx.prism((0, sy - 0.055, 2.7), anvil, 0.03, mat="metal", rot=(90, 0, 0), bevel=0.008, name="anvil_emblem")
    for dx in (-0.27, 0.27):
        for dz in (-0.17, 0.17):
            kit.fastener((dx, sy - 0.055, 2.7 + dz), (0, -1, 0))
    ctx.sphere((0.17, sy - 0.07, 2.62), 0.025, mat="ember", verts=6, name="spark")

    # eave rafter tails under the long eaves
    for x in (-2.2, -1.5, -0.8, 0.8, 1.5, 2.2):
        ctx.box((x, EYF + 0.1, EZ - 0.17), (0.16, 0.5, 0.14), mat="darkwood", bevel=0.03, name="rafter_tail",
                rot=(-20, 0, 0))
    for x in (-2.0, -1.0, 0.0, 1.0, 2.0):
        ctx.box((x, EYB - 0.1, EZ - 0.17), (0.16, 0.5, 0.14), mat="darkwood", bevel=0.03, name="rafter_tail",
                rot=(20, 0, 0))
