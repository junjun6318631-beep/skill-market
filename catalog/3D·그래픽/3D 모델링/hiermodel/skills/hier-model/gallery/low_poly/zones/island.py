"""Zone: island   (path island)
Proxy (the planned mass you must fill; see hm.py blueprint): [{"box": {"c": [0, 0, 0.05], "size": [3.3, 3.3, 0.3]}}, {"ellipsoid": {"c": [0, 0, -0.5], "r": [1.4, 1.4, 0.8]}}]
Budget: 250 parts   bbox min [-1.7, -1.7, -1.4] max [1.7, 1.7, 0.25]
Anchors (must line up with neighbours):
  (none)
Connections:
  (none)
Brief: floating island: an inverted faceted rock cone underneath with layered strata and a few hanging rocks, a flat grassy top at z ~0.15 with a slightly raised hill at the back, dirt path from the dock (front -Y) to the camp, a small pond with water plane on the right (-X) side, scattered boulders on the rim
Style: low_poly - read references/styles.md#low_poly
  materials: accent, canvas, dark, dirt, fire, glass, glow, grass, grass2, leaf, metal, primary, red, rock, rubber, secondary, water, wood
"""
from hmlib import detail as D
import math

TOP = 0.15


def rim_profile(ctx, n, r, jit):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + 0.2
        rr = r * (1 - jit * ctx.rng.random())
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts


def blob(ctx, cx, cy, r, n=7, jit=0.25):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + ctx.rng.random() * 0.4
        rr = r * (1 - jit * ctx.rng.random())
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def rock(ctx, p, s, mat="rock", tilt=25):
    """chunky faceted rock: a low 5-sided sphere, squashed."""
    sp = ctx.sphere(p, s, mat=mat, verts=5)
    return sp


def build(ctx):
    rng = ctx.rng
    # ---- 1. primary forms --------------------------------------------------
    # grass top: irregular 10-gon slab, z 0..0.15
    top_pts = [(1.62 * math.cos(a), 1.62 * math.sin(a)) for a in
               [2 * math.pi * i / 10 + 0.15 for i in range(10)]]
    top_pts = [(x * (0.93 + 0.07 * ((i * 7) % 3)), y * (0.93 + 0.07 * ((i * 7) % 3)))
               for i, (x, y) in enumerate(top_pts)]
    ctx.prism((0, 0, 0.075), top_pts, 0.15, mat="grass", name="top")

    # inverted strata cone: stacked frustums (rock / dirt bands), spun so facets never line up
    zs = [0.0, -0.2, -0.45, -0.7, -0.95, -1.2, -1.4]
    rs = [1.58, 1.46, 1.28, 1.04, 0.78, 0.45, 0.10]
    mats = ["dirt", "rock", "dirt", "rock", "rock", "dirt"]
    for i in range(6):
        h = zs[i] - zs[i + 1]
        ctx.cyl((0, 0, zs[i] - h / 2), rs[i + 1], h, mat=mats[i], verts=8, r2=rs[i],
                spin=18 * i, name="strata")

    # ---- 2. secondary forms ------------------------------------------------
    # raised hill at the back (two stacked facets)
    ctx.cyl((0, 0.85, TOP + 0.04), 0.78, 0.08, mat="grass2", verts=8, r2=0.58, spin=10, name="hill")
    ctx.cyl((0.05, 0.9, TOP + 0.1), 0.5, 0.06, mat="grass", verts=7, r2=0.34, spin=30, name="hill_top")

    # grass2 patches on the flat top (flat decals, 2 mm above)
    for (x, y, r) in [(0.9, -0.2, 0.34), (1.0, 0.5, 0.3), (-0.5, -0.9, 0.3), (0.5, -1.0, 0.26),
                      (-1.1, 0.9, 0.3), (0.2, 0.2, 0.2), (-0.3, 0.5, 0.22), (1.15, -0.9, 0.22)]:
        ctx.prism((0, 0, TOP + 0.006), blob(ctx, x, y, r, 7), 0.012, mat="grass2", name="patch")

    # dirt path: front rim -> centre, staggered slabs
    path = [(0.0, -1.55), (0.05, -1.3), (-0.05, -1.05), (0.1, -0.8), (0.0, -0.55),
            (-0.1, -0.3), (0.0, -0.1)]
    for i, (x, y) in enumerate(path):
        w = 0.34 - 0.012 * i
        ctx.box((x, y, TOP + 0.007), (w, 0.3, 0.014), mat="dirt", rot=(0, 0, 8 * (-1) ** i), name="path")
    for i, (x, y) in enumerate(path[:5]):
        for s in (1, -1):
            ctx.box((x + s * (0.22 + 0.02 * (i % 2)), y + 0.05, TOP + 0.02), (0.07, 0.09, 0.04),
                    mat="rock", rot=(0, 0, 20 * s + 7 * i), name="path_stone")

    # pond on -X side: dirt bank, water, stones, reeds
    px, py = -0.95, 0.15
    ctx.prism((0, 0, TOP + 0.008), blob(ctx, px, py, 0.5, 8, 0.1), 0.016, mat="dirt", name="bank")
    ctx.prism((0, 0, TOP + 0.02), blob(ctx, px, py, 0.4, 8, 0.1), 0.014, mat="water", name="water")
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.4
        rock(ctx, (px + 0.5 * math.cos(a), py + 0.5 * math.sin(a), TOP + 0.03), 0.06 + 0.02 * (i % 3),
             mat="rock")
    for (dx, dy) in [(0.42, 0.28), (0.36, 0.38), (0.5, 0.2)]:
        ctx.cyl((px - dx + 0.6, py + dy - 0.2, TOP + 0.06), 0.012, 0.12, mat="leaf", verts=4, r2=0.0, name="reed")

    # boulders along the rim
    for i, (a, s) in enumerate([(20, 0.13), (65, 0.09), (115, 0.15), (160, 0.1), (205, 0.12),
                                (250, 0.09), (300, 0.14), (335, 0.1)]):
        ar = math.radians(a)
        r = 1.4
        x, y = r * math.cos(ar), r * math.sin(ar)
        if abs(y + 1.5) < 0.3 and abs(x) < 0.3:
            continue
        ctx.sphere((x, y, TOP + 0.02), s * 0.62, mat="rock", verts=5, rot=(0, 0, a), name="boulder")
        ctx.sphere((x * 0.92, y * 0.92, TOP + 0.03), s * 0.55, mat="rock", verts=5, rot=(20, 0, a * 2),
                   name="pebble")

    # rock chunks protruding from the strata sides (faceted, tilted)
    for i in range(26):
        a = 2 * math.pi * i / 26 + 0.1 * (i % 3)
        zi = 1 + i % 4
        z = zs[zi] - 0.1
        r = rs[zi] * 0.97
        s = 0.11 + 0.05 * ((i * 5) % 3)
        ctx.box((r * math.cos(a), r * math.sin(a), z), (s * 1.3, s, s * 0.8),
                mat=("rock", "dirt")[(i + zi) % 2], taper=(0.7, 0.7), rot=(15 * (i % 3), 20, math.degrees(a)),
                name="chunk")

    # big strata ledges: wide wedges wrapped round the cone (large forms)
    for i in range(14):
        a = 2 * math.pi * i / 14 + 0.15
        zi = (i % 4) + 1
        r = rs[zi] * 0.72
        ctx.wedge((r * math.cos(a), r * math.sin(a), zs[zi] - 0.12), (0.8, 0.5, 0.42),
                  mat="rock", rot=(0, 0, math.degrees(a) - 90 + 180), name="ledge")
    # grass rim facets in two greens, wrapped round the top edge
    for i in range(12):
        a = 2 * math.pi * i / 12 + 0.1
        ctx.box((1.45 * math.cos(a), 1.45 * math.sin(a), TOP - 0.02), (0.45, 0.2, 0.06),
                mat=("grass2", "grass")[i % 2], rot=(0, 0, math.degrees(a) + 90), name="rim")
    # big lower slabs and mid-cone crags
    for i in range(10):
        a = 2 * math.pi * i / 10 + 0.5
        zi = 2 + (i % 3)
        r = rs[zi] * 0.85
        ctx.box((r * math.cos(a), r * math.sin(a), zs[zi] - 0.18), (0.5, 0.42, 0.55),
                mat="dirt", taper=(0.45, 0.6), rot=(0, 180, math.degrees(a)), name="crag")
    # hill facets: wedge slopes around the raised hill
    for i in range(8):
        a = 2 * math.pi * i / 8
        ctx.wedge((0.05 + 0.5 * math.cos(a), 0.9 + 0.5 * math.sin(a), TOP + 0.03), (0.34, 0.26, 0.07),
                  mat=("grass2", "grass")[i % 2], rot=(0, 0, math.degrees(a) - 90), name="hill_facet")
    # second ring of rim stones and rock steps near the dock and pond
    for i in range(14):
        a = 2 * math.pi * i / 14 + 0.3
        x, y = 1.28 * math.cos(a), 1.28 * math.sin(a)
        if y < -1.0 and abs(x) < 0.45:
            continue
        ctx.box((x, y, TOP + 0.03), (0.2, 0.15, 0.1), mat=("rock", "dirt")[i % 2], taper=(0.6, 0.6),
                rot=(0, 0, math.degrees(a) + 30), name="rim_stone")
    # hanging rocks below
    for (x, y, h, r) in [(0.35, 0.2, 0.5, 0.2), (-0.4, -0.25, 0.6, 0.17), (0.0, 0.0, 0.0, 0.0),
                         (0.15, -0.45, 0.4, 0.13), (-0.2, 0.4, 0.35, 0.12)]:
        if h <= 0:
            continue
        ctx.cyl((x, y, -0.7 - h / 2), 0.02, h, mat="rock", verts=5, r2=r, name="hang")
    for (x, y, z, s) in [(0.55, -0.4, -1.0, 0.1), (-0.5, 0.3, -1.1, 0.09), (-0.1, -0.6, -1.25, 0.08)]:
        ctx.sphere((x, y, z), s, mat="rock", verts=5, name="floating_rock")

    # ---- 3. tertiary: tufts and flowers ------------------------------------
    n = 0
    while n < 52:
        x, y = rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4)
        if x * x + y * y > 1.45 ** 2 or (abs(x) < 0.3 and y < 0.0) or (x + 0.95) ** 2 + (y - 0.15) ** 2 < 0.65 ** 2:
            continue
        ctx.cyl((x, y, TOP + 0.04), 0.035, 0.08, mat=("grass2", "leaf")[n % 2], verts=4, r2=0.0,
                spin=rng.uniform(0, 90), name="tuft")
        n += 1
    n = 0
    while n < 10:
        x, y = rng.uniform(-1.3, 1.3), rng.uniform(-1.3, 1.3)
        if x * x + y * y > 1.4 ** 2 or (abs(x) < 0.3 and y < 0.2) or (x + 0.95) ** 2 + (y - 0.15) ** 2 < 0.65 ** 2 \
                or abs(y) < 0.4 and abs(x) < 0.6:
            continue
        ctx.cyl((x, y, TOP + 0.04), 0.008, 0.08, mat="leaf", verts=4, name="stem")
        ctx.sphere((x, y, TOP + 0.09), 0.03, mat=("red", "accent")[n % 2], verts=5, name="flower")
        n += 1
