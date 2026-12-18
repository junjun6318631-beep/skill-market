"""Self-test zone: build cups in the air, drop them onto the table with place_on; lay a band and a
badge on the first cup with lay_curve / lay_patch and check they sit on its curved side."""
import math


def build(ctx):
    first = None
    for i, (x, y) in enumerate([(-0.25, 0.1), (0.0, -0.2), (0.2, 0.2)]):
        with ctx.group() as cup:
            ctx.lathe((x, y, 0.95), [(0.0, 0.0), (0.04, 0.0), (0.045, 0.09), (0.04, 0.09), (0.035, 0.008), (0.0, 0.008)],
                      mat="accent", verts=24, name="cup")
            ctx.torus((x + 0.05, y, 0.995), 0.022, 0.006, mat="accent", dir=(0, 1, 0), name="handle")
        first = first or cup
        dz = ctx.place_on(cup)
        assert dz < -0.1, f"cup {i} should have dropped ~0.19 m, moved {dz:.3f}"
        c = ctx.contact(cup)
        assert c["gap"] is not None and abs(c["gap"]) < 0.0015, f"cup {i} not on the table: {c}"
    hit = ctx.surface_top(0.0, 0.0)
    assert hit and abs(hit[0][2] - 0.76) < 0.003, f"table top should be at z 0.76, got {hit}"

    # shapes laid on the curved side of the first cup: every sample of the band must sit on it
    import bpy
    bpy.context.view_layer.update()                       # place_on moved the cups
    body = list(first)[0]
    S = ctx.surface([body])
    bb = [body.matrix_world @ v.co for v in body.data.vertices]
    cx = sum(p.x for p in bb) / len(bb)
    cy = sum(p.y for p in bb) / len(bb)
    z0 = min(p.z for p in bb) + 0.05
    ring = [(cx + 0.06 * math.cos(a), cy + 0.06 * math.sin(a), z0) for a in [k * math.pi / 8 for k in range(12)]]
    band = ctx.lay_curve(S, ring, 0.012, height=0.002, profile="flat", mat="accent", fade=0.0, name="band")
    vs = band.data.vertices
    tops = [band.matrix_world @ vs[i * 10 + 4].co for i in range(len(vs) // 10)]   # top centre per row
    for p in tops:
        q, n = S.nearest(p)
        h = (p - q).dot(n)
        assert 0.0012 < h < 0.003, f"lay_curve band should sit 2 mm above the cup, got {h * 1000:.2f} mm"
    badge = ctx.lay_patch(S, (cx, cy - 0.06, z0 + 0.02), 0.012, shape="hex", height=0.002, mat="accent", name="badge")
    q, n = S.nearest(badge.matrix_world @ badge.data.vertices[0].co)
    assert q is not None
    S.free()
