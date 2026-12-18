"""Zone: chassis - armoured recon rover lower hull (hard_surface_real).
Hull tub + V belly, bumpers with winch / tow gear, axle housings with hub flanges, skirts, stowage, mud flaps.
"""
import math
from mathutils import Vector
from hmlib import detail as D

HULL_X = 1.08   # hull half width (wheel discs start at 1.15)
DECK_Z = 1.5


def build(ctx):
    k = ctx.kit

    # ------------------------------------------------------------------ 1. primary forms
    # hull tub: side profile (y, z) extruded across x with a sloped glacis and a sloped tail
    ctx.box((0, 0.1, 1.15), (2 * HULL_X - 0.02, 4.4, 0.7), mat="dark", name="hull_core")
    ctx.box((0, -2.28, 0.98), (2 * HULL_X - 0.02, 0.46, 0.36), mat="secondary", name="hull_nose")
    ctx.box((0, 2.35, 1.0), (2 * HULL_X - 0.02, 0.3, 0.4), mat="secondary", name="hull_tail")

    # V belly plate: two sloped slabs meeting at the keel line + keel skid
    ang = math.degrees(math.atan2(0.22, HULL_X))
    for s in ctx.sides():
        ctx.box((s * HULL_X / 2, 0, 0.69), (math.hypot(HULL_X, 0.22), 4.9, 0.05), mat="secondary",
                rot=(0, -s * ang, 0), name="belly_plate")
    ctx.box((0, 0, 0.585), (0.2, 4.7, 0.05), mat="dark", name="keel_skid")
    for y in (-1.5, 1.5):
        for s in ctx.sides():
            ctx.box((s * 0.55, y, 0.73), (0.9, 0.05, 0.05), mat="dark", rot=(0, -s * ang, 0), name="belly_rib")

    # frame rails under the tub and crossmembers (dark inner frame, visible in gaps)
    for s in ctx.sides():
        ctx.box((s * 0.95, 0, 0.82), (0.1, 4.9, 0.1), mat="dark", name="rail")
    # deck plate (flat top for cabin / mission deck)
    deck = ctx.box((0, 0.2, DECK_Z - 0.02), (2 * HULL_X, 4.3, 0.04), mat="secondary", name="deck")

    # ------------------------------------------------------------------ 2. secondary: side armour, deck panels
    # side armour plates between wheel arches: segments along y
    segs = [(-2.43, -1.03), (-0.97, -0.78), (0.78, 0.97), (1.03, 2.43)]
    for s in ctx.sides():
        for (y0, y1) in segs:
            f = ctx.frame((s * (HULL_X + 0.004), (y0 + y1) / 2, 1.12), dir=(s, 0, 0), w=y1 - y0, h=0.62)
            if y1 - y0 > 0.5:
                k.dress(f, split=(2, 1), inset="none", fasteners=False)
            else:
                k.dress(f, split=(1, 1), inset="none", fasteners=False)
    # upper sill / deck edge rail
    for s in ctx.sides():
        ctx.box((s * (HULL_X - 0.02), 0.2, DECK_Z - 0.06), (0.1, 4.5, 0.08), mat="dark", name="sill")
    # deck panels (flat, low relief so cabin / deck sit on it)
    df = ctx.frame((0, 0.2, DECK_Z), dir=(0, 0, 1), w=2.0, h=4.2)
    D.panelize(ctx, df, 2, 5, gap=0.012, height=0.012, mat="primary", skip={(0, 2), (1, 2)})
    D.trim(ctx, df, width=0.03, height=0.02, mat="dark")

    # glacis armour (front slope) dressed
    gl_len = math.hypot(0.45, 0.48)
    gla = math.degrees(math.atan2(0.48, 0.45))
    gc = Vector((0, -2.27, 1.26))
    gdir = Vector((0, -0.48, 0.45)).normalized()
    gdir = Vector((0, -0.48, 0.45))  # outward normal of glacis slope ~ (0,-z,y)
    gf = ctx.frame(tuple(gc + Vector((0, -0.01, 0.01))), dir=(0, -0.55, 0.45), w=1.9, h=gl_len)
    k.dress(gf, split=(3, 1), inset="none", fasteners=False)
    # tail plate
    tf = ctx.frame((0, 2.42, 1.3), dir=(0, 0.5, 0.35), w=1.9, h=0.48)
    k.dress(tf, split=(3, 1), inset="none", fasteners=False)

    # ------------------------------------------------------------------ front bumper + winch
    ctx.box((0, -2.6, 0.82), (2.0, 0.2, 0.2), mat="dark", name="front_bumper_beam")
    bf = ctx.frame((0, -2.705, 0.82), dir=(0, -1, 0), w=2.0, h=0.2)
    D.bolt_border(ctx, bf, 6, 2, margin=0.04)
    # bumper corner wings
    for s in ctx.sides():
        ctx.prism((s * 0.9, -2.6, 0.82), [(-0.12, -0.1), (0.12, -0.1), (0.1, 0.1), (-0.1, 0.1)], 0.22,
                  mat="secondary", dir=(0, 0, 1), name="bumper_wing")
    # winch: housing, drum, cable, fairlead
    ctx.box((0, -2.55, 1.0), (0.7, 0.18, 0.2), mat="secondary", name="winch_housing")
    ctx.cyl((0, -2.55, 1.0), 0.07, 0.62, mat="metal", dir=(1, 0, 0), name="winch_drum")
    for s in ctx.sides():
        ctx.cyl((s * 0.28, -2.55, 1.0), 0.09, 0.05, mat="dark", dir=(1, 0, 0), name="winch_flange")
    ctx.cyl((0, -2.66, 0.92), 0.025, 0.2, mat="metal", dir=(0, 1, 0), name="winch_cable")
    ctx.box((0, -2.68, 0.9), (0.28, 0.04, 0.1), mat="dark", name="fairlead_plate")
    for s in ctx.sides():
        ctx.cyl((s * 0.12, -2.7, 0.9), 0.04, 0.06, mat="metal", dir=(1, 0, 0), name="fairlead_roller") if False else None
    ctx.torus((0, -2.7, 0.9), 0.05, 0.012, mat="metal", dir=(0, 1, 0), name="hawse")
    # tow hooks (prism + eye bolt)
    for s in ctx.sides():
        ctx.prism((s * 0.72, -2.7, 0.78), [(-0.07, -0.03), (0.07, -0.03), (0.07, 0.02), (0.02, 0.07),
                                           (-0.05, 0.07), (-0.07, 0.0)], 0.05,
                  mat="accent", dir=(0, 0, 1), rot=(90, 0, 0), name="tow_hook")
    # skid plates, bumper caps, side armour strips (medium forms)
    ctx.box((0, -2.5, 0.66), (1.5, 0.45, 0.04), mat="secondary", rot=(28, 0, 0), name="front_skid")
    ctx.box((0, 2.5, 0.66), (1.5, 0.4, 0.04), mat="secondary", rot=(-28, 0, 0), name="rear_skid")
    ctx.box((0, -2.6, 0.935), (1.96, 0.24, 0.04), mat="primary", name="front_bumper_cap")
    ctx.box((0, 2.6, 0.935), (1.96, 0.24, 0.04), mat="primary", name="rear_bumper_cap")
    for s in ctx.sides():
        ctx.box((s * (HULL_X + 0.012), 0.0, 1.43), (0.03, 4.7, 0.1), mat="primary", name="sill_armour")
    # front lights in the bumper
    for s in ctx.sides():
        k.light((s * 0.95, -2.71, 0.84), normal=(0, -1, 0), r=0.045)
    # intake vents on the glacis
    for s in ctx.sides():
        k.vent(ctx.frame((s * 0.62, -2.1, 1.33), dir=(0, -0.55, 0.45), w=0.4, h=0.2))

    # ------------------------------------------------------------------ rear bumper, tow bar, tail lights
    ctx.box((0, 2.6, 0.82), (2.0, 0.2, 0.2), mat="dark", name="rear_bumper_beam")
    rf = ctx.frame((0, 2.705, 0.82), dir=(0, 1, 0), w=2.0, h=0.2)
    D.bolt_border(ctx, rf, 6, 2, margin=0.04)
    for s in ctx.sides():
        k.light((s * 0.9, 2.71, 0.95), normal=(0, 1, 0), r=0.05)
        ctx.box((s * 0.9, 2.7, 0.82), (0.18, 0.04, 0.1), mat="glow", name="brake_light")
        ctx.box((s * 0.9, 2.7, 0.7), (0.12, 0.03, 0.05), mat="accent", name="reflector")
    # tow bar + ball hitch
    ctx.box((0, 2.66, 0.66), (0.36, 0.2, 0.1), mat="secondary", name="hitch_receiver")
    ctx.cyl((0, 2.68, 0.7), 0.02, 0.12, mat="metal", name="hitch_pin")
    ctx.box((0, 2.64, 0.72), (0.2, 0.18, 0.04), mat="metal", name="tow_bar")
    ctx.sphere((0, 2.69, 0.78), 0.035, mat="metal", name="tow_ball")
    for s in ctx.sides():
        ctx.prism((s * 0.55, 2.7, 0.78), [(-0.07, -0.03), (0.07, -0.03), (0.07, 0.02), (0.02, 0.07),
                                          (-0.05, 0.07), (-0.07, 0.0)], 0.05,
                  mat="accent", dir=(0, 0, 1), rot=(-90, 0, 0), name="tow_eye")
    # rear hatch panel with vent
    k.vent(ctx.frame((0, 2.5, 1.22), dir=(0, 1, 0.1), w=0.9, h=0.2))
    D.hatch(ctx, ctx.frame((0, 2.5, 1.0), dir=(0, 1, 0), w=0.9, h=0.4), 0.0, 0.0, 0.5, 0.25)

    # ------------------------------------------------------------------ axle housings + hub flanges
    for key in ("hub_f_L", "hub_m_L", "hub_r_L"):
        hx, hy, hz = ctx.anchor(key)
        # cross axle tube under hull
        ctx.cyl((0, hy, hz - 0.02), 0.09, 2 * HULL_X - 0.04, mat="dark", dir=(1, 0, 0), name="axle_tube")
        ctx.sphere((0, hy, hz - 0.02), 0.16, mat="secondary", name="diff_housing")
        for s in ctx.sides():
            # outer axle housing out through hull side
            ctx.cyl((s * 1.0, hy, hz), 0.13, 0.24, mat="secondary", dir=(1, 0, 0), name="axle_housing")
            ctx.cyl((s * 1.07, hy, hz), 0.17, 0.14, mat="metal", dir=(1, 0, 0), name="hub_flange")
            ctx.cyl((s * 1.145, hy, hz), 0.07, 0.03, mat="dark", dir=(1, 0, 0), name="hub_cap")
            D.bolt_ring(ctx, (s * 1.145, hy, hz), (s, 0, 0), 0.12, 4, r=0.012)
            # inboard bracket + joint, shock absorber to hull
            ctx.box((s * 1.03, hy, hz + 0.3), (0.1, 0.22, 0.26), mat="dark", name="arm_bracket")
            k.joint((s * 1.1, hy, hz + 0.2), axis=(0, 1, 0), r=0.045)
            D.piston(ctx, (s * 0.93, hy - 0.04, hz + 0.65), (s * 1.06, hy + 0.0, hz + 0.1), 0.035)

    # ------------------------------------------------------------------ side skirts between wheels
    for s in ctx.sides():
        for y in (-0.88, 0.88):
            sk = ctx.frame((s * 1.1, y, 0.86), dir=(s, 0, 0), w=0.22, h=0.28)
            k.dress(sk, split=(1, 1), inset="none", fasteners=False)
    # stowage boxes on the hull flanks between wheels
    for s in ctx.sides():
        for y in (-0.88, 0.88):
            b = ctx.box((s * 1.1, y, 1.3), (0.1, 0.2, 0.3), mat="secondary", name="stowage_box")
            fb = ctx.face(b, "+X")
            ctx.box((s * 1.155, y, 1.3), (0.01, 0.12, 0.03), mat="metal", name="latch")
            ctx.box((s * 1.115, y, 1.43), (0.05, 0.15, 0.03), mat="dark", name="lid_seam")

    # ------------------------------------------------------------------ mud flaps
    for s in ctx.sides():
        for y, dy in ((-2.55, -0.01), (2.56, 0.01)):
            ctx.box((s * 0.98, y, 0.88), (0.3, 0.025, 0.38), mat="rubber", name="mud_flap")
            ctx.box((s * 0.98, y + dy, 1.1), (0.3, 0.04, 0.04), mat="dark", name="flap_bracket")
            D.bolt_border(ctx, ctx.frame((s * 0.98, y + dy * 1.8, 1.1), dir=(0, dy, 0), w=0.24, h=0.04), 2, 2, margin=0.05, r=0.008)
