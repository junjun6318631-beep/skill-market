"""Zone: shelter - small wooden countryside bus shelter, tin roof, bench, boards, bus-stop sign (cel_anime)."""
import math
from hmlib import detail as D

X0, X1 = -2.5, 0.2          # shelter x extent (posts)
XC = (X0 + X1) / 2
W = X1 - X0
YF, YB = 0.45, 1.68         # front / back post centre y
WALL_Y = 1.70               # back wall board centre (boards y 1.64..1.76)
WF = 1.64                   # inner face of the back wall
DECK = 0.19                 # deck top
H_POST = 2.42
ZF = 2.40            # front beam centre z
ZB = 2.17            # back beam centre z


def roof_z(y):
    return 2.55 - (y - 0.2) * (0.30 / 1.70)


def wall_panel(ctx, x, z, w, h, mat, thick=0.012, y=WF):
    f = ctx.frame((x, y, z), dir=(0, -1, 0), w=w, h=h)
    return ctx.kit.panel(f, mat=mat, thick=thick, name="panel")


def build(ctx):
    base = ctx.surface_top(XC, 1.0)[0][2]          # sidewalk top (0.15)

    # ------------------------------------------------------------ 1. primary forms
    # deck
    ctx.box((XC, 1.1, base + 0.02), (W + 0.1, 1.4, 0.04), mat="concrete", bevel=0.006, name="deck_base")
    for i in range(9):
        ctx.box((X0 - 0.03 + (W + 0.06) * (i + 0.5) / 9, 1.1, DECK - 0.006), ((W + 0.06) / 9 - 0.012, 1.36, 0.012),
                mat="wood" if i % 2 else "pole", bevel=0.004, name="plank")
    # posts
    for x in (X0, X1):
        for y in (YF, YB):
            ph = (ZF if y == YF else ZB) + 0.06 - DECK
            ctx.box((x, y, DECK + ph / 2), (0.1, 0.1, ph), mat="wood", bevel=0.008, name="post")
            ctx.box((x, y, DECK + 0.03), (0.15, 0.15, 0.06), mat="dark", bevel=0.008, name="post_foot")
            ctx.box((x, y, DECK + 0.1), (0.125, 0.125, 0.025), mat="red", bevel=0.005, name="post_band")
    # back wall boards
    nb = 13
    bw = (W + 0.1) / nb
    for i in range(nb):
        ctx.box((X0 - 0.05 + bw * (i + 0.5), WALL_Y, DECK + 1.0), (bw - 0.012, 0.12, 2.0), mat="wood" if i % 2 else "pole",
                bevel=0.004, name="wall_board")
    # left side wall boards (full height half), right side open
    for i in range(7):
        ctx.box((X0 - 0.0, YF + 0.1 + (YB - YF - 0.2) * (i + 0.5) / 7, DECK + 0.55), (0.07, (YB - YF - 0.2) / 7 - 0.012, 1.1),
                mat="wood" if i % 2 else "pole", bevel=0.004, name="side_board")
    ctx.box((X0, (YF + YB) / 2, DECK + 1.14), (0.1, YB - YF, 0.07), mat="red", bevel=0.006, name="side_cap")
    # beams
    ctx.box((XC, YF, ZF), (W + 0.12, 0.1, 0.12), mat="wood", bevel=0.008, name="beam_front")
    ctx.box((XC, YB, ZB), (W + 0.12, 0.1, 0.12), mat="wood", bevel=0.008, name="beam_back")
    for x in (X0, X1):
        ctx.box((x, (YF + YB) / 2, (ZF + ZB) / 2), (0.1, math.hypot(YB - YF, ZF - ZB), 0.1), mat="wood", bevel=0.008,
                rot=(math.degrees(math.atan2(ZF - ZB, YB - YF)), 0, 0), name="beam_side")
    ctx.box((XC, WF - 0.05, DECK + 0.1), (W + 0.1, 0.1, 0.06), mat="dark", bevel=0.004, name="wall_skirt")

    # roof: tilted sheet, front high, sloping back
    ang = math.atan2(0.30, 1.70)
    L = math.hypot(1.70, 0.30) + 0.2
    ymid = 1.0
    rc = (XC + 0.15, ymid, roof_z(ymid) + 0.06)
    n = (0, math.sin(ang), math.cos(ang))
    rf = ctx.frame(rc, dir=n, w=W + 0.4, h=L)
    ctx.box(rf.at(0, 0, 0.0), (W + 0.4, L, 0.045), mat="secondary", orient=rf, bevel=0.006, name="roof_sheet")
    nr = 25
    pitch = (W + 0.36) / nr
    for i in range(nr):
        ctx.box(rf.at_abs(-(W + 0.36) / 2 + pitch * (i + 0.5), 0, 0.03), (pitch * 0.55, L - 0.02, 0.028),
                mat="tin" if i % 2 else "primary", orient=rf, bevel=0.006, name="roof_ridge")
    ctx.box(rf.at_abs(0, L / 2 - 0.0, -0.01), (W + 0.44, 0.06, 0.09), mat="red", orient=rf, bevel=0.01, name="roof_fascia")
    ctx.box(rf.at_abs(0, -L / 2 + 0.0, -0.01), (W + 0.44, 0.05, 0.08), mat="red", orient=rf, bevel=0.01, name="roof_fascia")
    for s in (-1, 1):
        ctx.box(rf.at_abs(s * (W + 0.4) / 2, 0, -0.01), (0.05, L, 0.08), mat="red", orient=rf, bevel=0.01, name="roof_edge")
    # rafters under the roof
    for i in range(5):
        x = X0 + W * i / 4
        yy = (YF + YB) / 2
        ctx.box((x, yy + 0.05, roof_z(yy) - 0.065), (0.05, YB - YF + 0.25, 0.05), mat="wood", bevel=0.004, orient=None,
                rot=(-math.degrees(ang), 0, 0), name="rafter")
    # gutter at the back
    ctx.cyl((XC + 0.15, 1.9, 2.22), 0.035, W + 0.3, mat="pole", dir=(1, 0, 0), verts=10, name="gutter")
    ctx.cyl((X0 - 0.08, 1.93, 1.2), 0.025, 2.0, mat="pole", dir=(0, 0, 1), verts=8, name="downpipe")

    # ------------------------------------------------------------ 2. secondary: wall dressing
    # wall rails (cel colour blocks)
    ctx.box((XC, WF - 0.01, DECK + 0.62), (W + 0.1, 0.02, 0.05), mat="red", bevel=0.004, name="wall_rail")
    ctx.box((XC, WF - 0.01, DECK + 1.95), (W + 0.1, 0.02, 0.05), mat="red", bevel=0.004, name="wall_rail")
    for x in (X0 + 0.02, X1 - 0.02):
        ctx.box((x, WF - 0.01, DECK + 1.0), (0.05, 0.02, 1.9), mat="red", bevel=0.004, name="wall_stile")
    # timetable board (right half of the wall, x ~ -0.55)
    tx, tz = -0.55, DECK + 1.5
    wall_panel(ctx, tx, tz, 0.62, 0.78, "dark", 0.02)
    wall_panel(ctx, tx, tz, 0.54, 0.7, "primary", 0.03)
    wall_panel(ctx, tx, tz + 0.29, 0.54, 0.12, "secondary", 0.04)
    ctx.kit.emblem(ctx.frame((tx - 0.2, WF - 0.05, tz + 0.29), dir=(0, -1, 0), w=0.08, h=0.08), mat="primary")
    for r in range(7):
        zz = tz + 0.16 - r * 0.085
        ctx.box((tx - 0.1, WF - 0.04, zz), (0.2, 0.012, 0.03), mat="dark", bevel=0.002, name="tt_time")
        ctx.box((tx + 0.12, WF - 0.04, zz), (0.2, 0.012, 0.03), mat="secondary" if r % 3 else "red", bevel=0.002, name="tt_row")
    for sx in (-0.26, 0.26):
        ctx.sphere((tx + sx, WF - 0.045, tz + 0.37), 0.014, mat="red", verts=8, name="tt_pin")
    # posters
    for (px, pz, pw, ph, c1, c2) in [(-1.35, DECK + 1.5, 0.5, 0.7, "secondary", "accent"), (-1.95, DECK + 1.55, 0.36, 0.5, "red", "primary"),
                                     (-1.0, DECK + 1.35, 0.3, 0.4, "accent", "secondary")]:
        wall_panel(ctx, px, pz, pw + 0.04, ph + 0.04, "dark", 0.012)
        wall_panel(ctx, px, pz, pw, ph, "primary", 0.02)
        wall_panel(ctx, px, pz + ph * 0.18, pw * 0.82, ph * 0.5, c1, 0.03)
        ctx.kit.emblem(ctx.frame((px, WF - 0.05, pz + ph * 0.2), dir=(0, -1, 0), w=pw * 0.34, h=pw * 0.34), mat=c2)
        ctx.box((px, WF - 0.04, pz - ph * 0.28), (pw * 0.7, 0.01, 0.03), mat="dark", bevel=0.002, name="poster_text")
        ctx.box((px - pw * 0.1, WF - 0.04, pz - ph * 0.38), (pw * 0.5, 0.01, 0.025), mat="secondary", bevel=0.002, name="poster_text")
        ctx.sphere((px, WF - 0.04, pz + ph / 2 - 0.01), 0.012, mat="red", verts=8, name="poster_pin")
    # small sticky notes
    for (px, pz, m) in [(-0.1, DECK + 1.2, "accent"), (-0.1, DECK + 1.0, "red"), (-0.9, DECK + 1.85, "accent")]:
        wall_panel(ctx, px, pz, 0.12, 0.12, m, 0.01)
    # wall clock
    ctx.cyl((-0.05, WF - 0.03, DECK + 1.75), 0.11, 0.03, mat="dark", dir=(0, -1, 0), verts=24, name="clock_rim")
    ctx.cyl((-0.05, WF - 0.05, DECK + 1.75), 0.092, 0.02, mat="primary", dir=(0, -1, 0), verts=24, name="clock_face")
    ctx.box((-0.05, WF - 0.065, DECK + 1.79), (0.012, 0.01, 0.06), mat="dark", bevel=0, name="clock_hand")
    ctx.box((-0.02, WF - 0.065, DECK + 1.75), (0.05, 0.01, 0.012), mat="red", bevel=0, name="clock_hand")
    for k in range(4):
        a = k * math.pi / 2
        ctx.box((-0.05 + 0.075 * math.cos(a), WF - 0.065, DECK + 1.75 + 0.075 * math.sin(a)), (0.012, 0.008, 0.012), mat="dark", bevel=0, name="clock_tick")
    # hanging lamp
    ctx.cyl((-1.1, 1.2, 2.2), 0.008, 0.2, mat="dark", dir=(0, 0, 1), verts=6, name="lamp_cord")
    ctx.sphere((-1.1, 1.2, 2.04), 0.075, mat="glow", verts=14, name="lamp_bulb")
    ctx.cyl((-1.1, 1.2, 2.12), 0.1, 0.07, mat="red", r2=0.03, dir=(0, 0, 1), verts=14, name="lamp_shade")
    ctx.kit.light((-1.1, 1.2, 1.98), normal=(0, 0, -1), r=0.02)

    # ------------------------------------------------------------ 3. bench + cushion
    bz = DECK + 0.46
    with ctx.group() as bench:
        for i in range(4):
            ctx.box((-1.0, 1.28 + (i - 1.5) * 0.095, bz), (1.5, 0.085, 0.045), mat="wood" if i % 2 else "pole", bevel=0.006, name="seat_slat")
        for i in range(2):
            ctx.box((-1.0, 1.52, bz + 0.24 + i * 0.13), (1.5, 0.04, 0.1), mat="wood" if i else "pole", bevel=0.006, name="back_slat")
        for sx in (-1, 1):
            x = -1.0 + sx * 0.66
            ctx.box((x, 1.3, bz - 0.2), (0.07, 0.07, 0.4), mat="red", bevel=0.006, name="bench_leg")
            ctx.box((x, 1.5, bz + 0.14), (0.07, 0.07, 0.5), mat="red", bevel=0.006, name="bench_leg")
            ctx.box((x, 1.4, bz - 0.04), (0.07, 0.34, 0.06), mat="red", bevel=0.006, name="bench_arm")
            ctx.box((x, 1.3, bz - 0.38), (0.12, 0.14, 0.03), mat="dark", bevel=0.006, name="bench_foot")
        ctx.box((-1.0, 1.4, bz - 0.28), (1.4, 0.04, 0.05), mat="wood", bevel=0.004, name="bench_stretcher")
    ctx.place_on  # (bench stands on own deck; explicit heights above)
    # cushion
    cf = ctx.frame((-1.4, 1.25, bz + 0.03), dir=(0, 0, 1), w=0.34, h=0.3)
    ctx.kit.panel(cf, mat="red", thick=0.06, name="cushion")
    ctx.kit.panel(cf.sub(-0.3, -0.3, 0.3, 0.3).offset(0.06), mat="primary", thick=0.01, name="cushion_pattern")
    ctx.kit.emblem(cf.offset(0.07), mat="accent")
    ctx.box((-1.4, 1.36, bz + 0.2), (0.3, 0.05, 0.22), mat="secondary", rot=(-15, 0, 0), bevel=0.02, name="cushion_back")
    # satchel + umbrella on the seat
    ctx.box((-0.55, 1.25, bz + 0.09), (0.2, 0.1, 0.13), mat="secondary", bevel=0.02, name="satchel")
    ctx.box((-0.55, 1.2, bz + 0.1), (0.2, 0.012, 0.06), mat="red", bevel=0.004, name="satchel_flap")
    ctx.box((-0.55, 1.2, bz + 0.17), (0.08, 0.012, 0.02), mat="accent", bevel=0.004, name="satchel_clasp")

    # ------------------------------------------------------------ 4. potted plant (left front corner)
    px, py = -2.2, 0.85
    with ctx.group() as pot:
        ctx.lathe((px, py, DECK), [(0, 0), (0.1, 0), (0.15, 0.18), (0.16, 0.22), (0.13, 0.22), (0.13, 0.19), (0, 0.19)], mat="red", smooth=0, name="pot")
        ctx.cyl((px, py, DECK + 0.2), 0.14, 0.03, mat="dark", verts=16, name="soil")
        ctx.cyl((px, py, DECK + 0.1), 0.16, 0.025, mat="accent", verts=16, name="pot_stripe")
    for k in range(7):
        a = k * 2 * math.pi / 7
        ctx.leaf((px, py, DECK + 0.22), (px + 0.28 * math.cos(a), py + 0.28 * math.sin(a), DECK + 0.5 + 0.1 * (k % 2)), 0.1,
                 mat="grass", shape="ovate", name="plant_leaf")
    for k in range(3):
        a = k * 2.1 + 0.4
        ctx.leaf((px, py, DECK + 0.25), (px + 0.08 * math.cos(a), py + 0.08 * math.sin(a), DECK + 0.75 + 0.05 * k), 0.07,
                 mat="grass", shape="lanceolate", name="plant_leaf")
    ctx.sphere((px + 0.05, py, DECK + 0.8), 0.045, mat="red", verts=10, name="plant_flower")
    ctx.sphere((px - 0.1, py + 0.05, DECK + 0.72), 0.04, mat="accent", verts=10, name="plant_flower")

    # ------------------------------------------------------------ 5. bus-stop sign on a post (front right)
    sx_, sy_ = 0.36, -0.02
    ctx.cyl((sx_, sy_, base + 0.02), 0.09, 0.04, mat="concrete", verts=16, name="sign_base")
    ctx.cyl((sx_, sy_, base + 1.2), 0.028, 2.35, mat="pole", verts=10, name="sign_post")
    ctx.cyl((sx_, sy_, base + 2.4), 0.04, 0.05, mat="dark", verts=10, name="sign_cap")
    sc = (sx_, sy_ - 0.05, base + 2.1)
    ctx.cyl(sc, 0.2, 0.025, mat="dark", dir=(0, -1, 0), verts=32, name="sign_rim")
    ctx.cyl((sc[0], sc[1] - 0.012, sc[2]), 0.17, 0.02, mat="secondary", dir=(0, -1, 0), verts=32, name="sign_disc")
    ctx.cyl((sc[0], sc[1] - 0.026, sc[2]), 0.135, 0.01, mat="primary", dir=(0, -1, 0), verts=32, name="sign_inner")
    # bus pictogram
    yb = sc[1] - 0.036
    ctx.box((sc[0], yb, sc[2] + 0.005), (0.15, 0.012, 0.1), mat="secondary", bevel=0.012, name="sign_bus")
    ctx.box((sc[0], yb - 0.007, sc[2] + 0.02), (0.12, 0.008, 0.04), mat="primary", bevel=0.004, name="sign_busglass")
    for sxx in (-0.04, 0.04):
        ctx.cyl((sc[0] + sxx, yb - 0.004, sc[2] - 0.05), 0.018, 0.012, mat="dark", dir=(0, -1, 0), verts=10, name="sign_wheel")
    ctx.box((sc[0], yb - 0.007, sc[2] - 0.025), (0.14, 0.008, 0.012), mat="red", bevel=0.002, name="sign_bus_stripe")
    # timetable plate
    tf = ctx.frame((sx_, sy_ - 0.05, base + 1.55), dir=(0, -1, 0), w=0.34, h=0.3)
    ctx.kit.panel(tf, mat="dark", thick=0.02, name="plate_back")
    ctx.kit.panel(tf.sub(-0.46, -0.46, 0.46, 0.46).offset(0.02), mat="primary", thick=0.012, name="plate_face")
    ctx.box((sx_, sy_ - 0.092, base + 1.66), (0.28, 0.01, 0.05), mat="red", bevel=0.003, name="plate_head")
    for r in range(3):
        ctx.box((sx_ - 0.05, sy_ - 0.092, base + 1.58 - r * 0.045), (0.14, 0.01, 0.022), mat="dark", bevel=0.002, name="plate_row")
        ctx.box((sx_ + 0.09, sy_ - 0.092, base + 1.58 - r * 0.045), (0.07, 0.01, 0.022), mat="secondary", bevel=0.002, name="plate_row")
    for z in (base + 1.72, base + 1.38):
        ctx.box((sx_, sy_ - 0.02, z), (0.07, 0.04, 0.025), mat="metal", bevel=0.004, name="plate_clamp")
    ctx.box((sx_, sy_ - 0.05, base + 1.3), (0.06, 0.012, 0.012), mat="red", bevel=0.002, name="plate_tab")

    # ------------------------------------------------------------ 6. tertiary: trim, front accessories
    # front edge fascia stripe + lamp under roof front
    for i in range(6):
        x = X0 + 0.1 + (W - 0.2) * i / 5
        ctx.box((x, YF - 0.06, ZF - 0.12), (0.12, 0.02, 0.08), mat="red" if i % 2 else "primary", bevel=0.004, name="valance")
    # cel highlight bars on posts
    for x in (X0, X1):
        for y in (YF,):
            ctx.box((x - 0.03, y - 0.055, DECK + 1.1), (0.018, 0.008, 1.9), mat="line", bevel=0, name="post_shine")
    ctx.box((XC, YF - 0.056, ZF), (W, 0.008, 0.02), mat="line", bevel=0, name="beam_shine")
    # seat shine, roof shine
    ctx.box((-1.0, 1.2, bz + 0.0235), (1.4, 0.012, 0.004), mat="line", bevel=0, name="seat_shine")
    # bench plaque + wall stripe
    for k in range(3):
        ctx.box((-1.0 + 0.08 * (k - 1), 1.515 - 0.021, bz + 0.37), (0.04, 0.006, 0.07), mat="red" if k % 2 == 0 else "accent", bevel=0.002, name="back_plaque")
    # flyer on side wall
    sf = ctx.frame((X0 + 0.04, 1.1, DECK + 0.75), dir=(1, 0, 0), w=0.3, h=0.4)
    ctx.kit.panel(sf, mat="primary", thick=0.01, name="side_flyer")
    ctx.kit.panel(sf.sub(-0.35, 0.0, 0.35, 0.4).offset(0.01), mat="secondary", thick=0.008, name="side_flyer_band")
    ctx.kit.emblem(sf.sub(-0.3, -0.45, 0.3, -0.05).offset(0.01), mat="red")
    # small trash bin by the right post
    bx, by = 0.0, 1.35
    ctx.cyl((bx, by, DECK + 0.2), 0.11, 0.4, mat="secondary", r2=0.095, verts=14, name="bin")
    ctx.cyl((bx, by, DECK + 0.41), 0.115, 0.03, mat="dark", verts=14, name="bin_rim")
    ctx.box((bx, by - 0.1, DECK + 0.25), (0.1, 0.01, 0.1), mat="primary", bevel=0.003, name="bin_label")
    ctx.kit.emblem(ctx.frame((bx, by - 0.106, DECK + 0.25), dir=(0, -1, 0), w=0.07, h=0.07), mat="red")
    # bike bell hung from beam? lantern: kit lights on front beam
    for x in (X0 + 0.5, X1 - 0.5):
        ctx.kit.light((x, YF - 0.06, ZF - 0.22), normal=(0, -1, 0), r=0.025)
    # grass tufts at deck edge
    for x in (-2.55, -1.6, -0.5, 0.2):
        ctx.leaf((x, 0.5, base), (x + 0.04, 0.46, base + 0.1), 0.04, mat="grass", shape="lanceolate", name="tuft")

    # ------------------------------------------------------------ 7. extras: bunting, map, cat, vines, lightbox
    fz = ZF - 0.2
    for i in range(12):
        x = X0 + 0.12 + (W - 0.24) * i / 11
        z = fz - 0.05 * math.sin(math.pi * i / 11) * 0 - 0.0
        ctx.prism((x, YF - 0.09, z), [(-0.055, 0.0), (0.055, 0.0), (0.0, -0.11)], 0.008, mat=("red", "primary", "secondary", "accent")[i % 4],
                  rot=(90, 0, 0), bevel=0.0015, name="bunting_flag")
    ctx.box((XC, YF - 0.09, fz + 0.002), (W, 0.01, 0.012), mat="dark", bevel=0, name="bunting_string")
    # route map on the wall (left of the clock)
    mx, mz = -1.78, DECK + 1.0
    wall_panel(ctx, mx, mz, 0.52, 0.4, "dark", 0.01)
    wall_panel(ctx, mx, mz, 0.48, 0.36, "primary", 0.02)
    wall_panel(ctx, mx, mz - 0.05, 0.4, 0.1, "grass", 0.03)
    ctx.box((mx - 0.06, WF - 0.04, mz + 0.05), (0.3, 0.01, 0.028), mat="secondary", bevel=0.002, rot=(0, 0, 0), name="route_blue")
    ctx.box((mx + 0.06, WF - 0.042, mz + 0.0), (0.03, 0.01, 0.2), mat="red", bevel=0.002, name="route_red")
    ctx.box((mx - 0.08, WF - 0.044, mz + 0.0), (0.2, 0.01, 0.02), mat="accent", bevel=0.002, rot=(0, 20, 0), name="route_accent")
    for dx, dz in ((-0.14, 0.08), (0.06, 0.0), (0.14, -0.06)):
        ctx.sphere((mx + dx, WF - 0.05, mz + dz), 0.02, mat="red", verts=10, name="route_stop")
    # cat on the bench (cel silhouette)
    cx_, cy_, cz_ = -0.8, 1.3, bz + 0.0235
    ctx.box((cx_, cy_, cz_ + 0.05), (0.2, 0.1, 0.1), mat="dark", bevel=0.03, name="cat_body")
    ctx.sphere((cx_ + 0.12, cy_ - 0.02, cz_ + 0.1), 0.05, mat="dark", verts=12, name="cat_head")
    for s in (-1, 1):
        ctx.prism((cx_ + 0.12, cy_ - 0.02 + s * 0.028, cz_ + 0.15), [(-0.012, 0), (0.012, 0), (0, 0.03)], 0.008, mat="dark", rot=(90, 0, 0), bevel=0, name="cat_ear")
        ctx.sphere((cx_ + 0.165, cy_ - 0.02 + s * 0.018, cz_ + 0.11), 0.008, mat="glow", verts=6, name="cat_eye")
    ctx.between((cx_ - 0.09, cy_, cz_ + 0.06), (cx_ - 0.2, cy_ + 0.03, cz_ + 0.14), 0.014, mat="dark", name="cat_tail")
    ctx.sphere((cx_ + 0.03, cy_ - 0.05, cz_ + 0.01), 0.02, mat="primary", verts=8, name="cat_paw")
    # vines climbing the left corner
    for k in range(9):
        z = DECK + 0.3 + k * 0.2
        side = -1 if k % 2 else 1
        ctx.leaf((X0 - 0.06, YB + 0.02 - 0.0, z), (X0 - 0.06 + side * 0.1, YB - 0.05, z + 0.12), 0.06, mat="grass", shape="heart", name="vine_leaf")
    ctx.between((X0 - 0.06, YB + 0.02, DECK), (X0 - 0.06, YB + 0.02, DECK + 2.1), 0.012, mat="grass", name="vine_stem")
    # shine bars on the wall boards (cel highlight)
    for i in range(0, nb, 2):
        ctx.box((X0 - 0.05 + bw * (i + 0.5) - 0.03, WF - 0.002, DECK + 0.95), (0.014, 0.004, 0.6), mat="line", bevel=0, name="board_shine")
    # light box on the left wall
    lf = ctx.frame((X0 + 0.04, 0.95, DECK + 1.6), dir=(1, 0, 0), w=0.42, h=0.55)
    ctx.kit.panel(lf, mat="dark", thick=0.03, name="lightbox")
    ctx.kit.panel(lf.sub(-0.44, -0.44, 0.44, 0.44).offset(0.03), mat="screen", thick=0.01, name="lightbox_screen")
    ctx.kit.emblem(lf.sub(-0.3, -0.1, 0.3, 0.4).offset(0.04), mat="secondary")
    ctx.box((X0 + 0.085, 0.95, DECK + 1.4), (0.01, 0.3, 0.03), mat="red", bevel=0.002, name="lightbox_text")
    # roof brackets + flowers + pebbles at the foot
    for x in (X0 + 0.3, XC, X1 - 0.3):
        ctx.box((x, 1.62, ZB - 0.15), (0.05, 0.1, 0.2), mat="red", bevel=0.005, rot=(0, 0, 0), name="bracket")
    for i, x in enumerate((-2.4, -2.0, -0.6, -0.15, 0.3)):
        ctx.cyl((x, 0.36, base + 0.04), 0.006, 0.08, mat="grass", verts=5, bevel=0, name="stem")
        ctx.kit.emblem(ctx.frame((x, 0.36, base + 0.085), dir=(0, 0, 1), w=0.07, h=0.07), mat=("red", "accent", "primary")[i % 3])
    ctx.sphere((-2.0, 0.28, base + 0.03), 0.04, mat="pole", verts=10, name="pebble")
    ctx.sphere((-0.3, 0.3, base + 0.025), 0.03, mat="concrete", verts=10, name="pebble")
    # ------------------------------------------------------------ 8. last touches
    for k in range(3):                                   # red bands on the sign post
        ctx.cyl((sx_, sy_, base + 0.6 + k * 0.12), 0.032, 0.035, mat="red" if k != 1 else "primary", verts=10, name="post_stripe")
    mf2 = ctx.frame((-0.9, 0.7, DECK), dir=(0, 0, 1), w=0.8, h=0.4)          # door mat
    ctx.kit.panel(mf2, mat="dark", thick=0.012, name="mat")
    ctx.kit.panel(mf2.sub(-0.42, -0.4, 0.42, 0.4).offset(0.012), mat="secondary", thick=0.006, name="mat_stripe")
    ctx.kit.panel(mf2.sub(-0.3, -0.2, 0.3, 0.2).offset(0.018), mat="primary", thick=0.004, name="mat_stripe")
    ux, uy = 0.05, 1.5                                   # umbrella leaning on the right post
    ctx.between((ux, uy, DECK + 0.02), (ux - 0.03, uy + 0.05, DECK + 0.9), 0.01, mat="dark", name="umbrella_stick")
    ctx.cyl((ux - 0.035, uy + 0.055, DECK + 0.72), 0.06, 0.4, mat="accent", r2=0.012, dir=(-0.1, 0.1, 1), verts=10, name="umbrella")
    ctx.sphere((ux, uy, DECK + 0.025), 0.018, mat="dark", verts=8, name="umbrella_tip")
    for (bx_, bz_, m) in ((-1.7, DECK + 1.15, "accent"), (-0.3, DECK + 1.7, "primary")):   # butterflies
        for s in (-1, 1):
            ctx.prism((bx_ + s * 0.02, WF - 0.03, bz_), [(0, 0), (s * 0.05, 0.03), (s * 0.04, -0.03)], 0.006, mat=m, rot=(90, 0, 0), bevel=0, name="butterfly")
    for s in (-1, 1):
        ctx.box((-1.0 + s * 0.45, 1.3, bz + 0.0235), (0.012, 0.3, 0.004), mat="line", bevel=0, name="seat_shine")
    ctx.box((-1.0, 1.4, bz - 0.0), (1.5, 0.02, 0.04), mat="dark", bevel=0.003, name="seat_rail")
    for x in (X0 + 0.45, XC, X1 - 0.45):
        ctx.box((x, 1.64, DECK + 0.06), (0.1, 0.02, 0.1), mat="accent", bevel=0.004, name="wall_plate")
