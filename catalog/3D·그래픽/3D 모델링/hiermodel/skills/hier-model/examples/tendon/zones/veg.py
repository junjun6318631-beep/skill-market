"""Vegetable tempura: kabocha slice, lotus root, half eggplant, shishito, shiitake, kakiage.

Every vegetable is built as its real shape first (core parts), then DIPPED: shared.fry() coats the
whole surface in one thin fused batter crust (ctx.coat). No sauce.
Repeated details (sepals, gill ridges, scoring cuts) are made once and copied (ctx.radial/array)."""
import math

from shared import V, SUB, norm, cross, basis, fry, crust


def kabocha(ctx, c, n):
    f = ctx.frame(c, dir=n, w=0.06, h=0.04)
    outer = [(0.05 * math.sin(math.radians(a)), 0.05 * math.cos(math.radians(a)) - 0.035) for a in range(-48, 49, 8)]
    inner = [(0.03 * math.sin(math.radians(a)), 0.03 * math.cos(math.radians(a)) - 0.035 + 0.006)
             for a in range(48, -49, -12)]
    flesh = ctx.prism(c, outer + inner, 0.009, mat="kabocha", orient=f, name="kabocha")
    skin_o = [(0.0525 * math.sin(math.radians(a)), 0.0525 * math.cos(math.radians(a)) - 0.035) for a in range(-46, 47, 8)]
    skin_i = [(0.0495 * math.sin(math.radians(a)), 0.0495 * math.cos(math.radians(a)) - 0.035) for a in range(46, -47, -8)]
    skin = ctx.prism(c, skin_o + skin_i, 0.0094, mat="kabocha_skin", orient=f, name="kabocha_skin")
    # batter on the flesh only: the dark green skin rim stays visible, as on real kabocha tempura
    arc_c = tuple(c[i] + f.v[i] * -0.035 for i in range(3))
    def off_skin(p, q):
        d = SUB(p, arc_c)
        along = sum(d[i] * f.n[i] for i in range(3))
        return math.sqrt(max(0.0, sum(x * x for x in d) - along * along)) < 0.0475
    fry(ctx, [flesh], thickness=0.0012, coverage=0.9, where=off_skin, name="kabocha_batter")


def renkon(ctx, c, n):
    u, v = basis(n)
    disc = ctx.cyl(c, 0.026, 0.008, mat="renkon", dir=n, verts=40, name="renkon")
    holes = [(0.0, 0.0, 0.0042)] + [(0.0155 * math.cos(k * 2 * math.pi / 7), 0.0155 * math.sin(k * 2 * math.pi / 7), 0.0048)
                                    for k in range(7)]
    hp = []
    for hx, hy, hr in holes:
        p = tuple(c[i] + u[i] * hx + v[i] * hy for i in range(3))
        hp.append((p, hr))
        ctx.cyl(p, hr, 0.0084, mat="renkon_hole", dir=n, verts=12, name="renkon_hole")

    def off_holes(p, nrm):                                # batter everywhere except over the holes
        for q, hr in hp:
            d = SUB(p, q)
            along = sum(d[i] * n[i] for i in range(3))
            if sum(x * x for x in d) - along * along < (hr + 0.0012) ** 2:
                return False
        return True
    fry(ctx, [disc], thickness=0.001, coverage=0.9, where=off_holes, name="renkon_batter")


def eggplant(ctx, base, toward, up):
    """Half a Japanese eggplant, cut lengthwise, cut face down: a teardrop dome of purple skin
    (narrow at the calyx, round at the far end), scored across the skin, green calyx with sepals."""
    d = norm(SUB(toward, base))
    L = 0.078
    path, scales = [], []
    N = 14
    for k in range(N + 1):
        t = k / N
        path.append(V(base, d, t * L))
        # teardrop width: thin neck at the calyx, widest at ~70 %, rounded closed end
        w = 0.0085 + 0.0095 * math.sin(math.pi * min(1.0, t / 0.72) / 2) ** 1.4
        if t > 0.72:
            w *= math.sqrt(max(0.0, 1 - ((t - 0.72) / 0.28) ** 2)) * 0.97 + 0.03
        scales.append((w, w * 0.95))
    dome = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(0, 181, 15)]
    flesh = ctx.loft(path, dome, [(sx * 0.93, sy * 0.9) for sx, sy in scales], mat="eggplant_in", up=up,
                     name="eggplant_flesh")
    skin_prof = dome + [(x * 0.93, y * 0.9) for x, y in dome[::-1]]       # crescent: skin only on the dome
    skin = ctx.loft(path, skin_prof, scales, mat="eggplant", up=up, name="eggplant_skin")
    ctx.texture(skin, "leather_grain", scale=0.0008, strength=0.06)
    # diagonal scoring through the skin (pale flesh shows in the cuts): one cut, arrayed along
    side = norm(cross(d, up))
    nrm = norm(cross(side, d))
    t0 = 0.22
    w0 = scales[int(t0 * N)][1]
    cut = ctx.box(V(V(base, d, t0 * L), nrm, w0 * 0.96), (0.0007, 0.0006, 0.018), mat="eggplant_in",
                  dir=norm(V(side, d, 0.8)), bevel=0, name="score")
    cuts = [cut] + ctx.array([cut], 5, move=tuple(d[i] * 0.0105 + nrm[i] * 0.0012 for i in range(3)))
    # calyx: a cap and five pointed sepals lying back over the skin, made once then copied round
    ctx.cyl(V(base, d, -0.002), 0.0075, 0.006, mat="calyx", dir=d, name="calyx")
    tip = V(V(base, d, 0.016), nrm, 0.0075)
    sepal = ctx.loft([V(base, d, -0.001), V(V(base, d, 0.007), nrm, 0.0082), tip],
                     [(1, 0), (0, 0.35), (-1, 0), (0, -0.35)], [(0.0042, 0.0012), (0.0032, 0.001), (0.0004, 0.0003)],
                     mat="calyx", up=nrm, name="sepal")
    ctx.radial([sepal], 5, axis=d, center=base, angle=150)                # over the dome only (cut face down)
    ctx.cyl(V(base, d, -0.009), 0.0022, 0.01, mat="stem", dir=d, name="eggplant_stem")
        # batter: the cut face and sides are coated; the glossy purple skin on top shows through big windows
    side_or_below = lambda p, q: sum(q[i] * up[i] for i in range(3)) < 0.55
    fry(ctx, [flesh, skin], thickness=0.0009, coverage=0.92, where=side_or_below, name="eggplant_batter", tare=0)
    top = ctx.coat([skin], 0.0006, mat="batter_pale", coverage=0.35, lump=0.0012, noise_scale=0.004,
                   where=lambda p, q: not side_or_below(p, q), name="eggplant_batter_top", max_faces=12000)


def shishito(ctx, pts):
    radii = [0.0055, 0.0062, 0.005, 0.0028]
    cores = [ctx.between(pts[i], pts[i + 1], radii[i], r2=radii[i + 1], mat="shishito", name="shishito")
             for i in range(3)]
    cores.append(ctx.sphere(pts[3], radii[3], mat="shishito", name="shishito_tip"))
    fry(ctx, cores, thickness=0.0009, coverage=0.82, name="shishito_batter")
    dd = norm(SUB(pts[0], pts[1]))
    ctx.cyl(V(pts[0], dd, 0.004), 0.0045, 0.003, mat="stem", dir=dd, name="shishito_cap")
    ctx.cyl(V(pts[0], dd, 0.009), 0.0013, 0.009, mat="stem", dir=dd, name="shishito_stem")


def shiitake(ctx, c, n):
    cap = ctx.lathe(c, [(0.0, 0.0), (0.021, 0.0), (0.0215, 0.002), (0.018, 0.007), (0.01, 0.0105), (0.0, 0.0115)],
                    mat="shiitake", dir=n, verts=36, name="shiitake_cap")
    ctx.texture(cap, "mushroom_cap", strength=0.0012, scale=0.008)
    gills = ctx.lathe(V(c, n, -0.0012), [(0.0, 0.0), (0.0195, 0.0), (0.0195, 0.0014), (0.0, 0.0014)], mat="gills",
                      dir=n, verts=36, name="shiitake_gills")
    u, v = basis(n)
    # one gill ridge, copied round the stem
    ridge = ctx.between(V(V(c, n, -0.0014), u, 0.006), V(V(c, n, -0.0014), u, 0.018), 0.0006, mat="gills",
                        verts=6, name="gill")
    ridges = [ridge] + ctx.radial([ridge], 12, axis=n, center=c)
    top = V(c, n, 0.0112)
    for a in (0.0, 90.0):                                 # cross cut on the cap (classic decoration)
        ctx.box(top, (0.016, 0.0016, 0.0012), mat="gills", dir=n, spin=a, bevel=0, name="cap_cut")
    # shiitake is battered on the gill side; the cap stays mostly bare and brown
    fry(ctx, [gills, cap] + ridges, thickness=0.001, coverage=0.9,
        where=lambda p, nrm: sum(nrm[i] * n[i] for i in range(3)) < 0.35, name="shiitake_batter", tare=0)


def kakiage(ctx, c, R):
    """Mixed fritter: a loose dome of thin vegetable strips held together by lacy batter."""
    rng = ctx.rng
    for k in range(48):
        a = rng.random() * 2 * math.pi
        rr = R * math.sqrt(rng.random())
        h = 0.018 * (1 - (rr / R) ** 2) * rng.uniform(0.6, 1.0)
        p = (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2] + h)
        b = rng.random() * 2 * math.pi
        dd = norm((math.cos(b), math.sin(b), rng.uniform(-0.5, 0.5)))
        mat = "onion" if k % 3 else ("carrot" if k % 2 else "mitsuba")
        ctx.box(p, (0.0026, 0.0014 if mat == "onion" else 0.0022, rng.uniform(0.02, 0.036)), mat=mat, dir=dd,
                spin=rng.uniform(0, 180), bevel=0.0005, name="strip")
    items = []
    for k in range(170):
        a = rng.random() * 2 * math.pi
        rr = R * 1.05 * math.sqrt(rng.random())
        h = 0.019 * (1 - (rr / (R * 1.05)) ** 2) * rng.uniform(0.3, 1.05)
        p = (c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2] + h)
        up = h > 0.012 and rng.random() < 0.45
        mat = "batter_pale" if rng.random() < 0.3 else "batter"
        r = rng.uniform(0.0018, 0.004)
        items.append((p, (0, 0, 1), (r, r), mat))
    lace = crust(ctx, items, name="kakiage_lace")


def build(ctx):
    # pieces that lie directly on the rice are built roughly in place, then dropped onto the rice
    # surface (zone rests_on rice): they sink in a few mm, as tempura settles into hot rice
    with ctx.group() as g:
        kakiage(ctx, (0.004, -0.018, 0.082), 0.032)
    ctx.place_on(g, sink=0.004)
    with ctx.group() as g:
        eggplant(ctx, (0.02, -0.066, 0.088), (0.07, -0.02, 0.1), norm((0.2, -0.45, 1.0)))
    ctx.place_on(g, sink=0.003)
    with ctx.group() as g:
        shiitake(ctx, (0.063, 0.006, 0.091), norm((0.6, -0.3, 1.0)))
    ctx.place_on(g, sink=0.002)
    # these lean on the kakiage and the bowl wall: placed by hand
    kabocha(ctx, (-0.052, -0.012, 0.1), norm((-0.45, -1.0, 0.7)))
    renkon(ctx, (-0.03, -0.052, 0.094), norm((-0.25, -1.0, 0.9)))
    shishito(ctx, [(-0.014, -0.03, 0.11), (0.0, -0.026, 0.114), (0.016, -0.025, 0.113), (0.028, -0.029, 0.11)])
