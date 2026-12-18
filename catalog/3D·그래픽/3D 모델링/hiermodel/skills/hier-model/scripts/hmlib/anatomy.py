"""Muscles that read as muscles: shapes from real muscle architecture, laid ON a body surface.

Why: an ellipsoid stuck on a body reads as a ball glued on (dragon_v2 neck). Real muscles are
flat-bottomed sheets and spindles lying on the bone/body, thickest in the belly, thinning to
tendons or flat aponeuroses that blend flush into the surface. See references/anatomy.md.

Two ways to use them:

1. A relief field on a parametric body (trunk, neck, tail, a limb tube). The body surface is
   (u, v) -> point; muscles are paths in (u, v) with a shape. field.lift(u, v) is the height the
   muscles add there. Put it INTO the body's surface function and into the function that places
   scales/plates, so the skin and its covering ride over the muscles:

       F = MuscleField([Muscle("scm", [(3.0, 285), (1.3, 350), (0.1, 30)], 0.22, 0.06, "bicipital"),
                        ...], metric=lambda u, v: (u, math.radians(v) * r(u)))
       h = F.lift(s, a)

2. A free muscle part (ctx.muscle): a lofted belly with a flat base lying on a surface (the
   parts in onto=, or a given up vector), tendons at the ends. For heads and limbs whose surface
   is not one tube.

Shapes (Wikipedia: Muscle architecture, Pennate muscle, Aponeurosis):
  fusiform   spindle: thick belly, tapering to a cord tendon at both ends (biceps, gastrocnemius,
             caudofemoralis). tendon= sets how much of the length is tendon.
  strap      long, even width, thin, broad attachments; may be segmented by tendinous
             intersections (rectus abdominis, longissimus, crocodile epaxials). segments=
  fan        convergent: broad origin, fibres converge to a narrow tendon (pectoralis,
             latissimus dorsi, temporalis, trapezius-like). width=(origin, insertion).
  bicipital  sternocleidomastoid-like strap: thick and narrow at the centre, broader and thinner
             at both ends.
  pennate    fibres oblique to a central tendon: a belly with a shallow groove along its middle
             (deltoid, rectus femoris, gastrocnemius heads).
  quad       thick fleshy quadrilateral (gluteus maximus, masseter): a broad, rounded block.
"""
import math

SHAPES = ("fusiform", "strap", "fan", "bicipital", "pennate", "quad")


def _smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def thickness_profile(shape, u, tendon=0.15):
    """Relative thickness 0..1 along the muscle (u = 0 origin .. 1 insertion)."""
    if shape in ("fusiform", "pennate"):
        t0, t1 = tendon * 0.6, 1.0 - tendon
        if u < t0 or u > t1:
            return 0.12                                    # tendon cord
        k = (u - t0) / max(t1 - t0, 1e-6)
        return 0.12 + 0.88 * math.sin(math.pi * k) ** 0.8
    if shape == "strap":
        return _smooth(u / 0.12) * _smooth((1 - u) / 0.12)
    if shape == "fan":
        # thin sheet at the broad origin, thickest two thirds along, then the tendon
        if u > 1.0 - tendon:
            return 0.2
        # ...starting as a thin aponeurosis, not a cliff
        return (0.25 + 0.75 * math.sin(math.pi * min(1.0, 0.15 + u * 0.9)) ** 0.7) * (0.12 + 0.88 * _smooth(u / 0.14))
    if shape == "bicipital":
        return 0.3 + 0.7 * math.sin(math.pi * u) ** 0.9
    if shape == "quad":
        return math.sin(math.pi * u) ** 0.45
    raise ValueError(f"unknown muscle shape '{shape}' ({', '.join(SHAPES)})")


def width_profile(shape, u, w0, w1, tendon=0.15):
    """Width (m) along the muscle: w0 at the origin, w1 at the insertion."""
    w = w0 + (w1 - w0) * u
    if shape in ("fusiform", "pennate"):
        t0, t1 = tendon * 0.6, 1.0 - tendon
        if u < t0 or u > t1:
            return w * 0.22
        k = (u - t0) / max(t1 - t0, 1e-6)
        return w * (0.35 + 0.65 * math.sin(math.pi * k) ** 0.6)
    if shape == "bicipital":
        return w * (1.0 - 0.38 * math.sin(math.pi * u))
    if shape == "fan":
        return w * (1.0 - 0.15 * u)
    return w


def across_profile(x, shape="fusiform"):
    """Section height 0..1 at x = -1..1 across the muscle: flat-bottomed lens whose edges meet
    the surface flush (no step), with a central groove on pennate muscles."""
    if abs(x) >= 1.0:
        return 0.0
    h = (1.0 - x * x) ** 1.5
    if shape == "pennate":
        h *= 1.0 - 0.22 * math.exp(-(x / 0.16) ** 2)
    if shape == "quad":
        h = (1.0 - x ** 4) ** 1.2
    return h


class Muscle:
    """A muscle path in a body's (u, v) parameters with a shape. width: one value or
    (origin, insertion) in metres; thick: belly height in metres; segments: tendinous
    intersections every `segments` metres (0 = none)."""

    def __init__(self, name, path, width, thick, shape="fusiform", tendon=0.15, segments=0.0):
        if shape not in SHAPES:
            raise ValueError(f"unknown muscle shape '{shape}' ({', '.join(SHAPES)})")
        self.name, self.path, self.shape = name, list(path), shape
        n = len(self.path)
        # width/thick: a number, (origin, insertion), or one value per path point (long muscles
        # that follow a tapering body, e.g. the epaxials from neck to tail tip)
        self.w_list = list(width) if isinstance(width, (list, tuple)) and len(width) == n and n > 2 else None
        self.t_list = list(thick) if isinstance(thick, (list, tuple)) else None
        if self.w_list:
            self.w0 = self.w1 = 1.0
        else:
            self.w0, self.w1 = (width, width) if isinstance(width, (int, float)) else tuple(width)
        self.thick = 1.0 if self.t_list else thick
        self.tendon, self.segments = tendon, segments

    def at(self, lst, t, fracs):
        for (f0, a), (f1, b) in zip(zip(fracs, lst), zip(fracs[1:], lst[1:])):
            if t <= f1:
                return a + (b - a) * (t - f0) / max(f1 - f0, 1e-9)
        return lst[-1]


class MuscleField:
    """Muscle relief on a parametric surface. metric(u, v) -> (x, y) maps surface parameters to
    a flat plane in metres (for a body tube: x = s, y = angle * radius). v_period wraps v
    (360 for an angle in degrees). mirror(v) maps a right-side v onto the left-side muscle
    list (lambda a: 180 - a for a body whose left side is a = 0); None = no mirroring."""

    def __init__(self, muscles, metric, v_period=None, mirror=None, is_right=None, overlap=0.35):
        self.muscles = muscles
        self.metric, self.period, self.mirror, self.is_right = metric, v_period, mirror, is_right
        self.overlap = overlap
        self._segs = []
        for m in muscles:
            pts = m.path
            segs, total = [], 0.0
            for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
                dv = v1 - v0
                if self.period:
                    dv = (dv + self.period / 2) % self.period - self.period / 2
                um = (u0 + u1) / 2
                x0, y0 = self.metric(u0, v0)
                x1, y1 = self.metric(u1, v0 + dv)
                L = math.hypot(x1 - x0, y1 - y0)
                segs.append((u0, v0, u1, v0 + dv, L, total))
                total += L
            tot = max(total, 1e-6)
            fr = [sg[5] / tot for sg in segs] + [1.0]
            self._segs.append((segs, tot, fr))

    def _one(self, m, segs, total, fracs, u, v):
        best = None
        for (u0, v0, u1, v1, L, acc) in segs:
            vv = v
            if self.period:                                 # bring v next to this segment
                mid = (v0 + v1) / 2
                vv = mid + ((v - mid + self.period / 2) % self.period - self.period / 2)
            x0, y0 = self.metric(u0, v0)
            x1, y1 = self.metric(u1, v1)
            px, py = self.metric(u, vv)
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy
            k = 0.0 if L2 < 1e-12 else min(max(((px - x0) * dx + (py - y0) * dy) / L2, 0.0), 1.0)
            d = math.hypot(px - (x0 + k * dx), py - (y0 + k * dy))
            if best is None or d < best[0]:
                best = (d, (acc + k * L) / total)
        d, t = best
        w = width_profile(m.shape, t, m.w0, m.w1, m.tendon)
        if m.w_list:
            w *= m.at(m.w_list, t, fracs)
        if d >= w / 2:
            return 0.0
        th = m.at(m.t_list, t, fracs) if m.t_list else m.thick
        h = th * thickness_profile(m.shape, t, m.tendon) * across_profile(2 * d / w, m.shape)
        if m.segments:
            h *= 1.0 - 0.28 * _groove(t * total, m.segments)
        return h

    def lift(self, u, v):
        """Height (m) the muscles add to the surface at (u, v)."""
        if self.mirror and self.is_right and self.is_right(v):
            v = self.mirror(v)
        hs = []
        for m, (segs, total, fracs) in zip(self.muscles, self._segs):
            h = self._one(m, segs, total, fracs, u, v)
            if h > 0:
                hs.append(h)
        if not hs:
            return 0.0
        top = max(hs)
        return top + self.overlap * (sum(hs) - top)      # superficial over deep: a little adds up


def _groove(x, period):
    """0..1: 1 at each tendinous intersection (every `period`), 0 between them."""
    f = (x % period) / period
    d = min(f, 1 - f) * period
    return math.exp(-(d / max(0.035, period * 0.08)) ** 2)


def muscle_bmesh(points, ups, w0, w1, thick, shape="fusiform", tendon=0.15, sink=0.35, n_across=14,
                 drape=None):
    """One muscle as a closed mesh: stations along `points` (world, on the surface) with outward
    `ups`; the section is the flat-bottomed lens of across_profile, `sink` * thick of it below the
    surface so the edges vanish into the body. drape(point, up) -> surface point or None bends each
    section across a curved or faceted surface (else only the centre line touches it and one rim
    lifts where the body curves away)."""
    import bmesh
    from mathutils import Vector
    P = [Vector(p) for p in points]
    U = [Vector(u).normalized() for u in ups]
    N = len(P)
    bm = bmesh.new()
    rings = []
    xs = [-math.cos(math.pi * k / (n_across - 1)) for k in range(n_across)]     # -1 .. 1, denser at the edges
    for i in range(N):
        u = i / (N - 1)
        t = (P[min(i + 1, N - 1)] - P[max(i - 1, 0)]).normalized()
        side = t.cross(U[i])
        if side.length < 1e-6:
            side = U[i].orthogonal()
        side.normalize()
        up = side.cross(t).normalized()
        if up.dot(U[i]) < 0:
            up, side = -up, -side
        w = width_profile(shape, u, w0, w1, tendon)
        h = thick * thickness_profile(shape, u, tendon)
        base = P[i] - up * (h * sink)
        dl = [Vector((0, 0, 0))] * n_across
        if drape is not None:
            dl = []
            for x in xs:
                f = P[i] + side * (x * w / 2)
                q = drape(f, up)
                dl.append((q - f) if q is not None else Vector((0, 0, 0)))
        top = [base + side * (x * w / 2) + up * (h * (sink + across_profile(x * 0.999, shape))) + d
               for x, d in zip(xs, dl)]
        bot = [base + side * (x * w / 2 * 0.92) + d for x, d in zip(xs[::-1][1:-1], dl[::-1][1:-1])]
        rings.append([bm.verts.new(v) for v in top + bot])
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            f = bm.faces.new((a[k], a[j], b[j], b[k]))
            f.smooth = True
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


class LimbSegment:
    """A limb bone segment A -> B as a tube with muscles on it (upper arm, thigh, shin, wing
    humerus). t = 0..1 along the bone, angle in degrees around it: 0 = e1, 90 = e2.
    radii: [r_A, r_mid, r_B] or a function t -> r. muscles: Muscle objects whose paths are
    (t, angle) pairs. point(t, angle, out) gives the skin with the muscles; build() makes the
    skin part; scales placed with point() ride over the muscles."""

    def __init__(self, A, B, radii, e1, e2, muscles=(), overlap=0.35):
        from mathutils import Vector
        self.A, self.B = Vector(A), Vector(B)
        self.L = (self.B - self.A).length
        self.d = (self.B - self.A).normalized()
        self.e1 = (Vector(e1) - self.d * Vector(e1).dot(self.d)).normalized()
        e2 = Vector(e2) - self.d * Vector(e2).dot(self.d) - self.e1 * Vector(e2).dot(self.e1)
        self.e2 = e2.normalized()
        self.radii = radii
        L = self.L
        self.field = MuscleField(list(muscles), lambda u, v: (u * L, math.radians(v) * self.radius(u)),
                                 v_period=360, overlap=overlap)

    def radius(self, t):
        if callable(self.radii):
            return self.radii(t)
        a, b, c = self.radii
        t = min(max(t, 0.0), 1.0)
        return a + (b - a) * t * 2 if t < 0.5 else b + (c - b) * (t - 0.5) * 2

    def dirn(self, ang):
        a = math.radians(ang)
        return self.e1 * math.cos(a) + self.e2 * math.sin(a)

    def _q(self, t, ang):
        n = self.dirn(ang)
        return self.A + self.d * (self.L * t) + n * (self.radius(t) + self.field.lift(t, ang % 360)), n

    def point(self, t, ang, out=0.0):
        p, n0 = self._q(t, ang)
        p1, _ = self._q(t + 0.02, ang)
        p2, _ = self._q(t, ang + 2.0)
        n = (p1 - p).cross(p2 - p)
        n = n.normalized() if n.length > 1e-9 else n0
        if n.dot(n0) < 0:
            n = -n
        return p + n * out, n

    def build(self, ctx, mat="primary", sides=64, step=0.04, t0=0.0, t1=1.0, name="limb", bone=None):
        """bone="femur": the skin is bound (skin mode) to that bone with weights from its own
        A..B parameter t, blending into the neighbour bones only near the ends."""
        ob = self._build(ctx, mat, sides, step, t0, t1, name)
        if bone is not None:
            ctx.bind(ob, "skin", bone=bone)
            ob["hm_limb"] = [float(c) for c in (*self.A, *self.B)]
            ob["hm_limb_r"] = [float(self.radius(0.0)), float(self.radius(1.0))]
        return ob

    def _build(self, ctx, mat, sides, step, t0, t1, name):
        k = max(6, int((t1 - t0) * self.L / step))
        path, profs = [], []
        side = self.d.cross(self.e2).normalized()          # the loft's own frame for up = e2
        nrm = side.cross(self.d).normalized()
        for i in range(k + 1):
            t = t0 + (t1 - t0) * i / k
            c = self.A + self.d * (self.L * t)
            path.append(tuple(c))
            ring = []
            for j in range(sides):
                p, _ = self._q(t, 360.0 * j / sides)
                v = p - c
                ring.append((v.dot(side), v.dot(nrm)))
            profs.append(ring)
        return ctx.loft(path, profs, 1.0, mat=mat, up=tuple(self.e2), cap=True, name=name)


def limb_fillet(limb, body, t_max=0.6, reach=0.25, angles=48, rows=8, out=0.0, root_out=None):
    """The skin where a limb leaves the body (shoulder, hip, wing root, neck base): without it the
    limb is a tube plugged into the body, with a crease and its round end showing. Returns
    (grid, rings): grid[i][j] world points for ctx.sheet (i from the body, 0, to the limb, rows;
    j round the limb, the last column repeats the first), and rings[i][j] = (point, normal, along)
    for placing scales on it.

    limb: a LimbSegment (point(t, ang), A, d, L). body(p) -> (surface point, outward normal) of
    the body nearest p (e.g. a parametric body, or surface_fn(parts)). Round the limb, the skin
    starts on the body `reach` metres out from where the limb surface leaves it, tangent to the
    body, and joins the limb surface tangent to the limb, so pectoral/deltoid/gluteal masses
    read as flowing from torso into limb. root_out: lift (m) over the body at the start."""
    from mathutils import Vector
    ro = out if root_out is None else root_out
    cols = []
    for j in range(angles):
        ang = 360.0 * j / angles
        te = t_max
        for k in range(int(t_max / 0.01) + 1):
            t = k * 0.01
            p, _ = limb.point(t, ang)
            q, n = body(p)
            if (p - q).dot(n) > 0.005:
                te = t
                break
        B, _ = limb.point(te, ang)
        q, nb = body(B)
        c = limb.A + limb.d * (limb.L * te)
        v = B - c
        v = v - nb * v.dot(nb)
        if v.length < 1e-4:
            v = limb.dirn(ang) - nb * limb.dirn(ang).dot(nb)
        v.normalize()
        Pb, nb = body(q + v * reach)
        Pb = Pb + nb * ro
        tl = min(1.0, te + reach * 0.8 / limb.L)
        Pl, nl = limb.point(tl, ang, out)
        k = (Pl - Pb).length * 1.1
        m0 = (-v - nb * (-v).dot(nb)).normalized() * k       # along the body toward the limb
        m1 = limb.d * k                                       # along the limb, away from the body
        col = []
        for i in range(rows + 1):
            u = i / rows
            h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
            h01, h11 = -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
            col.append((Pb * h00 + m0 * h10 + Pl * h01 + m1 * h11, nb.lerp(nl, u).normalized()))
        cols.append(col)
    grid = [[cols[j % angles][i][0] for j in range(angles + 1)] for i in range(rows + 1)]
    rings = []
    for i in range(rows + 1):
        ring = []
        for j in range(angles):
            p, ref = cols[j][i]
            a = cols[(j + 1) % angles][i][0] - cols[j - 1][i][0]
            b = cols[j][min(i + 1, rows)][0] - cols[j][max(i - 1, 0)][0]
            n = a.cross(b)
            n = n.normalized() if n.length > 1e-9 else ref
            if n.dot(ref) < 0:
                n = -n
            ring.append((p, n, b.normalized() if b.length > 1e-9 else limb.d))
        rings.append(ring)
    return grid, rings


def surface_fn(parts):
    """body(p) -> (nearest surface point, outward normal) over the given parts (interpolated,
    outward normals), for limb_fillet when the body is not parametric."""
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from mathutils.interpolate import poly_3d_calc
    sb = bmesh.new()
    for ob in parts:
        me = ob.data.copy()
        me.transform(ob.matrix_world)
        sb.from_mesh(me)
        bpy.data.meshes.remove(me)
    bmesh.ops.recalc_face_normals(sb, faces=sb.faces)
    sb.normal_update()
    sb.faces.ensure_lookup_table()
    tree = BVHTree.FromBMesh(sb)

    def body(p):
        q, _, idx, _ = tree.find_nearest(Vector(p))
        f = sb.faces[idx]
        w = poly_3d_calc([v.co for v in f.verts], q)
        n = Vector((0, 0, 0))
        for v, k in zip(f.verts, w):
            n += v.normal * k
        return q, (n.normalized() if n.length > 1e-8 else f.normal.copy())
    body.bm = sb
    return body
