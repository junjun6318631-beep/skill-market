"""Zone-to-zone awareness (runs inside Blender).

Neighbour surfaces: a zone that declares  "rests_on": ["rice"]  is built after rice, and can
ray-cast rice's surface proxy:

    hit = ctx.surface_top(x, y)              # (point, normal) of the topmost surface, or None
    hit = ctx.surface_below(p)               # first surface straight below p
    ctx.place_on(parts, gap=0.0, at=(x, y))  # move parts down/up until they just touch it
    ctx.contact(parts)                       # {'gap': m, 'sink': m} lowest gap / deepest sink

Finish passes (model.json "finish") additionally see every assembled part:

    ctx.find("veg.*batter*")                 # parts by name glob (zone.kind.nnnn)
    ctx.find(zone="prawns", kind="fused")
    ctx.zone_parts("rice")
"""
import fnmatch

import bmesh
import bpy
from mathutils import Vector, Matrix


class NeighbourError(RuntimeError):
    pass


def _bvh(ctx, onto):
    from . import cache
    from . import spec as S
    zids = [onto] if isinstance(onto, str) else (list(onto) if onto else S.rests_on(ctx.spec, ctx.id))
    if not zids:
        raise NeighbourError(f"zone '{ctx.id}' has no 'rests_on' in model.json and no onto= was given")
    # a group name means its leaves
    byid = S.zones_by_id(ctx.spec)
    leaves = []
    for z in zids:
        if z not in byid:
            raise NeighbourError(f"onto: '{z}' is not a zone")
        leaves += [l["id"] for l in S.leaves_under(ctx.spec, z)]
    key = tuple(sorted(set(leaves)))
    memo = ctx.__dict__.setdefault("_bvh_memo", {})
    if key not in memo:
        missing = [z for z in key if not cache.has_proxy(ctx.model_dir, z)]
        if missing:
            raise NeighbourError(
                f"zone '{ctx.id}' rests on {', '.join(missing)}, which has no surface proxy yet: build "
                + " and ".join(missing) + " first (hm.py build <dir> " + missing[0] + ")")
        memo[key] = cache.load_bvh(ctx.model_dir, key)
    return memo[key]


def surface_top(ctx, x, y, onto=None):
    """Topmost surface of the zones this zone rests on at (x, y): (point, normal) or None."""
    bvh, lo, hi = _bvh(ctx, onto)
    hit = bvh.ray_cast(Vector((x, y, hi.z + 1.0)), Vector((0, 0, -1)))
    if hit[0] is None:
        return None
    n = hit[1] if hit[1].z >= 0 else -hit[1]
    return tuple(hit[0]), tuple(n.normalized())


def surface_below(ctx, p, onto=None, max_dist=10.0):
    """First neighbour surface straight below point p: (point, normal) or None."""
    bvh, lo, hi = _bvh(ctx, onto)
    hit = bvh.ray_cast(Vector(p), Vector((0, 0, -1)), max_dist)
    if hit[0] is None:
        return None
    n = hit[1] if hit[1].z >= 0 else -hit[1]
    return tuple(hit[0]), tuple(n.normalized())


def _sample_verts(parts, cap=600):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for ob in parts:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ob.matrix_world
        n = len(me.vertices)
        step = max(1, n // max(1, cap // max(1, len(parts))))
        out += [mw @ me.vertices[i].co for i in range(0, n, step)]
        ev.to_mesh_clear()
    return out


def contact(ctx, parts, onto=None):
    """How parts meet the neighbour surface below them: gap = lowest clearance (m, >0 floating),
    sink = deepest penetration (m, >0 sunk in). Vertices with nothing below are ignored."""
    parts = [parts] if hasattr(parts, "matrix_world") else list(parts)
    bvh, lo, hi = _bvh(ctx, onto)
    d = []
    for v in _sample_verts(parts):
        hit = bvh.ray_cast(Vector((v.x, v.y, hi.z + 1.0)), Vector((0, 0, -1)))
        if hit[0] is not None:
            d.append(v.z - hit[0].z)
    if not d:
        return {"gap": None, "sink": None, "samples": 0}
    return {"gap": min(d), "sink": max(0.0, -min(d)), "samples": len(d)}


def place_on(ctx, parts, onto=None, gap=0.0, at=None, sink=0.0):
    """Move parts (one rigid group) so their lowest point just touches the neighbour surface.
    at=(x, y): first slide the group so its bounding-box centre is over that point.
    gap: clearance to leave (m); sink: how far to press in instead (soft things: rice, cushions,
    snow). Returns the vertical move (m)."""
    parts = [parts] if hasattr(parts, "matrix_world") else list(parts)
    if not parts:
        return 0.0
    bpy.context.view_layer.update()
    if at is not None:
        vs = _sample_verts(parts)
        cx = (min(v.x for v in vs) + max(v.x for v in vs)) / 2
        cy = (min(v.y for v in vs) + max(v.y for v in vs)) / 2
        T = Matrix.Translation((at[0] - cx, at[1] - cy, 0))
        for ob in parts:
            ob.matrix_world = T @ ob.matrix_world
    c = contact(ctx, parts, onto)
    if c["gap"] is None:
        raise NeighbourError(f"place_on: nothing of {onto or 'rests_on'} lies below these parts")
    dz = -(c["gap"] - gap + sink)
    T = Matrix.Translation((0, 0, dz))
    for ob in parts:
        ob.matrix_world = T @ ob.matrix_world
    bpy.context.view_layer.update()
    return dz


# ---------------------------------------------------------------- finish passes

def _all(ctx):
    allp = getattr(ctx, "all_parts", None)
    if allp is None:
        raise NeighbourError("find()/zone_parts() are for finish passes (model.json \"finish\"); "
                             "a zone sees other zones only through rests_on surfaces")
    return allp


def find(ctx, pattern=None, zone=None, kind=None):
    """Assembled parts by name glob ('veg.*batter*', names are zone.kind.nnnn), zone, or kind
    ('fused', 'scatter', 'box', ...). Finish passes only."""
    out = []
    for ob in _all(ctx):
        if zone and ob.get("hm_zone") != zone:
            continue
        if kind and ob.get("hm_kind") != kind:
            continue
        if pattern and not fnmatch.fnmatch(ob.name, pattern):
            continue
        out.append(ob)
    return out


def zone_parts(ctx, zid):
    return find(ctx, zone=zid)


COVER_WORDS = ("scale", "scute", "shingle", "feather", "tile", "plate", "belly", "crest", "spike",
               "spine", "spur", "claw", "talon", "barb", "scar", "wound", "collar", "ridge")


def bare_spots(ctx, parts, spacing, is_cover=None, occluders=None, min_size=0.0, seed_pts=None):
    """Spots where a covering (scales, shingles, fur tufts, moss) is missing: points on the
    surfaces of `parts` that are on the outside (no other part in front of them) and have no
    covering part within ~0.7 * spacing. Returns [(point, normal, part)], spaced ~spacing apart.
    is_cover(ob) says which parts count as covering (default: their name has a word of
    COVER_WORDS); occluders (default: every assembled part) hide spots. Finish passes only.
    Typical use: cover the seams between zones, where each builder stopped short of its bbox.

        for p, n, ob in ctx.bare_spots(body_parts, 0.15):
            scale(ctx, p, n, tailward(p), 0.18)
    """
    import math
    import random
    from mathutils.bvhtree import BVHTree
    is_cover = is_cover or (lambda ob: any(w in ob.name.split(".")[1] for w in COVER_WORDS)
                            if ob.name.count(".") >= 2 else False)
    occ = occluders if occluders is not None else _all(ctx)
    dg = bpy.context.evaluated_depsgraph_get()
    verts, polys, owner = [], [], []
    cell = spacing * 0.7
    grid = {}

    def key(p):
        return (int(math.floor(p[0] / cell)), int(math.floor(p[1] / cell)), int(math.floor(p[2] / cell)))

    def near_cover(p):
        k = key(p)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for q in grid.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        if (q - p).length < cell:
                            return True
        return False

    def mark(p):
        grid.setdefault(key(p), []).append(p.copy())

    for ob in occ:
        if ob.type != "MESH" or not ob.data.polygons:
            continue
        mw = ob.matrix_world
        cov = is_cover(ob)
        o = len(verts)
        verts += [mw @ v.co for v in ob.data.vertices]
        for pl in ob.data.polygons:
            polys.append([o + i for i in pl.vertices])
            owner.append(ob)
            if cov:
                mark(mw @ pl.center)
    tree = BVHTree.FromPolygons(verts, polys)
    rng = random.Random(7)
    out = []
    for ob in parts:
        if ob.type != "MESH" or is_cover(ob) or max(ob.dimensions) < min_size:
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ob.matrix_world
        bm = bmesh.new()
        try:
            bm.from_mesh(me)
            bm.transform(mw)
            # lofts and hand-made meshes may have inward faces: make normals point outward
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for f in bm.faces:
                if not f.is_valid:
                    continue
                vs = [v.co.copy() for v in f.verts]
                area = 0.0
                for i in range(1, len(vs) - 1):
                    area += (vs[i] - vs[0]).cross(vs[i + 1] - vs[0]).length / 2
                k = area / (spacing * spacing)
                n_s = int(k) + (1 if rng.random() < k - int(k) else 0)
                if not n_s:
                    continue
                nrm = f.normal.normalized()
                for _ in range(n_s):
                    a, b = rng.random(), rng.random()
                    if a + b > 1:
                        a, b = 1 - a, 1 - b
                    t = rng.randrange(1, len(vs) - 1)
                    p = vs[0] + (vs[t] - vs[0]) * a + (vs[t + 1] - vs[0]) * b
                    loc, hn, idx, d = tree.ray_cast(p + nrm * spacing * 2, -nrm, spacing * 3)
                    if loc is None or (loc - p).length > spacing * 0.35 or is_cover(owner[idx]):
                        continue
                    if near_cover(loc):
                        continue
                    if hn.dot(nrm) < 0:
                        hn = -hn
                    mark(loc)
                    out.append((loc, hn, ob))
        finally:
            bm.free()
            ev.to_mesh_clear()
    return out


def install(cls):
    cls.bare_spots = bare_spots
    cls.surface_top = surface_top
    cls.surface_below = surface_below
    cls.contact = contact
    cls.place_on = place_on
    cls.find = find
    cls.zone_parts = zone_parts
