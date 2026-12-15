"""Front body (prosoma): carapace dome with radial ribs, eight leg sockets, sternum and machinery."""
import math

from hmlib import detail as D
from shared import LEGS


def build(ctx):
    # 1. primary forms: dark frame core, chitin carapace dome, sternum plate underneath
    ctx.box((0, -0.25, 0.6), (0.5, 0.7, 0.24), mat="dark", taper=(0.86, 0.82), name="core")
    top = 0.66
    ctx.lathe((0, -0.27, top), [(0.335, 0.0), (0.33, 0.05), (0.29, 0.11), (0.2, 0.16), (0.0, 0.185)],
              mat="primary", name="carapace")
    stern = ctx.box((0, -0.27, 0.45), (0.38, 0.56, 0.05), mat="secondary", name="sternum")

    # 2. radial ribs from the central pit, like a real spider carapace (U4: grown structure)
    def dome_z(r):
        prof = [(0.0, 0.185), (0.2, 0.16), (0.29, 0.11), (0.33, 0.05)]
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            if r0 <= r <= r1:
                return top + z0 + (z1 - z0) * (r - r0) / (r1 - r0)
        return top + 0.05
    for k in range(10):
        a = math.radians(k * 36 + 18)
        c, s = math.cos(a), math.sin(a)
        p0 = (0.07 * c, -0.27 + 0.07 * s, dome_z(0.07) + 0.004)
        p1 = (0.3 * c, -0.27 + 0.3 * s, dome_z(0.3) + 0.004)
        ctx.between(p0, p1, 0.011, mat="secondary", name="rib")
    ctx.torus((0, -0.27, top + 0.186), 0.045, 0.01, mat="dark", name="fovea_ring")
    ctx.sphere((0, -0.27, top + 0.18), 0.03, mat="dark", name="fovea")
    for k in range(5):                       # dorsal spikes, leaning back
        y = -0.47 + k * 0.05
        ctx.cyl((0, y, dome_z(abs(y + 0.27)) + 0.022), 0.009, 0.05, r2=0.0008, mat="metal", verts=6,
                dir=(0, 0.6, 1), name="spike")

    # 3. leg sockets: collar, bolt ring, ball, a guard plate and a short piston each
    for side in ctx.sides():
        for n, ((hx, hy, hz), head, _) in LEGS.items():
            hip = (hx * side, hy, hz)
            a = math.radians(head)
            out = (math.cos(a) * side, math.sin(a), 0.0)
            ctx.tube(hip, 0.09, 0.066, 0.05, mat="metal", dir=out, name="socket")
            D.bolt_ring(ctx, (hip[0] - out[0] * 0.026, hip[1] - out[1] * 0.026, hip[2]), out, 0.078, 6, r=0.007)
            ctx.sphere((hip[0] - out[0] * 0.03, hip[1] - out[1] * 0.03, hip[2]), 0.055, mat="dark", name="socket_ball")
            g = ctx.frame((hip[0] - out[0] * 0.04, hip[1] - out[1] * 0.04, hip[2] + 0.1), dir=(out[0] * 0.5, out[1] * 0.5, 1),
                          w=0.12, h=0.1)
            ctx.box(g.center, (0.13, 0.1, 0.022), mat="primary", taper=(0.8, 0.8), orient=g, name="socket_guard")
            D.piston(ctx, (hip[0] * 0.55, hip[1], 0.47), (hip[0] - out[0] * 0.02, hip[1] - out[1] * 0.02, hip[2] - 0.06),
                     r=0.012, mat="metal", rod_mat="metal")
        # side skirt plates between the sockets
        for y0, y1 in ((-0.6, -0.45), (-0.43, -0.29), (-0.27, -0.13), (-0.11, 0.06)):
            f = ctx.frame((0.255 * side, (y0 + y1) / 2, 0.52), dir=(side, 0, -0.35), w=y1 - y0, h=0.08)
            ctx.box(f.center, (y1 - y0, 0.07, 0.018), mat="secondary", taper=(0.85, 0.8), orient=f, name="skirt")
        D.rivet_line(ctx, (0.27 * side, -0.6, 0.49), (0.27 * side, 0.05, 0.49), 8, r=0.006, normal=(side, 0, -0.3))
        # cables from the front sockets back to the waist
        D.cable_bundle(ctx, [(0.2 * side, -0.48, 0.5), (0.24 * side, -0.2, 0.47), (0.12 * side, 0.1, 0.55)], n=2,
                       r=0.008)

    # 4. underside machinery, clustered so it reads as components (R3)
    under = ctx.face(stern, "-Z")
    D.layered_plates(ctx, under.sub(-0.4, -0.45, 0.4, 0.1), layers=3, mats=("dark", "secondary"))
    D.kitbash(ctx, under.sub(-0.45, 0.15, 0.45, 0.48), n=5, seed=3)
    D.vent(ctx, ctx.frame((0, -0.08, 0.425), dir=(0, 0, -1), w=0.14, h=0.08), slats=4)

    # 5. neck and waist collars (connections to the head and the abdomen)
    neck = ctx.anchor("neck")
    ctx.tube(neck, 0.14, 0.1, 0.04, mat="metal", dir=(0, -1, 0), name="neck_collar")
    D.bolt_ring(ctx, (neck[0], neck[1] - 0.022, neck[2]), (0, -1, 0), 0.12, 8, r=0.007)
    waist = ctx.anchor("waist")
    ctx.tube((waist[0], waist[1] - 0.02, waist[2]), 0.11, 0.07, 0.04, mat="metal", dir=(0, 1, 0), name="waist_collar")
    D.bolt_ring(ctx, (waist[0], waist[1], waist[2]), (0, 1, 0), 0.09, 8, r=0.006)

    # 6. damage: one carapace patch torn away, the frame truss visible underneath (asymmetry)
    D.truss(ctx, (0.1, -0.12, 0.79), (0.22, -0.2, 0.74), width=0.04, n=4, mat="dark")
    ctx.box((0.16, -0.16, 0.775), (0.07, 0.05, 0.01), mat="accent", taper=(0.7, 0.9), rot=(10, -25, 30), name="rust")
