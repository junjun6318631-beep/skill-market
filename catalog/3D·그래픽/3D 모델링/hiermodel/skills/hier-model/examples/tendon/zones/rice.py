"""Rice: a mound filling the bowl, covered with ~2500 individual short grains.

Texture method: rice is a SCATTER texture - separate countable items, merged into one part."""
import math

from shared import rice_z

def build(ctx):
    mound = ctx.lathe((0, 0, 0), [(0.0, 0.0153), (0.07, 0.035), (0.0795, 0.056), (0.0805, 0.066), (0.074, 0.073),
                                  (0.05, 0.079), (0.0, 0.082)], mat="rice", verts=72, name="rice_mound")

    ctx.texture(mound, "rice_grains", n=2600, mat="rice",
                where=lambda p, n: n[2] > 0.15 and p[2] > 0.055, name="grains")

