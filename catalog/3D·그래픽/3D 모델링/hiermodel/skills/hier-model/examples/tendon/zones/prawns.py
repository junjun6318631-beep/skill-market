"""Two prawn tempura: a craggy fused batter crust over each body and a bare red tail fan.

Texture method (references/textures.md): batter is a FUSE texture - ~170 lumps per prawn are
scattered as one part, fused with the core into a single crust, then noise-displaced."""
import math

from shared import PRAWNS, PRAWN_R, V, SUB, norm, cross, batter_tube, crust


def build(ctx):
    rng = ctx.rng
    for (a, m, b), side in zip(PRAWNS, (-1, 1)):
        r0, r1, r2 = PRAWN_R
        cores = [ctx.between(a, m, r0 * 0.8, r2=r1 * 0.8, mat="batter", name="core"),
                 ctx.between(m, b, r1 * 0.8, r2=r2 * 0.74, mat="batter", name="core"),
                 ctx.sphere(a, r0 * 0.78, mat="batter", name="core_end")]
        items = batter_tube(ctx, a, m, r0 * 0.8, r1 * 0.8, 100, bands=((0.55, 0.25),), blob=(0.0024, 0.0042))
        items += batter_tube(ctx, m, b, r1 * 0.8, r2 * 0.74, 75, bands=((0.35, 0.2),), blob=(0.0022, 0.0038))
        cr = crust(ctx, items, cores, name="prawn_crust")
        # tail: last shell segment bare (red), then a fan of five blades with darker edges
        d = norm(SUB(b, m))
        seg_end = V(b, d, 0.008)
        ctx.between(V(b, d, -0.004), seg_end, 0.0058, r2=0.0046, mat="shrimp", name="tail_shell")
        across = norm(cross(d, (0, 0, 1)))
        fan_n = norm(cross(d, across))
        blade = [(0.0, 0.0), (0.0035, 0.004), (0.0048, 0.012), (0.0042, 0.019), (0.0018, 0.0225), (-0.0018, 0.0225),
                 (-0.0042, 0.019), (-0.0048, 0.012), (-0.0035, 0.004)]
        for k, ang in enumerate((-30, -14, 0, 14, 30)):
            dd = tuple(d[i] * math.cos(math.radians(ang)) + across[i] * math.sin(math.radians(ang)) for i in range(3))
            base = V(seg_end, dd, -0.001)
            cf = ctx.frame(base, dir=fan_n, w=0.01, h=0.02)
            spin = math.degrees(math.atan2(sum(dd[i] * cf.u[i] for i in range(3)), sum(dd[i] * cf.v[i] for i in range(3))))
            ctx.prism(base, blade, 0.0011 + 0.0003 * (k == 2), mat="shrimp", orient=cf, spin=-spin, bevel=0,
                      name="tail_blade")
            tip = [(x * 0.9, y) for x, y in blade if y > 0.012]
            ctx.prism(V(base, fan_n, 0.0004), tip, 0.0012, mat="shrimp_tip", orient=cf, spin=-spin, bevel=0,
                      name="tail_edge")
