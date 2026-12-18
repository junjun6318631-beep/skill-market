"""Zone: camp - A-frame tent, campfire, seats, tripod pot, props, signpost, fence."""
from hmlib import detail as D
import math


def build(ctx):
    rng = ctx.rng

    def gz(x, y):
        h = ctx.surface_top(x, y)
        return h[0][2] if h else 0.15

    def at(x, y, dz=0.0):
        return (x, y, gz(x, y) + dz)

    def log(a, b, r, mat="wood", name="log"):
        return ctx.between(a, b, r, mat=mat)

    # ---------------- tent (A-frame, ridge along Y) ----------------
    tx, ty = 0.72, 0.18
    z0 = gz(tx, ty)
    w, h, L = 0.32, 0.46, 0.66
    th = math.degrees(math.atan2(h, w))
    pw = math.hypot(w, h) + 0.02
    ctx.box((tx, ty, z0 + 0.01), (2 * w + 0.04, L + 0.04, 0.02), mat="dark", name="tent_floor")
    for s in (1, -1):
        ctx.box((tx + s * w / 2, ty, z0 + h / 2 + 0.01), (pw, L, 0.02), mat="canvas",
                rot=(0, s * th, 0), name="tent_side")
        # stripe on each slope
        ctx.box((tx + s * w / 2 + s * 0.012, ty, z0 + h / 2 + 0.012), (pw * 0.9, 0.07, 0.02),
                mat="red", rot=(0, s * th, 0), name="tent_stripe")
    for yy, sg in ((ty - L / 2, -1), (ty + L / 2, 1)):
        ctx.prism((tx, yy + sg * 0.005, z0), [(-w, 0), (w, 0), (0, h)], 0.02, mat="canvas",
                  rot=(90, 0, 0), name="tent_gable")
    # door opening on the front + flaps
    yf = ty - L / 2 - 0.015
    ctx.prism((tx, yf, z0), [(-0.13, 0), (0.13, 0), (0, 0.27)], 0.01, mat="dark",
              rot=(90, 0, 0), name="tent_door")
    for s in (1, -1):
        ctx.prism((tx + s * 0.075, yf - 0.012, z0),
                  [(-0.06, 0), (0.06, 0), (-s * 0.06, 0.26)], 0.01, mat="canvas",
                  rot=(90, 0, 0), name="tent_flap")
    # ridge pole + A poles
    ctx.between((tx, ty - L / 2 - 0.05, z0 + h + 0.02), (tx, ty + L / 2 + 0.05, z0 + h + 0.02),
                0.012, mat="wood")
    for yy in (ty - L / 2 - 0.03, ty + L / 2 + 0.03):
        for s in (1, -1):
            ctx.between((tx + s * (w + 0.02), yy, z0), (tx - s * 0.01, yy, z0 + h + 0.03),
                        0.011, mat="wood")
    # ropes and pegs
    for yy, sg in ((ty - L / 2, -1), (ty + L / 2, 1)):
        for s in (1, -1):
            px, py = tx + s * (w + 0.12), yy + sg * 0.2
            ctx.between((tx, yy + sg * 0.05, z0 + h + 0.02), (px, py, gz(px, py) + 0.025),
                        0.004, mat="dirt")
            peg = ctx.cyl((px, py, gz(px, py) + 0.02), 0.012, 0.07, mat="wood",
                          dir=(s * 0.4, sg * 0.4, 1.0), verts=5)

    # ---------------- campfire ----------------
    fx, fy = 0.02, 0.12
    fz = gz(fx, fy)
    ctx.cyl((fx, fy, fz + 0.008), 0.12, 0.016, mat="dark", verts=8, name="ash")
    for i in range(8):
        a = 2 * math.pi * i / 8
        px, py = fx + 0.16 * math.cos(a), fy + 0.16 * math.sin(a)
        ctx.sphere((px, py, gz(px, py) + 0.025), 0.045 + 0.008 * (i % 2), mat="rock",
                   verts=5, spin=i * 20)
    # crossed logs
    for a in (25, 115):
        r = math.radians(a)
        dx, dy = 0.13 * math.cos(r), 0.13 * math.sin(r)
        log((fx - dx, fy - dy, fz + 0.04), (fx + dx, fy + dy, fz + 0.055), 0.022)
        ctx.cyl((fx + dx, fy + dy, fz + 0.055), 0.017, 0.006, mat="dirt", verts=6,
                dir=(dx, dy, 0.1))
    # flames
    for (ox, oy, rr, hh, m) in [(0, 0, 0.055, 0.2, "fire"), (0.04, 0.02, 0.04, 0.14, "fire"),
                                (-0.04, -0.025, 0.04, 0.15, "fire"), (0.0, 0.0, 0.03, 0.26, "red"),
                                (-0.02, 0.04, 0.03, 0.11, "red")]:
        ctx.cyl((fx + ox, fy + oy, fz + 0.06 + hh / 2), rr, hh, mat=m, verts=5, r2=0.001,
                spin=ox * 300, name="flame")
    # flames are cones: r2 wide at +Z -> flip so the tip points up
    # (handled by using small r at +Z above); add sparks
    for i in range(3):
        ctx.box((fx + 0.06 * (i - 1), fy + 0.03 * (i % 2), fz + 0.3 + 0.03 * i), (0.012, 0.012, 0.012),
                mat="glow", rot=(20 * i, 30, 45))

    # tripod + hanging pot
    lg = 0.17
    top = (fx, fy, fz + 0.36)
    for i in range(3):
        a = math.radians(90 + 120 * i + 30)
        ctx.between((fx + 0.22 * math.cos(a), fy + 0.22 * math.sin(a),
                     gz(fx + 0.22 * math.cos(a), fy + 0.22 * math.sin(a))), (top[0], top[1], top[2] + 0.02),
                    0.011, mat="wood")
    ctx.between(top, (fx, fy, fz + 0.30), 0.004, mat="dark")
    ctx.lathe((fx, fy, fz + 0.2), [(0, 0), (0.05, 0.0), (0.065, 0.04), (0.06, 0.09), (0, 0.09)],
              mat="dark", verts=7, name="pot")
    ctx.torus((fx, fy, fz + 0.29), 0.05, 0.004, mat="dark", verts=7, minor=4)
    ctx.cyl((fx, fy, fz + 0.292), 0.058, 0.012, mat="metal", verts=7, name="pot_lid")

    # ---------------- log seats ----------------
    for (sx, sy, rt) in [(-0.3, 0.2, 20), (0.0, 0.46, 80), (-0.2, -0.12, 150)]:
        z = gz(sx, sy)
        ctx.cyl((sx, sy, z + 0.06), 0.08, 0.26, mat="wood", verts=6, dir=(math.cos(math.radians(rt)), math.sin(math.radians(rt)), 0.0))
        ctx.cyl((sx, sy, z + 0.06), 0.045, 0.21, mat="dirt", verts=6, dir=(math.cos(math.radians(rt)), math.sin(math.radians(rt)), 0.0))
        ctx.box((sx, sy, z + 0.007), (0.2, 0.1, 0.014), mat="dirt", rot=(0, 0, rt))

    # ---------------- backpack ----------------
    bx, by = 0.5, -0.32
    z = gz(bx, by)
    ctx.box((bx, by, z + 0.07), (0.12, 0.08, 0.14), mat="red", rot=(0, -8, 20), name="pack")
    ctx.box((bx + 0.01, by - 0.04, z + 0.18 - 0.04), (0.1, 0.07, 0.04), mat="red", rot=(0, -8, 20))
    ctx.box((bx - 0.03, by - 0.045, z + 0.06), (0.07, 0.03, 0.07), mat="canvas", rot=(0, -8, 20))
    ctx.box((bx + 0.04, by + 0.01, z + 0.22 - 0.04), (0.12, 0.045, 0.035), mat="dark", rot=(0, 80, 20))
    for s in (1, -1):
        ctx.box((bx + s * 0.035, by + 0.01, z + 0.16), (0.012, 0.012, 0.02), mat="dark", rot=(0, 0, 20))

    # ---------------- crates + barrel ----------------
    cx, cy = 1.0, -0.3
    z = gz(cx, cy)
    ctx.box((cx, cy, z + 0.065), (0.13, 0.13, 0.13), mat="wood", rot=(0, 0, 15), name="crate")
    for s in (1, -1):
        for zz in (0.012, 0.118):
            ctx.box((cx, cy, z + zz), (0.14, 0.14, 0.012), mat="dark", rot=(0, 0, 15))
    ctx.box((cx + 0.02, cy - 0.01, z + 0.13 + 0.05), (0.1, 0.1, 0.1), mat="wood", rot=(0, 0, -20), name="crate")
    ctx.box((cx + 0.02, cy - 0.01, z + 0.13 + 0.01), (0.108, 0.108, 0.012), mat="dark", rot=(0, 0, -20))
    ctx.box((cx - 0.13, cy - 0.12, z + 0.05), (0.1, 0.1, 0.1), mat="wood", rot=(0, 0, 40), name="crate")
    ctx.box((cx - 0.13, cy - 0.12, z + 0.098), (0.108, 0.108, 0.012), mat="dark", rot=(0, 0, 40))
    bx2, by2 = 1.08, -0.05
    z = gz(bx2, by2)
    ctx.cyl((bx2, by2, z + 0.09), 0.075, 0.18, mat="wood", verts=8, name="barrel")
    ctx.cyl((bx2, by2, z + 0.09), 0.085, 0.07, mat="wood", verts=8)
    for zz in (0.03, 0.15):
        ctx.tube((bx2, by2, z + zz), 0.08, 0.07, 0.015, mat="dark", verts=8)
    ctx.cyl((bx2, by2, z + 0.182), 0.06, 0.008, mat="dirt", verts=8)

    # ---------------- lantern on a post ----------------
    lx, ly = -0.38, -0.38
    z = gz(lx, ly)
    ctx.cyl((lx, ly, z + 0.2), 0.02, 0.4, mat="wood", verts=6, name="lamp_post")
    ctx.cyl((lx, ly, z + 0.02), 0.045, 0.04, mat="rock", verts=6, r2=0.03)
    ctx.between((lx, ly, z + 0.38), (lx + 0.09, ly, z + 0.38), 0.012, mat="wood")
    ctx.between((lx, ly, z + 0.3), (lx + 0.07, ly, z + 0.37), 0.01, mat="wood")
    ctx.between((lx + 0.09, ly, z + 0.38), (lx + 0.09, ly, z + 0.35), 0.003, mat="dark")
    ctx.box((lx + 0.09, ly, z + 0.325), (0.05, 0.05, 0.045), mat="glow", name="lantern")
    ctx.cyl((lx + 0.09, ly, z + 0.36), 0.001, 0.03, mat="dark", verts=4, r2=0.04, spin=45)
    ctx.box((lx + 0.09, ly, z + 0.298), (0.055, 0.055, 0.008), mat="dark")
    for sx in (1, -1):
        for sy in (1, -1):
            ctx.box((lx + 0.09 + sx * 0.026, ly + sy * 0.026, z + 0.325), (0.008, 0.008, 0.05), mat="dark")

    # ---------------- signpost ----------------
    sx0, sy0 = 0.46, -0.78
    z = gz(sx0, sy0)
    ctx.cyl((sx0, sy0, z + 0.17), 0.022, 0.34, mat="wood", verts=6, name="sign_post")
    ctx.cyl((sx0, sy0, z + 0.35), 0.001, 0.05, mat="wood", verts=6, r2=0.026)
    for (zz, dirx, mat) in [(0.3, 1, "wood"), (0.22, -1, "canvas")]:
        ln = 0.18
        c = (sx0 + dirx * 0.07, sy0 - 0.03, z + zz)
        ctx.prism(c, [(-dirx * 0.11, -0.04), (dirx * 0.07, -0.04), (dirx * 0.12, 0.0), (dirx * 0.07, 0.04), (-dirx * 0.11, 0.04)],
                  0.016, mat=mat, rot=(90, 0, 0), name="sign_arrow")
        ctx.box((c[0] - dirx * 0.015, c[1] - 0.012, c[2]), (0.1, 0.006, 0.012), mat="dark")
    ctx.box((sx0, sy0 - 0.02, z + 0.045), (0.05, 0.016, 0.05), mat="dirt")

    # ---------------- picket fence ----------------
    fy0 = -0.9
    xs = [0.52 + 0.12 * i for i in range(6)]
    for i, x in enumerate(xs):
        z = gz(x, fy0)
        hh = 0.15 + 0.012 * (i % 2)
        ctx.box((x, fy0, z + hh / 2), (0.04, 0.025, hh), mat="wood", rot=(0, 0, 0), name="picket")
        ctx.prism((x, fy0, z + hh), [(-0.02, 0), (0.02, 0), (0, 0.04)], 0.025, mat="wood",
                  rot=(90, 0, 0), name="picket_tip")
    for zz in (0.05, 0.11):
        ctx.box((0.52 + 0.3, fy0 + 0.017, gz(0.82, fy0) + zz), (0.66, 0.012, 0.02), mat="dirt")
    for x in (0.52, 0.82, 1.12):
        ctx.box((x, fy0, gz(x, fy0) + 0.09), (0.05, 0.04, 0.18), mat="wood", name="fence_post")
        ctx.box((x, fy0, gz(x, fy0) + 0.185), (0.06, 0.05, 0.015), mat="dirt")

    # ---------------- big masses: groundsheet, awning, boulders, table, bench ----------------
    ctx.cyl((fx, fy, gz(fx, fy) + 0.004), 0.42, 0.01, mat="dirt", verts=8, spin=10, name="camp_ground")
    ctx.cyl((fx, fy, gz(fx, fy) + 0.01), 0.3, 0.012, mat="dark", verts=8, spin=25, name="camp_ground")
    # awning over the tent door
    az = gz(tx, ty - L / 2 - 0.2)
    ctx.box((tx, ty - L / 2 - 0.19, az + 0.27), (0.5, 0.34, 0.016), mat="canvas", rot=(-14, 0, 0), name="awning")
    ctx.box((tx, ty - L / 2 - 0.28, az + 0.245), (0.5, 0.06, 0.02), mat="red", rot=(-14, 0, 0), name="awning_edge")
    for s in (1, -1):
        px = tx + s * 0.23
        ctx.cyl((px, ty - L / 2 - 0.33, az + 0.14), 0.011, 0.28, mat="wood", verts=6)
        ctx.between((px, ty - L / 2 - 0.33, az + 0.26), (px, ty - L / 2 - 0.04, az + 0.31), 0.009, mat="wood")
    # boulders
    for (px, py, r, sq) in [(1.08, 0.5, 0.12, 0.7), (0.92, 0.62, 0.08, 0.8), (-0.3, 0.72, 0.1, 0.7)]:
        z = gz(px, py)
        ctx.sphere((px, py, z + r * 0.45), r, mat="rock", verts=6, spin=px * 70, scale=None) if False else \
            ctx.sphere((px, py, z + r * 0.45), r, mat="rock", verts=6, spin=px * 70)
        ctx.sphere((px + r * 0.5, py - r * 0.4, z + r * 0.2), r * 0.6, mat="rock", verts=5, spin=px * 30)
    # camp table with plates
    tbx, tby = 0.38, -0.55
    z = gz(tbx, tby)
    ctx.box((tbx, tby, z + 0.17), (0.34, 0.2, 0.02), mat="wood", rot=(0, 0, -10), name="table_top")
    for sx_ in (1, -1):
        for sy_ in (1, -1):
            ctx.between((tbx + sx_ * 0.14, tby + sy_ * 0.07, z), (tbx + sx_ * 0.12, tby + sy_ * 0.06, z + 0.17),
                        0.012, mat="wood")
    ctx.cyl((tbx - 0.08, tby, z + 0.188), 0.035, 0.012, mat="canvas", verts=8)
    ctx.cyl((tbx + 0.06, tby + 0.02, z + 0.2), 0.02, 0.035, mat="red", verts=6)
    ctx.cyl((tbx + 0.11, tby - 0.04, z + 0.197), 0.015, 0.03, mat="metal", verts=6)
    ctx.box((tbx - 0.01, tby - 0.05, z + 0.19), (0.07, 0.04, 0.01), mat="dark", rot=(0, 0, 20))
    # long log bench across from the fire
    bz = gz(0.0, 0.5)
    ctx.cyl((0.0, 0.52, bz + 0.05), 0.05, 0.42, mat="wood", verts=6, dir=(1, 0.1, 0), name="bench")
    ctx.cyl((0.0, 0.52, bz + 0.05), 0.035, 0.43, mat="dirt", verts=6, dir=(1, 0.1, 0))
    # bedroll beside the tent
    rz = gz(0.45, 0.0)
    ctx.cyl((0.46, 0.02, rz + 0.04), 0.04, 0.2, mat="red", verts=6, dir=(0.2, 1, 0))
    ctx.cyl((0.46, 0.02, rz + 0.04), 0.03, 0.21, mat="canvas", verts=6, dir=(0.2, 1, 0))
    # pennant on the ridge
    ctx.between((tx, ty + L / 2 + 0.05, z0 + h + 0.02), (tx, ty + L / 2 + 0.05, z0 + h + 0.2), 0.006, mat="wood")
    ctx.prism((tx, ty + L / 2 + 0.05, z0 + h + 0.2), [(0, 0), (0.1, 0.02), (0, 0.05)], 0.006, mat="red",
              rot=(90, 0, 90), name="pennant")
    # second ring layer of stones
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.3
        px, py = fx + 0.15 * math.cos(a), fy + 0.15 * math.sin(a)
        ctx.sphere((px, py, gz(px, py) + 0.07), 0.035, mat="rock", verts=5, spin=i * 33)

    # ---------------- more camp life ----------------
    # chopping stump + axe
    kx, ky = -0.12, -0.45
    z = gz(kx, ky)
    ctx.cyl((kx, ky, z + 0.06), 0.07, 0.12, mat="wood", verts=7, name="stump")
    ctx.cyl((kx, ky, z + 0.122), 0.06, 0.008, mat="dirt", verts=7)
    ctx.between((kx, ky - 0.01, z + 0.14), (kx + 0.04, ky - 0.1, z + 0.2), 0.008, mat="wood")
    ctx.box((kx + 0.01, ky - 0.012, z + 0.15), (0.05, 0.012, 0.035), mat="metal", rot=(0, 20, 0))
    # log pile behind the tent side
    lz = gz(0.38, 0.55)
    for row, n in enumerate((4, 3, 2)):
        for i in range(n):
            ctx.cyl((0.12 + 0.0 + 0.0 + 0.05 * i + 0.025 * row + 0.2, 0.6 - 0.02, lz + 0.025 + 0.042 * row),
                    0.024, 0.26, mat="wood" if i % 2 else "dirt", verts=6, dir=(1, 0, 0))
    # bucket + rope coil
    ux, uy = 0.28, -0.34
    z = gz(ux, uy)
    ctx.cyl((ux, uy, z + 0.04), 0.04, 0.08, mat="metal", verts=7, r2=0.05)
    ctx.cyl((ux, uy, z + 0.075), 0.04, 0.006, mat="water", verts=7)
    ctx.torus((ux, uy, z + 0.095), 0.045, 0.004, mat="dark", verts=6, minor=4, rot=(60, 0, 0))
    ctx.torus((ux + 0.12, uy - 0.1, z + 0.015), 0.04, 0.012, mat="canvas", verts=7, minor=4)
    # fishing rod leaning on the tent
    ctx.between((0.38, 0.0, gz(0.38, 0.0)), (0.5, 0.05, gz(0.5, 0.05) + 0.5), 0.005, mat="wood")
    # flowers and mushrooms
    for i, (px, py) in enumerate([(0.15, 0.7), (-0.15, 0.66), (0.95, 0.72), (0.2, -0.65), (1.1, -0.55)]):
        z = gz(px, py)
        ctx.cyl((px, py, z + 0.03), 0.004, 0.06, mat="grass2", verts=4)
        ctx.sphere((px, py, z + 0.065), 0.02, mat="red" if i % 2 else "accent", verts=5)
    for (px, py) in [(0.7, 0.62), (-0.3, -0.3)]:
        z = gz(px, py)
        ctx.cyl((px, py, z + 0.02), 0.012, 0.04, mat="canvas", verts=5)
        ctx.sphere((px, py, z + 0.04), 0.03, mat="red", verts=5, hemi=True)
    # second fence segment turning toward the back
    for i in range(4):
        y = -0.8 + 0.12 * i
        x = 1.12
        z = gz(x, y)
        hh = 0.15
        ctx.box((x, y, z + hh / 2), (0.025, 0.04, hh), mat="wood", name="picket")
        ctx.prism((x, y, z + hh), [(-0.02, 0), (0.02, 0), (0, 0.04)], 0.025, mat="wood", rot=(90, 0, 90))
    for zz in (0.05, 0.11):
        ctx.box((1.127, -0.62, gz(1.12, -0.62) + zz), (0.012, 0.4, 0.02), mat="dirt")
    # kettle on a flat stone
    ctx.box((-0.12, 0.34, gz(-0.12, 0.34) + 0.012), (0.12, 0.1, 0.024), mat="rock", rot=(0, 0, 25))
    ctx.lathe((-0.12, 0.34, gz(-0.12, 0.34) + 0.024), [(0, 0), (0.035, 0), (0.04, 0.04), (0.02, 0.07), (0, 0.075)], mat="metal", verts=7)
    # lantern on the table
    ctx.box((0.46, -0.52, gz(0.46, -0.52) + 0.2), (0.035, 0.035, 0.05), mat="glow")

    # ---------------- large masses ----------------
    for (px, py, r) in [(1.0, 0.55, 0.19), (0.76, 0.66, 0.12), (-0.36, 0.62, 0.13)]:
        z = gz(px, py)
        ctx.sphere((px, py, z + r * 0.5), r, mat="rock", verts=6, spin=px * 50, name="big_rock")
        ctx.cyl((px - r * 0.3, py - r * 0.3, z + r * 0.35), r * 0.55, r * 0.5, mat="rock", verts=5, r2=r * 0.35, spin=20)
    # hammock between two posts, left of the fire
    hx0, hx1, hy = -0.4, 0.18, -0.62
    for x in (hx0, hx1):
        ctx.cyl((x, hy, gz(x, hy) + 0.16), 0.02, 0.32, mat="wood", verts=6, name="hammock_post")
    zA = gz(hx0, hy) + 0.28
    zB = gz(hx1, hy) + 0.28
    ctx.prism((0, hy, 0), [(hx0, zA), (hx1, zB), (-0.1, zA - 0.1), (-0.2, zA - 0.12)], 0.1, mat="red",
              rot=(90, 0, 0), name="hammock") if False else None
    ctx.box(((hx0 + hx1) / 2, hy, zA - 0.07), (0.5, 0.11, 0.02), mat="red", rot=(0, 0, 0), name="hammock")
    ctx.box(((hx0 + hx1) / 2 - 0.2, hy, zA - 0.035), (0.1, 0.11, 0.02), mat="red", rot=(0, -35, 0))
    ctx.box(((hx0 + hx1) / 2 + 0.2, hy, zA - 0.035), (0.1, 0.11, 0.02), mat="red", rot=(0, 35, 0))
    ctx.between((hx0, hy, zA), ((hx0 + hx1) / 2 - 0.25, hy, zA - 0.05), 0.004, mat="dirt")
    ctx.between((hx1, hy, zB), ((hx0 + hx1) / 2 + 0.25, hy, zA - 0.05), 0.004, mat="dirt")
    # tarp over the firewood
    ctx.box((0.34, 0.63, lz + 0.2), (0.4, 0.24, 0.012), mat="canvas", rot=(12, 0, 0), name="tarp")
    for (px, py) in [(0.15, 0.53), (0.53, 0.53), (0.15, 0.7), (0.53, 0.7)]:
        ctx.cyl((px, py, gz(px, py) + 0.1 + (0.02 if py < 0.6 else 0)), 0.01, 0.2 + (0.0 if py < 0.6 else 0.04), mat="wood", verts=5)
    # path-edge stones
    for i, y in enumerate([-0.3, -0.5, -0.7, -0.9]):
        for sd in (1, -1):
            px = sd * (0.36 + 0.03 * (i % 2))
            if px > 0 and abs(y - (-0.78)) < 0.2:
                continue
            ctx.sphere((px, y, gz(px, y) + 0.02), 0.04, mat="rock", verts=5, spin=i * 40)
    # bunting along the tent ropes
    for i in range(5):
        t = (i + 1) / 6
        px = tx + (-1) * (w + 0.12) * t
        py = ty - L / 2 + (-0.2) * t
        ctx.prism((px, py, z0 + h + 0.02 - (h - 0.0) * t * 0.9 + 0.0), [(-0.02, 0), (0.02, 0), (0, -0.04)], 0.004,
                  mat="red" if i % 2 else "accent", rot=(90, 0, 0), name="bunting")

    # raised grass plateau under the camp: big flat facets, stepped
    pz = gz(0.35, 0.0)
    ctx.cyl((0.4, -0.05, pz + 0.012), 0.74, 0.024, mat="grass2", verts=8, r2=0.7, spin=12, name="camp_lawn")
    ctx.cyl((0.0, -0.05, pz + 0.03), 0.62, 0.012, mat="dirt", verts=8, r2=0.58, spin=30, name="camp_plaza")
    # cut stone steps up to the plateau at the path end
    for i in range(3):
        ctx.box((0.0, -0.42 + 0.0 - 0.03 * i, pz + 0.01 * (3 - i) + 0.03), (0.34 - 0.03 * i, 0.07, 0.02), mat="rock",
                name="step")
    # extra stones and logs for scale
    for i, (px, py) in enumerate([(0.5, -0.1), (0.62, -0.62), (-0.42, 0.34), (0.2, 0.62), (1.12, 0.2), (0.88, -0.58)]):
        z = gz(px, py)
        ctx.sphere((px, py, z + 0.03), 0.055, mat="rock" if i % 2 else "dirt", verts=5, spin=i * 17)
        ctx.box((px + 0.05, py + 0.03, z + 0.01), (0.05, 0.04, 0.02), mat="rock", rot=(0, 0, 30 * i))
    for i, (px, py) in enumerate([(-0.28, -0.22), (0.3, 0.32), (0.55, 0.38), (-0.05, 0.75)]):
        z = gz(px, py)
        ctx.cyl((px, py, z + 0.04), 0.012, 0.08, mat="grass", verts=5, r2=0.05, spin=i * 25)
        ctx.cyl((px + 0.03, py + 0.03, z + 0.03), 0.01, 0.06, mat="grass2", verts=5, r2=0.04)

    # tent guy-line tags and stakes on the back, extra canvas patches
    for s_ in (1, -1):
        ctx.box((tx + s_ * w * 0.5, ty + 0.18, z0 + h * 0.5 + 0.02), (0.2, 0.16, 0.012), mat="primary", rot=(0, s_ * th, 0), name="patch")
        ctx.box((tx + s_ * w * 0.5, ty - 0.05, z0 + h * 0.5 + 0.02), (0.18, 0.06, 0.012), mat="secondary", rot=(0, s_ * th, 0), name="patch")
    for i in range(4):
        ctx.sphere((0.98 + 0.06 * (i % 2), 0.15 + 0.1 * i, gz(1.0, 0.15 + 0.1 * i) + 0.01), 0.03, mat="grass", verts=5, spin=i * 21)

    # ---------------- ground scatter: stones, grass tufts, firewood ----------------
    for (px, py, r) in [(0.3, 0.55, 0.04), (-0.35, 0.5, 0.05), (1.1, 0.35, 0.05), (0.62, -0.5, 0.035),
                        (-0.1, -0.5, 0.03), (0.25, -0.2, 0.025), (1.0, 0.6, 0.04)]:
        ctx.sphere((px, py, gz(px, py) + r * 0.4), r, mat="rock", verts=5, spin=px * 90)
    for (px, py) in [(0.35, 0.35), (-0.25, 0.4), (0.95, -0.6), (1.15, 0.05), (0.55, 0.65), (-0.15, 0.62),
                     (0.4, -0.55), (-0.38, -0.05)]:
        z = gz(px, py)
        for k in range(3):
            ctx.cyl((px + 0.015 * (k - 1), py, z + 0.025), 0.001, 0.05, mat="grass2", verts=4,
                    r2=0.012, dir=(0.25 * (k - 1), 0, 1), spin=45)
    # firewood stack by the tent
    wx, wy = 0.4, 0.5
    z = gz(wx, wy)
    for i in range(3):
        ctx.cyl((wx + 0.04 * i, wy, z + 0.02), 0.02, 0.2, mat="wood", verts=6, dir=(0.0, 1, 0))
    for i in range(2):
        ctx.cyl((wx + 0.02 + 0.04 * i, wy, z + 0.055), 0.02, 0.2, mat="wood", verts=6, dir=(0.0, 1, 0))
    ctx.cyl((wx + 0.04, wy, z + 0.09), 0.02, 0.2, mat="wood", verts=6, dir=(0.0, 1, 0))
