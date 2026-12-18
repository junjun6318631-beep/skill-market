"""Trunk: one skin over two bones (pelvis behind, chest in front), a belly band, spine plates."""
from shared import skin_tube


def build(ctx):
    ctx.bone("pelvis", head=(0, 0.3, 0.41), tail=(0, 0.0, 0.42), parent=None, joint="fixed")
    ctx.bone("chest", head=(0, 0.0, 0.42), tail=(0, -0.3, 0.44), parent="pelvis", joint="ball", swing=12, twist=8)
    ys = [0.34, 0.26, 0.15, 0.0, -0.15, -0.26, -0.34]
    path = [(0, y, 0.415 + 0.02 * (0.3 - y) / 0.6) for y in ys]
    radii = [(0.085, 0.075), (0.12, 0.1), (0.145, 0.115), (0.15, 0.12), (0.145, 0.115), (0.12, 0.1), (0.09, 0.08)]
    body = skin_tube(ctx, path, radii, name="trunk")
    ctx.bind(body, "skin", bones=["pelvis", "chest"])
    belly = skin_tube(ctx, [(0, y, z - 0.035) for (_, y, z) in path],
                      [(rx * 0.7, rz * 0.9) for rx, rz in radii], mat="belly", name="belly")
    ctx.bind(belly, "skin", bones=["pelvis", "chest"])
    # armour plates along the spine, each on the bone under it
    for k, y in enumerate((0.24, 0.16, 0.08, -0.06, -0.14, -0.22)):
        bone = "pelvis" if y > 0.0 else "chest"
        with ctx.on_bone(bone):
            ctx.box((0, y, 0.545 - 0.01 * abs(y) / 0.24), (0.06, 0.055, 0.03), mat="secondary",
                    taper=(0.5, 0.7), name="plate")
