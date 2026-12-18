"""Materials and low-level mesh builders (bmesh only, no bpy.ops, so they work
headless and fast). Every builder returns a bmesh centred on the origin with
its main axis along local +Z; ctx.py places it in the world."""
import math

import bmesh
import bpy


# ----------------------------------------------------------------- materials
def _set(bsdf, name, value):
    sock = bsdf.inputs.get(name)
    if sock is not None:
        sock.default_value = value


def _gltf_output_group():
    """Node group the glTF exporter reads `Thickness` from (for KHR_materials_volume)."""
    g = bpy.data.node_groups.get("glTF Material Output")
    if g is None:
        g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    if not g.interface.items_tree:
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        g.interface.new_socket("Thickness", in_out="INPUT", socket_type="NodeSocketFloat")
    return g


def add_bump(m, bump):
    """Shader-only relief: procedural texture (world position) -> Bump -> BSDF normal (+ coat).
    bump = {"kind": noise|voronoi|wave|checker|bricks, "scale": feature size in metres,
            "strength": 0-1, "distance": m (default scale/4), "distortion": for wave}.
    Shows in Blender renders (Cycles/EEVEE); glTF cannot carry procedural textures."""
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        return
    kind = bump.get("kind", "noise")
    feat = max(1e-5, float(bump.get("scale", 0.005)))
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    if kind == "voronoi":
        tx = nt.nodes.new("ShaderNodeTexVoronoi")
        out = tx.outputs["Distance"]
    elif kind == "wave":
        tx = nt.nodes.new("ShaderNodeTexWave")
        tx.wave_type = "BANDS"
        tx.inputs["Distortion"].default_value = float(bump.get("distortion", 0.5))
        out = tx.outputs["Fac"]
    elif kind == "checker":
        tx = nt.nodes.new("ShaderNodeTexChecker")
        out = tx.outputs["Fac"]
    elif kind == "bricks":
        tx = nt.nodes.new("ShaderNodeTexBrick")
        out = tx.outputs["Fac"]
    else:
        tx = nt.nodes.new("ShaderNodeTexNoise")
        if "Detail" in tx.inputs:
            tx.inputs["Detail"].default_value = 6.0
        out = tx.outputs["Fac"]
    tx.inputs["Scale"].default_value = 1.0 / feat
    nt.links.new(geo.outputs["Position"], tx.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = float(bump.get("strength", 0.4))
    bp.inputs["Distance"].default_value = float(bump.get("distance", feat / 4))
    nt.links.new(out, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    if "Coat Normal" in bsdf.inputs and bump.get("coat", False):
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Coat Normal"])


def make_materials(palette):
    """Palette roles -> Blender materials (Principled BSDF), with the physical fields of
    hmlib/materials.py: ior, transmission, volume absorption, coat, sheen, subsurface, alpha."""
    mats = {}
    for name, d in palette.items():
        m = bpy.data.materials.get("hm_" + name) or bpy.data.materials.new("hm_" + name)
        col = list(d.get("color", [0.5, 0.5, 0.5]))[:3]
        metal, rough = float(d.get("metal", 0.0)), float(d.get("rough", 0.5))
        tr = float(d.get("transmission") or 0.0)
        # viewport values only drive the Workbench preview: full metal renders near-black there,
        # so cap it; transmissive parts show their absorption tint, lightened and see-through
        view = col
        if tr > 0 and d.get("absorb"):
            view = [0.35 + 0.65 * c for c in d["absorb"]]
        m.diffuse_color = view + [1.0 - 0.55 * tr]
        m.metallic = min(metal, 0.45)
        m.roughness = max(rough, 0.3)
        if hasattr(m, "use_nodes"):
            m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        out = nt.nodes.get("Material Output")
        if bsdf:
            _set(bsdf, "Base Color", col + [1.0])
            _set(bsdf, "Metallic", metal)
            _set(bsdf, "Roughness", rough)
            if d.get("ior") is not None:
                _set(bsdf, "IOR", float(d["ior"]))
            if d.get("specular") is not None:
                _set(bsdf, "Specular IOR Level", float(d["specular"]))
            if tr:
                _set(bsdf, "Transmission Weight", tr)
            if d.get("coat"):
                _set(bsdf, "Coat Weight", float(d["coat"]))
                _set(bsdf, "Coat Roughness", float(d.get("coat_rough", 0.05)))
            if d.get("sheen"):
                _set(bsdf, "Sheen Weight", float(d["sheen"]))
                _set(bsdf, "Sheen Roughness", float(d.get("sheen_rough", 0.5)))
                # sheen takes the surface's own hue (velvet, peach fuzz, mushroom cap); the default
                # white tint exports as a white KHR_materials_sheen colour and greys dark surfaces
                tint = d.get("sheen_tint") or [min(1.0, c * 1.6 + 0.04) for c in col]
                _set(bsdf, "Sheen Tint", list(tint)[:3] + [1.0])
            if d.get("sss"):
                _set(bsdf, "Subsurface Weight", float(d["sss"]))
                _set(bsdf, "Subsurface Radius", tuple(d.get("sss_radius", (1.0, 0.2, 0.1))))
                _set(bsdf, "Subsurface Scale", float(d.get("sss_scale", 0.01)))
            if d.get("alpha") is not None and float(d["alpha"]) < 1:
                _set(bsdf, "Alpha", float(d["alpha"]))
                if hasattr(m, "surface_render_method"):
                    m.surface_render_method = "BLENDED"
            if d.get("emit"):
                _set(bsdf, "Emission Color", col + [1.0])
                _set(bsdf, "Emission Strength", float(d["emit"]))
        if out is not None and d.get("absorb") is not None and tr:
            va = nt.nodes.get("hm_absorb") or nt.nodes.new("ShaderNodeVolumeAbsorption")
            va.name = "hm_absorb"
            va.inputs["Color"].default_value = list(d["absorb"])[:3] + [1.0]
            # Beer-Lambert: transmitted colour = absorb after absorb_dist metres
            va.inputs["Density"].default_value = 1.0 / max(float(d.get("absorb_dist", 0.01)), 1e-4)
            nt.links.new(va.outputs[0], out.inputs["Volume"])
        if d.get("bump") and not nt.nodes.get("Bump"):
            add_bump(m, d["bump"])
        if d.get("thickness"):
            gn = nt.nodes.get("hm_gltf") or nt.nodes.new("ShaderNodeGroup")
            gn.name = "hm_gltf"
            gn.node_tree = _gltf_output_group()
            gn.inputs["Thickness"].default_value = float(d["thickness"])
        mats[name] = m
    return mats


# ----------------------------------------------------------------- helpers
def _smooth_sides(bm, cap_normal_z=0.99):
    """Smooth side faces, flat caps, and mark the cap rims sharp."""
    for f in bm.faces:
        f.smooth = abs(f.normal.z) < cap_normal_z
    for e in bm.edges:
        fs = e.link_faces
        if len(fs) == 2 and fs[0].smooth != fs[1].smooth:
            e.smooth = False


def _all_smooth(bm):
    for f in bm.faces:
        f.smooth = True


# ----------------------------------------------------------------- builders
def box(size, taper=None):
    """size=(x,y,z). taper=(sx,sy) scales the +Z face (frustum / armour plate)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
        if taper and v.co.z > 0:
            v.co.x *= taper[0]
            v.co.y *= taper[1]
    return bm


def cylinder(r, depth, verts=16, r2=None):
    """Closed cylinder (or cone/frustum when r2 is given) along Z."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=max(3, int(verts)),
                          radius1=r, radius2=r if r2 is None else r2, depth=depth)
    if verts >= 10:
        _smooth_sides(bm)
    return bm


def tube(r_out, r_in, depth, verts=24):
    """Hollow cylinder (ring / collar / barrel) along Z."""
    bm = bmesh.new()
    n = max(3, int(verts))
    h = depth / 2
    rings = []
    for r, z in ((r_out, -h), (r_out, h), (r_in, h), (r_in, -h)):
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n),
                                    r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a in range(4):
        ra, rb = rings[a], rings[(a + 1) % 4]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if n >= 10:
        _smooth_sides(bm)
    return bm


def sphere(r, verts=16, hemi=False):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=max(6, int(verts)), v_segments=max(4, int(verts) // 2), radius=r)
    if hemi:
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-6], context="VERTS")
        edges = [e for e in bm.edges if e.is_boundary]
        if edges:
            bmesh.ops.edgeloop_fill(bm, edges=edges)
    _all_smooth(bm)
    if hemi:
        for f in bm.faces:
            if f.normal.z < -0.99:
                f.smooth = False
    return bm


def torus(R, r, verts=24, minor=8):
    bm = bmesh.new()
    n, m = max(3, int(verts)), max(3, int(minor))
    grid = []
    for i in range(n):
        a = 2 * math.pi * i / n
        row = []
        for j in range(m):
            b = 2 * math.pi * j / m
            rr = R + r * math.cos(b)
            row.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), r * math.sin(b))))
        grid.append(row)
    for i in range(n):
        for j in range(m):
            bm.faces.new((grid[i][j], grid[(i + 1) % n][j], grid[(i + 1) % n][(j + 1) % m], grid[i][(j + 1) % m]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _all_smooth(bm)
    return bm


def prism(profile, depth, smooth=0):
    """Extrude a 2D polygon (list of (x,y), any winding, may be concave) along Z.
    smooth=k rounds the outline (Catmull-Rom, k points per edge) and shades the sides smooth:
    pebbles, pumpkin slices, cushions, organic cut shapes."""
    if smooth and smooth > 1:
        profile = catmull(profile, int(smooth), True)
    bm = bmesh.new()
    h = depth / 2
    bot = [bm.verts.new((x, y, -h)) for x, y in profile]
    top = [bm.verts.new((x, y, h)) for x, y in profile]
    n = len(profile)
    bm.faces.new(bot)
    bm.faces.new(top)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if smooth and smooth > 1:
        _smooth_sides(bm)
    return bm


def wedge(size):
    """Right-angle wedge: full height at -Y, sloping to zero at +Y (ramp, armour slope)."""
    sx, sy, sz = size
    return _rotate_prism_x([(-sy / 2, -sz / 2), (sy / 2, -sz / 2), (-sy / 2, sz / 2)], sx)


def _rotate_prism_x(profile_yz, length_x):
    bm = prism(profile_yz, length_x)
    # prism is extruded along Z with profile in XY; rotate so profile is YZ, extrusion X
    for v in bm.verts:
        x, y, z = v.co
        v.co = (z, x, y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def lathe(profile_rz, verts=24, smooth=0):
    """Revolve a (r, z) polyline around Z. Endpoints with r=0 close the shape.
    Good for drill bits, nozzles, gun barrels with steps, knobs. smooth=k rounds the profile
    (Catmull-Rom, k points per segment) and keeps every edge soft: vases, gourds, mushroom caps."""
    if smooth and smooth > 1:
        profile_rz = [(max(0.0, r), z) for r, z in catmull(profile_rz, int(smooth), False)]
    bm = bmesh.new()
    n = max(3, int(verts))
    rings = []
    for r, z in profile_rz:
        if r <= 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / n),
                                        r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a in range(len(rings) - 1):
        ra, rb = rings[a], rings[a + 1]
        if len(ra) == 1 and len(rb) == 1:
            continue
        for i in range(n):
            j = (i + 1) % n
            if len(ra) == 1:
                bm.faces.new((ra[0], rb[i], rb[j]))
            elif len(rb) == 1:
                bm.faces.new((ra[i], ra[j], rb[0]))
            else:
                bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
    for ring in (rings[0], rings[-1]):
        if len(ring) > 2:
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _all_smooth(bm)
    # sharpen steps: edges whose faces differ a lot in angle
    for e in ([] if smooth and smooth > 1 else bm.edges):
        fs = e.link_faces
        if len(fs) == 2 and fs[0].normal.angle(fs[1].normal, 0) > math.radians(35):
            e.smooth = False
    return bm


def catmull(points, per_seg=4, closed=False):
    """Catmull-Rom resample of a polyline of tuples (any dimension): `per_seg` points per segment,
    passing through every input point. Smooths paths and profiles."""
    P = [tuple(float(c) for c in p) for p in points]
    n = len(P)
    if n < 3 or per_seg <= 1:
        return P
    out = []
    segs = n if closed else n - 1
    for i in range(segs):
        p0 = P[(i - 1) % n] if closed else P[max(i - 1, 0)]
        p1, p2 = P[i], P[(i + 1) % n]
        p3 = P[(i + 2) % n] if closed else P[min(i + 2, n - 1)]
        for k in range(per_seg):
            t = k / per_seg
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2
                                    + (-a + 3 * b - 3 * c + d) * t3) for a, b, c, d in zip(p0, p1, p2, p3)))
    if not closed:
        out.append(P[-1])
    return out


def _lerp_list(vals, m, closed=False):
    """Resample per-point values (numbers, tuples or profiles) to m points by linear interpolation."""
    n = len(vals)
    if n == m:
        return list(vals)

    def mix(a, b, t):
        if isinstance(a, (int, float)):
            return a + (b - a) * t
        return type(a)(mix(x, y, t) for x, y in zip(a, b)) if not isinstance(a, list) else [mix(x, y, t) for x, y in zip(a, b)]
    out = []
    span = n if closed else n - 1
    for k in range(m):
        f = k / (m if closed else max(m - 1, 1)) * span
        i = min(int(f), span - 1 if not closed else n - 1)
        t = f - i
        out.append(mix(vals[i], vals[(i + 1) % n], t))
    return out


def loft(path, profile, scales, up=(0.0, 0.0, 1.0), cap=True, twist=0.0, closed=False, samples=1,
         smooth_profile=0):
    """Sweep a closed 2D profile along a 3D path [(x, y, z), ...] (world coords).

    profile   [(x, y), ...] for the whole path, or one profile per path point (same vertex count
              each): the section morphs along the path (round neck -> flat blade, square -> star).
    scales    one (sx, sy) or number per path point (or a single number): widths along the path.
    twist     degrees: a number spreads that much rotation from start to end, a list gives the
              angle per path point (twisted horns, drill flutes, ribbons, screws).
    closed    the path is a loop (ring, torus-like rims, tyres, bangles): no caps, ends joined.
    samples   Catmull-Rom points per path segment (1 = use the path as given; 4-6 = smooth curve).
    smooth_profile  Catmull-Rom points per profile edge (rounds a coarse profile).
    The profile's x runs sideways, y towards `up` (kept as upright as the path allows). Writes a UV
    layer (u around the section, v along the path) so the part can be textured or baked.
    Eggplants, fish, leaves, horns, blades, tapered limbs, handles, bananas, tentacles."""
    from mathutils import Vector, Matrix
    P = [tuple(p) for p in path]
    n0 = len(P)
    per_point = isinstance(profile[0][0], (list, tuple))
    profs = [list(map(tuple, pr)) for pr in profile] if per_point else None
    if isinstance(scales, (list, tuple)) and len(scales) == n0:
        sc = [(s, s) if isinstance(s, (int, float)) else tuple(s) for s in scales]
    else:
        s0 = scales if isinstance(scales, (int, float)) else scales
        sc = [(s0, s0) if isinstance(s0, (int, float)) else tuple(s0)] * n0
    if isinstance(twist, (list, tuple)):
        tw = [float(t) for t in twist]
    else:
        tw = [float(twist) * i / max(n0 - 1, 1) for i in range(n0)] if not closed else \
             [float(twist) * i / n0 for i in range(n0)]
    if samples and samples > 1 and n0 >= 3:
        P = catmull(P, samples, closed)
        m = len(P)
        sc = _lerp_list(sc, m, closed)
        tw = _lerp_list(tw, m, closed)
        if profs:
            profs = _lerp_list(profs, m, closed)
    if smooth_profile and smooth_profile > 1:
        if profs:
            profs = [catmull(pr, smooth_profile, True) for pr in profs]
        else:
            profile = catmull([tuple(p) for p in profile], smooth_profile, True)
    bm = bmesh.new()
    PV = [Vector(p) for p in P]
    N = len(PV)
    upv = Vector(up).normalized()
    rings = []
    prev_side = None
    for i, p in enumerate(PV):
        if closed:
            t = (PV[(i + 1) % N] - PV[(i - 1) % N]).normalized()
        else:
            t = (PV[min(i + 1, N - 1)] - PV[max(i - 1, 0)]).normalized()
        side = t.cross(upv)
        if side.length < 1e-6:
            side = prev_side or Vector((1, 0, 0))
        side.normalize()
        prev_side = side
        nrm = side.cross(t).normalized()
        if tw[i]:
            R = Matrix.Rotation(math.radians(tw[i]), 3, t)
            side, nrm = R @ side, R @ nrm
        sx, sy = sc[i]
        pr = profs[i] if profs else profile
        rings.append([bm.verts.new(p + side * (x * sx) + nrm * (y * sy)) for x, y in pr])
    n = len(rings[0])
    pairs = list(zip(rings, rings[1:]))
    if closed:
        pairs.append((rings[-1], rings[0]))
    faces = []
    for a, b in pairs:
        for i in range(n):
            j = (i + 1) % n
            faces.append(bm.faces.new((a[i], a[j], b[j], b[i])))
    if cap and not closed:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    # UVs: u around the section, v along the path length
    lens = [0.0]
    for a, b in zip(PV, PV[1:] + ([PV[0]] if closed else [])):
        lens.append(lens[-1] + (b - a).length)
    total = max(lens[-1], 1e-9)
    uv = bm.loops.layers.uv.new("UVMap")
    ring_of = {}
    for ri, ring in enumerate(rings):
        for vi, v in enumerate(ring):
            ring_of[v] = (ri, vi)
    for k, f in enumerate(faces):
        ri, i = divmod(k, n)
        for loop in f.loops:
            r2, vi = ring_of[loop.vert]
            rr = ri if r2 == ri else ri + 1
            uu = i if vi == i else i + 1
            loop[uv].uv = (uu / n, lens[rr] / total)
    return bm


def sheet(points, thickness=0.03, keep=None):
    """A continuous thin surface from a grid of world points points[i][j] (i along s, j along t),
    solidified to `thickness`. keep[i][j] (one per cell, ns x nt) removes cells for holes/tears;
    the open rims of removed cells get side walls. Smooth shaded, UVs (i/ns, j/nt)."""
    from mathutils import Vector
    ns, nt = len(points) - 1, len(points[0]) - 1
    P = [[Vector(points[i][j]) for j in range(nt + 1)] for i in range(ns + 1)]
    if keep is None:
        keep = [[True] * nt for _ in range(ns)]

    def nrm(i, j):
        a = P[min(i + 1, ns)][j] - P[max(i - 1, 0)][j]
        b = P[i][min(j + 1, nt)] - P[i][max(j - 1, 0)]
        n = a.cross(b)
        return n.normalized() if n.length > 1e-12 else Vector((0, 0, 1))

    used = set()
    for i in range(ns):
        for j in range(nt):
            if keep[i][j]:
                used.update({(i, j), (i + 1, j), (i, j + 1), (i + 1, j + 1)})
    bm = bmesh.new()
    top, bot = {}, {}
    h = thickness * 0.5
    for (i, j) in used:
        n = nrm(i, j)
        top[i, j] = bm.verts.new(P[i][j] + n * h)
        bot[i, j] = bm.verts.new(P[i][j] - n * h)
    uv = bm.loops.layers.uv.new("UVMap")

    def face(vs, ij):
        try:
            f = bm.faces.new(vs)
        except ValueError:
            return
        f.smooth = True
        for lp, (a, b) in zip(f.loops, ij):
            lp[uv].uv = (a / ns, b / nt)

    for i in range(ns):
        for j in range(nt):
            if not keep[i][j]:
                continue
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            face([top[k] for k in c], c)
            face([bot[k] for k in c[::-1]], c[::-1])
            # side walls on edges whose neighbour cell is missing
            for (a, b), (di, dj) in zip(((c[0], c[1]), (c[1], c[2]), (c[2], c[3]), (c[3], c[0])),
                                        ((0, -1), (1, 0), (0, 1), (-1, 0))):
                ni, nj = i + di, j + dj
                if 0 <= ni < ns and 0 <= nj < nt and keep[ni][nj]:
                    continue
                face([top[b], top[a], bot[a], bot[b]], [b, a, a, b])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
