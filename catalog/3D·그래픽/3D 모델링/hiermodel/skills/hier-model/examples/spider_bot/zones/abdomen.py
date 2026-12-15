"""Rear body (opisthosoma): a tilted ovoid of overlapping segment bands, dorsal plates and spines,
vents and coolant tanks on the sides, a ribbed pedicel and three spinnerets at the rear."""
import math

from hmlib import detail as D

AX = (0.0, 1.0, 0.15)                       # body axis, tilted up toward the rear
_l = math.sqrt(sum(c * c for c in AX))
AX = tuple(c / _l for c in AX)
C0 = (0.0, 0.2, 0.62)                       # axis start (front of the abdomen)
PROF = [(0.08, 0.0), (0.2, 0.08), (0.36, 0.25), (0.42, 0.48), (0.40, 0.7), (0.32, 0.92), (0.18, 1.05), (0.0, 1.09)]


def on_axis(t):
    return tuple(C0[i] + AX[i] * t for i in range(3))


def radius(t):
    for (r0, z0), (r1, z1) in zip(PROF, PROF[1:]):
        if z0 <= t <= z1:
            return r0 + (r1 - r0) * (t - z0) / (z1 - z0)
    return 0.0


def around(t, deg, extra=0.0):
    """Point on the shell surface at axis position t, angle deg (0 = top, +90 = left side)."""
    a = math.radians(deg)
    up = (0.0, -AX[2], AX[1])               # top direction, perpendicular to the axis
    side = (1.0, 0.0, 0.0)
    n = tuple(up[i] * math.cos(a) + side[i] * math.sin(a) for i in range(3))
    r = radius(t) + extra
    c = on_axis(t)
    return tuple(c[i] + n[i] * r for i in range(3)), n


def build(ctx):
    # 1. primary form: the shell
    ctx.lathe(C0, PROF, mat="primary", dir=AX, name="shell")

    # 2. segment bands (overlapping armour rings) with rivets on two of them
    ts = [0.18, 0.3, 0.42, 0.54, 0.66, 0.78, 0.9]
    for t in ts:
        ctx.torus(on_axis(t), radius(t) + 0.004, 0.013, mat="dark", dir=AX, name="band")
    for t in (0.42, 0.66):
        a, _ = around(t, -60, 0.012)
        b, _ = around(t, 60, 0.012)
        top, n = around(t, 0, 0.014)
        D.rivet_line(ctx, a, top, 5, r=0.006, normal=n)
        D.rivet_line(ctx, top, b, 5, r=0.006, normal=n)

    # 3. dorsal and flank plates between the bands, layered like chitin tergites (U8)
    plates = []
    for k in range(len(ts) - 1):
        t = (ts[k] + ts[k + 1]) / 2
        span = (ts[k + 1] - ts[k]) * 0.85
        for deg in (-96, -48, 0, 48, 96):
            if k == 3 and deg == 48:
                plates.append((t, deg, span, True))      # the missing plate (damage)
                continue
            plates.append((t, deg, span, False))
    for t, deg, span, missing in plates:
        p, n = around(t, deg, 0.012)
        f = ctx.frame(p, dir=n, w=0.2, h=span)
        if missing:
            D.truss(ctx, around(t - span / 2, deg, 0.0)[0], around(t + span / 2, deg, 0.0)[0], width=0.05, n=4)
            continue
        w = 0.22 * radius(t) / 0.42
        pl = ctx.box(p, (w, span, 0.022), mat="secondary" if deg == 0 else "primary", taper=(0.85, 0.75), orient=f,
                     name="tergite")
        if deg == 0:                         # two bolts holding each dorsal plate
            top = ctx.face(pl, "+Z")
            D.bolts(ctx, top, 2, 1, margin=0.2, r=0.007)
    for k, t in enumerate(ts):               # dorsal spines on the ridge
        p, n = around(t, 0, 0.02)
        d = tuple(n[i] + AX[i] * 0.7 for i in range(3))
        ln = 0.09 if 2 <= k <= 4 else 0.06
        ctx.cyl(tuple(p[i] + d[i] * ln * 0.4 for i in range(3)), 0.011, ln, r2=0.001, mat="metal", verts=6, dir=d,
                name="spine")

    # 4. flanks: cooling vents and coolant tanks piped forward to the waist (function clusters)
    for s in ctx.sides():
        for t in (0.45, 0.65):
            p, n = around(t, 90 * s, 0.01)
            D.vent(ctx, ctx.frame(p, dir=n, w=0.13, h=0.09), slats=4)
        tp, n = around(0.56, 125 * s, 0.07)
        D.tank(ctx, tp, AX, 0.05, 0.26, straps=2)
        a = tuple(tp[i] - AX[i] * 0.14 for i in range(3))
        D.pipe(ctx, [a, (0.16 * s, 0.24, 0.5), (0.06 * s, 0.16, 0.56)], r=0.012)
        D.indicator_row(ctx, ctx.frame(around(0.3, 70 * s, 0.01)[0], dir=around(0.3, 70 * s)[1], w=0.12, h=0.05),
                        n=3, mats=("glow",))

    # 5. pedicel: the narrow ribbed waist joining the front body
    w = ctx.anchor("waist")
    ctx.between(w, on_axis(0.02), 0.05, mat="dark", name="pedicel")
    for k in range(4):
        q = tuple(w[i] + (on_axis(0.02)[i] - w[i]) * (0.15 + 0.23 * k) for i in range(3))
        ctx.tube(q, 0.07, 0.05, 0.016, mat="metal", dir=AX, name="pedicel_ring")
    for s in ctx.sides():
        D.cable_bundle(ctx, [(0.06 * s, 0.16, 0.66), (0.09 * s, 0.2, 0.74), around(0.12, 40 * s, 0.01)[0]], n=3,
                       r=0.007)

    # 6. spinnerets at the rear, pointing back and down
    end = on_axis(1.06)
    for k, (dx, dz) in enumerate(((-0.05, -0.03), (0.05, -0.03), (0.0, -0.08))):
        base = (end[0] + dx, end[1] - 0.02, end[2] + dz)
        d = (dx * 2, 1.0, -0.6)
        ctx.lathe(base, [(0.028, 0.0), (0.024, 0.04), (0.012, 0.08), (0.006, 0.09)], mat="metal", dir=d,
                  name="spinneret")
        ctx.tube(base, 0.034, 0.024, 0.014, mat="dark", dir=d, name="spinneret_ring")

    # hydraulics driving the spinnerets, and short spines along the flanks
    blk = tuple(end[i] - AX[i] * 0.12 for i in range(3))
    blk = (blk[0], blk[1], blk[2] - 0.12)
    ctx.box(blk, (0.12, 0.08, 0.06), mat="dark", rot=(-20, 0, 0), name="spin_block")
    for s in ctx.sides():
        D.piston(ctx, (blk[0] + 0.04 * s, blk[1], blk[2] - 0.02), (end[0] + 0.05 * s, end[1] - 0.03, end[2] - 0.05),
                 r=0.01, mat="metal", rod_mat="metal")
        for t in (0.35, 0.55, 0.75):
            p, n = around(t, 72 * s, 0.015)
            d = tuple(n[i] + AX[i] * 0.6 for i in range(3))
            ctx.cyl(tuple(p[i] + d[i] * 0.02 for i in range(3)), 0.008, 0.05, r2=0.0008, mat="metal", verts=6,
                    dir=d, name="spine")

    # 7. underside machinery
    up, n = around(0.5, 180, 0.0)
    D.kitbash(ctx, ctx.frame(up, dir=n, w=0.22, h=0.3), n=5, seed=11)
