"""Demo of shapes laid on surfaces (ctx.lay_curve / ctx.lay_patch) vs a plain loft."""
import math


def build(ctx):
    # 1) a billowing membrane (sheet with big waves), 2 m x 1.4 m
    ns, nt = 40, 28
    pts = [[(0.1 + 2.0 * i / ns, -0.7 + 1.4 * j / nt,
             0.55 + 0.12 * math.sin(i / ns * 9.0) * math.cos(j / nt * 5.0) + 0.06 * math.sin(j / nt * 11))
            for j in range(nt + 1)] for i in range(ns + 1)]
    mem = ctx.sheet(pts, 0.02, mat="skin", name="membrane")
    S = ctx.surface([mem])

    def on(u, v, lift=0.0):        # a point near the sheet (sparse control points)
        i, j = u * ns, v * nt
        x = 0.1 + 2.0 * u
        y = -0.7 + 1.4 * v
        z = 0.55 + 0.12 * math.sin(i / ns * 9.0) * math.cos(j / nt * 5.0) + 0.06 * math.sin(j / nt * 11)
        return (x, y, z + 0.01 + lift)

    # left half: old way, a loft through 5 sparse points (dips under / floats over the waves)
    for k in range(3):
        sp = [on(0.05 + 0.4 * m / 4, 0.15 + 0.3 * k) for m in range(5)]
        prof = [(math.cos(2 * math.pi * a / 6), math.sin(2 * math.pi * a / 6)) for a in range(6)]
        ctx.loft(sp, prof, [(0.012, 0.012)] * 5, mat="old", samples=3, name="loft_vein")
    # right half: lay_curve through the same kind of sparse points: hugs the waves
    for k in range(3):
        sp = [on(0.55 + 0.4 * m / 4, 0.15 + 0.3 * k) for m in range(5)]
        ctx.lay_curve(S, sp, 0.03, profile="ridge", mat="vein", taper=(1.0, 0.4), name="vein")
    # a branching vein tree on the right half
    trunk = [on(0.55, 0.92), on(0.7, 0.85), on(0.85, 0.8), on(0.97, 0.78)]
    ctx.lay_curve(S, trunk, 0.035, mat="vein", taper=(1.0, 0.3), name="vein")
    ctx.lay_curve(S, [on(0.7, 0.85), on(0.8, 0.95), on(0.9, 0.98)], 0.02, mat="vein", taper=(0.8, 0.3), name="vein")
    # patches on the membrane
    ctx.lay_patch(S, on(0.25, 0.9), 0.12, shape="star", height=0.01, mat="gold", rot=10, name="star")
    ctx.lay_patch(S, on(0.45, 0.88), 0.08, shape="circle", height=0.03, profile="dome", mat="wart", name="wart")
    S.free()

    # 2) a sphere and a cylinder with plates, straps and studs laid on them
    ball = ctx.sphere((3.2, 0.0, 0.62), 0.6, mat="skin", verts=48)
    B = ctx.surface([ball])
    c = (3.2, 0.0, 0.62)
    ring = [(c[0] + 0.62 * math.cos(a), c[1] + 0.62 * math.sin(a), c[2] + 0.1 * math.sin(3 * a))
            for a in [2 * math.pi * k / 16 for k in range(17)]]
    ctx.lay_curve(B, ring, 0.07, height=0.012, profile="flat", mat="plate", fade=0.0, name="strap")
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.3
        ctx.lay_patch(B, (c[0] + 0.7 * math.cos(a) * 0.6, c[1] + 0.7 * math.sin(a) * 0.6 - 0.1, c[2] + 0.62),
                      0.09, shape="hex", height=0.015, mat="plate", name="hex")
    ctx.lay_patch(B, (c[0], c[1] - 0.7, c[2] + 0.25), 0.16, shape="square", scale=(1.6, 0.8), height=0.012,
                  mat="gold", rot=15, name="plate")
    for p, n in ctx.drape_points(B, [(c[0] - 0.62, c[1] - 0.3, c[2] + 0.3), (c[0] - 0.4, c[1] - 0.62, c[2] + 0.1),
                                     (c[0] + 0.1, c[1] - 0.62, c[2] - 0.3)], step=0.08):
        ctx.lay_patch(B, tuple(p + n * 0.01), 0.025, profile="cone", height=0.03, mat="gold", name="stud")
    B.free()
