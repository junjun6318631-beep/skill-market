"""Zone: vending - two drink vending machines, recycling bin pair, bicycle with basket (cel_anime)."""
import math
from hmlib import detail as D

ZB = 0.15          # sidewalk top
W, DEP = 0.60, 0.62
YF = 0.78          # machine front plane


def machine(ctx, cx, body, trim, accent, can_mats):
    yf, ym = YF, YF + DEP / 2
    # primary forms
    ctx.box((cx, ym, ZB + 0.05), (W + 0.02, DEP + 0.02, 0.10), mat="dark", name="plinth")
    ctx.box((cx, ym, 1.075), (W, DEP, 1.65), mat=body, name="vm_body")
    ctx.box((cx, ym, 1.93), (W + 0.04, DEP + 0.04, 0.07), mat=trim, name="vm_cap")
    # header sign
    ctx.box((cx, yf - 0.008, 1.77), (W - 0.06, 0.016, 0.20), mat=accent, name="header")
    ctx.box((cx, yf - 0.019, 1.77), (W - 0.10, 0.006, 0.16), mat="primary", name="header_inlay")
    for i, ww in enumerate((0.30, 0.22, 0.12)):
        ctx.box((cx - 0.04 - (0.30 - ww) / 2 + 0.0, yf - 0.026, 1.815 - i * 0.04), (ww, 0.006, 0.018),
                mat=accent if i != 1 else trim, name="header_text")
    ctx.kit.emblem(ctx.frame((cx + 0.2, yf - 0.026, 1.77), dir=(0, -1, 0), w=0.1, h=0.1))
    ctx.box((cx, yf - 0.012, 1.66), (W - 0.06, 0.01, 0.02), mat="glow", name="header_light")
    # display window
    wx, wz0, wz1, ww = cx - 0.09, 0.93, 1.61, 0.36
    wzc = (wz0 + wz1) / 2
    ctx.box((wx, yf - 0.002, wzc), (ww + 0.04, 0.006, wz1 - wz0 + 0.04), mat="dark", name="win_back")
    ctx.box((wx, yf - 0.065, wz1 + 0.012), (ww + 0.05, 0.075, 0.025), mat=trim, name="win_frame")
    ctx.box((wx, yf - 0.065, wz0 - 0.012), (ww + 0.05, 0.075, 0.025), mat=trim, name="win_frame")
    for s in (-1, 1):
        ctx.box((wx + s * (ww / 2 + 0.012), yf - 0.065, wzc), (0.025, 0.075, wz1 - wz0), mat=trim, name="win_frame")
    ctx.box((wx, yf - 0.014, wzc), (ww, 0.01, wz1 - wz0), mat="screen", name="win_light")
    shelf = [0.96 + 0.165 * k for k in range(4)]
    for k, z in enumerate(shelf):
        ctx.box((wx, yf - 0.03, z), (ww, 0.055, 0.012), mat=trim if k % 2 else "secondary", name="shelf")
        ctx.box((wx, yf - 0.0585, z - 0.0145), (ww, 0.004, 0.016), mat="primary", name="price_strip")
        for j in range(5):
            x = wx - 0.14 + 0.07 * j
            m = can_mats[(j + k) % len(can_mats)]
            if k < 3:
                ctx.cyl((x, yf - 0.03, z + 0.006 + 0.045), 0.026, 0.09, mat=m, verts=10, name="can")
                ctx.cyl((x, yf - 0.03, z + 0.006 + 0.0915), 0.022, 0.006, mat="metal", verts=10, name="can_top")
                ctx.cyl((x, yf - 0.03, z + 0.006 + 0.045), 0.0275, 0.03, mat="primary", verts=10, name="can_label")
            else:
                ctx.lathe((x, yf - 0.03, z + 0.006),
                          [(0, 0), (0.026, 0), (0.028, 0.06), (0.018, 0.09), (0.009, 0.1), (0.009, 0.115), (0, 0.115)],
                          mat=m, smooth=2, name="bottle")
                ctx.cyl((x, yf - 0.03, z + 0.006 + 0.12), 0.011, 0.014, mat="red" if j % 2 else "primary", verts=8, name="bottle_cap")
                ctx.cyl((x, yf - 0.03, z + 0.006 + 0.04), 0.0285, 0.03, mat="primary", verts=10, name="bottle_label")
    # control column
    px = cx + 0.195
    ctx.box((px, yf - 0.006, 1.27), (0.15, 0.012, 0.68), mat="dark", name="ctrl_plate")
    ctx.box((px, yf - 0.016, 1.27), (0.135, 0.01, 0.66), mat=trim, name="ctrl_inlay")
    ctx.box((px, yf - 0.026, 1.53), (0.10, 0.012, 0.05), mat="screen", name="price_screen")
    ctx.box((px, yf - 0.034, 1.53), (0.07, 0.004, 0.018), mat="red", name="price_digits")
    for r in range(4):
        for c in range(2):
            bx, bz = px - 0.032 + 0.064 * c, 1.43 - 0.066 * r
            ctx.cyl((bx, yf - 0.026, bz), 0.017, 0.012, mat="red" if (r + c) % 2 else "secondary", verts=10,
                    dir=(0, -1, 0), name="button")
            ctx.box((bx, yf - 0.024, bz - 0.027), (0.036, 0.008, 0.011), mat="primary", name="btn_label")
    ctx.box((px, yf - 0.026, 1.12), (0.08, 0.012, 0.075), mat="dark", name="coin_plate")
    ctx.box((px, yf - 0.034, 1.13), (0.012, 0.006, 0.04), mat="glow", name="coin_slot")
    ctx.box((px, yf - 0.034, 1.095), (0.05, 0.006, 0.012), mat="accent", name="coin_label")
    ctx.cyl((px, yf - 0.026, 1.02), 0.016, 0.012, mat="red", verts=10, dir=(0, -1, 0), name="return_btn")
    ctx.box((px, yf - 0.026, 0.975), (0.06, 0.01, 0.03), mat="dark", name="card_reader")
    # pickup bay
    bxc = cx - 0.03
    ctx.box((bxc, yf - 0.012, 0.50), (0.46, 0.03, 0.30), mat="dark", name="bay_frame")
    ctx.box((bxc, yf - 0.032, 0.50), (0.40, 0.012, 0.24), mat="glass", name="bay_flap")
    ctx.box((bxc, yf - 0.042, 0.56), (0.30, 0.008, 0.02), mat="primary", name="bay_handle")
    ctx.box((bxc, yf - 0.042, 0.38), (0.16, 0.008, 0.02), mat=accent, name="bay_label")
    # front seams, lower band, side stripes
    ctx.box((cx, yf - 0.004, 0.76), (W - 0.04, 0.006, 0.02), mat=accent, name="band")
    ctx.box((cx, yf - 0.004, 0.84), (W - 0.04, 0.006, 0.012), mat=trim, name="band")
    ctx.box((cx + 0.102, yf - 0.003, 0.38), (0.006, 0.006, 0.0), mat="line", name="seam") if False else None
    for s in (-1, 1):
        ctx.box((cx + s * (W / 2 + 0.004), ym - 0.02, 1.15), (0.01, DEP - 0.14, 0.9), mat=trim, name="side_panel")
        ctx.box((cx + s * (W / 2 + 0.01), ym - 0.02, 1.15), (0.006, DEP - 0.20, 0.82), mat=body, name="side_inlay")
        ctx.cyl((cx + s * (W / 2 + 0.014), ym - 0.02, 1.38), 0.075, 0.006, mat=accent, verts=14, dir=(s, 0, 0), name="side_dot")
        ctx.cyl((cx + s * (W / 2 + 0.019), ym - 0.02, 1.38), 0.04, 0.006, mat="primary", verts=14, dir=(s, 0, 0), name="side_dot2")
        for i in range(3):
            ctx.box((cx + s * (W / 2 + 0.014), ym - 0.02, 0.92 + 0.07 * i), (0.006, DEP - 0.26, 0.022), mat=accent if i == 1 else trim, name="side_bar")
        ctx.box((cx + s * (W / 2 + 0.01), ym - 0.02, 0.42), (0.006, DEP - 0.2, 0.2), mat=trim, name="side_lower")
    for i in range(4):
        ctx.box((cx - 0.15 + 0.1 * i, yf - 0.002, 0.30), (0.07, 0.006, 0.02), mat="dark", name="vent_slot")
    ctx.box((cx, yf - 0.006, 0.28), (W - 0.04, 0.004, 0.012), mat="line", name="seam")


def bin_(ctx, x, y, mat, lid):
    h = 0.80
    w, d = 0.24, 0.30
    ctx.box((x, y, ZB + h / 2), (w, d, h), mat=mat, taper=(1.0, 1.0), name="bin_body")
    ctx.box((x, y, ZB + h + 0.02), (w + 0.03, d + 0.03, 0.045), mat=lid, name="bin_lid")
    ctx.box((x, y - d / 2 - 0.002, ZB + h - 0.08), (0.14, 0.012, 0.07), mat="dark", name="bin_slot")
    ctx.box((x, y - d / 2 - 0.004, ZB + 0.43), (0.18, 0.006, 0.20), mat="primary", name="bin_label")
    for i in range(3):
        a = math.radians(90 + 120 * i)
        ctx.cyl((x + 0.04 * math.cos(a), y - d / 2 - 0.008, ZB + 0.43 + 0.04 * math.sin(a)), 0.016, 0.006,
                mat="grass" if mat == "tin" else "tin", verts=8, dir=(0, -1, 0), name="recycle_mark")
    ctx.box((x, y - d / 2 - 0.004, ZB + 0.12), (0.2, 0.006, 0.04), mat=lid, name="bin_band")
    ctx.box((x, y, ZB + 0.01), (w + 0.02, d + 0.02, 0.02), mat="dark", name="bin_foot")


def bike(ctx, bx):
    R = 0.29
    zc = ZB + R
    yF, yR = 0.52, 1.30
    for y in (yF, yR):
        D.wheel(ctx, (bx, y, zc), (1, 0, 0), R, 0.03, spokes=4)
        ctx.torus((bx, y, zc), R - 0.03, 0.006, mat="line", verts=18, dir=(1, 0, 0), name="rim_line")
    Rh = (bx, yR, zc)
    Fh = (bx, yF, zc)
    BB = (bx, 1.0, ZB + 0.25)
    S = (bx, 1.10, ZB + 0.72)
    Hb = (bx, 0.62, ZB + 0.55)
    H = (bx, 0.58, ZB + 0.72 + 0.04)
    for a, b, r, m in ((Rh, BB, 0.011, "secondary"), (BB, S, 0.012, "secondary"), (S, Rh, 0.009, "secondary"),
                       (BB, Hb, 0.013, "secondary"), (S, H, 0.012, "secondary"), (Hb, H, 0.014, "secondary"),
                       (Hb, Fh, 0.011, "secondary")):
        ctx.between(a, b, r, mat=m)
    ctx.between(S, (bx, 1.115, ZB + 0.84), 0.01, mat="metal")
    ctx.box((bx, 1.12, ZB + 0.865), (0.07, 0.19, 0.04), mat="dark", name="saddle")
    ctx.between(H, (bx, 0.57, ZB + 0.90), 0.01, mat="metal")
    ctx.between((bx - 0.17, 0.57, ZB + 0.90), (bx + 0.17, 0.57, ZB + 0.90), 0.009, mat="metal", name="handlebar")
    for s in (-1, 1):
        ctx.cyl((bx + s * 0.19, 0.57, ZB + 0.90), 0.014, 0.05, mat="dark", dir=(1, 0, 0), name="grip")
    ctx.cyl((bx + 0.04, BB[1], BB[2]), 0.06, 0.008, mat="metal", verts=14, dir=(1, 0, 0), name="chainring")
    ctx.between((bx + 0.05, BB[1], BB[2]), (bx + 0.05, BB[1] + 0.07, BB[2] - 0.09), 0.007, mat="dark", name="crank")
    ctx.box((bx + 0.075, BB[1] + 0.07, BB[2] - 0.09), (0.05, 0.08, 0.012), mat="dark", name="pedal")
    # mudguards
    ctx.torus((bx, yR, zc), R + 0.025, 0.007, mat="accent", verts=18, dir=(1, 0, 0), name="fender")
    # basket on the handlebar
    bz = ZB + 0.80
    by = 0.46
    ctx.box((bx, by, bz), (0.26, 0.20, 0.012), mat="tin", name="basket_base")
    for sy in (-1, 1):
        ctx.box((bx, by + sy * 0.10, bz + 0.06), (0.26, 0.01, 0.12), mat="tin", name="basket_wall")
    for sx in (-1, 1):
        ctx.box((bx + sx * 0.13, by, bz + 0.06), (0.01, 0.20, 0.12), mat="tin", name="basket_wall")
    ctx.box((bx, by - 0.102, bz + 0.12), (0.27, 0.014, 0.012), mat="line", name="basket_rim")
    ctx.box((bx, by + 0.102, bz + 0.12), (0.27, 0.014, 0.012), mat="line", name="basket_rim")
    ctx.between((bx, 0.57, ZB + 0.90), (bx, by + 0.08, bz), 0.006, mat="metal", name="basket_stay")
    ctx.box((bx, yR, ZB + 0.60), (0.12, 0.2, 0.01), mat="metal", name="rack")
    ctx.between((bx, 1.2, ZB + 0.61), (bx, 1.28, zc), 0.006, mat="metal", name="rack_stay")
    ctx.between(BB, (bx - 0.12, BB[1] + 0.03, ZB + 0.0), 0.006, mat="metal", name="kickstand")
    ctx.sphere((bx, 0.575, ZB + 0.78), 0.02, mat="glow", name="headlamp")


def build(ctx):
    machine(ctx, 1.42, "vend", "secondary", "red", ["red", "secondary", "accent", "tin", "primary"])
    machine(ctx, 2.04, "vend2", "primary", "accent", ["primary", "red", "secondary", "tin", "accent"])
    bin_(ctx, 2.52, 1.0, "secondary", "dark")
    bin_(ctx, 2.78, 1.0, "red", "dark")
    bike(ctx, 0.98)
