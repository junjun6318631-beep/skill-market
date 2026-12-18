"""Surface texture operations for zone code: fuse, displace, scatter, texture (recipes).

Parts are design units; texture is surface treatment. These operations add texture without
turning it into hundreds of loose parts (which always reads as beads glued on):

  ctx.fuse(parts)            many overlapping parts -> ONE continuous surface (voxel remesh +
                             smoothing); materials are carried over face by face.
                             Fried batter, icing, melted cheese, snow, dough, clay, lumpy rock.
  ctx.displace(part, ...)    pushes the surface along its normals with procedural noise.
                             Bark, rock, mushroom caps, wrinkled skin, hammered metal, ripples.
  ctx.scatter(target, n,...) thousands of small items on a surface, merged into ONE part.
                             Rice, sesame, sugar, hair, fur, grass, spines, scales, pebbles.
  material "bump"            (palette field) fine relief computed in the shader only:
                             pores, grain, weave, brushed lines. Blender renders only.
  ctx.texture(part, recipe)  applies a named recipe from hmlib/textures.py.

All results are ordinary parts: they export to glb/fbx/stl and the viewer, and each counts as
ONE part (ob["hm_items"] records how many items went into it).
"""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from . import shapes

# ----------------------------------------------------------------------------- helpers


def _evaluated_mesh_world(ob, dg):
    """(verts_world, faces[(idx...)], face_material_names) of an object with modifiers applied."""
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ob.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    faces = [tuple(p.vertices) for p in me.polygons]
    names = []
    for p in me.polygons:
        m = ob.data.materials[p.material_index] if p.material_index < len(ob.data.materials) else None
        names.append(m.name if m else None)
    ev.to_mesh_clear()
    return verts, faces, names


def _apply_modifiers(ob):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    new = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = new
    if old.users == 0:
        bpy.data.meshes.remove(old)


def _own_mesh(ob):
    """Give a part its own mesh before changing it. ctx.copy/array/radial share mesh data
    between copies (linked); displacing or re-materialling one copy would change them all."""
    if ob is not None and ob.data is not None and ob.data.users > 1:
        ob.data = ob.data.copy()
    return ob


def _remove_parts(ctx, parts):
    ids = {id(p) for p in parts}
    ctx.parts = [p for p in ctx.parts if id(p) not in ids]
    for ob in parts:
        me = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)


def _register(ctx, me, kind, name, items):
    ctx._n += 1
    nm = f"{ctx.id}.{name}.{ctx._n:04d}"
    me.name = nm
    ob = bpy.data.objects.new(nm, me)
    ctx.coll.objects.link(ob)
    ob["hm_zone"] = ctx.id
    ob["hm_kind"] = kind
    ob["hm_items"] = int(items)
    ctx.parts.append(ob)
    return ob


def _smooth_all(me):
    for p in me.polygons:
        p.use_smooth = True


_TEX_TYPES = {"noise": "CLOUDS", "voronoi": "VORONOI", "musgrave": "MUSGRAVE", "wood": "WOOD",
              "marble": "MARBLE", "wave": "WOOD", "distorted": "DISTORTED_NOISE", "stucci": "STUCCI"}


def _texture(kind, scale, detail, seed):
    t = bpy.data.textures.new(f"hm_{kind}_{seed}", _TEX_TYPES.get(kind, "CLOUDS"))
    if hasattr(t, "noise_scale"):
        t.noise_scale = scale
    if hasattr(t, "noise_depth"):
        t.noise_depth = int(max(0, min(6, detail)))
    if kind == "voronoi":
        t.distance_metric = "DISTANCE"
        t.color_mode = "INTENSITY"
    if kind in ("wood", "wave"):
        t.wood_type = "BANDNOISE" if kind == "wood" else "BANDS"
        t.noise_basis_2 = "SIN"
    if kind == "marble":
        t.marble_type = "SHARP"
    if kind == "musgrave":
        t.musgrave_type = "RIDGED_MULTIFRACTAL"
    return t


# ----------------------------------------------------------------------------- fuse


def _area_estimate(lo, hi):
    d = hi - lo
    return max(1e-8, 2 * (d.x * d.y + d.y * d.z + d.x * d.z) * 0.6)


def fuse(ctx, parts, voxel=None, smooth=0.5, iterations=4, name="fused", keep_mats=True, mat=None,
         max_faces=30000):
    """Merge overlapping parts into one continuous surface.

    voxel: remesh resolution in metres (default: a third of the smallest part, at least
    1/250 of the cluster size). Features smaller than ~2 voxels melt away; overlaps closer
    than a voxel join. smooth/iterations: Laplacian smoothing after the remesh (0 = blocky).
    keep_mats: each new face takes the material of the nearest original face (so glazed and
    plain batter stay where they were). mat: force one material instead."""
    parts = [p for p in parts if p is not None]
    if not parts:
        return None
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mat_names = []
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    min_dim = 1e9
    for ob in parts:
        verts, faces, names = _evaluated_mesh_world(ob, dg)
        if not verts:
            continue
        plo = Vector(map(min, *[tuple(v) for v in verts])) if len(verts) > 1 else verts[0]
        phi = Vector(map(max, *[tuple(v) for v in verts])) if len(verts) > 1 else verts[0]
        lo = Vector(map(min, lo, plo)); hi = Vector(map(max, hi, phi))
        min_dim = min(min_dim, max(1e-4, min(phi - plo)))
        bv = [bm.verts.new(v) for v in verts]
        for f, nmz in zip(faces, names):
            try:
                face = bm.faces.new([bv[i] for i in f])
            except ValueError:
                continue
            if nmz not in mat_names:
                mat_names.append(nmz)
            face.material_index = mat_names.index(nmz)
    size = (hi - lo).length
    if voxel is None:
        voxel = max(min_dim / 3.0, size / 250.0)
    # never finer than the face budget allows (a voxel remesh makes ~area / voxel^2 faces)
    voxel = max(voxel, math.sqrt(_area_estimate(lo, hi) / max_faces))
    me = bpy.data.meshes.new("hm_fuse_tmp")
    bm.to_mesh(me)
    for nmz in mat_names:
        me.materials.append(bpy.data.materials.get(nmz) if nmz else None)
    ob = _register(ctx, me, "fused", name, sum(int(p.get("hm_items", 1)) for p in parts))
    rm = ob.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel
    rm.adaptivity = 0.0
    if smooth and iterations:
        sm = ob.modifiers.new("Smooth", "SMOOTH")
        sm.factor = smooth
        sm.iterations = iterations
    _apply_modifiers(ob)
    me2 = ob.data
    # carry materials over from the nearest original face
    me2.materials.clear()
    if mat:
        me2.materials.append(ctx.mats[mat])
        for p in me2.polygons:
            p.material_index = 0
    else:
        for nmz in mat_names:
            me2.materials.append(bpy.data.materials.get(nmz) if nmz else None)
        if keep_mats and len(mat_names) > 1:
            bm.faces.ensure_lookup_table()
            tree = BVHTree.FromBMesh(bm)
            src_idx = [f.material_index for f in bm.faces]
            for p in me2.polygons:
                hit = tree.find_nearest(Vector(p.center))
                if hit and hit[2] is not None:
                    p.material_index = src_idx[hit[2]]
    bm.free()
    _smooth_all(me2)
    _remove_parts(ctx, parts)
    return ob


# ----------------------------------------------------------------------------- displace


def displace(ctx, part, strength, scale, kind="noise", detail=2, res=None, keep_edges=False, seed=0,
             direction="NORMAL", max_faces=30000):
    """Push the surface of `part` along its normals with procedural noise.

    strength: displacement in metres (peak to peak ~ strength). scale: feature size in metres.
    kind: noise | voronoi (cells, pits, hammered) | musgrave (ridged rock) | wood (bands with
    noise: bark, grain) | wave (regular bands: ripples, ribs) | marble | distorted | stucci.
    res: target mesh resolution in metres (default scale/5). keep_edges: subdivide instead of
    remeshing, so hard edges survive (hammered metal, carved stone)."""
    ob = _own_mesh(part)
    res = res or scale / 5.0
    bpy.context.view_layer.update()
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for c in ob.bound_box:
        p = ob.matrix_world @ Vector(c)
        lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    res = max(res, math.sqrt(_area_estimate(lo, hi) / max_faces))
    if keep_edges:
        nf = max(1, len(ob.data.polygons))
        levels = 0
        while levels < 5 and nf * 4 ** (levels + 1) <= max_faces:
            levels += 1
        if levels == 0:
            levels = 1 if nf * 4 <= max_faces * 2 else 0
        sd = ob.modifiers.new("Subdiv", "SUBSURF")
        sd.subdivision_type = "SIMPLE"
        sd.levels = sd.render_levels = levels
        if levels == 0:
            ob.modifiers.remove(sd)
    else:
        rm = ob.modifiers.new("Remesh", "REMESH")
        rm.mode = "VOXEL"
        rm.voxel_size = res
    # remember face materials: a voxel remesh drops them, they are carried back below
    src = None
    if len(ob.data.materials) > 1 and not keep_edges:
        src = bmesh.new()
        src.from_mesh(ob.data)
        src.transform(ob.matrix_world)
    md = ob.modifiers.new("Displace", "DISPLACE")
    md.texture = _texture(kind, scale, detail, seed)
    md.texture_coords = "GLOBAL"
    md.direction = direction
    md.strength = strength
    md.mid_level = 0.5
    _apply_modifiers(ob)
    if src is not None:
        src.faces.ensure_lookup_table()
        tree = BVHTree.FromBMesh(src)
        idx = [f.material_index for f in src.faces]
        mw = ob.matrix_world
        for p in ob.data.polygons:
            hit = tree.find_nearest(mw @ Vector(p.center))
            if hit and hit[2] is not None:
                p.material_index = idx[hit[2]]
        src.free()
    _smooth_all(ob.data)
    ob["hm_displaced"] = kind
    return ob


# ----------------------------------------------------------------------------- scatter

def _shape(kind, sz, rng):
    """Local geometry (verts, faces) of one scattered item; +Z = its normal, +Y = its 'along'."""
    L, W = sz
    if kind == "grain":          # rice / seed: ellipsoid along Y
        ring = [(W * math.cos(a), 0.0, W * 0.8 * math.sin(a)) for a in [i * math.pi / 3 for i in range(6)]]
        verts = [(0, -L, 0)] + [(x, y - L * 0.55, z * 0.75) for x, y, z in ring] + \
                [(x, 0, z) for x, y, z in ring] + [(x, L * 0.55, z * 0.75) for x, y, z in ring] + [(0, L, 0)]
        faces = [(0, 1 + (i + 1) % 6, 1 + i) for i in range(6)]
        for r in range(2):
            a, b = 1 + 6 * r, 1 + 6 * (r + 1)
            faces += [(a + i, a + (i + 1) % 6, b + (i + 1) % 6, b + i) for i in range(6)]
        faces += [(13 + i, 13 + (i + 1) % 6, 19) for i in range(6)]
        return verts, faces
    if kind == "sphere":
        n, m = 8, 5
        verts = [(0, 0, -W)]
        for j in range(1, m):
            ph = -math.pi / 2 + math.pi * j / m
            for i in range(n):
                th = 2 * math.pi * i / n
                verts.append((W * math.cos(ph) * math.cos(th), W * math.cos(ph) * math.sin(th), W * math.sin(ph)))
        verts.append((0, 0, W))
        faces = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
        for j in range(m - 2):
            a, b = 1 + n * j, 1 + n * (j + 1)
            faces += [(a + i, a + (i + 1) % n, b + (i + 1) % n, b + i) for i in range(n)]
        top = len(verts) - 1
        a = 1 + n * (m - 2)
        faces += [(a + i, a + (i + 1) % n, top) for i in range(n)]
        return verts, faces
    if kind in ("cone", "hair", "spike"):   # points along +Z (the normal)
        n = 4 if kind == "hair" else 6
        verts = [(W * math.cos(2 * math.pi * i / n), W * math.sin(2 * math.pi * i / n), 0) for i in range(n)]
        verts.append((0, 0, L))
        faces = [tuple(range(n))[::-1]] + [(i, (i + 1) % n, n) for i in range(n)]
        return verts, faces
    if kind == "blade":          # grass / fur strip: a tapered bent quad strip standing on the surface
        bend = rng.uniform(-0.4, 0.4) * L
        verts = [(-W, 0, 0), (W, 0, 0), (-W * 0.6, bend * 0.4, L * 0.5), (W * 0.6, bend * 0.4, L * 0.5), (0, bend, L)]
        faces = [(0, 1, 3, 2), (2, 3, 4)]
        return verts, faces
    if kind == "box":
        x, y, z = W, L, W
        verts = [(sx * x, sy * y, sz2 * z) for sx in (-1, 1) for sy in (-1, 1) for sz2 in (-1, 1)]
        faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return verts, faces
    if kind in ("flake", "scale"):  # flat irregular disc (flake) or rounded scale lying on the surface
        n = 7
        rad = [W * rng.uniform(0.6, 1.0) if kind == "flake" else W for _ in range(n)]
        verts = [(0, 0, W * 0.12)]
        for i in range(n):
            a = 2 * math.pi * i / n
            yy = math.sin(a) * L
            verts.append((rad[i] * math.cos(a), yy if kind == "flake" else max(yy, -L * 0.2), 0))
        faces = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [tuple(range(1, n + 1))[::-1]]
        return verts, faces
    raise ValueError(f"scatter shape '{kind}' unknown (grain, sphere, cone, hair, spike, blade, box, flake, scale)")


def _sample_surface(targets, n, rng, where=None, max_tries=40):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    tris = []
    for ob in targets:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        mw = ob.matrix_world
        for lt in me.loop_triangles:
            a, b, c = (mw @ me.vertices[i].co for i in lt.vertices)
            area = ((b - a).cross(c - a)).length / 2
            if area > 0:
                tris.append((a, b, c, area))
        ev.to_mesh_clear()
    if not tris:
        return []
    cum, tot = [], 0.0
    for t in tris:
        tot += t[3]
        cum.append(tot)
    import bisect
    out = []
    tries = 0
    while len(out) < n and tries < n * max_tries:
        tries += 1
        a, b, c, _ = tris[bisect.bisect_left(cum, rng.random() * tot)]
        r1, r2 = rng.random(), rng.random()
        if r1 + r2 > 1:
            r1, r2 = 1 - r1, 1 - r2
        p = a + (b - a) * r1 + (c - a) * r2
        nrm = (b - a).cross(c - a).normalized()
        if where is None or where(tuple(p), tuple(nrm)):
            out.append((p, nrm))
    return out


def scatter(ctx, target, n, shape="sphere", size=(0.004, 0.002), mat="primary", align="normal", embed=0.3,
            tilt=0.3, jitter=0.25, where=None, name="scatter", points=None):
    """Scatter n small items over the surface of target (a part or list of parts) and merge them
    into ONE part.

    size: (length, width) in metres; jitter varies both by +-jitter. align: "normal" (stand up:
    hair, spikes, grass), "tangent" (lie down: rice, scales, flakes), "random".
    embed: fraction of the item sunk into the surface. tilt: random lean (0-1).
    mat: material name, or a function (point, normal, rng) -> material name.
    where: optional filter (point, normal) -> bool, e.g. only upward faces.
    points: give your own items instead of sampling target: (point, normal) or
    (point, normal, (length, width)) or (point, normal, (length, width), material)."""
    rng = ctx.rng
    targets = target if isinstance(target, (list, tuple)) else [target]
    pts = points if points is not None else _sample_surface([t for t in targets if t is not None], n, rng, where)
    if not pts:
        return None
    bm = bmesh.new()
    mat_names = []
    for it in pts:
        p, nrm = Vector(it[0]), Vector(it[1]).normalized()
        sz = it[2] if len(it) > 2 and it[2] is not None else size
        L = sz[0] * (1 + rng.uniform(-jitter, jitter))
        W = sz[1] * (1 + rng.uniform(-jitter, jitter))
        verts, faces = _shape(shape, (L, W), rng)
        # local frame: z = up (normal or tangent-lying), y = along
        ref = Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))
        t1 = nrm.cross(ref).normalized()
        t2 = nrm.cross(t1)
        a = rng.random() * 2 * math.pi
        along = (t1 * math.cos(a) + t2 * math.sin(a))
        if align == "random":
            nrm2 = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
            up, along = nrm2, nrm2.cross(along).normalized() if nrm2.cross(along).length > 1e-6 else t1
        else:
            up = (nrm + (along * rng.uniform(-tilt, tilt))).normalized()
            along = (along - up * along.dot(up)).normalized()
        side = along.cross(up)
        sink = W * embed if shape not in ("cone", "hair", "spike", "blade") else L * embed * 0.2
        base = p - nrm * sink + (nrm * W * 0.5 if align == "tangent" else Vector((0, 0, 0)))
        bv = [bm.verts.new(base + side * x + along * y + up * z) for x, y, z in verts]
        m = it[3] if len(it) > 3 and it[3] else (mat(tuple(p), tuple(nrm), rng) if callable(mat) else mat)
        if m not in mat_names:
            mat_names.append(m)
        for f in faces:
            try:
                face = bm.faces.new([bv[i] for i in f])
                face.material_index = mat_names.index(m)
                face.smooth = shape in ("grain", "sphere")
            except ValueError:
                pass
    me = bpy.data.meshes.new("hm_scatter_tmp")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mat_names:
        if m not in ctx.mats:
            raise KeyError(f"unknown material '{m}'; palette has {sorted(ctx.mats)}")
        me.materials.append(ctx.mats[m])
    return _register(ctx, me, "scatter", name, len(pts))


# ----------------------------------------------------------------------------- coat / glaze


def _surface_area(ob):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ob.matrix_world
    me.calc_loop_triangles()
    a = 0.0
    for lt in me.loop_triangles:
        p0, p1, p2 = (mw @ me.vertices[i].co for i in lt.vertices)
        a += ((p1 - p0).cross(p2 - p0)).length / 2
    ev.to_mesh_clear()
    return a


def _mask(coverage, scale, seed=0):
    """Smooth noise mask: True on about `coverage` of the surface, in patches of ~scale metres."""
    from mathutils import noise
    th = 1.0 - 2.0 * coverage
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    return lambda p: noise.noise(Vector(p) / scale + off) * 2.2 > th


def coat(ctx, part, thickness, mat="primary", coverage=1.0, lump=None, where=None, noise_scale=None,
         name="coat", max_faces=60000, keep_inside=True):
    """Dip `part` (or a list of parts) in a coating that follows its whole surface: batter, breading,
    paint drips, moss, snow cover, mud, chocolate.

    thickness: coat thickness (m). lump: size of the coat's lumps (default 1.3 x thickness;
    bigger = craggier). coverage < 1 leaves bare windows in noise-shaped patches (noise_scale m).
    mat: name or f(point, normal, rng) -> name (e.g. darker where sauce soaked in on top).
    where: f(point, normal) -> bool, coat only there. The coated part itself stays inside."""
    targets = part if isinstance(part, (list, tuple)) else [part]
    lump = lump or thickness * 1.3
    area = sum(_surface_area(t) for t in targets)
    n = int(min(20000, max(30, area / (math.pi * (lump * 0.7) ** 2) * 1.6)))
    keep = _mask(coverage, noise_scale or lump * 6, ctx.rng.randint(0, 999)) if coverage < 1 else None
    pts = _sample_surface(targets, n, ctx.rng,
                          lambda p, nrm: (where is None or where(p, nrm)) and (keep is None or keep(p)))
    rng = ctx.rng
    items = []
    for p, nrm in pts:
        r = lump * rng.uniform(0.7, 1.25)
        c = Vector(p) + Vector(nrm) * (thickness - r * 0.55)
        m = mat(tuple(p), tuple(nrm), rng) if callable(mat) else mat
        items.append((tuple(c), tuple(nrm), (r, r), m))
    if not items:
        return None
    lumps = scatter(ctx, None, 0, shape="sphere", points=items, embed=0.0, jitter=0.0, name=name)
    ob = fuse(ctx, [lumps], voxel=lump / 2.6, smooth=0.3, iterations=2, name=name, max_faces=max_faces)
    displace(ctx, ob, lump * 0.25, lump * 1.4, kind="noise", detail=3, res=lump / 2.8, max_faces=max_faces)
    return ob


def _smoothstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))) if b != a else float(x >= a)
    return t * t * (3 - 2 * t)


def glaze(ctx, part, mat="primary", thickness=0.0005, coverage=0.6, up=0.15, where=None, patch=None,
          name="glaze", feather=0.5, drips=0, drip_len=None, pool=False):
    """A thin glossy layer poured over the top of `part` (or parts): sauce, syrup, honey, glaze,
    varnish runs, water film, melted butter, icing. It sits on upward faces (normal z > up), in
    noise-shaped patches covering ~coverage of them (patch: patch size in m).

    feather: 0 = hard cut edge (old behaviour); 0.5 = the film thins out smoothly toward its
    edges and toward steep sides, like a real pour. drips: number of runs that flow down from the
    film's lower edges, following the surface (drip_len: m, default 0.25 x the part's size),
    ending in a rounded bead. pool=True: a drip that reaches a flat surface spreads into a small
    puddle. Drips and pools are part of the same mesh (one part)."""
    from mathutils.bvhtree import BVHTree
    targets = part if isinstance(part, (list, tuple)) else [part]
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for ob in targets:
        verts, faces, _ = _evaluated_mesh_world(ob, dg)
        bv = [bm.verts.new(v) for v in verts]
        for v in verts:
            lo = Vector(map(min, lo, v)); hi = Vector(map(max, hi, v))
        for f in faces:
            try:
                bm.faces.new([bv[i] for i in f])
            except ValueError:
                pass
    bm.normal_update()
    bvh = BVHTree.FromBMesh(bm)
    size = max(hi - lo)
    from mathutils import noise
    th0 = 1.0 - 2.0 * coverage
    off = Vector([ctx.rng.uniform(0, 99) for _ in range(3)])
    psz = patch or size * 0.12

    def weight(p, nz):
        if where is not None and not where(tuple(p), (0, 0, nz)):
            return 0.0
        v = noise.noise(Vector(p) / psz + off) * 2.2 - th0
        if feather <= 0:
            return float(v > 0 and nz >= up)
        return _smoothstep(0.0, 0.9 * feather + 1e-3, v) * _smoothstep(up, up + 0.35 * feather + 1e-3, nz)

    w = {v: weight(v.co, v.normal.z) for v in bm.verts}
    drop = [f for f in bm.faces if max(w[v] for v in f.verts) < 0.02
            or (feather <= 0 and min(w[v] for v in f.verts) < 0.5)]
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    if not bm.faces:
        bm.free()
        return None
    bm.normal_update()
    out = bmesh.new()
    base = thickness * 0.12
    top, bot = {}, {}
    for v in bm.verts:
        if not v.link_faces:
            continue
        ww = w.get(v, 0.0)
        top[v] = out.verts.new(v.co + v.normal * (base + thickness * ww))
        bot[v] = out.verts.new(v.co + v.normal * base * 0.5)
    for f in bm.faces:
        out.faces.new([top[v] for v in f.verts])
        try:
            out.faces.new([bot[v] for v in reversed(f.verts)])
        except ValueError:
            pass
    for e in bm.edges:
        if len(e.link_faces) == 1:
            a, b2 = e.verts
            try:
                out.faces.new((top[a], top[b2], bot[b2], bot[a]))
            except ValueError:
                pass
    # drips: from thick film near the lower rim, flow down along the surface
    made = 0
    if drips:
        L = drip_len or size * 0.25
        cand = [v for v in bm.verts if v in top and w[v] > 0.35 and v.normal.z < 0.85
                and any(len(e.link_faces) == 1 for e in v.link_edges)]
        if not cand:
            cand = [v for v in bm.verts if v in top and w[v] > 0.3]
        ctx.rng.shuffle(cand)
        cand.sort(key=lambda v: v.co.z)
        used = []
        for v in cand:
            if made >= drips:
                break
            if any((v.co - u).length < L * 0.25 for u in used):
                continue
            used.append(v.co.copy())
            path = [v.co + v.normal * base]
            p, nrm = v.co.copy(), v.normal.copy()
            step = L / 14
            for _ in range(14):
                g = Vector((0, 0, -1))
                d = g - nrm * g.dot(nrm)
                if d.length < 1e-4:
                    break
                q = p + d.normalized() * step
                loc, n2, _, dist = bvh.find_nearest(q)
                if loc is None:
                    break
                p, nrm = loc, n2
                path.append(p + nrm * base)
            if len(path) < 3:
                continue
            r0 = thickness * ctx.rng.uniform(1.2, 1.8)
            k = len(path)
            scales = [r0 * (1.0 - 0.35 * i / (k - 1)) for i in range(k - 1)] + [r0 * 1.5]
            prof = [(math.cos(a) * 1.0, math.sin(a) * 0.55 + 0.45) for a in
                    [2 * math.pi * j / 8 for j in range(8)]]
            dbm = shapes.loft([tuple(x) for x in path], prof, scales, up=tuple(nrm), cap=True)
            _merge_bm(out, dbm)
            made += 1
            if pool and nrm.z > 0.75:
                pbm = shapes.lathe([(0.0, thickness * 0.6), (r0 * 3.2, thickness * 0.35), (r0 * 3.6, 0.0)], 16)
                for pv in pbm.verts:
                    pv.co = Vector(path[-1]) + Vector((pv.co.x, pv.co.y, pv.co.z))
                _merge_bm(out, pbm)
    me = bpy.data.meshes.new("hm_glaze_tmp")
    out.normal_update()
    out.to_mesh(me)
    out.free()
    bm.free()
    me.materials.append(ctx.mats[mat])
    ob = _register(ctx, me, "glaze", name, 1)
    ob["hm_drips"] = made
    if feather <= 0:
        sm = ob.modifiers.new("Smooth", "SMOOTH")
        sm.factor = 0.5
        sm.iterations = 3
        _apply_modifiers(ob)
    _smooth_all(ob.data)
    return ob


def _merge_bm(dst, src):
    vm = {v: dst.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            dst.faces.new([vm[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


# ----------------------------------------------------------------------------- repeat (copy / array / radial)

class _Group:
    def __init__(self, ctx):
        self.ctx, self.parts, self.bones = ctx, [], []

    def __enter__(self):
        self._start = len(self.ctx.parts)
        self._before = set(id(p) for p in self.ctx.parts)
        self.bones = []                       # bones declared inside the block (ctx.bone)
        stack = getattr(self.ctx, "_bone_groups", None)
        if stack is not None:
            stack.append(self.bones)
        return self

    def __exit__(self, *exc):
        self.parts = [p for p in self.ctx.parts if id(p) not in self._before]
        stack = getattr(self.ctx, "_bone_groups", None)
        if stack is not None and self.bones in stack:
            stack.remove(self.bones)
        return False

    def __iter__(self):
        return iter(self.parts)

    def __len__(self):
        return len(self.parts)


def group(ctx):
    """Collect the parts made inside a `with` block, to copy them as a unit:
        with ctx.group() as leg:
            build_leg(ctx, ...)
        ctx.radial(leg, 8, axis=(0, 0, 1), center=(0, 0, 0))"""
    return _Group(ctx)


def _xform(move=(0, 0, 0), rot=(0, 0, 0), about=(0, 0, 0), scale=1.0, axis=None, angle=0.0, mirror=None):
    from mathutils import Matrix, Euler
    T = Matrix.Translation(Vector(move))
    A = Matrix.Translation(Vector(about))
    Ai = Matrix.Translation(-Vector(about))
    if axis is not None:
        R = Matrix.Rotation(math.radians(angle), 4, Vector(axis).normalized())
    else:
        R = Euler(tuple(math.radians(a) for a in rot), "XYZ").to_matrix().to_4x4()
    S = Matrix.Diagonal((scale, scale, scale, 1.0)) if not isinstance(scale, (list, tuple)) else \
        Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    M = Matrix.Identity(4)
    if mirror:
        ax = "xyz".index(mirror.lower())
        d = [1.0, 1.0, 1.0, 1.0]
        d[ax] = -1.0
        M = Matrix.Diagonal(d)
    return T @ A @ R @ S @ M @ Ai


def copy(ctx, parts, move=(0, 0, 0), rot=(0, 0, 0), about=(0, 0, 0), scale=1.0, axis=None, angle=0.0,
         mirror=None, linked=True):
    """Copy parts (a list, a group, or one part) with a transform: move (m), rot (deg, XYZ) or
    axis+angle, about (pivot), scale, mirror ("x"/"y"/"z" across the pivot plane).
    linked=True shares mesh data between copies (tiny .blend/.glb, edits to one mesh affect all);
    each copy still counts as a part. Returns the new parts."""
    src = list(parts) if not hasattr(parts, "matrix_world") else [parts]
    group_bones = list(getattr(parts, "bones", None) or [])
    bpy.context.view_layer.update()          # matrix_world of freshly made parts is stale until then
    if linked and not mirror:
        # bake modifiers (auto bevel) into the source mesh first: exporters apply modifiers per
        # object, which would give every linked copy its own mesh again
        for ob in src:
            if len(ob.modifiers):
                _apply_modifiers(ob)
    M = _xform(move, rot, about, scale, axis, angle, mirror)
    out = []
    for ob in src:
        if len(ctx.parts) >= ctx.hard_limit:
            from .ctx import BudgetExceeded
            raise BudgetExceeded(f"zone '{ctx.id}' hit the hard limit of {ctx.hard_limit} parts while copying")
        new = ob.copy()
        if not linked or mirror:
            new.data = ob.data.copy()
        ctx._n += 1
        bits = ob.name.split(".")
        base = bits[1] if len(bits) >= 3 else "copy"
        new.name = f"{ctx.id}.{base}.{ctx._n:04d}"
        ctx.coll.objects.link(new)
        mw = M @ ob.matrix_world
        if mirror:
            # bake the mirror into the mesh so no copy carries a negative scale
            new.matrix_world = ob.matrix_world.copy()
            new.data.transform(ob.matrix_world.inverted() @ M @ ob.matrix_world)
            new.data.flip_normals()
        else:
            new.matrix_world = mw
        new["hm_zone"] = ctx.id
        ctx.parts.append(new)
        out.append(new)
    out = _Copied(out)
    if hasattr(ctx, "_bones"):
        from .bones import copy_bones
        out.bones = copy_bones(ctx, src, out, M, group_bones)
    return out


class _Copied(list):
    """The parts ctx.copy made; .bones = the bones it copied with them (name~k)."""
    bones = ()


def array(ctx, parts, n, move=(0, 0, 0), rot=(0, 0, 0), about=(0, 0, 0), scale=1.0, linked=True):
    """n - 1 further copies, each one step (move/rot/scale) beyond the previous: rows of windows,
    vertebrae, fence posts, rungs, stairs, a spiral staircase (move + rot). Returns all new parts."""
    out, cur = [], parts
    for _ in range(int(n) - 1):
        cur = copy(ctx, cur, move=move, rot=rot, about=about, scale=scale, linked=linked)
        out += cur
    return out


def radial(ctx, parts, n, axis=(0, 0, 1), center=(0, 0, 0), angle=360.0, linked=True):
    """n copies spread around an axis through center (the originals are copy 0): wheel spokes,
    petals, legs of a spider or a table, columns around a rotunda, bolts on a flange.
    angle < 360 spreads them over an arc (end included)."""
    src = parts if not hasattr(parts, "matrix_world") else [parts]
    step = angle / n if abs(angle) >= 360 else angle / max(1, n - 1)
    out = []
    for k in range(1, int(n)):
        out += copy(ctx, src, axis=axis, angle=step * k, about=center, linked=linked)
    return out


# ----------------------------------------------------------------------------- recipes


def texture(ctx, part, recipe, **over):
    """Apply a named texture recipe (hmlib/textures.py) to a part or list of parts."""
    from . import textures as T
    r = T.RECIPES.get(recipe)
    if r is None:
        raise KeyError(f"unknown texture recipe '{recipe}'; known: {', '.join(sorted(T.RECIPES))}")
    return r["apply"](ctx, part, **over)


def install(cls):
    cls.coat = coat
    cls.glaze = glaze
    cls.group = group
    cls.copy = copy
    cls.array = array
    cls.radial = radial
    cls.fuse = fuse
    cls.displace = displace
    cls.scatter = scatter
    cls.texture = texture
