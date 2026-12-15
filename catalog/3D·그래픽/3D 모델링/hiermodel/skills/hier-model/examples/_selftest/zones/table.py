"""Self-test zone: radial copies share a mesh; displacing one copy must leave the others alone."""


def _sig(ob):
    return round(sum(v.co.length for v in ob.data.vertices), 6), len(ob.data.vertices)


def build(ctx):
    ctx.cyl((0, 0, 0.74), 0.45, 0.04, mat="primary", verts=48, name="top")
    with ctx.group() as leg:
        ctx.box((0.3, 0, 0.36), (0.05, 0.05, 0.72), mat="secondary", name="leg")
    legs = list(leg) + ctx.radial(leg, 4, axis=(0, 0, 1), center=(0, 0, 0))
    assert len(legs) == 4, f"radial made {len(legs)} legs"
    assert legs[1].data is legs[0].data, "radial copies should share mesh data (linked)"
    before = _sig(legs[2])
    ctx.displace(legs[0], 0.004, 0.03, kind="noise", res=0.01, max_faces=4000)
    assert _sig(legs[2]) == before, "displacing one linked copy changed another (copy-on-write broken)"
    # copied leg positions: 90 degrees apart around the axis
    import bpy
    bpy.context.view_layer.update()
    xs = sorted(round(o.matrix_world.translation.x + o.matrix_world.translation.y, 3) for o in legs[1:])
    assert len(set(xs)) >= 2, f"radial copies did not move: {xs}"
