"""Zone build cache and surface proxies (runs inside Blender).

Every built leaf zone is saved as  <model>/out/zones/<id>.parts.blend  (its parts only) with the
hash of everything that can change it:  <id>.cache.json.  `assemble` appends cached zones
instead of running their modules again, and rebuilds only what changed.

Each zone also leaves a proxy of its outer surface,  <id>.proxy.npz  (world-space triangles,
decimated to ~PROXY_FACES), which later zones that `rests_on` it ray-cast against
(ctx.surface_top / ctx.place_on)."""
import glob
import hashlib
import json
import os
import re

import bpy
import bmesh
from mathutils import Vector

from .zonehash import zone_hash, is_valid, meta_path  # noqa: F401  (re-exported)

PROXY_FACES = 20000


def _zdir(model_dir):
    d = os.path.join(model_dir, "out", "zones")
    os.makedirs(d, exist_ok=True)
    return d


def save(model_dir, zid, parts, digest, bones=None):
    """Write the zone's parts (and the meshes/materials they use) to a small .blend, then the
    surface proxy and the declared bones (<id>.bones.json), then the hash (last, so a crash never
    leaves a 'valid' half cache)."""
    d = _zdir(model_dir)
    meta = os.path.join(d, f"{zid}.cache.json")
    if os.path.exists(meta):
        os.remove(meta)
    path = os.path.abspath(os.path.join(d, f"{zid}.parts.blend"))
    bpy.data.libraries.write(path, set(parts), fake_user=True)
    save_proxy(model_dir, zid, parts)
    save_bones(model_dir, zid, bones or [])
    with open(meta, "w") as f:
        json.dump({"hash": digest, "parts": len(parts), "names": [p.name for p in parts]}, f)


def bones_path(model_dir, zid):
    return os.path.join(model_dir, "out", "zones", f"{zid}.bones.json")


def save_bones(model_dir, zid, bones):
    """bones: list of dicts (Bone.to_dict() / mirror_bones)."""
    with open(bones_path(model_dir, zid), "w") as f:
        json.dump({"zone": zid, "bones": bones}, f, indent=1)


def load_bones(model_dir, zid):
    p = bones_path(model_dir, zid)
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return json.load(f).get("bones", [])


def _base(name):
    return re.sub(r"\.\d{3}$", "", name)


def load(model_dir, zid, coll, mats):
    """Append a cached zone. Materials are mapped back onto this scene's materials by name, so
    an assembled model has one 'hm_batter', not one per zone."""
    path = os.path.abspath(os.path.join(_zdir(model_dir), f"{zid}.parts.blend"))
    with open(os.path.join(_zdir(model_dir), f"{zid}.cache.json")) as f:
        names = json.load(f).get("names", [])
    by_name = {m.name: m for m in bpy.data.materials}
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in set(names)] if names else list(src.objects)
    merged = []
    order = {n: i for i, n in enumerate(names)}
    obs = [o for o in dst.objects if o is not None]
    obs.sort(key=lambda o: order.get(_base(o.name), len(order)))
    for ob in obs:
        ob.use_fake_user = False
        coll.objects.link(ob)
        if ob.data is not None:
            ob.data.use_fake_user = False
        for slot in ob.material_slots:
            m = slot.material
            if m is None:
                continue
            m.use_fake_user = False
            target = by_name.get(_base(m.name))
            if target is not None and target is not m:
                m.user_remap(target)
                merged.append(m)
            elif target is None:
                by_name[_base(m.name)] = m          # first copy of a recipe variant wins
    for m in set(merged):                     # only the duplicates this load brought in
        if m.users == 0:
            bpy.data.materials.remove(m)
    return obs


# ---------------------------------------------------------------- surface proxies

def _world_tris(parts):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for ob in parts:
        if ob.type != "MESH":
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        tmp = bmesh.new()
        tmp.from_mesh(me)
        tmp.transform(ob.matrix_world)
        me2 = bpy.data.meshes.new("_hm_tmp")
        tmp.to_mesh(me2)
        tmp.free()
        bm.from_mesh(me2)
        bpy.data.meshes.remove(me2)
        ev.to_mesh_clear()
    return bm


def save_proxy(model_dir, zid, parts, max_faces=PROXY_FACES):
    import numpy as np
    bm = _world_tris(parts)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new("_hm_proxy")
    bm.to_mesh(me)
    bm.free()
    n = len(me.polygons)
    if n > max_faces:
        ob = bpy.data.objects.new("_hm_proxy", me)
        bpy.context.scene.collection.objects.link(ob)
        md = ob.modifiers.new("dec", "DECIMATE")
        md.ratio = max_faces / n
        bpy.context.view_layer.update()
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        dm = bpy.data.meshes.new_from_object(ev)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        me = dm
    me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get("co", v)
    t = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    bpy.data.meshes.remove(me)
    np.savez_compressed(os.path.join(_zdir(model_dir), f"{zid}.proxy.npz"), v=v.reshape(-1, 3), t=t.reshape(-1, 3))


def has_proxy(model_dir, zid):
    return os.path.exists(os.path.join(_zdir(model_dir), f"{zid}.proxy.npz"))


def load_bvh(model_dir, zids):
    """One BVH over the proxies of several zones, plus their bounds."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    verts, tris, off = [], [], 0
    for z in zids:
        p = os.path.join(_zdir(model_dir), f"{z}.proxy.npz")
        if not os.path.exists(p):
            raise FileNotFoundError(z)
        d = np.load(p)
        verts.append(d["v"])
        tris.append(d["t"] + off)
        off += len(d["v"])
    v = np.concatenate(verts) if verts else np.zeros((0, 3), np.float32)
    t = np.concatenate(tris) if tris else np.zeros((0, 3), np.int32)
    bvh = BVHTree.FromPolygons([tuple(x) for x in v.tolist()], [tuple(x) for x in t.tolist()])
    lo = Vector(v.min(axis=0).tolist()) if len(v) else Vector((0, 0, 0))
    hi = Vector(v.max(axis=0).tolist()) if len(v) else Vector((0, 0, 0))
    return bvh, lo, hi
