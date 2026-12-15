"""Self-test zone: a lamp placed with place_on(at=...); mirrored to lamp_R."""


def build(ctx):
    with ctx.group() as lamp:
        ctx.cyl((0, 0, 1.0), 0.05, 0.015, mat="dark", name="base")
        ctx.between((0, 0, 1.0), (0, 0, 1.2), 0.006, mat="metal", name="stem")
        ctx.cyl((0, 0, 1.2), 0.06, 0.05, mat="accent", r2=0.03, name="shade")
    ctx.place_on(lamp, at=(0.32, 0.0))
