"""Liquids on surfaces: pools, runs, beads, hanging drips and droplets whose SHAPE follows the
liquid's viscosity (and a little its surface tension), not only its colour.

    ctx.liquid(onto, at, size, kind="blood")          # or viscosity=2.0 (Pa.s)

What viscosity changes (references/liquids.md has the reasoning and sources):

  low (water 0.001 Pa.s, fresh blood ~0.004)  - spreads thin and wide, ragged many-lobed outline,
      many narrow runs that go far and meander, a round bead at the end of each run; off an
      overhang it breaks into a short teardrop plus separate falling droplets; satellite spatter.
  middle (oil 0.1-0.3, syrup 2)                - fewer, wider runs that stop sooner; smoother edge.
  high (honey 10, slime 30, tar 1e4)          - thick, domed, smooth rounded lobes, short wide
      tongues that sag rather than run; off an overhang it stretches into a long thin thread
      that necks down and ends in a bulb (a rope, not droplets).

Shape is driven by one number v = look viscosity in 0..1 (log scale of Pa.s), so any liquid
between the presets works: viscosity=0.5 gives something between oil and syrup.
"""
import math
import random

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

# kind: (viscosity Pa.s, look v 0..1, material library name, film tension 0..1)
# look v is the log viscosity, nudged by what the eye reads: blood clots and its runs stop and
# bead sooner than water's; slime is shear-thinning and strings like something thicker.
PRESETS = {
    "water":  (0.001, 0.00, "water", 0.9),
    "blood":  (0.004, 0.28, "blood", 0.6),
    "blood_dried": (5.0, 0.70, "blood_dried", 0.3),
    "oil":    (0.25, 0.45, "motor_oil", 0.4),
    "syrup":  (2.0, 0.60, "honey", 0.4),
    "honey":  (10.0, 0.75, "honey", 0.35),
    "slime":  (30.0, 0.85, "slime", 0.5),
    "tar":    (1e4, 1.00, "tar", 0.2),
}


def look_v(viscosity):
    """Look viscosity 0..1 from Pa.s (water 0.001 -> 0, tar 1e4 -> 1)."""
    return min(1.0, max(0.0, (math.log10(max(viscosity, 1e-4)) + 3.0) / 7.0))


# Surface (nearest point / drape with smooth normals) lives in hmlib.surface and is shared with
# ctx.lay_curve / ctx.lay_patch; imported here so `from hmlib.liquid import Surface` keeps working.
from .surface import Surface  # noqa: E402


def _basis(n):
    t1 = n.orthogonal().normalized()
    return t1, n.cross(t1).normalized()


def _noise(rng, k):
    """A smooth periodic random function of angle (sum of k sine lobes)."""
    terms = [(rng.uniform(0.5, 1.0) / (i + 1) ** 0.8, i + 1, rng.uniform(0, 6.283)) for i in range(k)]
    tot = sum(a for a, _, _ in terms)
    return lambda th: sum(a * math.sin(f * th + ph) for a, f, ph in terms) / tot


def _profile(v, x):
    """Film height 0..1 across a run or out to a pool's rim (x 0 centre .. 1 edge): low
    viscosity = flat film with a rounded meniscus, high = a dome."""
    x = min(abs(x), 1.0)
    p = 2.0 + 4.0 * (1.0 - v)          # flat top when runny, dome when thick
    return (1.0 - x ** p) ** (0.35 + 0.3 * v)


# ---------------------------------------------------------------------------------------------
def pool_bmesh(S, c, n, g, R, h, v, rng, sides=40, rings=6):
    """A pool/film patch centred at c: elongated downhill, ragged when runny, lobed when thick."""
    t1, t2 = _basis(n)
    gt = g - n * g.dot(n)
    slope = gt.length
    down = gt.normalized() if slope > 1e-3 else t1
    irr = 0.08 + 0.32 * (1 - v)
    nz = _noise(rng, int(3 + 9 * (1 - v)))
    bm = bmesh.new()
    q0, nq0 = S.drape(c, n, R)
    centre = bm.verts.new(q0 + nq0 * h)
    top = []
    for k in range(1, rings + 1):
        f = k / rings
        ring = []
        for j in range(sides):
            th = 2 * math.pi * j / sides
            d = t1 * math.cos(th) + t2 * math.sin(th)
            r = R * (1 + irr * nz(th))
            r *= 1 + 0.7 * slope * max(0.0, d.dot(down)) * (1 - 0.5 * v)    # sags downhill
            q, nq = S.drape(c + d * (r * f), n, R)
            ring.append(bm.verts.new(q + nq * (h * _profile(v, f))))
        top.append(ring)
    for j in range(sides):
        jj = (j + 1) % sides
        bm.faces.new((centre, top[0][j], top[0][jj])).smooth = True
    for ra, rb in zip(top, top[1:]):
        for j in range(sides):
            jj = (j + 1) % sides
            bm.faces.new((ra[j], rb[j], rb[jj], ra[jj])).smooth = True
    # rim skirt just under the surface closes the solid
    skirt = []
    for vv in top[-1]:
        _, nq = S.nearest(vv.co)
        skirt.append(bm.verts.new(vv.co - (nq or n) * h * 0.4))
    for j in range(sides):
        jj = (j + 1) % sides
        bm.faces.new((top[-1][j], skirt[j], skirt[jj], top[-1][jj])).smooth = True
    bm.faces.new(list(reversed(skirt)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def trace_run(S, p0, g, length, step, meander, rng):
    """Follow gravity over the surface from p0. Returns (points, normals, end) where end is
    'flat' (ran out on level ground), 'drip' (reached an overhang / edge) or 'length'."""
    q, n = S.nearest(p0)
    pts, nrm = [q], [n]
    run = 0.0
    side_ph = rng.uniform(0, 6.28)
    while run < length:
        gt = g - n * g.dot(n)
        if n.dot(g) > 0.35:                       # surface faces down: it hangs and drips here
            return pts, nrm, "drip"
        if gt.length < 0.12:                      # level: the run stops and spreads
            return pts, nrm, "flat"
        d = gt.normalized()
        sd = n.cross(d).normalized()
        d = (d + sd * (meander * math.sin(side_ph + run / max(step * 7, 1e-6)))).normalized()
        p1 = q + d * step
        q1, n1 = S.nearest(p1)
        if q1 is None or (q1 - p1).length > step * 1.2:      # fell off an edge
            return pts, nrm, "drip"
        q, n = q1, n1
        pts.append(q)
        nrm.append(n)
        run += step
    return pts, nrm, "length"


def strip_bmesh(S, pts, nrm, widths, heights, v, n_across=10):
    """A run: a lens-section ribbon laid on the surface along pts (draped across, closed ends)."""
    bm = bmesh.new()
    xs = [-math.cos(math.pi * k / (n_across - 1)) for k in range(n_across)]
    rings = []
    N = len(pts)
    for i in range(N):
        t = (pts[min(i + 1, N - 1)] - pts[max(i - 1, 0)])
        t = t.normalized() if t.length > 1e-9 else Vector((0, 0, -1))
        n = nrm[i]
        side = t.cross(n).normalized()
        w, h = widths[i], heights[i]
        top, bot = [], []
        for x in xs:
            fp = pts[i] + side * (x * w / 2)
            q, nq = S.drape(fp, n, max(w, h) * 2)
            top.append(q + nq * (h * _profile(v, x)))
        for x in xs[::-1][1:-1]:
            fp = pts[i] + side * (x * w / 2 * 0.9)
            q, nq = S.drape(fp, n, max(w, h) * 2)
            bot.append(q - nq * h * 0.4)
        rings.append([bm.verts.new(c) for c in top + bot])
    m = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(m):
            j = (k + 1) % m
            f = bm.faces.new((a[k], a[j], b[j], b[k]))
            f.smooth = True
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def lathe_bmesh(a, axis, prof, sides=14):
    """Surface of revolution along axis from a: prof = [(distance, radius)], ends closed."""
    axis = axis.normalized()
    t1, t2 = _basis(axis)
    bm = bmesh.new()
    rings = []
    for d, r in prof:
        c = a + axis * d
        rings.append([bm.verts.new(c + (t1 * math.cos(2 * math.pi * k / sides) + t2 * math.sin(2 * math.pi * k / sides)) * max(r, 1e-5))
                      for k in range(sides)])
    for ra, rb in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            f = bm.faces.new((ra[k], ra[j], rb[j], rb[k]))
            f.smooth = True
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def drip_profile(L, r0, v):
    """Hanging drip from an edge: low v = short teardrop that pinches off, high v = long thread
    necking to a fine strand and ending in a bulb."""
    out = []
    K = 18
    rb = r0 * (1.05 - 0.35 * v)                   # bulb radius
    for i in range(K + 1):
        u = i / K
        if v < 0.5:                               # teardrop: thin neck then a full round drop
            neck = r0 * (1 - 0.55 * math.sin(math.pi * min(u / 0.55, 1.0)) ** 1.2)
            if u < 0.55:
                r = neck if u > 0.05 else r0
            else:
                k = (u - 0.55) / 0.45
                r = rb * math.sqrt(max(0.0, 1 - (2 * k - 1) ** 2)) + (0.45 * r0 if k < 0.5 else 0) * (1 - 2 * k)
        else:                                     # rope: long strand, slow taper, bulb at the end
            if u < 0.82:
                r = r0 * (0.95 - 0.75 * (u / 0.82) ** 0.6)
            else:
                k = (u - 0.82) / 0.18
                r = max(r0 * 0.2, rb * math.sqrt(max(0.0, 1 - (2 * k - 1) ** 2)))
        out.append((L * u, max(r, r0 * 0.06)))
    out[-1] = (L, 0.0)
    return out


# ---------------------------------------------------------------------------------------------
def pour(ctx, onto, at, size, kind="blood", viscosity=None, amount=1.0, gravity=(0, 0, -1),
         mat=None, runs=None, spatter=None, name="liquid"):
    """See ctx.liquid."""
    if kind not in PRESETS and viscosity is None:
        raise ValueError(f"liquid kind '{kind}': use one of {', '.join(PRESETS)} or give viscosity= (Pa.s)")
    mu, v, lib, tension = PRESETS.get(kind, (viscosity, None, None, 0.5))
    if viscosity is not None:
        v = look_v(viscosity)
    rng = random.Random(ctx.rng.random())
    g = Vector(gravity).normalized()
    own = not isinstance(onto, Surface)
    S = Surface(onto) if own else onto
    parts = []
    try:
        c, n = S.nearest(Vector(at))
        if c is None:
            raise ValueError("liquid(): `onto` has no surface")
        role = ctx._liquid_material(mat, lib)
        a = max(0.2, amount)
        h = size * (0.025 + 0.11 * v) * a ** 0.3          # film thickness
        R = size * (1.0 - 0.35 * v) * a ** 0.5            # runny spreads wider
        parts.append(ctx._make("liquid", pool_bmesh(S, c, n, g, R, h, v, rng), (0, 0, 0), role, 0,
                               name=name + "_pool"))
        # the pool spilling over an edge (table top, the lip of a wound, a scale's rim): hanging
        # drips where the pool's rim reaches a side that faces sideways or down
        t1, t2 = _basis(n)
        edge_pts = []
        for j in range(24):
            th = 2 * math.pi * j / 24
            d = t1 * math.cos(th) + t2 * math.sin(th)
            fp = c + d * (R * 1.05)
            q, nq = S.drape(fp, n, R)
            if q is None:
                continue
            if nq.dot(-g) < 0.3 or (q - fp).length > max(h * 3, R * 0.25):
                q2, _ = S.nearest(c + d * (R * 0.9))
                if q2 is not None and all((q2 - e).length > R * (0.5 + 0.6 * v) for e in edge_pts):
                    edge_pts.append(q2)
        n_edge = max(0, round(len(edge_pts) * (0.9 - 0.5 * v)))
        rng.shuffle(edge_pts)
        for e in edge_pts[:n_edge]:
            r0 = h * (0.9 + 0.8 * v) * rng.uniform(0.8, 1.15)
            Ld = size * (0.12 + 1.6 * v ** 1.4) * rng.uniform(0.7, 1.25)
            parts.append(ctx._make("liquid", lathe_bmesh(e - g * (r0 * 0.3), g, drip_profile(Ld, r0, v)), (0, 0, 0), role, 0,
                                   name=name + "_drip"))
            if v < 0.45:
                z = Ld
                for _ in range(rng.randint(0, 2)):
                    z += r0 * rng.uniform(2.5, 5.0)
                    rr = r0 * rng.uniform(0.45, 0.8)
                    parts.append(ctx._make("liquid", lathe_bmesh(e + g * z, g, [(0, 1e-4), (rr * 0.3, rr * 0.8), (rr, rr), (rr * 1.9, rr * 0.75), (rr * 2.4, 0.0)], 10),
                                           (0, 0, 0), role, 0, name=name + "_drop"))
        # runs downhill
        gt = g - n * g.dot(n)
        n_runs = runs if runs is not None else (round((4.5 - 3.5 * v) * a ** 0.5) if gt.length > 0.15 else 0)
        L = size * (1.0 + 9.0 * (1 - v) ** 1.5) * a ** 0.6
        w0 = size * (0.10 + 0.32 * v)
        down = gt.normalized() if gt.length > 1e-3 else t1
        across = n.cross(down).normalized()
        for k in range(n_runs):
            off = (k - (n_runs - 1) / 2) / max(1, n_runs) * R * 1.3 + rng.uniform(-0.15, 0.15) * R
            p0 = c + across * off + down * (R * 0.6)
            ln = L * rng.uniform(0.45, 1.0)
            pts, nrm, end = trace_run(S, p0, g, ln, max(size * 0.05, w0 * 0.35), 0.07 * (1 - v), rng)
            if len(pts) < 3:
                continue
            N = len(pts)
            wid = [w0 * rng.uniform(0.7, 1.1) * (1 - 0.35 * i / N) for i in range(N)]
            hei = [h * (0.75 + 0.25 * v) * (1 - 0.3 * i / N) for i in range(N)]
            # the front: a bead (runny) or a broad tongue (thick), fatter than the run
            for i in range(max(1, N - 3), N):
                f = (i - (N - 4)) / 3
                wid[i] *= 1 + (0.35 + 0.4 * v) * math.sin(math.pi * min(f, 1.0) * 0.5)
                hei[i] *= 1 + (0.8 - 0.3 * v) * math.sin(math.pi * min(f, 1.0) * 0.5)
            parts.append(ctx._make("liquid", strip_bmesh(S, pts, nrm, wid, hei, v), (0, 0, 0), role, 0,
                                   name=name + "_run"))
            if end == "drip":
                tip = pts[-1] + nrm[-1] * hei[-1] * 0.3
                r0 = wid[-1] * 0.32
                Ld = size * (0.15 + 1.5 * v ** 1.4) * rng.uniform(0.7, 1.2)
                parts.append(ctx._make("liquid", lathe_bmesh(tip, g, drip_profile(Ld, r0, v)), (0, 0, 0), role, 0,
                                       name=name + "_drip"))
                if v < 0.45:                        # runny: drops already broken off, falling
                    z = Ld
                    for j in range(rng.randint(1, 3)):
                        z += r0 * rng.uniform(2.5, 5.0)
                        rr = r0 * rng.uniform(0.45, 0.8)
                        parts.append(ctx._make("liquid", lathe_bmesh(tip + g * z, g, [(0, 1e-4), (rr * 0.3, rr * 0.8), (rr, rr), (rr * 1.9, rr * 0.75), (rr * 2.4, 0.0)], 10),
                                               (0, 0, 0), role, 0, name=name + "_drop"))
        # satellite spatter (runny liquids that hit hard)
        n_sp = spatter if spatter is not None else 0
        for _ in range(n_sp):
            ang = rng.uniform(0, 6.283)
            dist = R * rng.uniform(1.1, 2.2)
            d = t1 * math.cos(ang) + t2 * math.sin(ang)
            q, nq = S.drape(c + d * dist, n, R)
            rr = size * rng.uniform(0.03, 0.08) * (1 - 0.5 * v)
            sp = pool_bmesh(S, q, nq, g, rr, rr * (0.3 + 0.4 * v), v, rng, sides=12, rings=2)
            parts.append(ctx._make("liquid", sp, (0, 0, 0), role, 0, name=name + "_spatter"))
    finally:
        if own:
            S.free()
    return parts
