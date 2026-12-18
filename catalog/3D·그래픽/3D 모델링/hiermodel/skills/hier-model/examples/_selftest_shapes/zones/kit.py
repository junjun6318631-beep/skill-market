"""Selftest zone: the style part kit (steampunk) on one plate."""
from mathutils import Vector
from hmlib.ctx import Frame


def build(ctx):
    f = Frame(Vector((0, 0, 0.15)), Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)), 0.3, 0.2)
    parts = ctx.kit.dress(f)
    names = [p.name for p in parts]
    assert len(parts) >= 10, ("dress builds plate + trim + fasteners", len(parts))
    assert ctx.kit.k["panel"]["edge"] == "rivets" and ctx.kit.k["joint"] == "gear", "steampunk kit resolved"
    t = ctx.kit.thick(f)
    ctx.kit.joint((0.2, 0, 0.15), axis=(1, 0, 0), r=0.03)
    ctx.kit.vent(Frame(Vector(f.at(0.25, -0.25, t)), f.u, f.v, f.n, 0.08, 0.06))
    ctx.kit.light((-0.1, -0.05, 0.25), (0, -1, 0), r=0.012)
    ctx.kit.pipe([(-0.2, -0.05, 0.05), (-0.1, -0.1, 0.05), (0.0, -0.1, 0.1)], r=0.006)
    ctx.kit.emblem(Frame(Vector(f.at(0, 0.25, t * 2 + 0.002)), f.u, f.v, f.n, 0.06, 0.04))
    assert ctx.count > len(parts) + 4, "kit pieces counted"
