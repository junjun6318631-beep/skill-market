"""Zone: cabin - armoured crew cabin, hood, slanted windscreen, doors, lights, roof gear (hard_surface_real)."""
import math
from mathutils import Vector
from hmlib import detail as D

BASE = 1.505   # on top of deck panel relief
WX = 1.03      # cabin half width at base


def side_frame(s, y, z, w, h, off=0.0):
    return (s * (WX + off), y, z)


def build(ctx):
    k = ctx.kit
    SIDES = ctx.sides()

    # ------------------------------------------------------------ 1. primary forms
    # side profile (y,z) of the whole cabin as a prism across x: hood, slanted screen, roof, vertical tail
    prof = [(-2.3, BASE), (0.92, BASE), (0.92, 2.5), (-1.0, 2.5), (-1.0, 2.38), (-1.62, 1.82),
            (-2.3, 1.7)]
    sf = ctx.frame((0, 0, 0), dir=(1, 0, 0), w=1, h=1)
    ctx.prism((0, 0, 0), [(y, z) for y, z in prof], 2 * WX - 0.12, mat="dark", orient=sf, name="cabin_core")
    # big armour masses (L tier)
    ctx.box((0, -1.95, 1.64), (2 * WX, 0.7, 0.26), mat="primary", name="hood_mass", taper=None)
    ctx.box((0, -0.05, 1.74), (2 * WX, 1.9, 0.45), mat="primary", name="belt_mass")
    ctx.box((0, -0.05, 2.455), (2 * WX - 0.12, 2.0, 0.1), mat="primary", name="roof_slab")
    wsn = Vector((0, -0.56, 0.78)).normalized()
    ws = ctx.frame((0, -1.31, 2.1), dir=tuple(wsn), w=2 * WX - 0.1, h=0.78)
    ctx.box(ws.at(0, 0, 0.03), (2 * WX - 0.1, 0.78, 0.07), mat="primary", orient=ws, name="windscreen_armour",
            taper=(0.97, 0.95))
    ctx.box((0, 0.88, 2.0), (2 * WX, 0.08, 0.95), mat="secondary", name="rear_wall")
    for s in SIDES:
        ctx.box((s * (WX - 0.04), -0.05, 2.18), (0.1, 1.9, 0.4), mat="secondary", name="side_upper_wall")

    # ------------------------------------------------------------ 2. secondary forms
    # windscreen: glass in thick frame
    wf = ws.offset(0.075)
    ctx.box(wf.at(0, 0, 0.012), (1.85, 0.5, 0.02), mat="glass", orient=wf, name="windscreen_glass")
    D.trim(ctx, wf.sub(-0.46, -0.32, 0.46, 0.32), width=0.04, height=0.03, mat="dark")
    ctx.box(wf.at(0, 0, 0.02), (0.05, 0.54, 0.03), mat="dark", orient=wf, name="screen_post")
    # slanted side pillars and roof rails
    for s in SIDES:
        a = Vector((s * 1.0, -1.62, 1.84)); b = Vector((s * 1.0, -1.0, 2.4))
        ctx.between(a, b, 0.035, mat="dark")
    # wipers
    for xx in (-0.45, 0.2):
        base = ws.at(xx / (2 * WX), -0.4, 0.09)
        tip = ws.at(xx / (2 * WX) + 0.3, -0.38, 0.09)
        ctx.cyl(base, 0.02, 0.05, mat="metal", dir=tuple(wsn))
        ctx.between(base, tip, 0.006, mat="dark")
    # side windows (thick frames) and doors
    for s in SIDES:
        x = s * (WX + 0.001)
        door = ctx.frame((x, -0.1, 1.98), dir=(s, 0, 0), w=1.2, h=0.78)
        k.dress(door, mat="primary", split=(1, 1), inset="none", fasteners=False)
        win = ctx.frame((x + s * 0.052, -0.2, 2.2), dir=(s, 0, 0), w=0.95, h=0.3)
        ctx.box(win.at(0, 0, 0.0), (0.95, 0.3, 0.02), mat="glass", orient=win, name="side_glass")
        D.trim(ctx, win, width=0.045, height=0.03, mat="dark")
        ctx.box(win.at(0.1, 0, 0.012), (0.05, 0.3, 0.03), mat="dark", orient=win, name="window_post")
        # handles + hinges
        ctx.box((x + s * 0.06, 0.38, 1.95), (0.03, 0.14, 0.03), mat="metal", name="door_handle")
        ctx.between((x + s * 0.06, 0.3, 1.95), (x + s * 0.06, 0.3, 1.95 + 0.001), 0.001, mat="metal") if False else None
        for z in (1.78, 2.2):
            k.joint((x + s * 0.02, -0.72, z), axis=(0, 0, 1), r=0.022, length=0.12)
        ctx.box((x + s * 0.04, -0.1, 2.02), (0.02, 1.2, 0.02), mat="dark", name="door_seam_h")
        # sill step + armour skirt strip
        ctx.box((s * (WX + 0.03), -0.1, 1.54), (0.07, 1.4, 0.04), mat="secondary", name="door_step")
        # mirror
        ctx.box((s * 1.07, -1.18, 2.13), (0.2, 0.025, 0.04), mat="dark", name="mirror_arm")
        ctx.box((s * 1.07, -1.2, 2.15), (0.06, 0.04, 0.16), mat="secondary", name="mirror_head")
        ctx.box((s * 1.1, -1.222, 2.15), (0.055, 0.005, 0.14), mat="glass", name="mirror_glass")
        # grab handle
        ctx.between((s * 1.065, -1.0, 2.0), (s * 1.065, -0.85, 2.0), 0.014, mat="metal")
        ctx.between((s * 1.065, -1.0, 1.8), (s * 1.065, -1.0, 2.0), 0.012, mat="metal")
        ctx.between((s * 1.065, -0.85, 1.8), (s * 1.065, -0.85, 2.0), 0.012, mat="metal") if False else None

    # hood armour panels and intake vents
    hf = ctx.frame((0, -1.95, 1.775), dir=(0, 0, 1), w=1.9, h=0.62)
    k.dress(hf, mat="secondary", split=(3, 1), inset="none", fasteners=True)
    for s in SIDES:
        k.vent(ctx.frame((s * 0.6, -1.95, 1.79), dir=(0, 0, 1), w=0.32, h=0.2))
        # headlight clusters at the hood front corners
        fx = s * 0.78
        ctx.box((fx, -2.31, 1.64), (0.34, 0.06, 0.2), mat="dark", name="headlight_housing")
        k.light((fx - s * 0.07, -2.345, 1.64), normal=(0, -1, 0), r=0.06)
        k.light((fx + s * 0.1, -2.345, 1.64), normal=(0, -1, 0), r=0.035)
        ctx.box((fx, -2.34, 1.745), (0.3, 0.02, 0.03), mat="accent", name="drl_strip")
        ctx.box((fx, -2.33, 1.545), (0.3, 0.05, 0.03), mat="dark", name="light_guard")
    # hood front armour lip
    ctx.box((0, -2.31, 1.62), (0.9, 0.05, 0.24), mat="secondary", name="grille_plate")
    k.vent(ctx.frame((0, -2.345, 1.62), dir=(0, -1, 0), w=0.7, h=0.18))

    # roof: light bar, hatch, racks, antennas
    ctx.box((0, -0.92, 2.52), (1.5, 0.12, 0.07), mat="dark", name="lightbar_body")
    for i in range(6):
        k.light((-0.62 + i * 0.248, -0.985, 2.52), normal=(0, -1, 0), r=0.036)
    for s in SIDES:
        ctx.box((s * 0.78, -0.92, 2.49), (0.08, 0.14, 0.12), mat="secondary", name="lightbar_mount")
    rf = ctx.frame((-0.25, -0.2, 2.5), dir=(0, 0, 1), w=0.62, h=0.62)
    ctx.box((-0.25, -0.2, 2.5), (0.7, 0.7, 0.02), mat="dark", name="hatch_ring")
    ctx.box((-0.25, -0.2, 2.53), (0.58, 0.58, 0.04), mat="secondary", name="hatch_lid")
    D.bolt_ring(ctx, (-0.25, -0.2, 2.552), (0, 0, 1), 0.26, 4)
    ctx.cyl((-0.25, -0.2, 2.56), 0.05, 0.03, mat="metal", name="hatch_wheel_hub")
    ctx.torus((-0.25, -0.2, 2.565), 0.08, 0.01, mat="metal")
    for a in range(0, 360, 90):
        r = math.radians(a)
        ctx.between((-0.25, -0.2, 2.565), (-0.25 + 0.08 * math.cos(r), -0.2 + 0.08 * math.sin(r), 2.565), 0.008, mat="metal")
    k.joint((-0.25, 0.1, 2.545), axis=(1, 0, 0), r=0.025, length=0.15)
    # sensor / antenna cluster
    for ax, ay, h in ((0.65, 0.5, 0.0), (0.8, 0.35, 0.0)):
        ctx.cyl((ax, ay, 2.53), 0.05, 0.06, mat="secondary", name="antenna_base")
        ctx.cyl((ax, ay, 2.545), 0.014, 0.01, mat="metal", name="antenna_mast")
    ctx.box((-0.7, 0.45, 2.53), (0.3, 0.3, 0.06), mat="secondary", name="sensor_plinth")
    ctx.sphere((-0.7, 0.45, 2.53), 0.05, mat="dark", hemi=True, name="sensor_dome")
    ctx.cyl((-0.7, 0.4, 2.55), 0.02, 0.1, mat="glass", dir=(0, -1, 0), name="sensor_lens")
    # roof rails + stowage rack
    for s in SIDES:
        ctx.box((s * 0.86, 0.35, 2.515), (0.04, 0.9, 0.035), mat="metal", name="roof_rail")
    for y in (0.05, 0.4, 0.75):
        ctx.box((0, y, 2.51), (1.7, 0.03, 0.025), mat="dark", name="rack_bar")

    # rear wall details: panel + lights + vents
    rw = ctx.frame((0, 0.935, 2.0), dir=(0, 1, 0), w=2.0, h=0.9)
    k.dress(rw, mat="primary", split=(2, 1), inset="greeble", fasteners=False)
    for s in SIDES:
        k.dress(ctx.frame((s * 0.55, 0.945, 1.78), dir=(0, 1, 0), w=0.55, h=0.3), mat="secondary", split=(1, 1), inset="none", fasteners=False)
        k.light((s * 0.9, 0.95, 2.3), normal=(0, 1, 0), r=0.035)
    # side body panels (belt)
    for s in SIDES:
        bf = ctx.frame((s * (WX + 0.006), -0.05, 1.71), dir=(s, 0, 0), w=1.9, h=0.34)
        k.dress(bf, mat="secondary", split=(3, 1), inset="none", fasteners=False)
        for y in (-0.78, 0.75):
            k.fastener((s * (WX + 0.03), y, 1.7), (s, 0, 0))
    # windscreen corner bolts
    D.bolt_border(ctx, wf.sub(-0.5, -0.5, 0.5, 0.5), 4, 2, margin=0.02)

    # roof edge trim and fill detail until budget is used
    ctx.box((0, -1.015, 2.43), (2 * WX - 0.12, 0.05, 0.1), mat="secondary", name="visor_brow")
    # roof armour panels (medium forms) around the hatch and rack
    rp = ctx.frame((0.4, 0.15, 2.495), dir=(0, 0, 1), w=1.0, h=1.5)
    D.panelize(ctx, rp, 1, 3, gap=0.015, height=0.012, mat="secondary")
    rp2 = ctx.frame((-0.65, 0.45, 2.495), dir=(0, 0, 1), w=0.3, h=1.0)
    D.panelize(ctx, rp2, 1, 2, gap=0.015, height=0.012, mat="secondary")
    # side armour skirt plates on upper wall and A-pillar guards
    for s in SIDES:
        ctx.box((s * 1.06, -0.1, 1.5 + 0.12), (0.06, 1.3, 0.14), mat="primary", name="lower_guard")
        ctx.box((s * 1.0, -1.35, 1.68), (0.09, 0.5, 0.36), mat="primary", name="fender_cheek", taper=(0.9, 0.9))
        ctx.box((s * 1.0, 0.7, 2.1), (0.08, 0.3, 0.55), mat="primary", name="rear_pillar")
    # extra medium armour: fender wings, roof gutters, door armour, window shutters, brow plates
    for s in SIDES:
        ctx.box((s * 0.93, -1.95, 1.8), (0.16, 0.66, 0.05), mat="primary", name="hood_wing", taper=(0.95, 0.9))
        ctx.box((s * 0.98, -0.05, 2.5), (0.12, 1.95, 0.05), mat="secondary", name="roof_gutter")
        dp = ctx.frame((s * (WX + 0.03), -0.1, 1.73), dir=(s, 0, 0), w=1.1, h=0.3)
        k.dress(dp, mat="primary", split=(2, 1), inset="none", fasteners=False)
        ctx.box((s * (WX + 0.01), -1.12, 2.15), (0.06, 0.1, 0.45), mat="secondary", name="a_pillar_guard")
        ctx.box((s * (WX + 0.01), 0.35, 2.15), (0.06, 0.1, 0.45), mat="secondary", name="b_pillar_guard")
        ctx.box((s * (WX + 0.045), -0.2, 2.375), (0.03, 1.05, 0.05), mat="primary", name="window_brow")
        ctx.box((s * (WX + 0.045), -0.2, 2.025), (0.03, 1.05, 0.05), mat="primary", name="window_sill_plate")
    ctx.box((0, -1.62, 1.84), (2 * WX - 0.2, 0.06, 0.06), mat="secondary", name="screen_base_rail")
    ctx.box((0, -1.015, 2.395), (2 * WX - 0.2, 0.04, 0.06), mat="secondary", name="screen_top_rail")
    for s in SIDES:
        ctx.box((s * 0.45, -1.4, 1.99), (0.2, 0.12, 0.012), mat="dark", name="washer_jet_plate")
        ctx.box((s * 0.3, 0.68, 2.0), (0.1, 0.05, 0.3), mat="dark", name="rear_cable_gland")
