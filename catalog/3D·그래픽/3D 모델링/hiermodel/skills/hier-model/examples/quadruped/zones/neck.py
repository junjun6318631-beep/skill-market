"""Neck skin on the neck bone and a wedge head on the head bone (eyes, brow plates, nostrils)."""
from shared import skin_tube


def build(ctx):
    ctx.bone("neck", head=(0, -0.31, 0.44), tail=(0, -0.52, 0.5), joint="ball", swing=20, twist=10)
    ctx.bone("head", head=(0, -0.52, 0.5), tail=(0, -0.8, 0.46), joint="ball", swing=20, twist=10)
    neck = skin_tube(ctx, [(0, -0.27, 0.435), (0, -0.37, 0.46), (0, -0.46, 0.485), (0, -0.55, 0.5)],
                     [(0.085, 0.08), (0.075, 0.07), (0.065, 0.062), (0.06, 0.058)], name="neck_skin")
    ctx.bind(neck, "skin", bones=["neck", "head"])
    head = skin_tube(ctx, [(0, -0.5, 0.5), (0, -0.58, 0.505), (0, -0.68, 0.49), (0, -0.78, 0.465), (0, -0.83, 0.455)],
                     [(0.06, 0.055), (0.075, 0.06), (0.065, 0.05), (0.045, 0.035), (0.02, 0.02)], name="head_skin")
    ctx.bind(head, "skin", bone="head", bones=["head"])
    with ctx.on_bone("head"):
        for s in ctx.sides():
            ctx.sphere((0.055 * s, -0.62, 0.53), 0.018, mat="glass", name="eye")
            ctx.box((0.05 * s, -0.6, 0.56), (0.04, 0.05, 0.012), mat="secondary", taper=(0.6, 0.8), name="brow")
            ctx.cyl((0.018 * s, -0.81, 0.47), 0.006, 0.01, mat="dark", dir=(0, -1, 0.3), name="nostril")
    with ctx.on_bone("neck"):
        for y in (-0.36, -0.44):
            ctx.box((0, y, 0.535 + (y + 0.36) * -0.25), (0.045, 0.045, 0.025), mat="secondary", taper=(0.5, 0.7),
                    name="plate")
