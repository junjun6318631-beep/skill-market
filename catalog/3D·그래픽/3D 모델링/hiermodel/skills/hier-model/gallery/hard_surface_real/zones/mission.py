"""Zone: mission - rear deck of the rover: equipment housing, folding sensor mast, jerry can racks,
spare wheel, crates with cargo net, exhaust stacks, vents and access panels."""
import math
from mathutils import Vector
from hmlib import detail as D

Z0 = 1.5


def jerry_can(ctx, c, mat):
    """One jerry can centred at c (x, y, z); body + cap + handle + embossed cross. returns parts"""
    x, y, z = c
    out = [ctx.box((x, y, z), (0.2, 0.34, 0.4), mat=mat, name="jerry_can")]
    out.append(ctx.box((x, y - 0.06, z + 0.225), (0.07, 0.07, 0.05), mat="dark", name="jerry_handle"))
    out.append(ctx.cyl((x, y + 0.1, z + 0.22), 0.025, 0.04, mat="metal", name="jerry_cap"))
    return out


def build(ctx):
    k = ctx.kit

    # ------------------------------------------------------------ 1. primary forms
    # armoured equipment housing (big clean mass) with a sloped front
    hz = Z0 + 0.3
    housing = ctx.box((0, 1.5, hz), (1.64, 0.95, 0.6), mat="primary", name="equip_housing", bevel=0.012)
    ctx.box((0, 1.5, Z0 + 0.03), (1.72, 1.03, 0.06), mat="dark", name="housing_plinth")
    front = ctx.wedge((0, 0.98, Z0 + 0.6), (1.64, 0.12, 0.2), mat="primary", rot=(0, 0, 0), name="housing_brow") \
        if False else None
    # raised service deck at rear (carries crates)
    ctx.box((0, 2.12, Z0 + 0.04), (1.9, 0.5, 0.08), mat="secondary", name="rear_deck")
    # side racks: frame + floor on each side
    for s in ctx.sides():
        ctx.box((s * 0.97, 1.5, Z0 + 0.04), (0.3, 1.0, 0.08), mat="dark", name="rack_floor")
        for y in (1.0, 2.0):
            ctx.box((s * 0.97, y, Z0 + 0.3), (0.3, 0.05, 0.5), mat="dark", name="rack_post")
        ctx.box((s * 1.1, 1.5, Z0 + 0.5), (0.04, 1.0, 0.04), mat="dark", name="rack_rail_top")
        ctx.box((s * 1.1, 1.5, Z0 + 0.25), (0.04, 1.0, 0.04), mat="dark", name="rack_rail_low")
    # spare wheel on the tail: tyre + rim in a bracket
    sw_c = (0, 2.46, Z0 + 0.48)
    ctx.cyl(sw_c, 0.5, 0.3, mat="rubber", dir=(0, 1, 0), verts=32, name="spare_tyre")
    ctx.cyl((0, 2.46, Z0 + 0.48), 0.3, 0.32, mat="metal", dir=(0, 1, 0), verts=24, name="spare_rim")
    ctx.cyl((0, 2.63, Z0 + 0.48), 0.12, 0.05, mat="dark", dir=(0, 1, 0), name="spare_hub")
    ctx.box((0, 2.3, Z0 + 0.12), (0.5, 0.1, 0.24), mat="dark", name="spare_cradle")
    # mast base: turret drum on the housing top
    top = hz + 0.3
    ctx.cyl((0, 1.2, top + 0.06), 0.22, 0.12, mat="secondary", name="mast_base")
    ctx.tube((0, 1.2, top + 0.13), 0.24, 0.17, 0.04, mat="dark", name="mast_slew_ring")

    # ------------------------------------------------------------ 2. secondary forms
    # housing faces dressed with panels
    for s in ctx.sides():
        f = ctx.face(housing, "+X" if s > 0 else "-X")
        k.dress(f.sub(-0.4, -0.4, 0.4, 0.4), split=(2, 1), inset="none", fasteners=True)
    ff = ctx.face(housing, "-Y")
    k.dress(ff.sub(-0.46, -0.4, -0.02, 0.4), split=(1, 1), inset="none")
    k.vent(ff.sub(0.05, -0.3, 0.45, 0.3).offset(0.005))
    bf = ctx.face(housing, "+Y")
    k.dress(bf.sub(-0.46, -0.4, -0.02, 0.4), split=(1, 1), inset="none")
    k.dress(bf.sub(0.02, -0.4, 0.46, 0.4), split=(1, 1), inset="none")
    # top panels with a gap pattern
    tf = ctx.face(housing, "+Z")
    D.panelize(ctx, tf.sub(-0.48, -0.1, 0.48, 0.48), 3, 1, gap=0.015, height=0.012, mat="secondary")
    D.trim(ctx, tf.sub(-0.5, -0.5, 0.5, 0.5), width=0.02, height=0.012, mat="dark")
    # access hatch + vents on the roof of the housing
    k.dress(ctx.frame((0.4, 1.6, top + 0.004), dir=(0, 0, 1), w=0.5, h=0.4), split=(1, 1), inset="none")
    k.vent(ctx.frame((-0.4, 1.7, top + 0.014), dir=(0, 0, 1), w=0.5, h=0.3))

    # folding sensor mast: lower arm (folded back along housing top), hinge, upper mast, head
    m0 = Vector((0, 1.2, top + 0.15))
    ctx.box((0, 1.2, top + 0.22), (0.26, 0.2, 0.14), mat="primary", name="mast_yoke")
    for s in ctx.sides():
        ctx.box((s * 0.12, 1.2, top + 0.3), (0.04, 0.16, 0.16), mat="secondary", name="mast_clevis")
    k.joint((0, 1.2, top + 0.32), axis=(1, 0, 0), r=0.05, length=0.3)
    mast_top = Vector((0, 1.2, 2.75))
    ctx.between((0, 1.2, top + 0.32), tuple(mast_top - Vector((0, 0, 0.5))), 0.05, mat="secondary")
    ctx.between(tuple(mast_top - Vector((0, 0, 0.5))), tuple(mast_top - Vector((0, 0, 0.18))), 0.035, mat="metal")
    ctx.cyl(tuple(mast_top - Vector((0, 0, 0.5))), 0.065, 0.08, mat="dark", name="mast_collar")
    # piston stay
    D.piston(ctx, (0, 1.05, top + 0.12), (0, 1.17, top + 0.55), 0.015)
    # sensor head: camera box with lens, radar dome, lights
    ctx.box(tuple(mast_top - Vector((0, 0, 0.06))), (0.3, 0.22, 0.2), mat="primary", name="sensor_head", bevel=0.01)
    ctx.cyl(tuple(mast_top + Vector((0, -0.12, -0.06))), 0.07, 0.06, mat="dark", dir=(0, -1, 0), name="cam_barrel")
    D.lens(ctx, tuple(mast_top + Vector((0, -0.16, -0.06))), (0, -1, 0), 0.05)
    ctx.sphere(tuple(mast_top + Vector((0, 0.0, 0.04))), 0.1, hemi=True, mat="secondary", name="radar_dome")
    for s in ctx.sides():
        ctx.cyl(tuple(mast_top + Vector((s * 0.16, -0.04, -0.06))), 0.03, 0.04, mat="dark", dir=(s, 0, 0), name="sensor_pod")
        k.light(tuple(mast_top + Vector((s * 0.12, -0.12, 0.0))), normal=(0, -1, 0), r=0.018)
    ctx.cyl(tuple(mast_top + Vector((0.1, 0.05, 0.0))), 0.008, 0.2, mat="metal", name="whip")

    # jerry cans in racks (3 per side, mixed colour)
    for s in ctx.sides():
        for i, y in enumerate((1.18, 1.5, 1.82)):
            mat = "accent" if (i + (s > 0)) % 3 == 0 else "secondary" if i % 2 else "primary"
            jerry_can(ctx, (s * 0.97, y, Z0 + 0.28), mat)
        # strap
        ctx.box((s * 0.97, 1.5, Z0 + 0.485), (0.28, 1.0, 0.012), mat="dark", name="can_strap") if False else None

    # crates + cargo net on rear deck
    crates = []
    for s in ctx.sides():
        c = ctx.box((s * 0.55, 2.1, Z0 + 0.2), (0.6, 0.4, 0.34), mat="secondary", name="crate")
        k.dress(ctx.face(c, "+Z").offset(0.0), split=(2, 1), inset="none", fasteners=False)
        crates.append(c)
    # cargo net (grid of straps) over centre
    for i in range(5):
        x = -0.36 + i * 0.18
        ctx.box((x, 2.1, Z0 + 0.5), (0.01, 0.4, 0.01), mat="rubber", name="net_v")
    for j in range(4):
        y = 1.96 + j * 0.095
        ctx.box((0, y, Z0 + 0.5), (0.8, 0.01, 0.01), mat="rubber", name="net_h")
    # exhaust stacks at rear corners (front of spare wheel flanks)
    for s in ctx.sides():
        x = s * 0.97
        ctx.cyl((x, 2.35, Z0 + 0.4), 0.07, 0.8, mat="dark", name="exhaust_stack")
        ctx.tube((x, 2.35, Z0 + 0.82), 0.075, 0.05, 0.04, mat="metal", name="exhaust_lip")
        ctx.cyl((x, 2.35, Z0 + 0.5), 0.085, 0.06, mat="metal", name="stack_band")
        ctx.cyl((x, 2.35, Z0 + 0.15), 0.085, 0.06, mat="metal", name="stack_band")

    # ------------------------------------------------------------ 3. tertiary detail
    # spare wheel lug nuts + tyre treads
    for i in range(6):
        a = i * math.pi / 3
        p = (0.2 * math.cos(a), 2.66, Z0 + 0.48 + 0.2 * math.sin(a))
        k.fastener(p, (0, 1, 0), size=0.014)
    ctx.torus((0, 2.62, Z0 + 0.48), 0.4, 0.03, mat="dark", dir=(0, 1, 0), name="tyre_shoulder")
    # tail light bar housings flanking the wheel on deck
    for s in ctx.sides():
        k.light((s * 0.62, 2.38, Z0 + 0.1), normal=(0, 1, 0), r=0.03)
    # mast base bolts
    for i in range(5):
        a = i * 2 * math.pi / 5
        k.fastener((0.2 * math.cos(a), 1.2 + 0.2 * math.sin(a), top + 0.15), (0, 0, 1))
    # housing corner fasteners + warning label
    D.hazard_stripes(ctx, ctx.frame((-0.2, 0.975, hz - 0.2), dir=(0, -1, 0), w=0.5, h=0.06), n=5)
    k.emblem(ctx.frame((0.7, 0.99, hz + 0.05), dir=(0, -1, 0), w=0.18, h=0.1).offset(0.0))
    # pipes: fuel line from racks to housing, cable run to mast
    for s in ctx.sides():
        k.pipe([(s * 0.9, 1.5, Z0 + 0.3), (s * 0.84, 1.5, Z0 + 0.2), (s * 0.84, 1.3, Z0 + 0.1)], r=0.012)
    k.pipe([(0.1, 1.2, top + 0.1), (0.12, 1.0, top + 0.05), (0.2, 0.98, top - 0.05)], r=0.01)
    # greebles on top of housing and racks
    # antenna + beacon at rear of the housing
