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


def install(cls):
    cls.surface_top = surface_top
    cls.surface_below = surface_below
    cls.contact = contact
    cls.place_on = place_on
    cls.find = find
    cls.zone_parts = zone_parts
