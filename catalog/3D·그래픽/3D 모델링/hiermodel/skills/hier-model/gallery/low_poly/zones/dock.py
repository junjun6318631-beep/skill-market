"""Zone: dock - wooden pier, rowboat in a hanging pool, rod, bucket, rope, lamp, land props."""
from hmlib import detail as D
import math
from mathutils import Vector

DECK = 0.25          # pier deck top
Y0, Y1 = -1.16, -1.78


def land(ctx, x, y):
    hit = ctx.surface_top(x, y)
    return hit[0][2] if hit else 0.15


def rope(ctx, a, b, r=0.007, sag=0.0, n=1, mat="canvas"):
    a, b = Vector(a), Vector(b)
    if n == 1 or sag == 0:
        return [ctx.between(a, b, r, mat=mat, r2=None)]
    pts = []
    for i in range(n + 1):
        t = i / n
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        pts.append(p)
    return [ctx.between(pts[i], pts[i + 1], r, mat=mat) for i in range(n)]


def build(ctx):
    rng = ctx.rng
    # ============ 1. primary forms ==========================================
    # pier stringers + planks
    for sx in (-0.14, 0.14):
        ctx.box((sx, (Y0 + Y1) / 2, DECK - 0.075), (0.05, abs(Y1 - Y0), 0.05), mat="dirt", name="stringer")
    n_pl = 9
    for i in range(n_pl):
        y = Y0 - 0.0705 * i - 0.03
        ln = 0.40 + 0.03 * ((i * 5) % 3)
        ctx.box((0.01 * ((i * 3) % 3 - 1), y, DECK - 0.02), (ln, 0.064, 0.04),
                mat=("wood", "dirt")[i % 2] if i % 3 else "wood", rot=(0, 0, 1.2 * ((i % 3) - 1)),
                name="plank")
    # posts (hex, under the deck, three pairs)
    for i, y in enumerate((-1.3, -1.52, -1.74)):
        for sx in (-0.2, 0.2):
            h = 0.52 + 0.04 * (i % 2)
            ctx.cyl((sx, y, -0.2 + h / 2), 0.03, h, mat="wood", verts=6, name="post")
            ctx.cyl((sx, y, -0.2 + h + 0.015), 0.034, 0.03, mat="dirt", verts=6, r2=0.015, name="post_cap")
            ctx.box((sx, y, DECK - 0.075), (0.065, 0.065, 0.05), mat="dirt", name="post_clamp")
    # cross braces (X) between the post pairs
    for y in (-1.52, -1.74):
        ctx.between((-0.2, y, -0.12), (0.2, y, 0.12), 0.012, mat="dirt")
        ctx.between((0.2, y, -0.12), (-0.2, y, 0.12), 0.012, mat="dirt")
    # long diagonal braces along the sides
    for sx in (-0.2, 0.2):
        ctx.between((sx, -1.3, 0.1), (sx, -1.52, -0.12), 0.012, mat="dirt")
        ctx.between((sx, -1.74, 0.1), (sx, -1.52, -0.12), 0.012, mat="dirt")
    # land ramp: wedge step where the deck meets the grass, path stones
    ctx.box((0, -1.17, 0.19), (0.46, 0.08, 0.1), mat="dirt", name="landing_beam")
    for s in (-1, 1):
        ctx.box((s * 0.15, -1.1, 0.19), (0.14, 0.12, 0.09), mat="dirt", taper=(0.7, 0.7), name="landing_step")
    ctx.box((0, -1.08, 0.172), (0.32, 0.1, 0.045), mat="wood", name="step")

    # hanging pool with the rowboat (a drop of water under the pier's side)
    PX, PY, PZ = -0.62, -1.54, -0.06
    ctx.cyl((PX, PY, PZ - 0.07), 0.25, 0.14, mat="water", verts=8, r2=0.1, name="pool")
    ctx.cyl((PX, PY, PZ + 0.002), 0.245, 0.014, mat="glass", verts=8, name="pool_top")
    # rim stones around the pool
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2
        ctx.sphere((PX + 0.26 * math.cos(a), PY + 0.26 * math.sin(a), PZ - 0.01), 0.035 + 0.01 * (i % 3),
                   mat="rock", verts=5, name="pool_stone")
    # lily pads (flat 7-gon discs) + flowers
    pads = [(PX + 0.18, PY - 0.12), (PX + 0.2, PY + 0.04), (PX - 0.2, PY + 0.14), (PX - 0.19, PY - 0.1),
            (PX + 0.04, PY + 0.2), (PX + 0.06, PY - 0.22)]
    for i, (x, y) in enumerate(pads):
        r = 0.045 + 0.01 * (i % 3)
        ctx.cyl((x, y, PZ + 0.012), r, 0.01, mat=("leaf", "grass2")[i % 2], verts=7, spin=40 * i, name="lily")
        ctx.cyl((x + r * 0.35, y, PZ + 0.016), r * 0.45, 0.004, mat="water", verts=3, spin=40 * i, name="lily_cut")
    for (x, y, m) in [(PX + 0.2, PY + 0.04, "red"), (PX - 0.2, PY + 0.14, "accent")]:
        ctx.cyl((x, y, PZ + 0.04), 0.022, 0.03, mat=m, verts=6, r2=0.01, name="lily_flower")
        ctx.sphere((x, y, PZ + 0.058), 0.01, mat="accent", verts=5, name="lily_core")

    # ---- rowboat ------------------------------------------------------------
    bz = PZ + 0.03
    outline = [(0, -0.19), (0.07, -0.1), (0.1, 0.0), (0.085, 0.12), (0.05, 0.19),
               (-0.05, 0.19), (-0.085, 0.12), (-0.1, 0.0), (-0.07, -0.1)]
    ctx.prism((PX, PY, bz), [(x * 0.85, y * 0.95) for x, y in outline], 0.03, mat="dirt", name="hull_floor")
    ctx.prism((PX, PY, bz + 0.02), [(x * 0.8, y * 0.9) for x, y in outline], 0.012, mat="wood", name="hull_deck")
    for i in range(len(outline)):
        a = Vector((*outline[i], 0))
        b = Vector((*outline[(i + 1) % len(outline)], 0))
        m = (a + b) / 2
        t = b - a
        ln = t.length
        nrm = Vector((t.y, -t.x, 0)).normalized()
        if nrm.dot(m) < 0:
            nrm = -nrm
        c = Vector((PX + m.x * 1.0, PY + m.y, bz + 0.07)) + nrm * 0.0
        d = Vector((nrm.x * 0.9, nrm.y * 0.9, 0.38)).normalized()
        fr = ctx.frame(c, dir=tuple(d), w=ln, h=0.12)
        ctx.box(c, (ln * 1.05, 0.12, 0.022), orient=fr, mat="red" if i % 3 else "accent", name="hull_side")
    # bow stem and stern block
    ctx.wedge((PX, PY - 0.2, bz + 0.07), (0.04, 0.05, 0.12), mat="red", rot=(0, 0, 180), name="bow")
    ctx.box((PX, PY + 0.19, bz + 0.07), (0.1, 0.03, 0.12), mat="red", name="stern")
    # thwarts (seats) and oarlocks
    for dy in (-0.05, 0.08):
        ctx.box((PX, PY + dy, bz + 0.1), (0.2, 0.045, 0.02), mat="wood", name="thwart")
    for s in (-1, 1):
        ctx.cyl((PX + s * 0.105, PY + 0.02, bz + 0.15), 0.012, 0.04, mat="dark", verts=5, name="oarlock")
    # oars resting across: one shipped, one laid inside
    ctx.between((PX - 0.13, PY + 0.04, bz + 0.17), (PX + 0.22, PY - 0.05, bz + 0.2), 0.009, mat="wood")
    ctx.box((PX + 0.255, PY - 0.058, bz + 0.2), (0.07, 0.035, 0.008), mat="wood", rot=(0, 0, -14), name="oar_blade")
    ctx.between((PX + 0.12, PY + 0.12, bz + 0.05), (PX - 0.1, PY + 0.14, bz + 0.05), 0.009, mat="wood")
    ctx.box((PX - 0.14, PY + 0.143, bz + 0.05), (0.07, 0.035, 0.008), mat="wood", name="oar_blade")
    # mooring rope from the bow ring to the nearest pier post
    ctx.sphere((PX, PY - 0.2, bz + 0.12), 0.014, mat="dark", verts=5, name="bow_ring")
    rope(ctx, (PX, PY - 0.2, bz + 0.12), (-0.2, -1.52, 0.17), r=0.007, sag=0.04, n=4)
    ctx.torus((-0.2, -1.52, 0.17), 0.033, 0.008, mat="canvas", verts=8, minor=4, name="post_wrap")
    # little anchor lump
    ctx.sphere((PX + 0.12, PY - 0.14, bz + 0.05), 0.025, mat="rock", verts=5, name="ballast")

    # ============ 2. secondary: rails, lamp, rod, bucket, coil ==============
    # rope rail along the +X side and end
    tops = [(0.2, -1.3, 0.37), (0.2, -1.52, 0.375), (0.2, -1.74, 0.37)]
    for i in range(2):
        rope(ctx, tops[i], tops[i + 1], r=0.008, sag=0.03, n=3)
    ctx.torus((0.2, -1.3, 0.34), 0.036, 0.008, mat="canvas", verts=8, minor=4, name="rail_wrap")
    # rail on the -X side with a second row of posts
    tops2 = [(-0.2, -1.3, 0.37), (-0.2, -1.52, 0.375), (-0.2, -1.74, 0.37)]
    for i in range(2):
        rope(ctx, tops2[i], tops2[i + 1], r=0.008, sag=0.03, n=3)
    ctx.torus((-0.2, -1.74, 0.34), 0.036, 0.008, mat="canvas", verts=8, minor=4, name="rail_wrap")
    # end beam
    ctx.box((0, -1.8, DECK - 0.02), (0.44, 0.04, 0.05), mat="dirt", name="end_beam")
    # the end posts are tall: lamp post at the far corner
    lx, ly = 0.2, -1.74
    ctx.cyl((lx, ly, 0.46), 0.016, 0.2, mat="dark", verts=5, name="lamp_pole")
    ctx.box((lx - 0.045, ly, 0.555), (0.1, 0.014, 0.014), mat="dark", name="lamp_arm")
    ctx.between((lx - 0.01, ly, 0.51), (lx - 0.06, ly, 0.555), 0.007, mat="dark")
    ctx.box((lx - 0.09, ly, 0.52), (0.05, 0.05, 0.07), mat="glass", taper=(0.9, 0.9), name="lamp_glass")
    ctx.box((lx - 0.09, ly, 0.52), (0.03, 0.03, 0.05), mat="glow", name="lamp_flame")
    ctx.cyl((lx - 0.09, ly, 0.57), 0.04, 0.03, mat="dark", verts=4, r2=0.005, name="lamp_cap")
    ctx.cyl((lx - 0.09, ly, 0.481), 0.03, 0.01, mat="dark", verts=4, name="lamp_base")
    ctx.cyl((lx, ly, 0.36), 0.025, 0.02, mat="dark", verts=6, name="lamp_foot")

    # fishing rod resting on the rail post, line and red bobber
    rod_a = Vector((0.07, -1.4, 0.275))
    rod_b = Vector((0.5, -1.78, 0.58))
    ctx.between(rod_a, rod_b, 0.009, mat="wood", r2=0.004)
    ctx.cyl(rod_a, 0.016, 0.07, mat="dark", verts=5, dir=tuple(rod_b - rod_a), name="rod_grip")
    ctx.sphere(rod_a + (rod_b - rod_a) * 0.12, 0.014, mat="dark", verts=5, name="reel")
    ctx.torus(rod_a + (rod_b - rod_a) * 0.5, 0.012, 0.003, mat="metal", verts=5, minor=3, name="rod_eye")
    ctx.between(rod_b, (0.5, -1.77, 0.18), 0.002, mat="canvas")
    ctx.sphere((0.5, -1.77, 0.17), 0.02, mat="red", verts=6, name="bobber")
    ctx.cyl((0.5, -1.77, 0.19), 0.012, 0.02, mat="canvas", verts=5, r2=0.004, name="bobber_top")

    # rope coil on the deck
    cx, cy = -0.1, -1.42
    for k in range(3):
        ctx.torus((cx, cy, DECK + 0.012 + 0.014 * k), 0.05 - 0.004 * k, 0.012, mat="canvas", verts=8,
                  minor=4, name="coil")
    ctx.cyl((cx, cy, DECK + 0.025), 0.02, 0.05, mat="canvas", verts=5, name="coil_core")
    ctx.between((cx + 0.05, cy, DECK + 0.01), (cx + 0.14, cy - 0.06, DECK + 0.005), 0.009, mat="canvas")

    # bucket on the pier (tapered, with handle) + a fish
    bx, by = 0.0, -1.62
    ctx.cyl((bx, by, DECK + 0.045), 0.05, 0.09, mat="metal", verts=7, r2=0.065, name="bucket")
    ctx.cyl((bx, by, DECK + 0.086), 0.053, 0.008, mat="dark", verts=7, name="bucket_water")
    ctx.torus((bx, by, DECK + 0.09), 0.065, 0.006, mat="dark", verts=7, minor=3, name="bucket_rim")
    ctx.torus((bx, by, DECK + 0.1), 0.06, 0.005, mat="dark", verts=6, minor=3, name="bucket_handle",
              rot=(80, 0, 0))
    ctx.box((bx + 0.01, by, DECK + 0.1), (0.07, 0.025, 0.025), mat="accent", taper=(0.6, 0.8), rot=(0, 20, 8),
            name="fish")
    ctx.box((bx + 0.055, by, DECK + 0.11), (0.03, 0.03, 0.006), mat="accent", taper=(0.3, 1.0), rot=(0, 20, 8),
            name="fish_tail")

    # ============ 3. land props =============================================
    # firewood stack, left of the path
    sx, sy = -0.62, -1.1
    gz = land(ctx, sx, sy)
    for row in range(3):
        for k in range(3 - row if row < 2 else 2):
            xx = sx + (k - (2 - row) / 2.0) * 0.065
            ctx.cyl((xx, sy, gz + 0.03 + row * 0.052), 0.03, 0.18, mat=("wood", "dirt")[(k + row) % 2],
                    verts=6, rot=(0, 90, 6 * (k - row)), name="log")
            ctx.cyl((xx - 0.09, sy, gz + 0.03 + row * 0.052), 0.02, 0.006, mat="canvas", verts=6,
                    rot=(0, 90, 0), name="log_end")
    # chopping stump with axe
    tx, ty = -0.88, -1.08
    gz = land(ctx, tx, ty)
    ctx.cyl((tx, ty, gz + 0.04), 0.07, 0.08, mat="wood", verts=7, name="stump")
    ctx.cyl((tx, ty, gz + 0.082), 0.06, 0.006, mat="canvas", verts=7, name="stump_top")
    ctx.between((tx + 0.01, ty, gz + 0.09), (tx + 0.05, ty - 0.03, gz + 0.19), 0.008, mat="wood")
    ctx.box((tx + 0.06, ty - 0.035, gz + 0.2), (0.05, 0.012, 0.03), mat="metal", taper=(1.0, 0.5), name="axe_head")
    # crates + barrels on the right
    for (x, y, s, rz) in [(0.5, -1.17, 0.14, 12), (0.72, -1.2, 0.11, -20)]:
        gz = land(ctx, x, y)
        ctx.box((x, y, gz + s / 2), (s, s, s), mat="wood", rot=(0, 0, rz), name="crate")
        ctx.box((x, y, gz + s + 0.005), (s * 1.06, s * 1.06, 0.012), mat="dirt", rot=(0, 0, rz), name="crate_lid")
        ctx.box((x, y, gz + s / 2), (s * 1.04, s * 0.14, s * 1.04), mat="dirt", rot=(0, 0, rz), name="crate_band")
    gz = land(ctx, 0.5, -1.17)
    ctx.box((0.5, -1.17, gz + 0.14 + 0.07), (0.1, 0.1, 0.14), mat="primary", rot=(0, 0, 40), name="crate_top")
    # barrel
    bx2, by2 = 0.9, -1.08
    gz = land(ctx, bx2, by2)
    ctx.cyl((bx2, by2, gz + 0.07), 0.065, 0.14, mat="wood", verts=8, name="barrel")
    for dz in (0.03, 0.11):
        ctx.tube((bx2, by2, gz + dz), 0.072, 0.06, 0.016, mat="dark", verts=8, name="barrel_hoop")
    ctx.cyl((bx2, by2, gz + 0.143), 0.06, 0.008, mat="dirt", verts=8, name="barrel_lid")
    # fish-drying rack with three fish
    rx, ry = 0.3, -1.1
    gz = land(ctx, rx, ry)
    for s in (-1, 1):
        ctx.cyl((rx + s * 0.1, ry, gz + 0.1), 0.014, 0.2, mat="wood", verts=5, rot=(0, 8 * s, 0), name="rack_leg")
    ctx.between((rx - 0.115, ry, gz + 0.19), (rx + 0.115, ry, gz + 0.19), 0.01, mat="wood")
    for i, dx in enumerate((-0.06, 0.0, 0.06)):
        ctx.box((rx + dx, ry, gz + 0.14), (0.025, 0.012, 0.075), mat=("accent", "rock", "accent")[i],
                taper=(0.5, 0.8), rot=(0, 0, 0), name="hung_fish")
        ctx.between((rx + dx, ry, gz + 0.19), (rx + dx, ry, gz + 0.175), 0.002, mat="canvas")
    # lantern on a stub near the path
    # small stepping stones and pebbles around dock entry
    for i in range(7):
        a = math.radians(200 + i * 22)
        x, y = 0.0 + 0.35 * math.cos(a) * (1 + 0.5 * (i % 2)), -1.0 + 0.1 * math.sin(a)
        ctx.box((x, y, land(ctx, x, y) + 0.015), (0.07 + 0.015 * (i % 3), 0.06, 0.04), mat="rock",
                taper=(0.6, 0.6), rot=(0, 0, 25 * i), name="pebble")
    # tufts of tall grass and reeds near the pier base
    for i in range(14):
        x = rng.uniform(-1.05, 1.0)
        y = rng.uniform(-1.3, -1.0)
        if abs(x) < 0.3 or x * x + y * y > 1.5 ** 2:
            continue
        ctx.cyl((x, y, land(ctx, x, y) + 0.04), 0.03, 0.08, mat=("grass2", "leaf")[i % 2], verts=4, r2=0.0,
                spin=rng.uniform(0, 90), name="tuft")
    # net draped over the stump side: two canvas folds
    ctx.box((-0.8, -1.07, land(ctx, -0.8, -1.07) + 0.025), (0.12, 0.08, 0.05), mat="canvas", taper=(0.7, 0.7),
            rot=(0, 0, 30), name="net")
    # planks leaning on the left of the crates (spare wood)
    # plank end caps underneath hanging a lantern near the entry
    ctx.cyl((-0.3, -1.12, land(ctx, -0.3, -1.12) + 0.1), 0.012, 0.2, mat="wood", verts=5, name="sign_pole")
    ctx.box((-0.3, -1.12, land(ctx, -0.3, -1.12) + 0.22), (0.16, 0.012, 0.07), mat="wood", taper=(0.9, 0.9),
            name="sign")
    ctx.prism((-0.3, -1.125, land(ctx, -0.3, -1.12) + 0.22), [(-0.04, -0.015), (0.04, -0.015), (0.0, 0.025)],
              0.004, mat="red", rot=(90, 0, 0), name="sign_mark")

    # ============ medium forms: awning, boulders, landing ===================
    ax, ay = 0.68, -1.15
    gz = land(ctx, ax, ay)
    for (dx, dy) in [(-0.2, -0.1), (0.2, -0.1), (-0.2, 0.1), (0.2, 0.1)]:
        ctx.cyl((ax + dx, ay + dy, gz + 0.17), 0.016, 0.34 + (0.04 if dy > 0 else 0), mat="wood", verts=5, name="awn_pole")
    ctx.wedge((ax, ay, gz + 0.36), (0.5, 0.3, 0.08), mat="canvas", rot=(0, 0, 0), name="awn_roof")
    ctx.box((ax, ay, gz + 0.32), (0.5, 0.26, 0.012), mat="red", name="awn_edge")
    ctx.box((ax, ay + 0.12, gz + 0.19), (0.38, 0.015, 0.3), mat="canvas", name="awn_back")
    # boulders at the pier root, big facets
    for (x, y, r, rz) in [(-0.36, -1.2, 0.1, 10), (0.36, -1.22, 0.09, 50), (-0.5, -1.06, 0.07, 80),
                          (0.5, -1.06, 0.06, 20)]:
        g = land(ctx, x, y)
        ctx.sphere((x, y, g + r * 0.5), r, mat="rock", verts=5, rot=(0, 0, rz), name="boulder")
        ctx.sphere((x + r * 0.8, y + r * 0.3, g + r * 0.3), r * 0.55, mat="rock", verts=5, rot=(20, 0, rz), name="boulder_s")
    # hull ribs inside the boat
    for dy in (-0.12, 0.0, 0.14):
        ctx.box((PX, PY + dy, bz + 0.045), (0.17 - 0.02 * abs(dy) * 4, 0.012, 0.025), mat="dirt", name="rib")
    # side planks along the pier edge (decorative toe boards)
    for sx in (-0.205, 0.205):
        ctx.box((sx, (Y0 + Y1) / 2 - 0.02, DECK + 0.01), (0.02, abs(Y1 - Y0) - 0.1, 0.03), mat="dirt", name="toe_board")
    # lanterns on the awning poles and on the sign
    ctx.box((ax + 0.2, ay - 0.1, gz + 0.3), (0.035, 0.035, 0.05), mat="glow", name="awn_lantern")
    ctx.cyl((ax + 0.2, ay - 0.1, gz + 0.335), 0.025, 0.02, mat="dark", verts=4, r2=0.005, name="awn_lantern_cap")

    # ---- large forms: shore ledges, big rocks, floating chunk, entry boards ----
    for (x, y, w, d, rz) in [(-0.9, -1.22, 0.4, 0.28, 15), (0.8, -1.38, 0.3, 0.24, -25)]:
        g = land(ctx, x, y)
        ctx.box((x, y, g + 0.05), (w, d, 0.12), mat="rock", taper=(0.6, 0.55), rot=(0, 0, rz), name="shore_ledge")
        ctx.box((x + 0.03, y - 0.02, g + 0.11), (w * 0.6, d * 0.55, 0.08), mat="grass2", taper=(0.7, 0.7),
                rot=(0, 0, rz + 20), name="shore_cap")
    for (x, y, r) in [(-1.08, -1.3, 0.14), (0.98, -1.28, 0.08)]:
        g = land(ctx, x, y)
        ctx.sphere((x, y, g + r * 0.35), r, mat="rock", verts=5, rot=(0, 0, x * 100), name="big_rock")
    ctx.cyl((0.05, -1.7, -0.16), 0.0, 0.2, mat="rock", verts=5, name="under_pier_rock") if False else None
    ctx.cyl((0.0, -1.55, -0.07), 0.14, 0.2, mat="rock", verts=5, r2=0.03, name="under_pier_rock")
    # entry boards over the grass at the pier root
    for i in range(4):
        ctx.box((0.0, -1.0 - 0.0, 0.17), (0.0001, 0.0001, 0.0001), mat="dirt", name="x") if False else None
    for i, dx in enumerate((-0.2, -0.1, 0.0, 0.1, 0.2)):
        ctx.box((dx, -1.11, 0.172), (0.09, 0.14, 0.03), mat=("wood", "dirt")[i % 2], rot=(0, 0, 3 * (i - 2)),
                name="entry_board")
    # buoy and rope loops hung on the pier posts, floats in the pool
    ctx.sphere((-0.215, -1.74, 0.0), 0.04, mat="red", verts=6, name="buoy")
    ctx.cyl((-0.215, -1.74, 0.045), 0.02, 0.03, mat="canvas", verts=5, r2=0.008, name="buoy_top")
    ctx.between((-0.2, -1.74, 0.2), (-0.215, -1.74, 0.04), 0.006, mat="canvas")
    for (x, y) in [(PX + 0.05, PY + 0.1), (PX - 0.1, PY - 0.2)]:
        ctx.cyl((x, y, PZ + 0.012), 0.035, 0.01, mat="leaf", verts=7, spin=25, name="lily")
    for (x, y) in [(0.95, -1.12), (-1.05, -1.0), (0.6, -1.3), (-0.7, -1.3)]:
        if x * x + y * y < 1.45 ** 2:
            ctx.cyl((x, y, land(ctx, x, y) + 0.04), 0.035, 0.08, mat="leaf", verts=4, r2=0.0, name="tuft")
    ctx.box((0.1, -1.7, DECK + 0.012), (0.09, 0.03, 0.025), mat="accent", taper=(0.5, 0.8), rot=(0, 0, 30), name="deck_fish")
    ctx.box((-0.1, -1.68, DECK + 0.02), (0.03, 0.03, 0.03), mat="metal", name="tackle")
    ctx.sphere((0.14, -1.28, DECK + 0.04), 0.035, mat="canvas", verts=6, name="sack")
    ctx.cyl((0.14, -1.28, DECK + 0.085), 0.015, 0.02, mat="dark", verts=5, name="sack_tie")
    print("parts", ctx.count, "remaining", ctx.remaining)
