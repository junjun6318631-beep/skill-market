"""Workbench preview renders tiled into one contact-sheet PNG (one image to look
at = fewer tokens than several)."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector

VIEWS = {
    # name: direction the camera LOOKS along (model faces -Y)
    "front": (0, 1, 0),
    "back": (0, -1, 0),
    "left": (-1, 0, 0),       # looks at the model's left side (+X)
    "right": (1, 0, 0),
    "top": (0, 0, -1),
    "iso": (-0.75, 1.0, -0.6),   # from front-left-above
    "iso_back": (0.75, -1.0, -0.6),
}


def _color(v, default):
    from . import spec as S
    try:
        return tuple(S.parse_color(v)) if v is not None else default
    except Exception:
        return default


def setup_scene(res=512, look=None):
    """Workbench preview. `look` is style.render: world colour, light (STUDIO | FLAT),
    outline, cavity, specular - so a cel or low-poly preset previews closer to its style."""
    look = look or {}
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "FLAT" if look.get("light") == "FLAT" else "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_cavity = bool(look.get("cavity", True))
    sh.cavity_type = "BOTH"
    sh.cavity_ridge_factor = 1.0
    sh.cavity_valley_factor = 1.0
    sh.show_object_outline = bool(look.get("outline", True))
    sh.object_outline_color = (0.02, 0.02, 0.02)
    sh.show_shadows = False
    sh.show_specular_highlight = bool(look.get("specular", True))
    sc.display.render_aa = "8"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("hm_world")
    sc.world.color = _color(look.get("world"), (0.30, 0.32, 0.36))
    sc.render.film_transparent = False
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"
    return sc


def world_bounds(objs):
    bpy.context.view_layer.update()
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for ob in objs:
        if ob.type != "MESH":
            continue
        mw = ob.matrix_world
        for c in ob.bound_box:
            p = mw @ Vector(c)
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
    return lo, hi


def add_marker_objects(coll, zone_bbox=None, anchors=None):
    """Wire box for the zone bbox and small magenta spheres for anchors."""
    import bmesh
    made = []
    mat = bpy.data.materials.get("hm_marker") or bpy.data.materials.new("hm_marker")
    mat.diffuse_color = (1.0, 0.0, 0.9, 1.0)
    if zone_bbox:
        # 12 thin bars (wire display does not render in Workbench)
        lo, hi = Vector(zone_bbox[0]), Vector(zone_bbox[1])
        t = max(0.002, (hi - lo).length * 0.0025)
        bm = bmesh.new()
        for ax in range(3):
            o1, o2 = [i for i in range(3) if i != ax]
            for a in (lo[o1], hi[o1]):
                for b in (lo[o2], hi[o2]):
                    c = Vector((0, 0, 0)); c[ax] = (lo[ax] + hi[ax]) / 2; c[o1] = a; c[o2] = b
                    size = Vector((t, t, t)); size[ax] = hi[ax] - lo[ax]
                    r = bmesh.ops.create_cube(bm, size=1.0)
                    for v in r["verts"]:
                        v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z)) + c
        me = bpy.data.meshes.new("hm_zone_bbox")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new("hm_zone_bbox", me)
        coll.objects.link(ob)
        made.append(ob)
    for name, p in (anchors or {}).items():
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.015)
        me = bpy.data.meshes.new("hm_anchor_" + name)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new("hm_anchor_" + name, me)
        ob.location = p
        coll.objects.link(ob)
        made.append(ob)
    return made


def setup_cycles(res=512, samples=48, lo=None, hi=None, look=None):
    """Physically based check render: Cycles, three area lights, soft sky, a floor that takes
    shadows. Shows what Workbench cannot: refraction, absorption, coat, sheen, subsurface."""
    look = look or {}
    mood = look.get("cycles") or {}      # per-style lighting mood: world, strength, light_scale, key
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.max_bounces = 8
    cy.transmission_bounces = 8
    cy.transparent_max_bounces = 8
    try:
        cy.use_denoising = True
        cy.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = "AgX"
    except TypeError:
        sc.view_settings.view_transform = "Filmic"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("hm_world")
    w = sc.world
    if hasattr(w, "use_nodes"):
        w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = list(_color(mood.get("world") or look.get("world"), (0.30, 0.32, 0.36))) + [1.0]
        bg.inputs["Strength"].default_value = mood.get("strength", 0.35)
    if lo is not None:
        center, size = (lo + hi) / 2, max((hi - lo).length, 0.1)
        for nm, off, energy, col, sz in (
                ("hm_key", Vector((-1.2, -1.6, 1.8)), 600, tuple(_color(mood["key"], (1, 1, 1))) if mood.get("key") else (1.0, 0.96, 0.9), 0.6),
                ("hm_fill", Vector((1.8, -0.8, 0.6)), 120, (0.85, 0.9, 1.0), 1.0),
                ("hm_rim", Vector((0.6, 1.8, 1.4)), 650, (0.9, 0.95, 1.0), 0.5)):
            ld = bpy.data.lights.get(nm) or bpy.data.lights.new(nm, "AREA")
            ld.energy = energy * size * size / 4 * mood.get("light_scale", 1.0)
            ld.color = col
            ld.size = sz * size
            ob = bpy.data.objects.get(nm) or bpy.data.objects.new(nm, ld)
            if ob.name not in sc.collection.objects:
                sc.collection.objects.link(ob)
            ob.location = center + off * size
            ob.rotation_mode = "QUATERNION"
            ob.rotation_quaternion = (center - ob.location).to_track_quat("-Z", "Y")
        if bpy.data.objects.get("hm_floor") is None:
            import bmesh
            bm = bmesh.new()
            bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size * 4)
            me = bpy.data.meshes.new("hm_floor")
            bm.to_mesh(me)
            bm.free()
            fm = bpy.data.materials.new("hm_floor_mat")
            fl_col = [0.5 * c for c in _color(mood.get("world") or look.get("world"), (0.30, 0.32, 0.36))]
            fm.diffuse_color = fl_col + [1]
            if hasattr(fm, "use_nodes"):
                fm.use_nodes = True
            b = fm.node_tree.nodes.get("Principled BSDF")
            b.inputs["Base Color"].default_value = fl_col + [1]
            b.inputs["Roughness"].default_value = 0.8
            me.materials.append(fm)
            fl = bpy.data.objects.new("hm_floor", me)
            fl.location = (center.x, center.y, lo.z - 0.001)
            sc.collection.objects.link(fl)
    return sc


def render_sheet(objs, out_png, views=("front", "left", "iso"), res=512, cols=None, frame_bounds=None, look=None,
                 engine="workbench", samples=48):
    """engine: "workbench" (fast flat preview) or "cycles" (physically based materials)."""
    bpy.context.view_layer.update()
    if engine == "cycles":
        lo0, hi0 = frame_bounds or world_bounds(objs)
        sc = setup_cycles(res, samples, lo0, hi0, look)
    else:
        sc = setup_scene(res, look)
    bpy.context.view_layer.update()
    lo, hi = frame_bounds or world_bounds(objs)
    center = (lo + hi) / 2
    radius = max((hi - lo).length / 2, 1e-3)
    cam_data = bpy.data.cameras.get("hm_cam") or bpy.data.cameras.new("hm_cam")
    cam_data.type = "ORTHO"
    cam_data.clip_start = 0.001
    cam_data.clip_end = radius * 20
    cam = bpy.data.objects.get("hm_cam") or bpy.data.objects.new("hm_cam", cam_data)
    if cam.name not in sc.collection.objects:
        sc.collection.objects.link(cam)
    sc.camera = cam
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
    # one tile folder per output image: zones built in parallel must not overwrite each other's tiles
    tmpdir = os.path.join(os.path.dirname(out_png) or ".", ".tiles_" + os.path.splitext(os.path.basename(out_png))[0])
    os.makedirs(tmpdir, exist_ok=True)
    tiles = []
    for v in views:
        d = Vector(VIEWS[v]).normalized()
        q = d.to_track_quat("-Z", "Y")
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = q
        cam.location = center - d * radius * 4
        m = q.to_matrix()
        right, up = m.col[0], m.col[1]
        ext_r = max(abs((c - center).dot(right)) for c in corners)
        ext_u = max(abs((c - center).dot(up)) for c in corners)
        cam_data.ortho_scale = 2 * max(ext_r, ext_u) * 1.08
        p = os.path.join(tmpdir, f"{v}.png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        tiles.append(p)
    _compose(tiles, out_png, cols or len(tiles), res)
    for p in tiles:
        os.remove(p)
    try:
        os.rmdir(tmpdir)
    except OSError:
        pass
    return out_png


def _compose(paths, out_png, cols, res):
    rows = math.ceil(len(paths) / cols)
    sheet = np.ones((rows * res, cols * res, 4), dtype=np.float32)
    for k, p in enumerate(paths):
        img = bpy.data.images.load(p)
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)
        r, c = k // cols, k % cols
        y0 = (rows - 1 - r) * res        # blender images start bottom-left
        sheet[y0:y0 + h, c * res:c * res + w] = px
        # 2px separator
        sheet[y0:y0 + h, c * res:c * res + 2] = (0, 0, 0, 1)
        bpy.data.images.remove(img)
    out = bpy.data.images.new("hm_sheet", cols * res, rows * res, alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = out_png
    out.file_format = "PNG"
    out.save()
    bpy.data.images.remove(out)
