"""Shapes laid ON a surface: ridges, grooves-as-bands, straps, seams, veins, scars, decals, plates,
emblems that follow the real faces of other parts instead of floating over them or sinking in.

    S = ctx.surface(parts)                     # build once, reuse for many calls, S.free() after
    ctx.lay_curve(S, pts, width=0.02, height=0.006, profile="ridge", mat="vein")
    ctx.lay_patch(S, at, size=0.15, shape="hex", height=0.01, profile="flat", mat="metal")
    for p, n in ctx.drape_points(S, pts, step=0.05): ...   # points on the surface + normals

Why: a curve lofted through a few points cuts the chords between them, so on a curved or
billowing surface it dips under the skin and looks broken (a vein that vanishes into a wing
membrane), or lifts off it. Here the path is resampled densely and every sample AND every vertex
across the width is dropped onto the surface along its local normal, so the base hugs the faces
everywhere; the shape is then raised along the surface normal by its profile and sunk a little
below it (`sink`) so no gap shows at the edges.
"""
import math

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc


class Surface:
    """Nearest point / ray hits on a set of parts, with interpolated outward normals. Build one
    and pass it as `onto` to many lay_* or liquid calls over the same body (call .free() after)."""

    def __init__(self, parts, smooth_deg=35.0):
        import bpy
        sb = bmesh.new()
        dg = bpy.context.evaluated_depsgraph_get()       # once: each call re-evaluates the scene
        for ob in parts:
            if ob.type != "MESH":
                continue
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            n0 = len(sb.verts)
            sb.from_mesh(me)
            ev.to_mesh_clear()
            sb.verts.ensure_lookup_table()
            mw = ev.matrix_world                         # evaluated: right after a move too
            for v in sb.verts[n0:]:
                v.co = mw @ v.co
        bmesh.ops.recalc_face_normals(sb, faces=sb.faces)
        sb.normal_update()
        sb.faces.ensure_lookup_table()
        if not sb.faces:
            sb.free()
            raise ValueError("surface: the parts have no faces")
        self.bm = sb
        self.tree = BVHTree.FromBMesh(sb)
        # corner normals with auto smooth: average only the faces round a vertex that are within
        # `smooth_deg` of this face, so curved skin reads smooth and a box's faces stay flat.
        # Computed lazily for the faces a call touches: a creature's scales are 100k+ faces.
        self.cs = math.cos(math.radians(smooth_deg))
        self.corner = {}

    def _corners(self, idx):
        cn = self.corner.get(idx)
        if cn is None:
            f = self.bm.faces[idx]
            fn = f.normal
            cn = []
            for v in f.verts:
                acc = Vector((0, 0, 0))
                for lf in v.link_faces:
                    if lf.normal.dot(fn) >= self.cs:
                        acc += lf.normal * lf.calc_area()
                cn.append(acc.normalized() if acc.length > 1e-12 else fn.copy())
            self.corner[idx] = cn
        return cn

    def _n(self, q, idx):
        f = self.bm.faces[idx]
        w = poly_3d_calc([v.co for v in f.verts], q)
        n = Vector((0, 0, 0))
        for c, k in zip(self._corners(idx), w):
            n += c * k
        return n.normalized() if n.length > 1e-8 else f.normal.copy()

    def nearest(self, p):
        q, _, idx, d = self.tree.find_nearest(Vector(p))
        if q is None:
            return None, None
        return q, self._n(q, idx)

    def drape(self, p, n, reach):
        """The surface under p seen along -n (falls back to the nearest point)."""
        p, n = Vector(p), Vector(n)
        hit, _, idx, _ = self.tree.ray_cast(p + n * reach, -n, reach * 2)
        if hit is None:
            return self.nearest(p)
        return hit, self._n(hit, idx)

    def free(self):
        self.bm.free()


# ---------------------------------------------------------------------------------------------
PROFILES = {
    # height 0..1 across the width, x = -1 .. 1 (0 = centre line)
    "ridge": lambda x: (1.0 - x * x) ** 0.6,                 # vein, seam, weld bead, raised scar
    "round": lambda x: math.sqrt(max(0.0, 1.0 - x * x)),     # cable, pipe half, rope laid on
    "flat":  lambda x: min(1.0, (1.0 - abs(x)) / 0.22),      # strap, band, trim, panel strip
    "peak":  lambda x: 1.0 - abs(x),                         # crease, keel, sharp ridge
}
PATCH_PROFILES = {
    # height 0..1 from the centre (r = 0) to the rim (r = 1)
    "flat": lambda r: min(1.0, (1.0 - r) / 0.18),            # plate, badge, decal, patch
    "dome": lambda r: math.sqrt(max(0.0, 1.0 - r * r)),      # blister, wart, boss, gem
    "cone": lambda r: 1.0 - r,                               # stud, nub
    "lens": lambda r: (1.0 - r * r) ** 0.6,                  # scar, puddle-like film
}


def _profile(table, p):
    if callable(p):
        return p
    if p not in table:
        raise ValueError(f"profile '{p}': use one of {', '.join(table)} or a function")
    return table[p]


def _resolve(onto):
    """(Surface, own?) from parts or a Surface."""
    if isinstance(onto, Surface):
        return onto, False
    if hasattr(onto, "tree") and hasattr(onto, "drape"):      # a liquid.Surface from older code
        return onto, False
    return Surface(list(onto)), True


def catmull_rom(pts, step):
    """Points along a Catmull-Rom spline through pts, about `step` apart (ends kept)."""
    P = [Vector(p) for p in pts]
    if len(P) < 2:
        return P
    out = [P[0].copy()]
    ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n = max(1, int(math.ceil((p2 - p1).length / max(step, 1e-5))))
        for k in range(1, n + 1):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    return out


def drape_path(S, pts, step, up=None, reach=None):
    """[(point, normal)] along pts resampled every `step`, each dropped onto S along the current
    normal; normals keep one side (the side `up` points to, or the side the first point is on)."""
    dense = catmull_rom(pts, step)
    q0, n0 = S.nearest(dense[0])
    if q0 is None:
        raise ValueError("surface: nothing to lay on")
    # side: `up` if given, else the outward side of the face nearest the first point (faces are
    # oriented outward, so this is right whether the point is above the skin or a little inside
    # a thin sheet; the offset p - q is not: inside a sheet it points to the far side)
    if up is not None and n0.dot(Vector(up)) < 0:
        n0 = -n0
    cur = n0
    reach = reach or max(step * 4, 0.05)
    out = []
    for p in dense:
        q, n = S.drape(p, cur, reach)
        if q is None:
            continue
        if n.dot(cur) < 0:
            n = -n
        out.append((q, n))
        cur = n
    return out


def _frames(path):
    """tangent and side vectors along a draped path."""
    T = []
    for i, (q, n) in enumerate(path):
        a = path[max(i - 1, 0)][0]
        b = path[min(i + 1, len(path) - 1)][0]
        t = b - a
        t = t - n * t.dot(n)
        if t.length < 1e-9:
            t = T[-1][0] if T else n.orthogonal()
        t.normalize()
        T.append((t, n.cross(t).normalized()))
    return T


def lay_curve_bmesh(S, pts, width, height, profile="ridge", taper=(1.0, 1.0), fade=0.15,
                    step=None, up=None, sink=None, cross=5):
    """bmesh of a band/ridge whose base follows S along pts (see module doc)."""
    prof = _profile(PROFILES, profile)
    step = step or max(width * 1.5, 0.008)        # samples along: enough to follow the faces
    path = drape_path(S, pts, step, up, reach=max(width * 6, step * 4, 0.03))
    if len(path) < 2:
        raise ValueError("lay_curve(): the path does not reach the surface")
    fr = _frames(path)
    m = len(path)
    # arc length for taper and fades
    L = [0.0]
    for i in range(1, m):
        L.append(L[-1] + (path[i][0] - path[i - 1][0]).length)
    tot = max(L[-1], 1e-6)
    sink = height * 0.35 if sink is None else sink
    xs = [-1 + 2 * k / (cross - 1) for k in range(cross)]
    bm = bmesh.new()
    top, bot = [], []
    for i, ((q, n), (t, b)) in enumerate(zip(path, fr)):
        f = L[i] / tot
        s = taper[0] + (taper[1] - taper[0]) * f
        if fade > 0:                                   # ends run out into the surface
            e = min(f, 1 - f) / fade
            if e < 1.0:
                s *= 0.12 + 0.88 * (e * e * (3 - 2 * e))
        w, h = width * 0.5 * s, height * s
        rt, rb = [], []
        for x in xs:
            g = q + b * (x * w)
            bq, bn = S.drape(g, n, max(w * 3, h * 4, 0.01))
            if bq is None:
                bq, bn = g, n
            if bn.dot(n) < 0:
                bn = -bn
            rt.append(bm.verts.new(bq + bn * (h * prof(x))))
            rb.append(bm.verts.new(bq - bn * (sink * s if sink else 0.0)))
        top.append(rt)
        bot.append(rb)
    for i in range(m - 1):
        for k in range(cross - 1):
            bm.faces.new((top[i][k], top[i][k + 1], top[i + 1][k + 1], top[i + 1][k]))
            bm.faces.new((bot[i][k], bot[i + 1][k], bot[i + 1][k + 1], bot[i][k + 1]))
        for k, a in ((0, 1), (cross - 1, -1)):        # side walls
            v = (top[i][k], top[i + 1][k], bot[i + 1][k], bot[i][k])
            bm.faces.new(v if a > 0 else v[::-1])
    bm.faces.new(top[0][::-1] + bot[0])               # end caps
    bm.faces.new(top[-1] + bot[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces:
        fc.smooth = True
    return bm


def outline(shape, sides=32, points=5, inner=0.45):
    """2D outline (unit size) for lay_patch: circle, ellipse(=circle, scale it), square/rect,
    hex, oct, tri, diamond, star, or a list of (u, v) points around the centre."""
    if not isinstance(shape, str):
        return [(float(u), float(v)) for u, v in shape]
    if shape in ("circle", "ellipse"):
        return [(math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    reg = {"tri": 3, "diamond": 4, "hex": 6, "oct": 8}
    if shape in reg:
        nn = reg[shape]
        return [(math.cos(2 * math.pi * k / nn + math.pi / 2), math.sin(2 * math.pi * k / nn + math.pi / 2))
                for k in range(nn)]
    if shape in ("square", "rect"):
        return [(1, -1), (1, 1), (-1, 1), (-1, -1)]
    if shape == "star":
        return [((1 if k % 2 == 0 else inner) * math.cos(math.pi * k / points + math.pi / 2),
                 (1 if k % 2 == 0 else inner) * math.sin(math.pi * k / points + math.pi / 2))
                for k in range(points * 2)]
    raise ValueError(f"lay_patch(): unknown shape '{shape}'")


def _densify(poly, seg):
    out = []
    for i in range(len(poly)):
        a, b = Vector(poly[i]), Vector(poly[(i + 1) % len(poly)])
        n = max(1, int(math.ceil((b - a).length / seg)))
        out += [a.lerp(b, k / n) for k in range(n)]
    return out


def lay_patch_bmesh(S, at, size, shape="circle", height=0.005, profile="flat", rot=0.0, dir=None,
                    up=None, sink=None, rings=6, scale=(1.0, 1.0)):
    """bmesh of a plate/decal/blister/scar outline laid on S at `at` (see module doc)."""
    prof = _profile(PATCH_PROFILES, profile)
    c, n0 = S.nearest(Vector(at))
    if c is None:
        raise ValueError("lay_patch(): nothing to lay on")
    if up is not None and n0.dot(Vector(up)) < 0:        # else: the nearest face's outward side
        n0 = -n0
    if dir is not None:
        t1 = Vector(dir) - n0 * Vector(dir).dot(n0)
        t1 = t1.normalized() if t1.length > 1e-6 else n0.orthogonal().normalized()
    else:
        t1 = n0.orthogonal().normalized()
    t2 = n0.cross(t1).normalized()
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    t1, t2 = t1 * cr + t2 * sr, t2 * cr - t1 * sr
    ol = outline(shape)
    ol = _densify([(u * scale[0], v * scale[1]) for u, v in ol], 2.0 * math.pi / 40)
    sink = height * 0.35 if sink is None else sink
    reach = max(size * 2, height * 6, 0.02)
    bm = bmesh.new()

    def put(u, v, r):
        g = c + (t1 * u + t2 * v) * size
        q, nq = S.drape(g, n0, reach)
        if q is None:
            q, nq = g, n0
        if nq.dot(n0) < 0:
            nq = -nq
        return bm.verts.new(q + nq * (height * prof(r))), bm.verts.new(q - nq * sink)

    ct, cb = put(0.0, 0.0, 0.0)
    T, B = [], []
    for k in range(1, rings + 1):
        r = k / rings
        rt, rb = [], []
        for p in ol:
            a, b = put(p.x * r, p.y * r, r)
            rt.append(a)
            rb.append(b)
        T.append(rt)
        B.append(rb)
    m = len(ol)
    # the rim wall gets its own vertices so smooth shading does not bend the top's edge normals
    # down the wall (that reads as a pyramid on a flat plate)
    WT = [bm.verts.new(v.co) for v in T[-1]]
    WB = [bm.verts.new(v.co) for v in B[-1]]
    for j in range(m):
        j2 = (j + 1) % m
        bm.faces.new((ct, T[0][j], T[0][j2]))
        bm.faces.new((cb, B[0][j2], B[0][j]))
        for k in range(rings - 1):
            bm.faces.new((T[k][j], T[k + 1][j], T[k + 1][j2], T[k][j2]))
            bm.faces.new((B[k][j], B[k][j2], B[k + 1][j2], B[k + 1][j]))
        bm.faces.new((WT[j], WB[j], WB[j2], WT[j2]))                # rim wall
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for fc in bm.faces:
        fc.smooth = True                                 # flat shading shows the facets under it
    return bm
