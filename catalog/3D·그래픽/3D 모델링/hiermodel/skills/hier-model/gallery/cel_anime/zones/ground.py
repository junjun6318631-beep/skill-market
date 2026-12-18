"""Zone: ground - road, kerb, sidewalk slabs, grass verge, small street furniture (cel_anime)."""
import math
from hmlib import detail as D

ROAD_T = 0.06      # road top
WALK_T = 0.15      # sidewalk / kerb / verge top (flat: shelter, vending machines, pole stand here)
BASE_T = 0.12


def stroke(ctx, x, y, w, h, mat="line", z=ROAD_T):
    return ctx.box((x, y, z + 0.0035), (w, h, 0.007), mat=mat, bevel=0.0015, name="paint")


def letter(ctx, ch, x0, y0, cw=0.26, ch_h=0.46, t=0.07, mat="line"):
    """Block letter B/U/S on the road, x0,y0 = lower-left corner (text top toward +Y)."""
    segs = {
        "B": [("v", 0, 0, 1), ("h", 0, 1, 0.85), ("h", 0, 0.5, 0.85), ("h", 0, 0, 0.85), ("v", 1, 0.5, 0.5), ("v", 1, 0, 0.5)],
        "U": [("v", 0, 0, 1), ("v", 1, 0, 1), ("h", 0, 0, 1)],
        "S": [("h", 0, 1, 1), ("h", 0, 0.5, 1), ("h", 0, 0, 1), ("v", 0, 0.5, 0.5), ("v", 1, 0, 0.5)],
    }[ch]
    out = []
    for k, a, b, ln in segs:
        if k == "v":
            h = ch_h * ln
            out.append(stroke(ctx, x0 + a * (cw - t) + t / 2, y0 + b * ch_h + h / 2, t, h, mat))
        else:
            out.append(stroke(ctx, x0 + cw * ln / 2, y0 + b * (ch_h - t) + t / 2, cw * ln, t, mat))
    return out


def tuft(ctx, x, y, s, mat="grass", name="tuft"):
    """Flat spiky grass tuft, one prism: crisp cel silhouette."""
    pts = [(-0.5, 0), (-0.42, 0.7), (-0.25, 0.25), (-0.12, 1.0), (0.02, 0.3), (0.2, 0.85), (0.28, 0.25), (0.5, 0.55), (0.5, 0)]
    prof = [(a * s, b * s * 0.55) for a, b in pts]
    return ctx.prism((x, y, WALK_T), prof, 0.012, mat=mat, rot=(90, 0, 0), bevel=0, name=name)


def build(ctx):
    rng = ctx.rng
    # ---------------------------------------------------------------- 1. primary forms
    ctx.box((0, 1.0, BASE_T / 2), (6.2, 2.2, BASE_T), mat="dark", bevel=0.004, name="base")          # y -0.1..2.1
    ctx.box((0, -1.1, ROAD_T / 2), (6.2, 2.0, ROAD_T), mat="asphalt", bevel=0.004, name="road")      # y -2.1..-0.1
    ctx.box((0, -1.62, ROAD_T + 0.001), (6.2, 0.96, 0.002), mat="dark", bevel=0, name="lane_far")
    for i in range(6):                       # far-lane asphalt tiles, alternating tone
        ctx.box((-3.1 + 6.2 / 6 * (i + 0.5), -1.62, ROAD_T + 0.002), (6.2 / 6 - 0.02, 0.96, 0.004),
                mat="asphalt", bevel=0, name="lane_tile")
    ctx.box((-1.2, -1.6, ROAD_T + 0.004), (3.0, 0.9, 0.003), mat="dark", bevel=0, name="road_patch")
    ctx.box((-1.0, -0.6, ROAD_T + 0.003), (3.3, 0.8, 0.004), mat="secondary", bevel=0, name="bus_fill")
    for cx_, w_ in ((-2.85, 0.48), (1.3, 1.2), (2.5, 1.2)):   # near-lane tiles around the bus box
        ctx.box((cx_, -0.68, ROAD_T + 0.002), (w_, 0.9, 0.004), mat="asphalt", bevel=0, name="lane_tile")
    ctx.box((0, -0.19, ROAD_T + 0.002), (6.2, 0.1, 0.004), mat="dark", bevel=0, name="gutter")
    # kerb: separate blocks, alternating tones
    kx = [-3.1 + i * (6.2 / 6) for i in range(7)]
    for i in range(6):
        a, b = kx[i], kx[i + 1]
        ctx.box(((a + b) / 2, 0.0, WALK_T / 2), (b - a - 0.02, 0.24, WALK_T), mat="concrete" if i % 2 else "pole",
                bevel=0.01, name="kerb")
        ctx.box(((a + b) / 2, -0.06, WALK_T + 0.002), (b - a - 0.2, 0.025, 0.004), mat="line", bevel=0, name="kerb_shine")
    ctx.box((-1.0, -0.118, 0.10), (3.1, 0.012, 0.09), mat="red", bevel=0.003, name="kerb_paint")
    # grass verge at the back edge
    for i in range(6):
        a, b = kx[i], kx[i + 1]
        ctx.box(((a + b) / 2, 1.97, WALK_T / 2), (b - a - 0.03, 0.26, WALK_T), mat="grass", bevel=0.03, name="verge")

    # ---------------------------------------------------------------- 2. sidewalk slabs (kit plates)
    y_a = (0.12, 0.98)
    y_b = (0.98, 1.84)
    for i in range(2):
        w = 3.1 - 0.025
        f = ctx.frame((-1.55 + 3.1 * i, (y_a[0] + y_a[1]) / 2, BASE_T), dir=(0, 0, 1), w=w, h=y_a[1] - y_a[0] - 0.025)
        ctx.kit.panel(f, mat="concrete" if i == 0 else "pole", thick=WALK_T - BASE_T, name="slab")
    for i in range(12):
        w = 6.2 / 12
        cx = -3.1 + w * (i + 0.5)
        f = ctx.frame((cx, (y_b[0] + y_b[1]) / 2, BASE_T), dir=(0, 0, 1), w=w - 0.025, h=y_b[1] - y_b[0] - 0.025)
        ctx.kit.panel(f, mat="pole" if i % 2 == 0 else "concrete", thick=WALK_T - BASE_T, name="slab")
        # cel highlight bar in the slab corner
        ctx.box((cx - w * 0.2, y_b[0] + 0.1, WALK_T + 0.002), (w * 0.3, 0.025, 0.004), mat="line", bevel=0, name="slab_shine")

    # ---------------------------------------------------------------- 3. road paint
    bx0, bx1, by0, by1 = -2.6, 0.7, -1.0, -0.2
    t = 0.07
    stroke(ctx, (bx0 + bx1) / 2, by0 + t / 2, bx1 - bx0, t, "red", ROAD_T + 0.004)
    stroke(ctx, (bx0 + bx1) / 2, by1 - t / 2, bx1 - bx0, t, "red", ROAD_T + 0.004)
    stroke(ctx, bx0 + t / 2, (by0 + by1) / 2, t, by1 - by0, "red", ROAD_T + 0.004)
    stroke(ctx, bx1 - t / 2, (by0 + by1) / 2, t, by1 - by0, "red", ROAD_T + 0.004)
    for k, chh in enumerate("BUS"):
        for p in letter(ctx, chh, -1.55 + k * 0.42, -0.79, mat="line"):
            pass
    for i in range(6):                       # hatch stripes inside the bus box (accent)
        ctx.prism((-2.35 + i * 0.52, -0.6, ROAD_T + 0.0065), [(-0.12, -0.38), (0.12, -0.38), (0.24, 0.38), (0.0, 0.38)],
                  0.003, mat="tin", name="hatch")
    for i in range(8):
        stroke(ctx, -2.85 + i * 0.8, -1.55, 0.45, 0.07, "line")
    stroke(ctx, 0, -2.02, 6.2, 0.07, "line")
    for i in range(3):                       # crosswalk bars
        stroke(ctx, 1.95 + i * 0.5, -1.12, 0.3, 1.75, "line")
    for x in (-2.0, -0.4):                   # lane arrows
        ctx.prism((x, -1.9, ROAD_T + 0.004), [(-0.3, -0.05), (0.1, -0.05), (0.1, -0.15), (0.35, 0.0), (0.1, 0.15), (0.1, 0.05), (-0.3, 0.05)],
                  0.007, mat="line", name="paint_arrow")
    for i in range(8):                       # road studs along the centre line
        ctx.cyl((-2.6 + i * 0.8, -1.3, ROAD_T + 0.004), 0.025, 0.008, mat="accent", verts=8, bevel=0, name="stud")

    # ---------------------------------------------------------------- 4. street furniture
    for gx in (-2.9, 1.3):
        gf = ctx.frame((gx, -0.35, ROAD_T), dir=(0, 0, 1), w=0.32, h=0.16)
        ctx.box(gf.at(0, 0, 0.004), (0.36, 0.2, 0.008), mat="dark", orient=gf, bevel=0.004, name="grate_frame")
        ctx.kit.vent(gf.offset(0.008))
        for k in range(3):
            ctx.box(gf.at(-0.3 + 0.3 * k, 0, 0.016), (0.012, 0.15, 0.014), mat="metal", orient=gf, bevel=0.002, name="grate_bar")
    mc = (0.95, -1.35, ROAD_T)
    ctx.cyl((mc[0], mc[1], mc[2] + 0.006), 0.36, 0.012, mat="dark", verts=28, name="manhole_rim")
    ctx.cyl((mc[0], mc[1], mc[2] + 0.016), 0.30, 0.012, mat="metal", verts=28, name="manhole_cover")
    ctx.torus((mc[0], mc[1], mc[2] + 0.024), 0.2, 0.008, mat="dark", verts=24, name="manhole_ring")
    ctx.torus((mc[0], mc[1], mc[2] + 0.024), 0.1, 0.008, mat="dark", verts=18, name="manhole_ring")
    mf = ctx.frame((mc[0], mc[1], mc[2] + 0.022), dir=(0, 0, 1), w=0.14, h=0.14)
    ctx.kit.emblem(mf)
    sx, sy = -2.88, 0.5
    ctx.box((sx, sy, WALK_T + 0.045), (0.22, 0.22, 0.09), mat="pole", bevel=0.03, name="marker_stone")
    ctx.box((sx, sy, WALK_T + 0.095), (0.18, 0.18, 0.02), mat="concrete", bevel=0.008, name="marker_cap")
    ctx.box((sx, sy - 0.112, WALK_T + 0.045), (0.12, 0.006, 0.05), mat="red", bevel=0.002, name="marker_sign")
    ctx.sphere((sx + 0.2, sy + 0.1, WALK_T + 0.025), 0.035, mat="pole", verts=10, name="pebble")
    ctx.sphere((sx + 0.15, sy - 0.15, WALK_T + 0.02), 0.025, mat="concrete", verts=10, name="pebble")
    for i in range(6):                       # yellow tactile paving by the kerb, right of the shelter
        f = ctx.frame((0.72, 0.28 + i * 0.2, WALK_T), dir=(0, 0, 1), w=0.14, h=0.14)
        ctx.kit.panel(f, mat="accent", thick=0.008, name="tactile")

    # ---------------------------------------------------------------- 5. verge: bushes, weeds, wildflowers
    for (x, y, w, d, m) in [(-2.85, 1.96, 0.5, 0.28, "grass"), (1.0, 1.96, 0.6, 0.3, "grass"), (1.75, 1.97, 0.5, 0.28, "grass"),
                            (2.35, 1.98, 0.55, 0.26, "grass"), (-0.5, 2.0, 0.5, 0.2, "grass"), (-1.8, 2.0, 0.6, 0.2, "grass"),
                            (-1.2, 2.0, 0.5, 0.2, "secondary"), (0.2, 2.0, 0.5, 0.2, "secondary"), (-2.4, 2.0, 0.45, 0.2, "secondary"),
                            (2.85, 1.96, 0.4, 0.28, "secondary"), (-1.55, 1.99, 0.45, 0.2, "secondary"),
                            (-0.9, 1.99, 0.45, 0.2, "grass"), (0.45, 1.99, 0.4, 0.2, "grass"), (-2.0, 1.99, 0.4, 0.2, "secondary")]:
        blob = [(-w / 2, 0), (-w * 0.42, d * 0.3), (-w * 0.2, d * 0.5), (0.0, d * 0.4), (w * 0.22, d * 0.5), (w * 0.44, d * 0.3), (w / 2, 0)]
        ctx.prism((x, y - d / 2, WALK_T), blob, 0.0, mat=m, name="bush") if False else \
            ctx.box((x, y, WALK_T + 0.04), (w, d, 0.08), mat=m, bevel=0.035, taper=(0.8, 0.7), name="bush")
    spots = []
    for x in (-3.0, -2.5, -2.2, 0.75, 1.3, 2.0, 2.6, 3.0, -0.2, -1.2, -2.6, 0.2, 1.55, -1.7):
        y = 2.03 if -2.6 < x < 0.6 else 1.9 + rng.uniform(0.0, 0.1)
        spots.append((x + rng.uniform(-0.05, 0.05), y))
    for n, (x, y) in enumerate(spots):
        tuft(ctx, x, y, 0.16 + rng.uniform(0, 0.05), mat="grass" if n % 2 else "secondary")
    petal = ["red", "line", "accent", "vend2"]
    for n in range(10):
        x, y = spots[n][0] + 0.1, min(spots[n][1] + 0.03, 2.05)
        h = 0.045
        ctx.cyl((x, y, WALK_T + h / 2), 0.007, h, mat="grass", verts=5, bevel=0, name="stem")
        fr = ctx.frame((x, y, WALK_T + h), dir=(0, 0, 1), w=0.09, h=0.09)
        ctx.kit.emblem(fr, mat=petal[n % 4])
    for x in (-2.4, 2.6):
        ctx.leaf((x, 1.88, WALK_T), (x + 0.1, 1.8, WALK_T + 0.05), 0.07, mat="grass", shape="round", name="clover")
    # fallen petals / leaves on the slabs (flat cel shapes)
    for n in range(8):
        x = -2.5 + n * 0.75 + rng.uniform(-0.1, 0.1)
        y = 1.2 + rng.uniform(-0.1, 0.4) if (x < -2.6 or x > 3.0 or n % 2) else 1.6
        if -2.6 < x < 0.6 or 0.8 < x < 2.9:
            y = 1.72
        ctx.prism((x, y, WALK_T + 0.002), [(0, -0.03), (0.025, 0), (0, 0.03), (-0.025, 0)], 0.004, mat="red" if n % 2 else "accent",
                  rot=(0, 0, rng.uniform(0, 90)), bevel=0, name="petal")
