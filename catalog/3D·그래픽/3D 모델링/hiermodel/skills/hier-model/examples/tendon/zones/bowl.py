"""Donburi: black lacquer outside, red lacquer inside, a gold line under the rim."""
# outer surface from the foot up to the rim, then back down the inside (one closed solid)
INNER = [(0.0, 0.015), (0.03, 0.016), (0.055, 0.021), (0.071, 0.035), (0.080, 0.056), (0.083, 0.078)]


def build(ctx):
    ctx.lathe((0, 0, 0), [(0.0, 0.004), (0.046, 0.004), (0.047, 0.0), (0.052, 0.0), (0.053, 0.009),
                          (0.062, 0.016), (0.075, 0.033), (0.084, 0.055), (0.0878, 0.077), (0.0876, 0.0802),
                          (0.0852, 0.0812)] + INNER[::-1], mat="lacquer", verts=96, name="bowl")
    # red interior: a thin shell straddling the inside surface (0.4 mm proud of it)
    front = [(r - 0.0004 if r > 0 else 0.0, z + 0.0004) for r, z in INNER]
    back = [(r + 0.0008 if r > 0 else 0.0, z - 0.0008) for r, z in INNER][::-1]
    ctx.lathe((0, 0, 0), front + back, mat="lacquer_red", verts=96, name="bowl_inside")
    ctx.torus((0, 0, 0.0765), 0.0874, 0.0007, mat="gold", verts=96, minor=6, name="gold_line")
    ctx.torus((0, 0, 0.0035), 0.0505, 0.0006, mat="gold", verts=64, minor=6, name="foot_line")
