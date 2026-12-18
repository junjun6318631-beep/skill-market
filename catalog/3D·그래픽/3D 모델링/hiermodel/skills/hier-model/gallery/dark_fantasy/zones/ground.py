"""Zone: ground - ruined chapel floor, steps, rubble, graves, roots, bones."""
import math
from mathutils import Vector
from hmlib import detail as D

PLINTH = 0.10
FLOOR = 0.30


def build(ctx):
    rng = ctx.rng
    R = rng.uniform

    # ---------- 1. primary forms ----------
    plinth = ctx.box((0, -0.25, PLINTH / 2), (7.0, 6.4, PLINTH), mat="secondary", bevel=0, name="dirt_plinth")
    try:
        ctx.displace(plinth, 0.025, 0.7, kind="noise", keep_edges=True)
    except Exception:
        pass
    # chapel footing under the flagstones
    ctx.box((0, 0.5, 0.18), (5.7, 4.3, 0.16), mat="dark", name="footing")
    # threshold under the facade (y -2.4..-1.6), broken in three
    for i, (x0, x1) in enumerate([(-2.8, -1.1), (-1.1, 0.5), (0.5, 2.8)]):
        ctx.box(((x0 + x1) / 2, -2.0, 0.24 + 0.02 * i % 3 * 0.5), (x1 - x0 - 0.03, 0.8, 0.12 + 0.04 * (i % 2)),
                mat="primary", name="threshold")

    # flagstones: 7 x 5, uneven, some sunken, some broken away
    cols, rows = 7, 5
    x0, x1, y0, y1 = -2.8, 2.8, -1.6, 2.6
    cw, rh = (x1 - x0) / cols, (y1 - y0) / rows
    sunk = {(2, 1), (3, 3), (5, 2), (1, 4)}
    missing = {(4, 0), (2, 3)}
    slabs = []
    for c in range(cols):
        for r in range(rows):
            if (c, r) in missing:
                continue
            top = FLOOR - (0.03 if (c, r) in sunk else 0) - R(0, 0.012)
            h = top - 0.2
            w, d = cw - R(0.03, 0.06), rh - R(0.03, 0.06)
            cx = x0 + (c + 0.5) * cw + R(-0.012, 0.012)
            cy = y0 + (r + 0.5) * rh + R(-0.012, 0.012)
            mat = "primary" if rng.random() > 0.2 else "dark"
            s = ctx.box((cx, cy, 0.2 + h / 2), (w, d, h), mat=mat,
                        rot=(R(-1.2, 1.2), R(-1.2, 1.2), R(-1.5, 1.5)), name="flag")
            slabs.append(s)
    # cracks across slabs
    for _ in range(9):
        cx, cy = R(-2.5, 2.5), R(-1.3, 2.3)
        ctx.box((cx, cy, FLOOR + 0.002), (R(0.4, 0.9), 0.014, 0.006), mat="dark",
                rot=(0, 0, R(0, 180)), bevel=0, name="crack")

    # entrance steps (three, worn, each broken in two)
    tops = [0.17, 0.225, 0.275]
    for i, t in enumerate(tops):
        y = -2.55 - 0.27 * (3 - 1 - i) - 0.0
        yc = -2.4 - 0.27 * (i + 0.5) if False else -2.4 - 0.27 * (3 - i - 0.5)
        for j, (xa, xb) in enumerate([(-1.25, 0.1 + 0.2 * i), (0.1 + 0.2 * i, 1.25)]):
            ctx.box(((xa + xb) / 2, yc, t / 2 + 0.0), (xb - xa - 0.025, 0.27, t),
                    mat="primary", rot=(R(-1.5, 1.5), R(-2, 2), R(-1, 1)), name="step")
    # worn dip and chips on steps
    for _ in range(4):
        ctx.box((R(-1.1, 1.1), R(-3.1, -2.5), 0.2), (R(0.05, 0.12), R(0.04, 0.09), 0.04), mat="primary",
                rot=(R(0, 30), R(0, 30), R(0, 90)), name="chip")

    # ---------- 2. grave slabs, marker, voussoirs ----------
    def slab(x, y, ang, tilt, w=0.7, l=1.45, name="grave"):
        g = ctx.box((x, y, 0.1 + 0.05), (w, l, 0.12), mat="primary", rot=(tilt[0] * 0.5, tilt[1] * 0.5, ang), name=name)
        f = ctx.face(g, "+Z")
        ctx.kit.panel(f.sub(-0.4, -0.45, 0.4, 0.45).offset(0.0), mat="dark", thick=0.012)
        ctx.kit.emblem(f.sub(-0.25, 0.0, 0.25, 0.4).offset(0.012))
        return g
    slab(-2.5, -2.75, 8, (6, -4))
    slab(2.35, -2.65, -12, (-5, 5))
    # fallen second corner
    ctx.box((2.6, -3.05, 0.14), (0.4, 0.5, 0.08), mat="primary", rot=(10, -8, 25), name="grave_chip")

    # broken grave marker: base, stump, fallen head and arm
    ctx.box((-1.7, -3.15, 0.17), (0.5, 0.5, 0.14), mat="primary", rot=(0, 0, 6), name="marker_base")
    ctx.box((-1.7, -3.15, 0.35), (0.22, 0.2, 0.26), mat="primary", rot=(2, 1, 6), name="marker_stump")
    ctx.box((-1.25, -3.3, 0.14), (0.7, 0.2, 0.17), mat="primary", rot=(12, 0, 38), name="marker_head")
    ctx.box((-1.0, -3.0, 0.14), (0.3, 0.17, 0.12), mat="primary", rot=(0, 8, 70), name="marker_arm")

    # fallen voussoirs: tapering arch stones
    for i, (x, y, a) in enumerate([(3.1, -1.6, 20), (3.05, -0.4, 80), (-3.1, -0.9, 150),
                                   (-3.0, 0.8, 40), (3.1, 0.9, 110), (-2.0, -3.3, 5)]):
        prof = [(-0.2, -0.13), (0.2, -0.11), (0.17, 0.13), (-0.17, 0.12)]
        ctx.prism((x, y, 0.2), prof, 0.26, mat="primary", rot=(R(-70, 70) if i % 2 else 0, 0, a), name="voussoir")

    # rubble
    spots = []
    for _ in range(40):
        side = rng.choice("LRFB")
        if side == "L":
            p = (R(-3.4, -2.95), R(-2.4, 2.9))
        elif side == "R":
            p = (R(2.95, 3.4), R(-2.4, 2.9))
        elif side == "F":
            p = (R(-3.4, 3.4), R(-3.45, -2.9))
        else:
            p = (R(-3.4, 3.4), R(2.75, 2.95))
        if abs(p[0]) < 1.4 and p[1] < -2.4:
            continue
        spots.append(p)
    # a few inside the chapel at the walls' foot (corners)
    spots += [(-2.4, 2.35), (2.45, 2.3), (-2.35, -1.4), (2.4, 0.2)]
    for i, (x, y) in enumerate(spots):
        s = R(0.07, 0.22) * (1.3 if i % 9 == 0 else 1.0)
        n = rng.choice([5, 6, 7])
        prof = [(math.cos(2 * math.pi * k / n) * s * R(0.6, 1.0), math.sin(2 * math.pi * k / n) * s * R(0.6, 1.0))
                for k in range(n)]
        h = s * R(0.5, 1.0)
        z = (FLOOR + 0.02 if abs(x) < 2.8 and -1.6 < y < 2.6 else 0.1) + h * 0.2
        ctx.prism((x, y, min(z, 0.34)), prof, h, mat="dark" if i % 4 == 0 else "primary",
                  rot=(R(-20, 20), R(-20, 20), R(0, 360)), name="rubble")

    # ---------- 3. roots, bones, moss, texture ----------
    def root(pts, r0):
        n = len(pts)
        prof = [(math.cos(a) * 1, math.sin(a) * 0.8) for a in [k * math.pi / 3 for k in range(6)]]
        ctx.loft([Vector(p) for p in pts], prof, scales=[r0 * (1 - 0.8 * k / (n - 1)) for k in range(n)],
                 mat="secondary", samples=4, name="root")
    root([(3.3, 2.8, 0.2), (3.0, 2.5, 0.14), (2.7, 2.7, 0.2), (2.4, 2.4, 0.13), (2.1, 2.7, 0.12)], 0.1)
    root([(3.3, 2.5, 0.18), (3.1, 1.9, 0.12), (3.25, 1.3, 0.17), (3.0, 0.7, 0.11)], 0.07)
    root([(-3.3, 2.7, 0.22), (-3.0, 2.4, 0.13), (-3.2, 1.8, 0.2), (-2.95, 1.2, 0.12)], 0.09)
    root([(-3.3, 0.4, 0.15), (-3.0, 0.0, 0.1), (-3.2, -0.6, 0.14)], 0.06)
    root([(2.9, -3.3, 0.14), (3.1, -2.9, 0.11), (2.85, -2.5, 0.12)], 0.05)
    root([(-0.5, 2.85, 0.14), (0.1, 2.7, 0.1), (0.7, 2.85, 0.12), (1.2, 2.7, 0.09)], 0.05)

    # skull and bones near the front-right grave
    sx, sy = 1.55, -3.15
    ctx.sphere((sx, sy, 0.15), 0.085, mat="bone", rot=(0, 0, -20), name="skull")
    ctx.box((sx + 0.02, sy - 0.05, 0.12), (0.1, 0.07, 0.05), mat="bone", rot=(0, 0, -20), name="jaw")
    for dx in (-0.03, 0.03):
        ctx.sphere((sx + dx - 0.02, sy - 0.07, 0.165), 0.02, mat="dark", name="eye_socket")
    ctx.box((sx, sy - 0.06, 0.135), (0.02, 0.03, 0.03), mat="dark", name="nose")
    for (x, y, a) in [(1.0, -3.3, 30), (1.9, -3.0, -50)]:
        for (dx, s_) in ((-1, 1), (1, 1)):
            pass
        ctx.between((x - 0.15 * math.cos(math.radians(a)), y - 0.15 * math.sin(math.radians(a)), 0.12),
                    (x + 0.15 * math.cos(math.radians(a)), y + 0.15 * math.sin(math.radians(a)), 0.12),
                    0.014, mat="bone", name="femur")
        ctx.sphere((x - 0.16 * math.cos(math.radians(a)), y - 0.16 * math.sin(math.radians(a)), 0.12), 0.024, mat="bone")
        ctx.sphere((x + 0.16 * math.cos(math.radians(a)), y + 0.16 * math.sin(math.radians(a)), 0.12), 0.024, mat="bone")
    # ribs
    for i in range(5):
        ctx.torus((1.3 + 0.07 * i, -2.85 + 0.03 * i, 0.12), 0.07, 0.007, mat="bone", verts=12, minor=4,
                  rot=(90, 0, 15), name="rib")

    # moss patches
    mosses = []
    for (x, y, s) in [(-3.0, 1.5, 0.4), (3.0, 1.9, 0.35), (-1.3, -3.2, 0.3), (-2.9, -2.8, 0.45), (2.7, -3.2, 0.3),
                      (-2.7, 2.7, 0.35), (1.8, 2.85, 0.3), (-2.2, 2.3, 0.25), (2.4, -1.3, 0.22)]:
        z = FLOOR + 0.01 if abs(x) < 2.8 and -1.6 < y < 2.6 else 0.1
        m = ctx.sphere((x, y, z), s, mat="moss", hemi=True, scale=None, name="moss") if False else \
            ctx.cyl((x, y, z + 0.01), s, 0.025, mat="moss", verts=10, rot=(0, 0, R(0, 90)), name="moss")
        mosses.append(m)
    # moss hairs / pebbles / floor grit as one part each
    try:
        ctx.scatter(plinth, 260, shape="blade", size=(0.05, 0.012), mat="moss", align="normal",
                    where=lambda p, n: n[2] > 0.5 and (abs(p[0]) > 2.7 or p[1] < -2.7 or p[1] > 2.7))
        ctx.scatter(plinth, 220, shape="sphere", size=(0.03, 0.03), mat="dark", align="random",
                    where=lambda p, n: n[2] > 0.5 and (abs(p[0]) > 2.85 or p[1] < -2.6 or p[1] > 2.7))
    except Exception:
        pass
    if slabs:
        try:
            ctx.scatter(slabs[:12], 140, shape="flake", size=(0.05, 0.03), mat="dark", align="tangent",
                        where=lambda p, n: n[2] > 0.5)
        except Exception:
            pass

    # small stuff: loose pebbles, grit stones, step wear, hairline cracks, bone scraps
    for i in range(45):
        if i % 3 == 0:
            x, y = R(-2.7, 2.7), R(-1.5, 2.5); z = FLOOR
        else:
            x, y = R(-3.4, 3.4), R(-3.4, 2.95); z = 0.1
            if abs(x) < 2.9 and -2.5 < y < 2.7:
                x = math.copysign(R(2.95, 3.4), x)
        s = R(0.02, 0.05)
        ctx.prism((x, y, z + s * 0.2), [(s, 0), (s * 0.3, s * 0.8), (-s * 0.8, s * 0.4), (-s * 0.5, -s * 0.7), (s * 0.4, -s * 0.8)],
                  s * 0.9, mat="dark" if i % 2 else "primary", rot=(R(-20, 20), R(-20, 20), R(0, 360)), name="pebble")
    for i in range(12):
        ctx.box((R(-2.6, 2.6), R(-1.4, 2.4), FLOOR + 0.004), (R(0.15, 0.4), 0.01, 0.008), mat="dark",
                rot=(0, 0, R(0, 180)), bevel=0, name="crack_branch")
    for i in range(6):
        ctx.box((R(-1.1, 1.1), -2.4 - 0.27 * (i % 3) - 0.13, 0.30 - 0.05 * (i % 3)), (R(0.2, 0.4), 0.012, 0.006),
                mat="dark", rot=(0, 0, R(-15, 15)), bevel=0, name="step_crack")
    for i in range(8):
        a = R(0, 360)
        ctx.between((R(2.4, 3.3), R(-3.4, -2.8), 0.11), (R(2.4, 3.3), R(-3.4, -2.8), 0.12), 0.008, mat="bone", name="bone_scrap")
