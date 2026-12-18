"""Selftest zone: stage-4 shape features. Asserts its own results."""
import math


def _nv(ob):
    return len(ob.data.vertices)


def build(ctx):
    pts = [(0, 0), (0.07, 0.0), (0.085, 0.03), (0.07, 0.065), (0.0, 0.08)]
    hard = ctx.lathe((-0.12, 0.12, 0), pts, mat="dough")
    bun = ctx.lathe((-0.12, 0, 0), pts, mat="dough", smooth=4)
    assert _nv(bun) > 2 * _nv(hard), ("smooth lathe adds profile points", _nv(bun), _nv(hard))
    g = ctx.glaze(bun, mat="sauce", thickness=0.003, coverage=0.75, drips=4, pool=True)
    assert g is not None and int(g.get("hm_drips", 0)) >= 1, "glaze made no drips"
    lo = min((g.matrix_world @ v.co).z for v in g.data.vertices)
    assert lo < 0.03, ("drips run down the bun", lo)
    for i in range(3):
        a = math.radians(120 * i)
        lf = ctx.leaf((0.1, 0, 0.02), (0.1 + 0.09 * math.cos(a), 0.09 * math.sin(a), 0.05), 0.05, mat="leaf",
                      curl=0.3, droop=0.25, serration=8, shape="heart")
    assert _nv(lf) > 60 and lf.dimensions.length < 0.2, ("leaf is a fine lofted blade", _nv(lf))
    # morph square -> circle (same start angle and winding), twisted, resampled
    sq = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    circ = [(math.cos(math.radians(-135 + 90 * j)) * 1.41, math.sin(math.radians(-135 + 90 * j)) * 1.41) for j in range(4)]
    path = [(0.0, 0.15, 0.0), (0.0, 0.15, 0.08), (0.03, 0.17, 0.15), (0.08, 0.17, 0.2)]
    horn = ctx.loft(path, [sq, sq, circ, circ], [0.02, 0.016, 0.01, 0.002], mat="primary", twist=180, samples=5,
                    smooth_profile=3)
    assert horn.data.uv_layers, "loft writes UVs"
    assert _nv(horn) > 4 * len(path) * 4, ("samples/smooth_profile add vertices", _nv(horn))
    ring = [(0.07 * math.cos(2 * math.pi * k / 8), -0.15 + 0.07 * math.sin(2 * math.pi * k / 8), 0.03) for k in range(8)]
    r = ctx.loft(ring, [(math.cos(2 * math.pi * j / 8), math.sin(2 * math.pi * j / 8)) for j in range(8)], 0.012,
                 mat="metal", closed=True, samples=4)
    import bmesh
    bm = bmesh.new(); bm.from_mesh(r.data)
    assert all(e.is_manifold for e in bm.edges), "closed loft is a watertight ring"
    bm.free()
    ctx.prism((0.15, -0.15, 0.01), [(-0.04, -0.02), (0.03, -0.03), (0.05, 0.01), (0.0, 0.03), (-0.05, 0.01)], 0.02,
              mat="secondary", smooth=4)
