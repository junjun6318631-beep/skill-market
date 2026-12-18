"""Tapering tail skin on three bones, shrinking plates along the top."""
from shared import skin_tube, _lerp


def build(ctx):
    pts = [(0, 0.31, 0.41), (0, 0.5, 0.36), (0, 0.69, 0.27), (0, 0.88, 0.16)]
    for i, n in enumerate(("tail1", "tail2", "tail3")):
        ctx.bone(n, head=pts[i], tail=pts[i + 1], joint="ball", swing=15, twist=6)
    path = [(0, 0.27, 0.415), (0, 0.4, 0.39), (0, 0.55, 0.34), (0, 0.7, 0.265), (0, 0.84, 0.18), (0, 0.9, 0.145)]
    radii = [(0.085, 0.075), (0.07, 0.065), (0.055, 0.05), (0.04, 0.036), (0.022, 0.02), (0.008, 0.008)]
    tail = skin_tube(ctx, path, radii, name="tail_skin")
    ctx.bind(tail, "skin", bones=["tail1", "tail2", "tail3"])
    for k in range(6):
        t = 0.16 + 0.14 * k
        seg = min(2, int(t * 3))
        a, b = pts[seg], pts[seg + 1]
        c = _lerp(a, b, t * 3 - seg)
        r = 0.07 - 0.009 * k
        with ctx.on_bone(("tail1", "tail2", "tail3")[seg]):
            ctx.box((0, c[1], c[2] + r * 0.95), (0.04 - 0.004 * k, 0.04, 0.02), mat="secondary",
                    taper=(0.5, 0.7), name="plate")
