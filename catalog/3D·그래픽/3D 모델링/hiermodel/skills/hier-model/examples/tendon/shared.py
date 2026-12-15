"""Helpers for the tendon example: geometry maths and tempura batter.

Real tempura batter is not a smooth shell: it is a crust of many small irregular lumps with
lacy flakes standing off it (U2 small tier, U4 'how it was made': droplets of batter fried).
So every battered item is a core form plus a cloud of small spheres on its surface.
"""
import math

V = lambda a, b, s=1.0: (a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s)
SUB = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def norm(a):
    l = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def basis(d):
    """Two unit vectors perpendicular to d."""
    d = norm(d)
    ref = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
    u = norm(cross(d, ref))
    return u, cross(d, u)


def _glazed(t, nz, bands, rng):
    """Tare soaks in where it was poured: in bands along the piece, on the upward side."""
    for t0, w in bands:
        if abs(t - t0) < w and nz > 0.05 - 0.3 * (1 - abs(t - t0) / w):
            return True
    return nz > 0.75 and rng.random() < 0.15


def _batter_mat(rng, glazed):
    return "batter_pale" if rng.random() < 0.22 else "batter"


def batter_tube(ctx, a, b, r0, r1, n, bands=((0.3, 0.12), (0.7, 0.1)), blob=(0.0026, 0.0044), flakes=0.12,
                skip_bottom=False):
    """Crust lumps over a tapered tube a (radius r0) -> b (r1), returned as scatter items
    (point, normal, (r, r), material). Fuse them with the core (ctx.texture(..., "fried_batter"))
    so they melt into one craggy crust instead of reading as beads.
    bands: (t, half-width) stretches where tare soaked in (top side)."""
    rng = ctx.rng
    d = SUB(b, a)
    L = math.sqrt(sum(x * x for x in d))
    dn = norm(d)
    u, v = basis(dn)
    items = []
    for k in range(n):
        t = (k + rng.random()) / n
        th = rng.random() * 2 * math.pi
        nrm = tuple(u[i] * math.cos(th) + v[i] * math.sin(th) for i in range(3))
        if skip_bottom and nrm[2] < -0.6:
            continue
        r = r0 + (r1 - r0) * t
        flake = rng.random() < flakes
        x = rng.random()
        size = blob[0] * 0.7 if x < 0.25 else (blob[1] * 1.35 if x > 0.85 else rng.uniform(*blob))
        br = size * (0.45 if flake else 1.0) * (0.75 + 0.25 * r / max(r0, 1e-6))
        off = r + (br * 0.9 if flake else -br * 0.25)
        items.append((V(V(a, dn, t * L), nrm, off), nrm, (br, br), _batter_mat(rng, _glazed(t, nrm[2], bands, rng))))
    return items


def batter_face(ctx, f, n, bands=((0.0, 0.25),), blob=(0.0022, 0.0038), cover=1.0):
    """Crust lumps on a flat face (frame f), as scatter items. bands: (fv, half-width) glazed rows."""
    rng = ctx.rng
    items = []
    m = max(1, int(math.sqrt(n)))
    for k in range(n):
        fu = ((k % m) + rng.random()) / m - 0.5
        fv = ((k // m) % m + rng.random()) / m - 0.5
        fu, fv = fu * cover, fv * cover
        if fu * fu + fv * fv > 0.27:
            continue
        br = rng.uniform(*blob)
        glazed = f.n[2] > 0.2 and any(abs(fv - b0) < w for b0, w in bands)
        items.append((f.at(fu, fv, br * 0.1), tuple(f.n), (br, br), _batter_mat(rng, glazed)))
    return items


def crust(ctx, items, cores=(), name="crust"):
    """Lumps (+ optional core parts) -> one fused tempura crust part."""
    lumps = ctx.scatter(None, 0, shape="sphere", points=items, embed=0.0, jitter=0.15, name="lumps")
    rs = sorted(it[2][1] for it in items)
    return ctx.texture([c for c in cores if c is not None] + [lumps], "fried_batter", name=name,
                       lump=rs[len(rs) // 2])


def batter_mat(p, n, rng):
    """Material for a coat lump. Colour varies in smooth patches (noise over position), not per lump:
    per-lump random colours average out to a dull beige speckle at viewing distance."""
    from mathutils import noise, Vector
    v = noise.noise(Vector(p) / 0.007)
    return "batter_pale" if v > 0.3 else "batter"


def fry(ctx, cores, thickness=0.0011, coverage=0.92, where=None, name="batter", tare=0):
    """Dip vegetable cores in batter (ctx.coat: one continuous thin crust over the whole surface,
    small bare windows where the vegetable shows through). With tare > 0 it also pours a sauce over the top
    (ctx.glaze: a glossy translucent film on upward faces, in patches). tare=0 (default): no sauce."""
    c = ctx.coat(cores, thickness, mat=batter_mat, coverage=coverage, lump=thickness * 1.5, where=where,
                 name=name, max_faces=22000)
    if c is not None and tare:
        ctx.glaze(c, mat="tare", thickness=0.0004, coverage=tare, up=0.35, patch=0.02, name="tare")
    return c


# ------------------------------------------------------------------ layout shared by zones
# rice surface: (r, z) points of the mound's top, centre to the bowl wall
RICE_TOP = [(0.0, 0.082), (0.05, 0.079), (0.074, 0.073), (0.0805, 0.066)]


def rice_z(r):
    for (r0, z0), (r1, z1) in zip(RICE_TOP, RICE_TOP[1:]):
        if r <= r1:
            return z0 + (z1 - z0) * (max(r, r0) - r0) / (r1 - r0)
    return RICE_TOP[-1][1]


def rice_normal(x, y):
    r = math.hypot(x, y)
    e = 0.002
    dz = (rice_z(r + e) - rice_z(max(0.0, r - e))) / (2 * e)
    if r < 1e-6:
        return (0.0, 0.0, 1.0)
    return norm((-dz * x / r, -dz * y / r, 1.0))


# prawn bodies: (front end, middle, tail base); tails continue along the last segment
PRAWNS = [
    ((-0.046, -0.026, 0.084), (-0.032, 0.022, 0.108), (-0.02, 0.07, 0.126)),
    ((0.048, -0.02, 0.085), (0.036, 0.026, 0.112), (0.022, 0.073, 0.134)),
]
PRAWN_R = (0.0135, 0.0125, 0.0095)      # battered radius at the three points (core is smaller)
