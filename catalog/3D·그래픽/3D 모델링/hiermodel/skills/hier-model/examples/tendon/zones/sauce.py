"""Garnish: a mitsuba sprig (no sauce)."""
import math

from shared import PRAWNS, PRAWN_R, V, SUB, norm, cross, rice_z, rice_normal


def build(ctx):
    rng = ctx.rng
    # mitsuba (Japanese parsley): three leaflets and a stem, laid on top in front of the prawns
    # resting on the right prawn: its crust height comes from the prawns zone's surface
    hit = ctx.surface_top(0.03, 0.03)
    base = (0.03, 0.03, hit[0][2] + 0.0008) if hit else (0.03, 0.03, 0.127)
    ctx.between(base, (0.038, 0.012, 0.118), 0.0009, mat="mitsuba", verts=6, name="stem")
    leaf = [(0.0, 0.0), (0.006, 0.004), (0.0075, 0.011), (0.004, 0.016), (0.0, 0.014), (-0.004, 0.016),
            (-0.0075, 0.011), (-0.006, 0.004)]
    for ang in (-55, 0, 55):
        f = ctx.frame(base, dir=(-0.2, -0.3, 1.0), w=0.02, h=0.02)
        ctx.prism(base, leaf, 0.0006, mat="mitsuba", orient=f, spin=ang, bevel=0, name="leaf")
