"""Face cluster: eight eyes plus sensor pits, chelicerae with hooked fangs, pedipalps, mouth grille."""
from hmlib import detail as D


def _n(v):
    l = sum(c * c for c in v) ** 0.5
    return tuple(c / l for c in v)


def build(ctx):
    # 1. primary form: a tapered head block pointing forward, with a face plate
    hf = ctx.frame((0, -0.79, 0.62), dir=(0, -1, 0), w=0.4, h=0.3)
    ctx.box(hf.center, (0.42, 0.3, 0.32), mat="dark", taper=(0.82, 0.78), orient=hf, name="head_core")
    face = ctx.frame((0, -0.955, 0.63), dir=(0, -1, 0.12), w=0.32, h=0.24)
    D.layered_plates(ctx, face, layers=3, shrink=0.8, mats=("primary", "secondary"))
    top = ctx.frame((0, -0.8, 0.79), dir=(0, -0.15, 1), w=0.3, h=0.26)
    tp = D.chamfer_plate(ctx, top, -0.5, -0.5, 0.5, 0.5, chamfer=0.25, mat="primary")
    D.bolts(ctx, top.offset(0.012), 2, 2, margin=0.12, r=0.007)

    # 2. eyes: two big main eyes, six smaller ones, each a red lens with a glowing core behind it
    eyes = []
    for s in ctx.sides():
        eyes += [((0.07 * s, -0.995, 0.69), (0, -1, 0.15), 0.046),          # anterior median (main)
                 ((0.155 * s, -0.975, 0.645), (0.55 * s, -1, 0.1), 0.03),    # anterior lateral
                 ((0.06 * s, -0.9, 0.81), (0, -0.35, 1), 0.028),            # posterior median (top)
                 ((0.175 * s, -0.88, 0.75), (1 * s, -0.35, 0.6), 0.03)]     # posterior lateral
    for c, n, r in eyes:
        n = _n(n)
        D.lens(ctx, c, n, r, mat="glass", ring="metal")
        ctx.sphere((c[0] - n[0] * r * 0.6, c[1] - n[1] * r * 0.6, c[2] - n[2] * r * 0.6), r * 0.55, mat="glow",
                   name="eye_core")
    # too many eyes: a ring of tiny sensor pits around the main pair
    for k in range(10):
        u = -0.5 + k / 9
        p = face.at(u * 0.8, 0.42 - 0.18 * (u * 2) ** 2, 0.02)
        ctx.cyl(p, 0.011, 0.012, mat="glow", dir=face.n, name="sensor")
        ctx.tube(p, 0.017, 0.011, 0.014, mat="metal", dir=face.n, name="sensor_ring")
    for s in ctx.sides():                    # brow ridges over the main eyes
        ctx.box((0.075 * s, -0.985, 0.75), (0.11, 0.05, 0.03), mat="primary", taper=(0.7, 0.8),
                rot=(-20, 0, 12 * s), name="brow")
    for k in range(5):                       # crest spikes on top
        x = (k - 2) * 0.05
        ctx.cyl((x, -0.78, 0.84), 0.01, 0.07, r2=0.001, mat="metal", verts=6, dir=(0, 0.5, 1), name="crest")

    # 3. chelicerae: armoured bases with hooked chrome fangs, each driven by a piston
    for s in ctx.sides():
        bf = ctx.frame((0.085 * s, -0.975, 0.47), dir=(0, -0.4, -1), w=0.1, h=0.12)
        ctx.box(bf.center, (0.1, 0.12, 0.17), mat="primary", taper=(0.75, 0.7), orient=bf, name="chelicera")
        D.layered_plates(ctx, ctx.frame((0.085 * s, -1.03, 0.47), dir=(0, -1, -0.2), w=0.08, h=0.12),
                         layers=2, mats=("secondary",))
        pts = [(0.085 * s, -1.0, 0.4), (0.075 * s, -1.045, 0.32), (0.045 * s, -1.04, 0.245), (0.012 * s, -1.0, 0.215)]
        radii = [0.026, 0.018, 0.011, 0.004]
        for i in range(3):
            ctx.between(pts[i], pts[i + 1], radii[i], r2=radii[i + 1], mat="metal", name="fang")
        D.hinge(ctx, (0.085 * s, -0.995, 0.405), (1, 0, 0), 0.024, 0.07, knuckles=3, mat="metal")
        D.piston(ctx, (0.1 * s, -0.9, 0.52), (0.08 * s, -1.045, 0.33), r=0.01, mat="metal", rod_mat="metal")

    # 4. pedipalps: short feelers beside the fangs, segmented like small legs
    for s in ctx.sides():
        pp = [(0.17 * s, -0.86, 0.5), (0.24 * s, -0.95, 0.52), (0.27 * s, -1.03, 0.39), (0.25 * s, -1.05, 0.25)]
        for i in range(3):
            a, b = pp[i], pp[i + 1]
            ctx.between(a, b, 0.012, mat="dark", name="palp_core")
            mid = tuple((a[j] + b[j]) / 2 for j in range(3))
            d = tuple(b[j] - a[j] for j in range(3))
            f = ctx.frame(mid, dir=d, w=0.05, h=0.05)
            ln = sum(x * x for x in d) ** 0.5
            ctx.box(mid, (0.045 - i * 0.008, 0.04 - i * 0.007, ln * 0.8), mat="primary", taper=(0.7, 0.7),
                    orient=f, name="palp_shell")
            ctx.sphere(b, 0.02 - i * 0.003, mat="dark", name="palp_joint")
        ctx.cyl((0.25 * s, -1.055, 0.225), 0.008, 0.04, r2=0.0008, mat="metal", dir=(0, -0.3, -1), name="palp_claw")

    # 5. mouth: a grille with a row of teeth, cables back to the neck, side vents and plates
    mouth = ctx.frame((0, -0.965, 0.52), dir=(0, -1, -0.15), w=0.15, h=0.07)
    D.honeycomb(ctx, mouth, cols=5, rows=2, mat="dark")
    for k in range(7):
        x = (k - 3) * 0.02
        ctx.cyl((x, -0.972, 0.545), 0.006, 0.035, r2=0.0006, mat="bone", verts=6, dir=(0, -0.2, -1), name="tooth")
    for s in ctx.sides():
        side = ctx.frame((0.205 * s, -0.8, 0.63), dir=(s, 0, 0), w=0.28, h=0.24)
        D.panelize(ctx, side.sub(-0.45, -0.1, 0.45, 0.45), cols=2, rows=1, mat="primary")
        D.vent(ctx, side.sub(-0.35, -0.45, 0.25, -0.15), slats=4)
        D.cable_bundle(ctx, [(0.12 * s, -0.7, 0.5), (0.1 * s, -0.66, 0.56)], n=2, r=0.008)
        D.rivet_line(ctx, side.at(-0.45, 0.48, 0.006), side.at(0.45, 0.48, 0.006), 6, r=0.006, normal=side.n)
    D.kitbash(ctx, ctx.frame((0, -0.8, 0.465), dir=(0, 0, -1), w=0.28, h=0.22), n=4, seed=7)
