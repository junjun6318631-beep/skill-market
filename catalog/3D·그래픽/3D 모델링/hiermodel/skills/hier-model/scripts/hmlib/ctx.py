"""ZoneContext: the only API a zone module needs.

    def build(ctx):
        body = ctx.box((0, 0, 1.2), (0.6, 0.4, 0.5), mat="primary")
        f = ctx.face(body, "-Y")                 # front face of the box
        ctx.box(f.at(0, 0.2, 0.01), (0.3, 0.1, 0.02), orient=f, mat="dark")

Every call creates ONE part (one Blender object) and returns it.
Positions are world coordinates in metres (Z up, model faces -Y, +X = model's left).

Orientation options (pick one):
    dir=(x,y,z)        local +Z of the part points along this vector (cylinders, pipes)
    orient=face|frame  local X,Y,Z = face.u, face.v, face.n (lay things on a face)
    rot=(rx,ry,rz)     Euler XYZ in degrees
  plus spin=deg        extra rotation about the part's own local Z
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector

from . import shapes


class Frame:
    """A placement frame: origin + orthonormal axes u (local X), v (local Y), n (local Z).
    Faces returned by ctx.face() are Frames with a width (along u) and height (along v)."""

    def __init__(self, center, u, v, n, w=0.0, h=0.0):
        self.center = Vector(center)
        self.u, self.v, self.n = Vector(u).normalized(), Vector(v).normalized(), Vector(n).normalized()
        self.w, self.h = w, h

    def at(self, fu=0.0, fv=0.0, off=0.0):
        """Point on the face. fu, fv in [-0.5, 0.5] = fraction of width/height from the centre,
        off = distance along the normal (positive = outward)."""
        return tuple(self.center + self.u * (fu * self.w) + self.v * (fv * self.h) + self.n * off)

    def at_abs(self, du=0.0, dv=0.0, off=0.0):
        """Like at() but du, dv in metres."""
        return tuple(self.center + self.u * du + self.v * dv + self.n * off)

    def sub(self, fu0, fv0, fu1, fv1):
        """Sub-rectangle of the face, fractions in [-0.5, 0.5]."""
        c = Vector(self.at((fu0 + fu1) / 2, (fv0 + fv1) / 2))
        return Frame(c, self.u, self.v, self.n, abs(fu1 - fu0) * self.w, abs(fv1 - fv0) * self.h)

    def offset(self, off):
        return Frame(self.center + self.n * off, self.u, self.v, self.n, self.w, self.h)

    def matrix3(self):
        return Matrix((self.u, self.v, self.n)).transposed()

    def __repr__(self):
        c = self.center
        return f"Frame(c=({c.x:.3f},{c.y:.3f},{c.z:.3f}) n=({self.n.x:.2f},{self.n.y:.2f},{self.n.z:.2f}) w={self.w:.3f} h={self.h:.3f})"


def frame_from_dir(direction, origin=(0, 0, 0)):
    n = Vector(direction).normalized()
    q = n.to_track_quat("Z", "Y")
    m = q.to_matrix()
    return Frame(origin, m.col[0], m.col[1], m.col[2])


_FACE_AXES = {"+X": (0, 1), "-X": (0, -1), "+Y": (1, 1), "-Y": (1, -1), "+Z": (2, 1), "-Z": (2, -1)}


class BudgetExceeded(Exception):
    pass


class ZoneContext:
    def __init__(self, spec, zone, collection, materials, hard_limit_factor=1.6):
        from . import spec as specmod
        self._specmod = specmod
        self.spec = spec
        self.zone = zone
        self.id = zone["id"]
        self.coll = collection
        self.mats = materials
        self.style = spec["style"]
        self.density = float(self.style.get("detail_density", 1.0))
        sh = self.style.get("shape") or {}
        self.flat = bool(sh.get("flat"))
        self.max_verts = int(sh.get("max_verts") or 0)
        b = spec.get("bounds")
        height = (b["max"][2] - b["min"][2]) if b else 2.0
        self.voxel = float(sh.get("voxel") or 0) * height      # grid size in metres (0 = off)
        self.bbox_min = Vector(zone["bbox"]["min"])
        self.bbox_max = Vector(zone["bbox"]["max"])
        self.budget = specmod.budget_of(spec, self.id)
        self.hard_limit = int(self.budget * hard_limit_factor) + 10
        self.parts = []
        self.rng = random.Random(self.id)
        self._n = 0
        self.model_dir = None          # set by the runner (neighbour proxies live in <model>/out/zones)
        self.all_parts = None          # finish passes only: every assembled part

    # ------------------------------------------------------------ info
    @property
    def count(self):
        return len(self.parts)

    @property
    def remaining(self):
        return self.budget - len(self.parts)

    @property
    def center(self):
        return tuple((self.bbox_min + self.bbox_max) / 2)

    @property
    def size(self):
        return tuple(self.bbox_max - self.bbox_min)

    def anchor(self, ref):
        """'name' (this zone, its ancestors/descendants) or 'zone.name' (any zone)."""
        return tuple(self._specmod.resolve_anchor(self.spec, ref, self.id))

    def sides(self):
        """(+1, -1): loop to place symmetric features inside one zone, x * s."""
        return (1, -1)

    # ------------------------------------------------------------ core
    def _auto_verts(self, r):
        v = int((10 + r * 160) * self.density)
        v = max(6, min(48, v - v % 2))
        return self._cap_verts(v)

    def _cap_verts(self, v):
        """style.shape.max_verts caps round parts (low-poly / PS1 looks)."""
        if self.max_verts and v > self.max_verts:
            return self.max_verts
        return v

    def _auto_bevel(self, dims):
        mn = min(d for d in dims if d > 0) if any(d > 0 for d in dims) else 0
        if mn < 0.015:
            return 0.0
        return min(float(self.style.get("bevel", 0.01)), mn * float(self.style.get("bevel_ratio", 0.12)))

    def _voxelize(self, bm, center, q):
        """Voxel style: replace the part by an axis-aligned box on the grid that covers it."""
        g = self.voxel
        m = q.to_matrix()
        lo = Vector((1e9, 1e9, 1e9)); hi = Vector((-1e9, -1e9, -1e9))
        for v in bm.verts:
            p = m @ v.co
            lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
        bm.free()
        lo = lo + Vector(center); hi = hi + Vector(center)
        a = Vector([math.floor(lo[i] / g + 0.25) * g for i in range(3)])
        b = Vector([math.ceil(hi[i] / g - 0.25) * g for i in range(3)])
        for i in range(3):
            if b[i] - a[i] < g - 1e-9:
                c = round(((lo[i] + hi[i]) / 2) / g - 0.5) * g
                a[i], b[i] = c, c + g
        # snapped boxes share planes; inflate each a hair (later parts - usually the detail - a bit
        # more) so coincident faces do not z-fight in renders and viewers
        eps = g * 0.004 * (1 + self._n % 6)
        size = tuple(b - a + Vector((2 * eps,) * 3))
        return shapes.box(size), tuple((a + b) / 2), size

    def _rotation(self, rot, dir, orient, spin):
        if orient is not None:
            m = orient.matrix3() if isinstance(orient, Frame) else Matrix(orient).transposed()
            q = m.to_quaternion()
        elif dir is not None:
            q = Vector(dir).normalized().to_track_quat("Z", "Y")
        elif rot is not None:
            from mathutils import Euler
            q = Euler([math.radians(a) for a in rot], "XYZ").to_quaternion()
        else:
            q = Quaternion()
        if spin:
            q = q @ Quaternion((0, 0, 1), math.radians(spin))
        return q

    def _make(self, kind, bm, center, mat, bevel, rot=None, dir=None, orient=None, spin=0.0, name=None, dims=None):
        if len(self.parts) >= self.hard_limit:
            bm.free()
            raise BudgetExceeded(f"zone '{self.id}' hit the hard limit of {self.hard_limit} parts "
                                 f"(budget {self.budget}); reduce detail")
        if mat not in self.mats:
            bm.free()
            raise KeyError(f"unknown material '{mat}'; palette has {sorted(self.mats)}")
        self._n += 1
        nm = f"{self.id}.{name or kind}.{self._n:04d}"
        if self.voxel > 0:
            bm, center, dims = self._voxelize(bm, center, self._rotation(rot, dir, orient, spin))
            rot = dir = orient = None
            spin = 0.0
            bevel = 0
        me = bpy.data.meshes.new(nm)
        bm.to_mesh(me)
        bm.free()
        if self.flat:
            for poly in me.polygons:
                poly.use_smooth = False
        me.materials.append(self.mats[mat])
        ob = bpy.data.objects.new(nm, me)
        self.coll.objects.link(ob)
        ob.location = Vector(center)
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = self._rotation(rot, dir, orient, spin)
        if bevel == "auto":
            bevel = self._auto_bevel(dims or (1, 1, 1))
        if bevel and bevel > 0:
            md = ob.modifiers.new("Bevel", "BEVEL")
            md.width = bevel
            md.segments = int(self.style.get("bevel_segments", 2))
            md.limit_method = "ANGLE"
            md.angle_limit = math.radians(40)
        ob["hm_zone"] = self.id
        ob["hm_kind"] = kind
        self.parts.append(ob)
        return ob

    # ------------------------------------------------------------ primitives
    def box(self, center, size, mat="primary", bevel="auto", taper=None, **o):
        """Box of size (x,y,z) in its local axes. taper=(sx,sy) narrows the local +Z face."""
        return self._make("box", shapes.box(size, taper), center, mat, bevel, dims=size, **o)

    def cyl(self, center, r, depth, mat="metal", verts=None, r2=None, bevel="auto", **o):
        """Cylinder along local Z (use dir=...). r2 makes a cone/frustum."""
        v = self._cap_verts(verts) if verts else self._auto_verts(max(r, r2 or 0))
        return self._make("cyl", shapes.cylinder(r, depth, v, r2), center, mat, bevel, dims=(2 * r, 2 * r, depth), **o)

    def tube(self, center, r_out, r_in, depth, mat="metal", verts=None, bevel="auto", **o):
        v = self._cap_verts(verts) if verts else self._auto_verts(r_out)
        return self._make("tube", shapes.tube(r_out, r_in, depth, v), center, mat, bevel,
                          dims=(r_out - r_in, r_out - r_in, depth), **o)

    def sphere(self, center, r, mat="metal", verts=None, hemi=False, **o):
        v = self._cap_verts(verts) if verts else self._auto_verts(r)
        return self._make("sphere", shapes.sphere(r, v, hemi), center, mat, 0, **o)

    def torus(self, center, R, r, mat="metal", verts=None, minor=8, **o):
        v = self._cap_verts(verts) if verts else self._auto_verts(R)
        return self._make("torus", shapes.torus(R, r, v, minor), center, mat, 0, **o)

    def prism(self, center, profile, depth, mat="primary", bevel="auto", smooth=0, **o):
        """Extrude polygon `profile` [(x,y),...] (local XY) by `depth` along local Z.
        smooth=4 rounds the outline (organic slices, pebbles, cushions) and shades it soft."""
        xs = [p[0] for p in profile]
        ys = [p[1] for p in profile]
        dims = (max(xs) - min(xs), max(ys) - min(ys), depth)
        return self._make("prism", shapes.prism(profile, depth, smooth), center, mat, bevel, dims=dims, **o)

    def wedge(self, center, size, mat="primary", bevel="auto", **o):
        """Full height at local -Y sloping to 0 at local +Y."""
        return self._make("wedge", shapes.wedge(size), center, mat, bevel, dims=size, **o)

    def lathe(self, center, profile_rz, mat="metal", verts=None, smooth=0, **o):
        """Revolve [(r, z), ...] around local Z. r=0 at an end closes it to a point.
        smooth=4 rounds the profile and keeps every edge soft (vases, gourds, mushroom caps)."""
        v = self._cap_verts(verts) if verts else self._auto_verts(max(p[0] for p in profile_rz))
        return self._make("lathe", shapes.lathe(profile_rz, v, smooth), center, mat, 0, **o)

    def loft(self, path, profile, scales=1.0, mat="primary", up=(0, 0, 1), cap=True, name=None,
             twist=0.0, closed=False, samples=1, smooth_profile=0):
        """Sweep a closed 2D profile along a path (world points), widths from `scales` per point.
        One part. For organic and streamlined forms primitives cannot make: an eggplant half, a
        fish body, a leaf, a horn, a blade, a banana. (Voxel styles still box it.)
        profile may be one profile per path point (same vertex count) to morph the section;
        twist (degrees, total or per point) twists it; closed=True makes a ring; samples=4-6
        smooths the path (Catmull-Rom); smooth_profile=3 rounds a coarse section. UVs included."""
        bm = shapes.loft(path, profile, scales, up, cap, twist=twist, closed=closed, samples=samples,
                         smooth_profile=smooth_profile)
        return self._make("loft", bm, (0, 0, 0), mat, 0, name=name)

    def muscle(self, origin, insertion, width, thick, shape="fusiform", via=(), onto=None, up=None,
               tendon=0.15, sink=0.35, mat="primary", stations=16, name="muscle"):
        """A muscle as it really lies: a flat-bottomed belly ON a surface, edges flush, thinning to
        tendons or an aponeurosis (see references/anatomy.md). origin/insertion/via: world points
        (attachments on bone); width: metres, or (origin, insertion) for a fan; thick: belly height.
        shape: fusiform | strap | fan | bicipital | pennate | quad. onto: parts whose surface it
        lies on (path and orientation are projected onto them); else up= gives the outward
        direction (one vector or one per via point). Never model a muscle as a sphere/ellipsoid."""
        from mathutils import Vector
        from . import anatomy as AN
        pts = [tuple(origin)] + [tuple(v) for v in via] + [tuple(insertion)]
        path = shapes.catmull(pts, max(2, stations // max(1, len(pts) - 1)), False) if len(pts) > 2 else \
            [tuple(Vector(pts[0]).lerp(Vector(pts[1]), k / (stations - 1))) for k in range(stations)]
        P = [Vector(p) for p in path]
        drape = None
        if onto:
            import bmesh
            from mathutils.bvhtree import BVHTree
            from mathutils.interpolate import poly_3d_calc
            sb = bmesh.new()
            for ob in onto:
                me = ob.data.copy()
                me.transform(ob.matrix_world)
                sb.from_mesh(me)
                bpy.data.meshes.remove(me)
            # outward, interpolated normals: a face normal alone tilts the section facet by facet,
            # and flipping it by which side of the face the path point is on sends a muscle whose
            # attachment lies on or in the bone into the body
            bmesh.ops.recalc_face_normals(sb, faces=sb.faces)
            sb.normal_update()
            sb.faces.ensure_lookup_table()
            tree = BVHTree.FromBMesh(sb)

            def smooth_n(q, idx):
                f = sb.faces[idx]
                cs = [v.co for v in f.verts]
                wts = poly_3d_calc(cs, q)
                n = Vector((0, 0, 0))
                for v, k in zip(f.verts, wts):
                    n += v.normal * k
                return n.normalized() if n.length > 1e-8 else f.normal.copy()

            ups, onp = [], []
            for p in P:
                q, _, idx, _ = tree.find_nearest(p)
                if q is None:
                    onp.append(p)
                    ups.append(Vector(up or (0, 0, 1)))
                    continue
                onp.append(q)
                ups.append(smooth_n(q, idx))
            P = onp
            reach = max(width if isinstance(width, (int, float)) else max(width), thick) * 1.5

            def drape(f, u):
                hit, _, _, d = tree.ray_cast(f + u * reach, -u, reach * 2)
                if hit is None:
                    hit = tree.find_nearest(f)[0]
                return hit
        else:
            u0 = up or (0, 0, 1)
            if isinstance(u0[0], (list, tuple)):
                ups = shapes._lerp_list([tuple(x) for x in u0], len(P), False)
            else:
                ups = [u0] * len(P)
        w0, w1 = (width, width) if isinstance(width, (int, float)) else width
        bm = AN.muscle_bmesh(P, ups, w0, w1, thick, shape, tendon, sink, drape=drape)
        if onto:
            sb.free()
        return self._make("muscle", bm, (0, 0, 0), mat, 0, name=name)

    def liquid(self, onto, at, size, kind="blood", viscosity=None, amount=1.0, gravity=(0, 0, -1),
               mat=None, runs=None, spatter=None, name="liquid"):
        """Liquid poured at `at` over the surfaces of `onto` (parts): a pool, runs that follow
        gravity over the surface, a bead or tongue at each run's front, hanging drips where a run
        reaches an overhang or edge, falling droplets, optional spatter. The SHAPE follows the
        viscosity (references/liquids.md): kind = water | blood | blood_dried | oil | syrup |
        honey | slime | tar, or viscosity= in Pa.s for anything between. size: pool radius scale
        (m); amount: more liquid = wider, longer, more runs. onto: parts, or one
        hmlib.liquid.Surface built once and reused for many pours. mat: palette role (default: the
        liquid's library material, added to the palette if missing). Returns the parts."""
        from . import liquid as LQ
        return LQ.pour(self, onto, at, size, kind, viscosity, amount, gravity, mat, runs, spatter, name)

    # ---------------------------------------------------------------- shapes laid on a surface
    def surface(self, parts):
        """A reusable surface (hmlib.surface.Surface) over `parts` for lay_curve / lay_patch /
        drape_points / liquid; build once for many calls and .free() it after."""
        from .surface import Surface
        return Surface(list(parts))

    def drape_points(self, onto, pts, step=0.05, up=None):
        """[(point, normal)] along pts resampled every `step` m and dropped onto the surface of
        `onto` (parts or ctx.surface): to place rivets, spikes or scales along a line on skin."""
        from . import surface as SF
        S, own = SF._resolve(onto)
        try:
            return [(q.copy(), n.copy()) for q, n in SF.drape_path(S, pts, step, up)]
        finally:
            if own:
                S.free()

    def lay_curve(self, onto, pts, width, height=None, profile="ridge", mat="primary", taper=(1.0, 1.0),
                  fade=0.15, step=None, up=None, sink=None, cross=5, name="lay"):
        """A band laid ON the surface of `onto` (parts or ctx.surface) along pts: vein, seam, weld
        bead, strap, trim line, cable, scar ridge. The path is resampled and every vertex across
        the width is dropped onto the real faces, so it never dips under curved skin or floats
        over it. width (m) across; height (m) above the surface (default 0.35 x width); profile
        ridge | round | flat | peak or f(x) for x -1..1; taper (start, end) width/height factors;
        fade: fraction of the length over which each end runs into the surface (0 = blunt ends);
        sink: how far the base goes below the surface (default 0.35 x height); up: a direction
        that picks the side of a thin sheet (default: the outward side of the face nearest
        pts[0]). Returns the part."""
        from . import surface as SF
        h = width * 0.35 if height is None else height
        S, own = SF._resolve(onto)
        try:
            bm = SF.lay_curve_bmesh(S, pts, width, h, profile, taper, fade, step, up, sink, cross)
        finally:
            if own:
                S.free()
        return self._make("lay", bm, (0, 0, 0), mat, 0, name=name)

    def lay_patch(self, onto, at, size, shape="circle", height=0.005, profile="flat", mat="primary",
                  rot=0.0, dir=None, up=None, sink=None, scale=(1.0, 1.0), rings=6, name="patch"):
        """A shape laid ON the surface of `onto` at `at`, bent to the faces under it: plate,
        badge, decal, scar, blister, wart, boss, rivet head, hatch, emblem. size: radius (m);
        shape circle | square | hex | oct | tri | diamond | star or a list of (u, v) outline
        points (unit size, around the centre); scale (u, v) stretches it (ellipse, long plate);
        rot degrees about the normal; dir: the in-surface direction of +u. profile flat | dome |
        cone | lens or f(r) for r 0..1. Returns the part."""
        from . import surface as SF
        S, own = SF._resolve(onto)
        try:
            bm = SF.lay_patch_bmesh(S, at, size, shape, height, profile, rot, dir, up, sink, rings, scale)
        finally:
            if own:
                S.free()
        return self._make("patch", bm, (0, 0, 0), mat, 0, name=name)

    def _liquid_material(self, mat, lib):
        role = mat or lib
        if role in self.mats:
            return role
        if not lib:
            raise KeyError(f"liquid(): material '{role}' is not in the palette; give mat= a palette role")
        from . import spec as SP
        self.mats.update(shapes.make_materials({role: SP._mat_entry({"material": lib})}))
        return role

    def sheet(self, points, thickness=0.03, mat="primary", keep=None, name=None):
        """One continuous thin surface (wing membrane, cloth, sail, banner, skin flap) from a grid of
        world points points[i][j]; keep[i][j] per cell (ns x nt) cuts holes and tears (their rims get
        walls). Use this, not rows of strips: strips read as stacked slats with stepped edges."""
        return self._make("sheet", shapes.sheet(points, thickness, keep), (0, 0, 0), mat, 0, name=name)

    def leaf(self, base, tip, width, mat="primary", up=(0, 0, 1), curl=0.25, droop=0.15, twist=0.0,
             serration=0, serr_depth=0.12, midrib=0.4, thickness=None, shape="ovate", segments=10,
             name="leaf"):
        """A leaf, petal, feather vane or fin as one part: a thin lofted blade from `base` to `tip`.
        width: widest point (m). curl: how much the blade cups across (0 flat, 0.5 a deep U).
        droop: how far the tip bends down toward -up, as a fraction of the length. twist: degrees.
        serration: teeth along the edge (count), serr_depth their depth (fraction of width).
        midrib: depth of the central vein groove on top (fraction of the thickness).
        shape: "ovate" (widest near the base), "lanceolate" (long, narrow), "round", "heart"
        (lobed base). Mitsuba, basil, maple teeth, lettuce, petals, scales, fins."""
        b, t = Vector(base), Vector(tip)
        L = (t - b).length
        if L < 1e-6:
            raise ValueError("leaf(): base and tip are the same point")
        th = thickness or max(width * 0.025, 0.0002)
        upv = Vector(up).normalized()
        n = max(4, int(segments))
        path, scales = [], []
        for i in range(n + 1):
            f = i / n
            p = b + (t - b) * f - upv * (droop * L * f * f)
            path.append(tuple(p))
            if shape == "lanceolate":
                w = math.sin(math.pi * f) ** 0.8 * (1 - 0.35 * f)
            elif shape == "round":
                w = math.sin(math.pi * min(1.0, f * 1.05)) ** 0.5
            elif shape == "heart":
                w = (math.sin(math.pi * f) ** 0.6) * (1.0 + 0.35 * max(0.0, 0.3 - f) / 0.3)
            else:
                w = math.sin(math.pi * f ** 0.8) ** 0.7
            if serration and 0.05 < f < 0.97:
                ph = (f * serration) % 1.0
                w *= 1.0 - serr_depth * (1.0 - ph)
            scales.append((max(w, 0.02) * width / 2, 1.0))
        k = 7                                     # points per surface across the blade
        top, bot = [], []
        for j in range(k):
            x = -1 + 2 * j / (k - 1)
            y = curl * width / 2 * x * x
            groove = -th * midrib * max(0.0, 1 - abs(x) * 4)
            top.append((x, y + th / 2 + groove))
            bot.append((x, y - th / 2))
        profile = top[::-1] + bot[1:-1]
        return self.loft(path, profile, scales, mat=mat, up=tuple(upv), name=name, twist=twist)

    def between(self, a, b, r, mat="metal", verts=None, r2=None, **o):
        """Cylinder (rod, strut, pipe segment) from point a to point b."""
        a, b = Vector(a), Vector(b)
        d = b - a
        if d.length < 1e-6:
            raise ValueError("between(): a and b are the same point")
        return self.cyl(tuple((a + b) / 2), r, d.length, mat=mat, verts=verts, r2=r2, dir=tuple(d), **o)

    # ------------------------------------------------------------ frames
    def face(self, ob, side):
        """Frame on a face of part `ob`'s local bounding box: side in +X -X +Y -Y +Z -Z.
        n points outward; u, v span the face; w, h are its size. Use with orient=face."""
        if side not in _FACE_AXES:
            raise ValueError(f"side must be one of {list(_FACE_AXES)}")
        ax, sg = _FACE_AXES[side]
        bb = [Vector(c) for c in ob.bound_box]
        lo = Vector((min(c.x for c in bb), min(c.y for c in bb), min(c.z for c in bb)))
        hi = Vector((max(c.x for c in bb), max(c.y for c in bb), max(c.z for c in bb)))
        c = (lo + hi) / 2
        c[ax] = hi[ax] if sg > 0 else lo[ax]
        n = Vector((0, 0, 0)); n[ax] = sg
        # choose u, v so (u, v, n) is right-handed; for side faces keep v = world-ish up
        if ax == 2:
            u = Vector((1, 0, 0)); v = n.cross(u)
        else:
            v = Vector((0, 0, 1)); u = v.cross(n)
        ext = hi - lo
        iu = [abs(u[i]) for i in range(3)].index(1.0)
        iv = [abs(v[i]) for i in range(3)].index(1.0)
        mw = ob.matrix_world.copy() if ob.parent else Matrix.LocRotScale(ob.location, ob.rotation_quaternion, ob.scale)
        r3 = mw.to_3x3().normalized()
        return Frame(mw @ c, r3 @ u, r3 @ v, r3 @ n, ext[iu], ext[iv])

    def frame(self, center, dir=(0, 0, 1), w=0.0, h=0.0):
        """Free frame at `center` whose normal is `dir`."""
        f = frame_from_dir(dir, center)
        f.w, f.h = w, h
        return f

    def bounds_face(self, side):
        """Frame on a face of this ZONE's bbox (handy for laying out big panels)."""
        lo, hi = self.bbox_min, self.bbox_max
        ax, sg = _FACE_AXES[side]
        c = (lo + hi) / 2
        c[ax] = hi[ax] if sg > 0 else lo[ax]
        n = Vector((0, 0, 0)); n[ax] = sg
        if ax == 2:
            u = Vector((1, 0, 0)); v = n.cross(u)
        else:
            v = Vector((0, 0, 1)); u = v.cross(n)
        ext = hi - lo
        return Frame(c, u, v, n, abs(ext.dot(u)), abs(ext.dot(v)))


# surface texture operations: ctx.fuse / ctx.displace / ctx.scatter / ctx.texture (texture_ops.py)
from .texture_ops import install as _install_texture_ops  # noqa: E402

_install_texture_ops(ZoneContext)
from .neighbors import install as _install_neighbors  # noqa: E402
_install_neighbors(ZoneContext)
# style part kit: ctx.kit.panel / dress / fastener / joint / vent / light / pipe / emblem (kit.py)
from .kit import install as _install_kit  # noqa: E402
_install_kit(ZoneContext)

from .bones import install as _install_bones  # noqa: E402
_install_bones(ZoneContext)
