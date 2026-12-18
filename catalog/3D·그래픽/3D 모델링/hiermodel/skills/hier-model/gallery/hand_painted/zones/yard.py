"""Zone: yard - open forge work area in front of the workshop (hand_painted)."""
from hmlib import detail as D


def build(ctx):
    rng = ctx.rng
    kit = ctx.kit

    def gz(x, y):
        h = ctx.surface_top(x, y)
        return h[0][2] if h else 0.45

    def tilt(a=2.0):
        return (rng.uniform(-a, a), rng.uniform(-a, a), rng.uniform(-2 * a, 2 * a))

    # ------------------------------------------------------------------ barrel helper
    def barrel(x, y, r, h, water=False, lid=True, mat="wood"):
        z0 = gz(x, y)
        ctx.lathe((x, y, z0), [(0, 0), (r * 0.86, 0), (r, h * 0.3), (r * 1.06, h * 0.55), (r * 0.98, h * 0.82),
                               (r * 0.88, h), (0, h)], mat=mat, smooth=4, name="barrel")
        for k, t in enumerate((0.1, 0.3, 0.5, 0.7, 0.9)):
            rr = r * (0.9 + 0.16 * (1 - abs(t - 0.55) * 1.7))
            ctx.torus((x, y, z0 + h * t), rr, 0.022, mat="metal", verts=14, minor=5, name="hoop")
        if water:
            ctx.cyl((x, y, z0 + h * 0.9), r * 0.86, 0.03, mat="glass", verts=14, name="water")
            ctx.torus((x, y, z0 + h * 0.97), r * 0.88, 0.03, mat="darkwood", verts=14, minor=5, name="rim")
        elif lid:
            ctx.cyl((x, y, z0 + h + 0.01), r * 0.86, 0.04, mat="darkwood", verts=12, name="lid")
            kit.fastener((x + r * 0.45, y, z0 + h + 0.04), (0, 0, 1))
            kit.fastener((x - r * 0.45, y, z0 + h + 0.04), (0, 0, 1))

    # ------------------------------------------------------------------ crate helper
    def crate(x, y, s, rz=0.0, z=None):
        z0 = gz(x, y) if z is None else z
        c = ctx.box((x, y, z0 + s / 2), (s, s, s), mat="wood", bevel=0.03, rot=(0, 0, rz), name="crate")
        f = ctx.face(c, "-Y")
        ctx.box(f.at(0, 0, 0.012), (s * 0.12, s * 1.02, 0.03), orient=f, mat="darkwood", bevel=0.01, name="slat")
        ctx.box(f.at(0.34, 0, 0.012), (s * 0.12, s * 1.02, 0.03), orient=f, mat="darkwood", bevel=0.01, name="slat")
        ctx.box(f.at(-0.34, 0, 0.012), (s * 0.12, s * 1.02, 0.03), orient=f, mat="darkwood", bevel=0.01, name="slat")
        ctx.box(f.at(0, 0.3, 0.02), (s * 0.95, s * 0.12, 0.03), orient=f, mat="darkwood", bevel=0.01, name="brace")
        ctx.box(f.at(0, -0.3, 0.02), (s * 0.95, s * 0.12, 0.03), orient=f, mat="darkwood", bevel=0.01, name="brace")
        kit.fastener(f.at(-0.34, 0.3, 0.035), (0, -1, 0))
        kit.fastener(f.at(0.34, -0.3, 0.035), (0, -1, 0))
        return c

    # ================================================================== 1. PRIMARY FORMS
    # --- hearth: chunky stone mass, hood, chimney throat (big L parts)
    hx, hy = 1.78, -1.3
    z0 = gz(hx, hy)
    hearth = ctx.box((hx, hy, z0 + 0.38), (1.15, 0.7, 0.76), mat="stone", bevel=0.06, taper=(0.96, 0.96), name="hearth")
    ctx.box((hx, hy, z0 + 0.8), (1.28, 0.8, 0.12), mat="stone", bevel=0.05, name="hearth_cap")
    hood = ctx.box((hx, hy + 0.1, z0 + 1.35), (1.0, 0.5, 1.0), mat="stone", bevel=0.06, taper=(0.55, 0.6), name="hood")
    ctx.box((hx, -1.02, z0 + 1.8), (0.5, 0.2, 0.8), mat="stone", bevel=0.05, name="flue")

    # --- awning posts + cloth
    for px in (0.95, 2.4):
        ctx.box((px, -2.42, z0 + 1.0), (0.15, 0.15, 2.0), mat="darkwood", bevel=0.03, rot=(0, 0, rng.uniform(-3, 3)), name="post")
        ctx.box((px, -2.42, z0 + 0.04), (0.28, 0.28, 0.1), mat="stone", bevel=0.03, name="post_foot")
    ctx.box((1.68, -2.42, z0 + 2.03), (1.7, 0.15, 0.14), mat="darkwood", bevel=0.03, rot=(0, 1, 0), name="front_beam")
    for px in (0.95, 2.4):
        ctx.box((px, -1.7, z0 + 2.06), (0.12, 1.45, 0.12), mat="darkwood", bevel=0.03, name="side_beam")
    # cloth: sloping sheet from beam at wall down to front beam
    cloth_main = ctx.box((1.68, -1.7, z0 + 2.15), (1.75, 1.45, 0.06), mat="cloth", bevel=0.02, rot=(-4, 0, 0), name="awning")
    ctx.box((1.68, -1.7, z0 + 2.17), (0.3, 1.4, 0.03), mat="gold", bevel=0.01, rot=(-4, 0, 0), name="awning_stripe")
    ctx.box((1.18, -1.7, z0 + 2.17), (0.22, 1.4, 0.03), mat="gold", bevel=0.01, rot=(-4, 0, 0), name="awning_stripe")
    ctx.box((2.18, -1.7, z0 + 2.17), (0.22, 1.4, 0.03), mat="gold", bevel=0.01, rot=(-4, 0, 0), name="awning_stripe")

    # --- anvil on stump
    ax, ay = 1.17, -1.98
    sz = gz(ax, ay)
    ctx.lathe((ax, ay, sz), [(0, 0), (0.3, 0), (0.27, 0.12), (0.26, 0.45), (0.3, 0.52), (0, 0.52)], mat="wood", smooth=3, name="stump")
    for k in range(3):
        ctx.torus((ax, ay, sz + 0.1 + k * 0.17), 0.285 - 0.01 * k, 0.018, mat="darkwood", verts=12, minor=4, name="stump_ring")
    ctx.box((ax, ay, sz + 0.57), (0.34, 0.2, 0.1), mat="metal", bevel=0.03, taper=(0.8, 0.9), name="anvil_foot")
    ctx.box((ax, ay, sz + 0.68), (0.22, 0.16, 0.14), mat="metal", bevel=0.03, name="anvil_waist")
    anvil = ctx.box((ax, ay, sz + 0.8), (0.52, 0.2, 0.12), mat="metal", bevel=0.035, name="anvil_top")
    ctx.cyl((ax + 0.34, ay, sz + 0.8), 0.1, 0.24, r2=0.025, mat="metal", dir=(1, 0, 0), name="anvil_horn")
    ctx.box((ax - 0.3, ay, sz + 0.78), (0.1, 0.12, 0.08), mat="metal", bevel=0.02, name="anvil_heel")
    ctx.box((ax, ay, sz + 0.865), (0.5, 0.2, 0.02), mat="gold", bevel=0.008, name="anvil_face")

    # ================================================================== 2. SECONDARY
    # hearth stonework: big rounded stones on front/sides, arch opening, glow
    hf = ctx.face(hearth, "-Y")
    ctx.box(hf.at(0, 0.05, 0.02), (0.62, 0.38, 0.05), orient=hf, mat="dark", bevel=0.03, name="firebox")
    ctx.box(hf.at(0, 0.02, 0.05), (0.5, 0.3, 0.05), orient=hf, mat="ember", bevel=0.02, name="fire_glow")
    ctx.box(hf.at(0, 0.18, 0.03), (0.75, 0.1, 0.07), orient=hf, mat="stone", bevel=0.03, name="lintel")
    for sx in (-1, 1):
        ctx.box(hf.at(sx * 0.37, 0.05, 0.04), (0.12, 0.45, 0.08), orient=hf, mat="stone", bevel=0.03, name="jamb")
    for i, (u, v) in enumerate([(-0.42, -0.35), (-0.2, -0.38), (0.0, -0.37), (0.22, -0.36), (0.42, -0.35),
                                (-0.43, 0.38), (0.43, 0.38), (-0.25, 0.4), (0.25, 0.4)]):
        ctx.box(hf.at(u, v, 0.03), (0.2, 0.2, 0.06), orient=hf, mat="stone", bevel=0.04, rot=(0, 0, rng.uniform(-8, 8)), name="hearth_stone")
    for sx in (-1, 1):
        for v in (-0.2, 0.15):
            ctx.box((hx + sx * 0.585, hy - 0.05 + v * 0.3, z0 + 0.38 + v), (0.06, 0.3, 0.26), mat="stone", bevel=0.03, rot=(0, 0, rng.uniform(-4, 4)), name="side_stone")
    # embers and coals inside
    for k in range(8):
        ctx.sphere((hx + rng.uniform(-0.2, 0.2), hy - 0.36, z0 + 0.38 + rng.uniform(0.0, 0.1)), rng.uniform(0.04, 0.065),
                   mat="ember", verts=6, name="ember")
    for k in range(4):
        ctx.sphere((hx + rng.uniform(-0.22, 0.22), hy - 0.38, z0 + 0.3 + rng.uniform(0, 0.05)), 0.06, mat="dark", verts=6, name="coal")
    # hood band & rivets
    hdf = ctx.face(hood, "-Y")
    kit.dress(hdf.sub(-0.4, -0.35, 0.4, 0.2).offset(0.01), mat="metal", fasteners=True)
    kit.emblem(hdf.sub(-0.2, 0.0, 0.2, 0.4).offset(0.03))
    # hearth rim iron band
    for z in (z0 + 0.08,):
        ctx.box((hx, hy - 0.36, z), (1.2, 0.05, 0.08), mat="metal", bevel=0.02, name="hearth_band")

    # leather bellows beside the hearth
    bx, by, bz = 0.88, -1.35, z0 + 0.5
    ctx.box((bx, by, bz - 0.2), (0.32, 0.5, 0.06), mat="darkwood", bevel=0.02, name="bellows_stand_top")
    for sx in (-1, 1):
        ctx.box((bx + sx * 0.12, by, bz - 0.06 - 0.2), (0.06, 0.06, 0.34), mat="darkwood", bevel=0.015, name="bellows_leg")
    ctx.box((bx, by, bz - 0.1), (0.36, 0.55, 0.06), mat="darkwood", bevel=0.02, name="bellows_board_lo")
    ctx.box((bx, by, bz + 0.2), (0.34, 0.5, 0.06), mat="darkwood", bevel=0.02, rot=(5, 0, 0), name="bellows_board_hi")
    ctx.box((bx, by, bz + 0.05), (0.3, 0.45, 0.28), mat="cloth", bevel=0.04, taper=(1.0, 0.9), name="bellows_leather")
    for k in range(3):
        ctx.box((bx, by, bz - 0.02 + k * 0.08), (0.34, 0.5, 0.025), mat="gold", bevel=0.01, name="bellows_fold")
    ctx.cyl((bx + 0.2, by, bz + 0.0), 0.035, 0.3, r2=0.02, mat="metal", dir=(1, 0, 0), name="bellows_nozzle")
    ctx.box((bx, by - 0.38, bz + 0.2), (0.04, 0.3, 0.04), mat="darkwood", bevel=0.01, rot=(0, 0, 0), name="bellows_handle")
    ctx.sphere((bx, by - 0.55, bz + 0.2), 0.045, mat="wood", verts=8, name="bellows_knob")
    for i in range(4):
        kit.fastener((bx + (i % 2 - 0.5) * 0.24, by + (i // 2 - 0.5) * 0.36, bz + 0.235), (0, 0, 1))

    # awning details: scalloped valance, ropes, brackets
    for i in range(4):
        x = 0.95 + 0.2 + i * 0.37
        ctx.prism((x, -2.4, z0 + 2.12), [(-0.18, 0.0), (0.18, 0.0), (0.16, -0.22), (0.0, -0.4), (-0.16, -0.22)], 0.04,
                  mat="cloth" if i % 2 == 0 else "gold", rot=(90, 0, 0), bevel=0.012, name="pennant")
    for px in (0.95, 2.4):
        ctx.box((px + (0.1 if px < 1.5 else -0.1), -2.42, z0 + 1.8), (0.16, 0.08, 0.3), mat="darkwood", bevel=0.02,
                rot=(0, 30 if px < 1.5 else -30, 0), name="strut")
        kit.joint((px, -2.42, z0 + 1.55), axis=(0, 1, 0), r=0.06)
    for px in (1.5, 1.95):
        ctx.box((px, -1.05, z0 + 2.16), (0.14, 0.1, 0.14), mat="darkwood", bevel=0.02, name="wall_cleat")

    # anvil / tool details on the stump
    kit.fastener((ax - 0.15, ay - 0.1, sz + 0.87), (0, 0, 1))
    kit.fastener((ax + 0.15, ay - 0.1, sz + 0.87), (0, 0, 1))
    # hammers: one on the anvil, big one leaning on stump
    ctx.between((ax - 0.05, ay + 0.02, sz + 0.88), (ax - 0.05, ay - 0.3, sz + 0.88), 0.022, mat="wood", name="hammer_handle")
    ctx.box((ax - 0.05, ay + 0.04, sz + 0.93), (0.12, 0.09, 0.08), mat="metal", bevel=0.02, name="hammer_head")
    ctx.between((ax + 0.38, ay - 0.15, sz + 0.0), (ax + 0.46, ay - 0.1, sz + 0.62), 0.03, mat="wood", name="sledge_handle")
    ctx.box((ax + 0.47, ay - 0.1, sz + 0.68), (0.16, 0.13, 0.12), mat="metal", bevel=0.03, rot=(0, 0, 20), name="sledge_head")
    ctx.box((ax + 0.47, ay - 0.1, sz + 0.76), (0.12, 0.1, 0.03), mat="gold", bevel=0.01, name="sledge_hi")
    # tongs on the anvil face
    ctx.between((ax + 0.15, ay - 0.05, sz + 0.9), (ax + 0.05, ay - 0.32, sz + 0.9), 0.014, mat="dark", name="tong_a")
    ctx.between((ax + 0.15, ay - 0.03, sz + 0.9), (ax + 0.2, ay - 0.32, sz + 0.9), 0.014, mat="dark", name="tong_b")
    ctx.sphere((ax + 0.15, ay - 0.04, sz + 0.9), 0.025, mat="metal", verts=6, name="tong_pin")
    # glowing hot iron bar
    ctx.box((ax + 0.12, ay + 0.02, sz + 0.885), (0.3, 0.04, 0.025), mat="ember", bevel=0.005, rot=(0, 0, 10), name="hot_iron")

    # quench barrel with water (L)
    barrel(1.98, -2.0, 0.32, 0.72, water=True, mat="wood")
    ctx.box((1.98 + 0.34, -2.0, gz(2.3, -2.0) + 0.55), (0.14, 0.04, 0.5), mat="metal", bevel=0.01, rot=(0, 20, 0), name="tong_lean")

    # coal pile and sacks near hearth
    cx, cy = 2.2, -1.75
    ctx.sphere((cx, cy, gz(cx, cy) + 0.02), 0.28, mat="dark", verts=8, hemi=True, name="coal_mound")
    for k in range(6):
        a = rng.uniform(0, 6.28)
        rr = rng.uniform(0.05, 0.22)
        ctx.sphere((cx + rr * 0.9 * (1 if k % 2 else -1) * abs(rng.uniform(0.3, 1)), cy + rr * rng.uniform(-1, 1),
                    gz(cx, cy) + 0.1 + rng.uniform(0, 0.12)), rng.uniform(0.04, 0.07), mat="dark", verts=6, name="coal")
    ctx.sphere((cx - 0.05, cy - 0.1, gz(cx, cy) + 0.28), 0.04, mat="gold", verts=6, name="coal_spark")
    # shovel
    ctx.between((cx + 0.15, cy - 0.2, gz(cx, cy)), (cx + 0.05, cy - 0.28, gz(cx, cy) + 0.7), 0.018, mat="wood", name="shovel_handle")
    ctx.box((cx + 0.17, cy - 0.2, gz(cx, cy) + 0.1), (0.14, 0.04, 0.2), mat="metal", bevel=0.01, rot=(0, -8, 0), name="shovel_blade")

    # ------------------------------------------------------------ weapon rack (left side -X)
    rx, ry = -1.42, -1.1
    rz = gz(rx, ry)
    for sx in (-1, 1):
        ctx.box((rx + sx * 0.5, ry, rz + 0.62), (0.12, 0.12, 1.25), mat="darkwood", bevel=0.03, rot=(0, 0, sx * 1.5), name="rack_post")
        ctx.sphere((rx + sx * 0.5, ry, rz + 1.28), 0.08, mat="darkwood", verts=8, name="rack_finial")
    for z in (0.35, 0.95):
        ctx.box((rx, ry - 0.02, rz + z), (1.14, 0.1, 0.1), mat="wood", bevel=0.03, name="rack_rail")
    ctx.box((rx, ry + 0.02, rz + 0.65), (0.98, 0.06, 0.14), mat="wood", bevel=0.02, name="rack_back")
    kit.emblem(ctx.frame((rx, ry - 0.09, rz + 0.65), dir=(0, -1, 0), w=0.14, h=0.12))
    swords = [(-0.32, 0.0), (-0.16, 4), (0.0, -3), (0.16, 2)]
    for sx_, lean in swords:
        sx2 = rx + sx_
        blade_len = 0.62
        ctx.box((sx2, ry - 0.08, rz + 0.62 + 0.0), (0.08, 0.03, blade_len), mat="metal", bevel=0.01, taper=(0.6, 1.0), rot=(0, lean, 0), name="sword_blade")
        ctx.box((sx2, ry - 0.08, rz + 0.62 + 0.0), (0.03, 0.04, blade_len * 0.9), mat="gold", bevel=0.008, rot=(0, lean, 0), name="sword_fuller")
        ctx.box((sx2 - 0.01 * lean / 4, ry - 0.08, rz + 0.3), (0.2, 0.05, 0.05), mat="gold", bevel=0.015, name="sword_guard")
        ctx.cyl((sx2, ry - 0.08, rz + 0.2), 0.022, 0.17, mat="cloth", dir=(0, 0, 1), name="sword_grip")
        ctx.sphere((sx2, ry - 0.08, rz + 0.1), 0.035, mat="gold", verts=8, name="sword_pommel")
    # axes
    for ax_x, mir in ((0.34, 1), (0.5, -1)):
        px = rx + ax_x - (0.13 if mir == 1 else 0.05)
        ctx.between((px, ry - 0.1, rz + 0.1), (px + 0.0, ry - 0.1, rz + 1.0), 0.025, mat="wood", name="axe_haft")
        ctx.prism((px + 0.0, ry - 0.1, rz + 0.88), [(0, 0.1), (0.2, 0.17), (0.17, 0.0), (0.2, -0.17), (0, -0.1)], 0.05,
                  mat="metal", rot=(90, 0, 0 if mir == 1 else 180), bevel=0.012, name="axe_head")
    # hooks along the rack beam: tongs, hammers
    for i, u in enumerate((-0.45, -0.3, 0.45)):
        ctx.box((rx + u, ry - 0.09, rz + 1.12), (0.04, 0.06, 0.12), mat="metal", bevel=0.01, name="hook")
        ctx.box((rx + u, ry - 0.12, rz + 0.98), (0.04, 0.04, 0.26), mat="metal", bevel=0.01, name="hook_tool")
    for u in (-0.45, 0.0, 0.45):
        kit.fastener((rx + u, ry - 0.07, rz + 0.95 + 0.03), (0, -1, 0))
        kit.fastener((rx + u, ry - 0.07, rz + 0.35 + 0.03), (0, -1, 0))

    # ------------------------------------------------------------ grindstone
    gx, gy = -1.12, -1.9
    gzz = gz(gx, gy)
    for sx in (-1, 1):
        ctx.box((gx + sx * 0.2, gy, gzz + 0.3), (0.07, 0.5, 0.6), mat="darkwood", bevel=0.025, taper=(1.0, 0.75),
                rot=(0, 0, 0), name="grind_frame")
        ctx.box((gx + sx * 0.2, gy, gzz + 0.04), (0.1, 0.66, 0.08), mat="darkwood", bevel=0.02, name="grind_foot")
    ctx.cyl((gx, gy, gzz + 0.42), 0.33, 0.14, mat="stone", dir=(1, 0, 0), verts=16, name="grindstone")
    ctx.cyl((gx, gy, gzz + 0.42), 0.12, 0.3, mat="metal", dir=(1, 0, 0), verts=8, name="grind_axle")
    ctx.torus((gx + 0.075, gy, gzz + 0.42), 0.31, 0.02, mat="gold", verts=16, minor=5, dir=(1, 0, 0), name="grind_rim")
    ctx.between((gx + 0.23, gy, gzz + 0.42), (gx + 0.3, gy - 0.18, gzz + 0.62), 0.018, mat="metal", name="crank_arm")
    ctx.sphere((gx + 0.3, gy - 0.18, gzz + 0.62), 0.04, mat="wood", verts=8, name="crank_knob")
    ctx.box((gx, gy - 0.3, gzz + 0.06), (0.4, 0.18, 0.12), mat="wood", bevel=0.03, name="grind_trough")
    ctx.box((gx, gy - 0.3, gzz + 0.12), (0.34, 0.12, 0.02), mat="glass", bevel=0.005, name="grind_water")

    # ------------------------------------------------------------ crates & barrels (stack)
    crate(-2.05, -2.0, 0.55, rz=6)
    crate(-1.9, -1.45, 0.45, rz=-5)
    crate(-2.05, -2.0, 0.5, rz=-4, z=gz(-2.05, -2.0) + 0.55)
    barrel(-2.12, -1.5, 0.3, 0.78, water=False, mat="wood")
    # sacks beside crates
    for (sx_, sy_, s) in ((-2.0, -2.38, 1.0), (-2.15, -2.3, 0.85)):
        ctx.sphere((sx_, sy_, gz(sx_, sy_) + 0.14), 0.2 * s, mat="secondary", verts=8, name="sack")
        ctx.cyl((sx_, sy_, gz(sx_, sy_) + 0.3 * s), 0.07 * s, 0.1, mat="cloth", verts=8, name="sack_tie")
    # tool rest: pickaxe leaning on crate
    ctx.between((-2.35, -1.8, gz(-2.3, -1.8)), (-2.38, -1.95, gz(-2.3, -1.8) + 0.95), 0.025, mat="wood", name="pick_haft")
    ctx.box((-2.38, -1.95, gz(-2.3, -1.8) + 0.98), (0.4, 0.05, 0.07), mat="metal", bevel=0.015, name="pick_head")


    # ------------------------------------------------------------ big calm slabs (large tier)
    ctx.box((1.38, -1.72, z0 + 0.012), (2.2, 1.5, 0.025), mat="cloth", bevel=0.01, name="rug")
    for dy in (-0.7, 0.7):
        ctx.box((1.38, -1.72 + dy, z0 + 0.03), (2.2, 0.1, 0.02), mat="gold", bevel=0.008, name="rug_border")
    ctx.box((-1.6, -1.72, z0 + 0.012), (1.9, 1.45, 0.025), mat="gold", bevel=0.01, rot=(0, 0, 2), name="straw_mat")
    hw = ctx.box((1.78, -0.96, z0 + 1.05), (1.4, 0.1, 2.0), mat="stone", bevel=0.04, name="hearth_wall")
    ctx.box((1.75, -1.4, z0 + 0.015), (1.5, 1.0, 0.03), mat="dark", bevel=0.01, name="soot_slab")
    ctx.box((1.68, -1.7, z0 + 2.08), (1.6, 1.5, 0.05), mat="darkwood", bevel=0.02, rot=(-4, 0, 0), name="awning_lining")
    ctx.box((rx, -0.97, rz + 0.78), (1.7, 0.08, 1.5), mat="darkwood", bevel=0.03, name="rack_wall")
    kit.dress(ctx.face(hw, '-Y').sub(-0.45, -0.1, 0.45, 0.45).offset(0.0), mat='stone', fasteners=False)
    for k in range(5):
        ctx.box((rx - 0.68 + k * 0.34, -1.02, rz + 0.78), (0.03, 0.04, 1.5), mat="wood", bevel=0.01, name="rack_wall_seam")
    # duckboards: wide planks over the rug and the straw mat
    for k in range(5):
        ctx.box((1.55, -2.2 + k * 0.3, z0 + 0.04), (1.5, 0.27, 0.05), mat="wood", bevel=0.015,
                rot=(0, 0, rng.uniform(-1.5, 1.5)), name="duckboard")
    for k in range(4):
        ctx.box((-1.55, -1.9 + k * 0.3, z0 + 0.04), (1.4, 0.27, 0.05), mat="darkwood", bevel=0.015,
                rot=(0, 0, rng.uniform(-1.5, 1.5)), name="duckboard")
    # extra stacked crates and a big barrel
    crate(-1.65, -2.2, 0.5, rz=8)
    crate(-1.63, -2.2, 0.4, rz=-10, z=gz(-1.65, -2.2) + 0.5)
    barrel(-2.12, -1.0 - 0.0, 0.0001, 0.0001) if False else None
    # side windscreens: plank fences closing the work area at both ends
    for sx, x in ((1, 2.45), (-1, -2.45)):
        for k in range(7):
            ctx.box((x, -2.25 + k * 0.2, gz(x * 0.98, -1.8) + 0.47 + rng.uniform(-0.03, 0.03)), (0.05, 0.19, 0.95 + rng.uniform(-0.08, 0.08)),
                    mat="wood" if k % 2 == 0 else "darkwood", bevel=0.015, rot=(0, rng.uniform(-1, 1), 0), name="fence_plank")
        for z in (0.25, 0.75):
            ctx.box((x - sx * 0.04, -1.65, gz(x * 0.98, -1.8) + z), (0.04, 1.45, 0.1), mat="darkwood", bevel=0.02, name="fence_rail")
        ctx.box((x - sx * 0.03, -1.65, gz(x * 0.98, -1.8) + 0.5), (0.03, 1.5, 0.9), mat="stone", bevel=0.02, name="fence_backing")
        ctx.box((x - sx * 0.07, -1.65, gz(x * 0.98, -1.8) + 0.55), (0.02, 0.7, 0.6), mat="cloth", bevel=0.015, taper=(0.9, 0.9), name="fence_banner")
        kit.emblem(ctx.frame((x - sx * 0.085, -1.65, gz(x * 0.98, -1.8) + 0.55), dir=(-sx, 0, 0), w=0.3, h=0.3))
        ctx.box((x, -2.28, gz(x * 0.98, -1.8) + 0.55), (0.1, 0.1, 1.1), mat="darkwood", bevel=0.03, name="fence_post")
        ctx.sphere((x, -2.28, gz(x * 0.98, -1.8) + 1.13), 0.07, mat="gold", verts=8, name="fence_cap")
    # ================================================================== 3. TERTIARY: fill budget
    # glowing sparks on the floor, small pebbles, horseshoes, nails
    for k in range(2):
        x, y = 1.0 + rng.uniform(-0.1, 0.4), -1.6 + rng.uniform(0, 0.15)
        ctx.sphere((x, y, gz(x, y) + 0.02), 0.025, mat="ember", verts=6, name="spark")
    # horseshoes hanging on the awning post
    for k in range(3):
        ctx.torus((0.95, -2.34, z0 + 1.2 + k * 0.17), 0.055, 0.013, mat="metal", verts=10, minor=4, dir=(0, 1, 0), name="horseshoe")
    # lantern hanging from awning
    ctx.cyl((1.68, -2.0, z0 + 1.88), 0.012, 0.2, mat="metal", verts=5, name="lantern_chain")
    ctx.box((1.68, -2.0, z0 + 1.7), (0.16, 0.16, 0.2), mat="glow", bevel=0.03, name="lantern")
    ctx.box((1.68, -2.0, z0 + 1.82), (0.2, 0.2, 0.05), mat="metal", bevel=0.02, name="lantern_cap")
    ctx.box((1.68, -2.0, z0 + 1.58), (0.2, 0.2, 0.04), mat="metal", bevel=0.02, name="lantern_base")
