"""Export-time optimisation, run by `assemble` after the check render and before export.

reduce_faces(parts, max_tris)
    Fits the model under a triangle budget for the exported file. Each unique mesh gets a share
    in proportion to its visible surface (world area, summed over the objects that use it), by
    water-filling: meshes already under their share keep every face, the rest are decimated
    (collapse) to their share. Shared meshes stay shared: the decimated copy replaces the data of
    every user, so the glb still stores it once.

bake_textures(parts, out_dir, ...)
    Bakes procedural bump / colour variation (which glTF cannot carry) into per-part normal and
    colour maps, and rewires the material to Image Texture -> (Normal Map) -> BSDF so the
    exporter writes normalTexture / baseColorTexture. See bake_textures for the rules.
"""
import math
import os

import bpy
import bmesh

MIN_RATIO = 0.08          # never collapse a mesh below 8% of its faces
MIN_TRIS = 400            # meshes this small are never touched


# ------------------------------------------------------------------ helpers
def _eval_tris(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        area = sum(p.area for p in me.polygons)
    finally:
        ev.to_mesh_clear()
    sc = ob.matrix_world.to_scale()
    return tris, area * abs(sc.x * sc.y * sc.z) ** (2.0 / 3.0)


def mesh_groups(parts):
    """Unique mesh data -> list of objects using it (only mesh objects)."""
    groups = {}
    for ob in parts:
        if ob.type == "MESH" and ob.data is not None:
            groups.setdefault(ob.data.name, []).append(ob)
    return groups


def total_tris(parts, unique=True):
    dg = bpy.context.evaluated_depsgraph_get()
    if unique:
        return sum(_eval_tris(obs[0], dg)[0] for obs in mesh_groups(parts).values())
    return sum(_eval_tris(ob, dg)[0] for ob in parts if ob.type == "MESH")


# ------------------------------------------------------------------ face budget
def reduce_faces(parts, max_tris, passes=6):
    """Collapse decimation rarely lands exactly on the ratio asked, and small or clamped meshes
    keep their faces, so this runs a few passes, re-measuring each time."""
    before = None
    changed = {}
    stripped = 0
    min_tris = MIN_TRIS
    # A many-part model (scales, rivets, arrows) is mostly meshes too small to decimate, and on
    # those the bevel modifier is most of the triangles. Over budget: first drop the bevels of
    # small parts (invisible at viewing distance), smallest first, then let decimation reach
    # smaller meshes.
    dg = bpy.context.evaluated_depsgraph_get()
    before = total_tris(parts)
    if before > max_tris * 1.03:
        small = sorted((ob for ob in parts if ob.type == "MESH" and any(m.type == "BEVEL" for m in ob.modifiers)),
                       key=lambda o: max(o.dimensions))
        cur = total_tris(parts)
        for ob in small:
            if cur <= max_tris * 0.9 or max(ob.dimensions) > 0.6:
                break
            t0 = _eval_tris(ob, dg)[0]
            for m in list(ob.modifiers):
                if m.type == "BEVEL":
                    ob.modifiers.remove(m)
            dg = bpy.context.evaluated_depsgraph_get()
            cur -= t0 - _eval_tris(ob, dg)[0]
            stripped += 1
        bpy.context.view_layer.update()
    for _ in range(passes):
        dg = bpy.context.evaluated_depsgraph_get()
        groups = mesh_groups(parts)
        info = []                                   # (key, tris, weight)
        for key, obs in groups.items():
            tris, area = _eval_tris(obs[0], dg)
            w = area + sum(_eval_tris(o, dg)[1] for o in obs[1:])
            info.append((key, tris, max(w, 1e-9)))
        cur = sum(t for _, t, _ in info)
        if before is None:
            before = cur
        if cur <= max_tris * 1.03:
            break
        # water-filling: find lam so that sum(min(tris, lam * w)) == max_tris
        lo, hi = 0.0, max(t / w for _, t, w in info)
        for _ in range(60):
            lam = (lo + hi) / 2
            tot = sum(min(t, lam * w) for _, t, w in info)
            lo, hi = (lam, hi) if tot < max_tris else (lo, lam)
        floor = sum(t for _, t, _ in info if t <= min_tris)
        if floor > max_tris * 0.6:                  # small meshes alone exceed the budget
            min_tris = max(48, min_tris // 2)
        for key, tris, w in info:
            share = lo * w
            if tris <= min_tris or tris <= share * 1.02:
                continue
            ratio = max(MIN_RATIO, share / tris)
            nm = key.removesuffix("_lod")
            _decimate_group(groups[key], ratio)
            changed[nm] = changed.get(nm, 1.0) * ratio
        bpy.context.view_layer.update()
    after = total_tris(parts)
    top = sorted(changed.items(), key=lambda x: x[1])[:8]
    return {"before_tris": before, "max_tris": max_tris, "decimated": len(changed), "after_tris": after,
            "bevels_dropped": stripped, "min_tris": min_tris,
            "top": [{"mesh": k, "ratio": round(r, 3)} for k, r in top]}


def _decimate_group(obs, ratio):
    ob = obs[0]
    if len(obs) == 1:
        m = ob.modifiers.get("hm_budget")
        if m is not None:                            # a later pass: tighten the same modifier
            m.ratio = max(0.01, m.ratio * ratio)
            return
        m = ob.modifiers.new("hm_budget", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.ratio = ratio
        m.use_collapse_triangulate = False
        return
    # shared mesh: bake the decimated result once and give it to every user
    tmp = bpy.data.objects.new("hm_tmp_dec", ob.data)
    bpy.context.scene.collection.objects.link(tmp)
    for src in ob.modifiers:                         # same stack as the users (normally none)
        if src.type in ("BEVEL", "WEIGHTED_NORMAL"):
            tmp.modifiers.new(src.name, src.type)
    m = tmp.modifiers.new("hm_budget", "DECIMATE")
    m.decimate_type = "COLLAPSE"
    m.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    new.name = ob.data.name + "_lod"
    bpy.data.objects.remove(tmp, do_unlink=True)
    for o in obs:
        for src in list(o.modifiers):
            if src.type in ("BEVEL", "WEIGHTED_NORMAL"):
                o.modifiers.remove(src)
        o.data = new


# ------------------------------------------------------------------ texture bake
def _needs_bake(mat):
    """A material whose look depends on procedural nodes glTF drops: bump, noise-driven colour."""
    if not mat or not mat.use_nodes:
        return False
    types = {n.type for n in mat.node_tree.nodes}
    return bool(types & {"BUMP", "TEX_NOISE", "TEX_VORONOI", "TEX_WAVE", "TEX_MUSGRAVE", "DISPLACEMENT"})


def _bsdf(mat):
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    return None


def _color_is_procedural(mat):
    b = _bsdf(mat)
    return bool(b and b.inputs["Base Color"].is_linked)


def _size_px(ob, px_per_10cm, cap):
    d = max(ob.dimensions) if ob.dimensions else 0.1
    s = int(2 ** round(math.log2(max(64, min(cap, d / 0.1 * px_per_10cm)))))
    return max(64, min(cap, s))


def _unwrap(ob):
    me = ob.data
    # existing UVs (loft, primitives) may be degenerate or overlapping: a bake needs a clean,
    # non-overlapping layout, so always lay out a fresh one
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name="UVMap")
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(active_object=ob, object=ob, selected_objects=[ob],
                                   selected_editable_objects=[ob]):
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")


def bake_textures(parts, out_dir, px_per_10cm=512, cap=1024, budget_mb=8.0, max_parts=120):
    """Bake bump -> tangent normal map (and noise-driven base colour -> colour map) for parts
    whose material glTF cannot express. Each baked part gets its own material copy wired as
    Image Texture -> Normal Map -> BSDF. Parts are taken largest first; scattered items
    (scattered items, e.g. rice grains) are skipped. Total texture size is kept under budget_mb by
    halving resolutions. Returns a report."""
    scene = bpy.context.scene
    prev_engine = scene.render.engine
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 1
    scene.cycles.device = "CPU"
    tex_dir = os.path.join(out_dir, "textures")
    os.makedirs(tex_dir, exist_ok=True)
    cands = []
    for ob in parts:
        if ob.type != "MESH" or ob.get("hm_kind") == "scatter" or not ob.data.polygons:
            continue
        mats = [s.material for s in ob.material_slots if s.material]
        if mats and any(_needs_bake(m) for m in mats):
            cands.append(ob)
    cands.sort(key=lambda o: -max(o.dimensions))
    skipped = max(0, len(cands) - max_parts)
    cands = cands[:max_parts]
    sizes = {ob.name: _size_px(ob, px_per_10cm, cap) for ob in cands}

    def est_mb():
        # normal PNG ~1.6 B/px, colour JPEG ~0.35 B/px (measured on bump-heavy food & metal parts)
        return sum(s * s * (1.6 + (0.35 if any(_color_is_procedural(x.material) for x in o.material_slots if x.material) else 0))
                   for o in cands for s in [sizes[o.name]]) / 1e6

    while est_mb() > budget_mb and max(sizes.values(), default=64) > 64:
        sizes = {k: max(64, v // 2) for k, v in sizes.items()}
    rep = {"parts": 0, "maps": 0, "skipped_over_cap": skipped, "est_mb": round(est_mb(), 2), "errors": []}
    for ob in cands:
        try:
            _bake_one(ob, sizes[ob.name], tex_dir)
            rep["parts"] += 1
            rep["maps"] += 2 if _color_is_procedural_baked(ob) else 1
        except Exception as e:                       # one bad part must not stop the export
            rep["errors"].append(f"{ob.name}: {e}")
    scene.render.engine = prev_engine
    return rep


def _color_is_procedural_baked(ob):
    return bool(ob.get("hm_baked_color"))


def _bake_one(ob, px, tex_dir):
    """One normal map (and one colour map if any slot's colour is procedural) for the whole
    object; every material slot gets its own baked copy pointing at the same images."""
    if ob.data.users > 1:                            # its own mesh: UVs and materials go on it
        ob.data = ob.data.copy()
    _unwrap(ob)
    mats = []
    for slot in ob.material_slots:
        if not slot.material:
            continue
        src = slot.material
        mat = src.copy()
        mat.name = src.name + "~baked"
        slot.link = "OBJECT"
        slot.material = mat
        mats.append(mat)
    safe = ob.name.replace("/", "_").replace(".", "_")
    want_col = any(_color_is_procedural(m) for m in mats)
    jobs = [("NORMAL", "nrm")] + ([("DIFFUSE", "col")] if want_col else [])
    nodes = {}                                       # tag -> [(mat, image node)]
    scene = bpy.context.scene
    for kind, tag in jobs:
        img = bpy.data.images.new(f"{safe}_{tag}", px, px, alpha=False, float_buffer=False)
        if tag == "nrm":
            img.colorspace_settings.name = "Non-Color"
        for mat in mats:
            nt = mat.node_tree
            node = nt.nodes.get("hm_bake_" + tag) or nt.nodes.new("ShaderNodeTexImage")
            node.name = "hm_bake_" + tag
            node.image = img
            for n in nt.nodes:
                n.select = False
            node.select = True
            nt.nodes.active = node
            nodes.setdefault(tag, []).append((mat, node))
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        if kind == "NORMAL":
            bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", margin=4, use_clear=True)
        else:
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=4, use_clear=True)
        ext = "png" if tag == "nrm" else "jpg"
        img.filepath_raw = os.path.join(tex_dir, f"{safe}_{tag}.{ext}")
        img.file_format = "PNG" if tag == "nrm" else "JPEG"
        scene.render.image_settings.quality = 85
        img.save()
    for mat in mats:
        nt = mat.node_tree
        bsdf = _bsdf(mat)
        if not bsdf:
            continue
        nrm = next(n for m, n in nodes["nrm"] if m is mat)
        for inp in ("Normal", "Coat Normal"):
            if inp in bsdf.inputs:
                for l in list(bsdf.inputs[inp].links):
                    nt.links.remove(l)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nrm.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        if "col" in nodes and bsdf.inputs["Base Color"].is_linked:
            col = next(n for m, n in nodes["col"] if m is mat)
            for l in list(bsdf.inputs["Base Color"].links):
                nt.links.remove(l)
            nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
        elif "col" in nodes:                         # this slot was plain: leave its colour alone
            col = next(n for m, n in nodes["col"] if m is mat)
            nt.nodes.remove(col)
        # displacement output is renderer-only; glTF ignores it
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if out and out.inputs.get("Displacement"):
            for l in list(out.inputs["Displacement"].links):
                nt.links.remove(l)
    if want_col:
        ob["hm_baked_color"] = 1
