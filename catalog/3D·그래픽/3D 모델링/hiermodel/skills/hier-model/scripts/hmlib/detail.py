"""Detail helpers: the cheap way to multiply part count with believable
hard-surface detail. Every helper takes the ZoneContext first, places parts on
a Frame (from ctx.face / ctx.frame / ctx.bounds_face) and returns the list of
parts it created. Sizes default to fractions of the frame so they scale.

    from hmlib import detail as D
    f = ctx.face(chest, "-Y")
    D.panelize(ctx, f, cols=3, rows=2)          # 6 raised plates with panel gaps
    D.bolts(ctx, f, 4, 3)                       # 12 hex bolt heads
    D.vent(ctx, f.sub(-0.4, -0.4, 0, -0.1), slats=5)
"""
import math

from mathutils import Vector

from .ctx import Frame, frame_from_dir


def _thick(f, frac=0.04, lo=0.004, hi=0.03):
    return max(lo, min(hi, min(f.w, f.h) * frac))


# -------------------------------------------------------------- fasteners
def bolts(ctx, f, nx, ny, margin=0.08, r=None, mat="metal", hex=True):
    """Grid of bolt heads on frame f (nx * ny parts)."""
    r = r or max(0.004, min(f.w, f.h) * 0.03)
    out = []
    for i in range(nx):
        for j in range(ny):
            fu = 0 if nx == 1 else -0.5 + margin + (1 - 2 * margin) * i / (nx - 1)
            fv = 0 if ny == 1 else -0.5 + margin + (1 - 2 * margin) * j / (ny - 1)
            out.append(ctx.cyl(f.at(fu, fv, r * 0.35), r, r * 0.7, mat=mat, verts=6 if hex else 12,
                               orient=f, bevel=0, name="bolt"))
    return out


def bolt_border(ctx, f, n_u, n_v, margin=0.06, r=None, mat="metal"):
    """Bolts around the edge of the frame only (2*(n_u+n_v)-4 parts)."""
    r = r or max(0.004, min(f.w, f.h) * 0.025)
    out = []
    for i in range(n_u):
        for j in range(n_v):
            if 0 < i < n_u - 1 and 0 < j < n_v - 1:
                continue
            fu = -0.5 + margin + (1 - 2 * margin) * i / max(1, n_u - 1)
            fv = -0.5 + margin + (1 - 2 * margin) * j / max(1, n_v - 1)
            out.append(ctx.cyl(f.at(fu, fv, r * 0.35), r, r * 0.7, mat=mat, verts=6, orient=f, bevel=0, name="bolt"))
    return out


def bolt_ring(ctx, center, normal, radius, n, r=None, mat="metal"):
    fr = frame_from_dir(normal, center)
    r = r or max(0.004, radius * 0.08)
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        p = fr.center + (fr.u * math.cos(a) + fr.v * math.sin(a)) * radius + fr.n * r * 0.35
        out.append(ctx.cyl(tuple(p), r, r * 0.7, mat=mat, verts=6, dir=tuple(fr.n), bevel=0, name="bolt"))
    return out


def rivet_line(ctx, a, b, n, r=0.006, normal=(0, -1, 0), mat="metal"):
    a, b = Vector(a), Vector(b)
    out = []
    for k in range(n):
        p = a.lerp(b, k / max(1, n - 1))
        out.append(ctx.sphere(tuple(p), r, mat=mat, verts=8, hemi=True, dir=normal, name="rivet"))
    return out


# -------------------------------------------------------------- surfaces
def panelize(ctx, f, cols=2, rows=2, gap=None, height=None, mat="primary", skip=(), inset=0.0, taper=0.92):
    """Split the frame into cols x rows raised plates separated by gaps (panel lines).
    skip = {(col,row), ...} to leave holes for other details. Returns the plates."""
    gap = gap if gap is not None else max(0.004, min(f.w, f.h) * 0.025)
    height = height if height is not None else _thick(f, 0.05)
    out = []
    w = (f.w * (1 - 2 * inset) - gap * (cols + 1)) / cols
    h = (f.h * (1 - 2 * inset) - gap * (rows + 1)) / rows
    if w <= 0 or h <= 0:
        return out
    for i in range(cols):
        for j in range(rows):
            if (i, j) in skip:
                continue
            du = -f.w * (0.5 - inset) + gap + w / 2 + i * (w + gap)
            dv = -f.h * (0.5 - inset) + gap + h / 2 + j * (h + gap)
            out.append(ctx.box(f.at_abs(du, dv, height / 2), (w, h, height), mat=mat, orient=f,
                               taper=(taper, taper), name="panel"))
    return out


def plate(ctx, f, fu0, fv0, fu1, fv1, height=None, mat="primary", taper=0.9):
    """One raised plate covering a sub-rectangle of the frame."""
    s = f.sub(fu0, fv0, fu1, fv1)
    height = height if height is not None else _thick(s, 0.06)
    return ctx.box(s.at(0, 0, height / 2), (s.w, s.h, height), mat=mat, orient=f, taper=(taper, taper), name="plate")


def trim(ctx, f, width=None, height=None, mat="dark"):
    """Raised frame along the 4 edges of f (4 parts)."""
    width = width or max(0.006, min(f.w, f.h) * 0.06)
    height = height or _thick(f, 0.05)
    out = []
    for sgn in (-1, 1):
        out.append(ctx.box(f.at_abs(0, sgn * (f.h - width) / 2, height / 2), (f.w, width, height), mat=mat, orient=f, name="trim"))
        out.append(ctx.box(f.at_abs(sgn * (f.w - width) / 2, 0, height / 2), (width, f.h - 2 * width, height), mat=mat, orient=f, name="trim"))
    return out


def vent(ctx, f, slats=5, depth=None, mat="dark", slat_mat="metal", angle=30):
    """Recessed-looking vent: dark back plate + frame + angled slats (slats + 5 parts)."""
    depth = depth or _thick(f, 0.08)
    out = [ctx.box(f.at(0, 0, depth * 0.15), (f.w, f.h, depth * 0.3), mat=mat, orient=f, name="vent_back")]
    out += trim(ctx, f, height=depth, mat=slat_mat)
    inner_h = f.h * 0.86
    sh = inner_h / slats
    for k in range(slats):
        dv = -inner_h / 2 + sh * (k + 0.5)
        out.append(ctx.box(f.at_abs(0, dv, depth * 0.55), (f.w * 0.86, sh * 0.85, depth * 0.12),
                           mat=slat_mat, orient=Frame(f.center, f.u, _rot(f.v, f.u, angle), _rot(f.n, f.u, angle)), name="slat"))
    return out


def _rot(vec, axis, deg):
    from mathutils import Quaternion
    return Quaternion(axis, math.radians(deg)) @ vec


def greebles(ctx, f, n=12, seed=0, mats=("dark", "metal"), min_frac=0.06, max_frac=0.2, height=None, cyl_ratio=0.3):
    """n small random boxes/cylinders scattered on a jittered grid over f (no overlaps)."""
    import random
    rng = random.Random(f"{ctx.id}:{seed}")
    cols = max(1, round(math.sqrt(n * f.w / max(f.h, 1e-6))))
    rows = max(1, math.ceil(n / cols))
    cells = [(i, j) for i in range(cols) for j in range(rows)]
    rng.shuffle(cells)
    height = height or _thick(f, 0.06)
    out = []
    cw, ch = f.w / cols, f.h / rows
    for i, j in cells[:n]:
        sw = cw * rng.uniform(0.45, 0.85)
        sh = ch * rng.uniform(0.45, 0.85)
        sw = max(min(sw, f.w * max_frac * 2), f.w * min_frac)
        sh = max(min(sh, f.h * max_frac * 2), f.h * min_frac)
        hh = height * rng.uniform(0.5, 1.6)
        du = -f.w / 2 + cw * (i + 0.5) + rng.uniform(-0.1, 0.1) * cw
        dv = -f.h / 2 + ch * (j + 0.5) + rng.uniform(-0.1, 0.1) * ch
        m = rng.choice(mats)
        if rng.random() < cyl_ratio:
            r = min(sw, sh) / 2
            out.append(ctx.cyl(f.at_abs(du, dv, hh / 2), r, hh, mat=m, orient=f, name="greeble"))
        else:
            out.append(ctx.box(f.at_abs(du, dv, hh / 2), (sw, sh, hh), mat=m, orient=f, name="greeble"))
    return out


def light(ctx, f, fu=0.0, fv=0.0, w=None, h=None, mat="glow", housing="dark"):
    """Rectangular light: housing + emissive lens (2 parts)."""
    w = w or f.w * 0.3
    h = h or f.h * 0.1
    t = _thick(f, 0.04)
    return [ctx.box(f.at(fu, fv, t / 2), (w * 1.15, h * 1.4, t), mat=housing, orient=f, name="light_housing"),
            ctx.box(f.at(fu, fv, t + t * 0.15), (w, h, t * 0.3), mat=mat, orient=f, bevel=0, name="light")]


def lens(ctx, center, normal, r, mat="glass", ring="metal"):
    """Round lens / eye / camera: housing tube + glass dome + ring (3 parts)."""
    fr = frame_from_dir(normal, center)
    d = r * 0.5
    return [ctx.tube(fr.at_abs(0, 0, d / 2), r * 1.25, r * 0.95, d, mat=ring, dir=normal, name="lens_housing"),
            ctx.sphere(fr.at_abs(0, 0, d * 0.2), r, mat=mat, hemi=True, dir=normal, name="lens"),
            ctx.torus(fr.at_abs(0, 0, d), r * 1.1, r * 0.12, mat=ring, dir=normal, name="lens_ring")]


# -------------------------------------------------------------- mechanical
def pipe(ctx, points, r, mat="metal", joints=True, joint_mat=None):
    """Polyline pipe: a cylinder per segment + a sphere at each bend."""
    out = []
    pts = [Vector(p) for p in points]
    for a, b in zip(pts, pts[1:]):
        out.append(ctx.between(tuple(a), tuple(b), r, mat=mat, name="pipe"))
    if joints:
        for p in pts[1:-1]:
            out.append(ctx.sphere(tuple(p), r * 1.15, mat=joint_mat or mat, name="pipe_joint"))
        for p, q in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            d = (p - q).normalized()
            out.append(ctx.cyl(tuple(p - d * r * 0.3), r * 1.35, r * 0.6, mat=joint_mat or "dark", dir=tuple(d), name="pipe_flange"))
    return out


def cable_bundle(ctx, points, n=3, r=0.008, spacing=None, mat="rubber"):
    """n parallel thin pipes following the same path (offset sideways)."""
    spacing = spacing or r * 2.4
    pts = [Vector(p) for p in points]
    d = (pts[-1] - pts[0]).normalized()
    side = d.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = d.cross(Vector((1, 0, 0)))
    side.normalize()
    out = []
    for k in range(n):
        off = side * (k - (n - 1) / 2) * spacing
        out += pipe(ctx, [tuple(p + off) for p in pts], r, mat=mat, joints=False)
    return out


def piston(ctx, a, b, r, mat="metal", rod_mat="secondary", eyes=True, bones=None):
    """Hydraulic piston from a to b: housing, rod, collar, optional eye mounts (3-5 parts).
    bones=("femur", "tibia"): a sits on the first bone and b on the second; the housing (and
    collar) follows the first bone and keeps aiming at b, the rod follows the second and keeps
    aiming at a, so the piston telescopes when the joint between them bends (bind mode 'aim')."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = d.length
    dn = d.normalized()
    mid = a + dn * L * 0.55
    body = ctx.between(tuple(a), tuple(mid), r, mat=mat, name="piston_body")
    rod = ctx.between(tuple(mid - dn * r * 0.2), tuple(b), r * 0.45, mat=rod_mat, name="piston_rod")
    collar = ctx.cyl(tuple(mid), r * 1.15, r * 0.5, mat="dark", dir=tuple(dn), name="piston_collar")
    out = [body, rod, collar]
    eye_parts = []
    if eyes:
        side = dn.cross(Vector((0, 0, 1)))
        if side.length < 1e-3:
            side = dn.cross(Vector((1, 0, 0)))
        for p in (a, b):
            e = ctx.tube(tuple(p), r * 1.1, r * 0.45, r * 1.2, mat="dark", dir=tuple(side), name="piston_eye")
            out.append(e)
            eye_parts.append(e)
    if bones:
        ba, bb = bones
        ctx.bind([body, collar], "aim", bone=ba, to=bb, pivot=tuple(a), at=tuple(b))
        ctx.bind([rod], "aim", bone=bb, to=ba, pivot=tuple(b), at=tuple(a))
        if eye_parts:
            ctx.bind([eye_parts[0]], "rigid", bone=ba)
            ctx.bind([eye_parts[1]], "rigid", bone=bb)
    return out


def hinge(ctx, center, axis, r, length, knuckles=3, mat="metal", pin_mat="dark"):
    """Barrel hinge along `axis`: alternating knuckles + pin (knuckles + 1 parts)."""
    c, ax = Vector(center), Vector(axis).normalized()
    seg = length / knuckles
    out = [ctx.cyl(tuple(c), r * 0.45, length * 1.08, mat=pin_mat, dir=tuple(ax), name="hinge_pin")]
    for k in range(knuckles):
        p = c + ax * (-length / 2 + seg * (k + 0.5))
        out.append(ctx.cyl(tuple(p), r, seg * 0.9, mat=mat, dir=tuple(ax), name="hinge_knuckle"))
    return out


def radial_array(ctx, n, center, axis, radius, make, phase=0.0):
    """Call make(pos, frame, k) n times around `axis`. frame.n points radially outward,
    frame.v along the axis. Use it for drill flutes, turbine blades, wheel lugs, teeth."""
    base = frame_from_dir(axis, center)
    out = []
    for k in range(n):
        a = phase + 2 * math.pi * k / n
        radial = base.u * math.cos(a) + base.v * math.sin(a)
        pos = base.center + radial * radius
        fr = Frame(pos, radial.cross(base.n) * -1, base.n, radial)
        res = make(tuple(pos), fr, k)
        if res is None:
            continue
        out += res if isinstance(res, list) else [res]
    return out


def helix(ctx, n, center, axis, r0, r1, length, turns, make):
    """Call make(pos, frame, k) at n points along a helix from r0 to r1 radius over `length`
    (drill spiral, spring, screw thread). frame.n = radial out, frame.v = tangent."""
    base = frame_from_dir(axis, center)
    out = []
    for k in range(n):
        t = k / max(1, n - 1)
        a = 2 * math.pi * turns * t
        rr = r0 + (r1 - r0) * t
        radial = base.u * math.cos(a) + base.v * math.sin(a)
        pos = base.center + base.n * (length * t) + radial * rr
        tangent = (radial.cross(base.n) * -1).normalized()
        fr = Frame(pos, tangent.cross(radial), tangent, radial)
        res = make(tuple(pos), fr, k)
        if res is None:
            continue
        out += res if isinstance(res, list) else [res]
    return out


def ribs(ctx, a, b, n, size, mat="dark", dir=None):
    """n evenly spaced boxes from a to b (ribbing, rungs, treads, fins)."""
    a, b = Vector(a), Vector(b)
    out = []
    for k in range(n):
        p = a.lerp(b, (k + 0.5) / n) if n > 1 else (a + b) / 2
        out.append(ctx.box(tuple(p), size, mat=mat, dir=dir, name="rib"))
    return out


def treads(ctx, center, axis, radius, width, n=24, mat="rubber", size=None):
    """Tyre/track tread blocks around a wheel (n parts)."""
    size = size or (width, 2 * math.pi * radius / n * 0.6, radius * 0.08)
    return radial_array(ctx, n, center, axis, radius,
                        lambda p, fr, k: ctx.box(p, (size[1], size[0], size[2]), mat=mat, orient=fr, name="tread"))


# ======================================================================
# Techniques distilled from studio hard-surface models (see references/detailing.md)
# ======================================================================

def chamfer_plate(ctx, f, fu0=-0.5, fv0=-0.5, fu1=0.5, fv1=0.5, chamfer=0.2, corners=(1, 1, 1, 1),
                  height=None, mat="primary"):
    """Armour plate with cut corners (the mecha-armour silhouette). corners = which of
    (bottom-left, bottom-right, top-right, top-left) are cut; chamfer = fraction of the short side."""
    s = f.sub(fu0, fv0, fu1, fv1)
    height = height if height is not None else _thick(s, 0.06)
    c = min(s.w, s.h) * chamfer
    hw, hh = s.w / 2, s.h / 2
    pts = []
    for (x, y), cut, (dx1, dy1), (dx2, dy2) in (
            ((-hw, -hh), corners[0], (0, c), (c, 0)),
            ((hw, -hh), corners[1], (-c, 0), (0, c)),
            ((hw, hh), corners[2], (0, -c), (-c, 0)),
            ((-hw, hh), corners[3], (c, 0), (0, -c))):
        if cut:
            pts += [(x + dx1, y + dy1), (x + dx2, y + dy2)]
        else:
            pts.append((x, y))
    return ctx.prism(s.at(0, 0, height / 2), pts, height, mat=mat, orient=f, name="chamfer_plate")


def layered_plates(ctx, f, layers=3, shrink=0.78, height=None, mats=("primary",), chamfer=0.18, shift_v=0.0):
    """Stacked, progressively smaller plates (terraced superstructure / layered armour).
    Each layer sits on the previous one; shift_v slides upper layers along v."""
    height = height if height is not None else _thick(f, 0.05)
    out, base = [], f
    for k in range(layers):
        s = 1.0 if k == 0 else shrink ** k
        sub = base.sub(-0.5 * s, -0.5 * s + shift_v * k, 0.5 * s, 0.5 * s + shift_v * k)
        sub = sub.offset(height * k)
        out.append(chamfer_plate(ctx, sub, chamfer=chamfer, height=height, mat=mats[k % len(mats)]))
    return out


def hazard_stripes(ctx, f, n=6, mats=("accent", "dark"), slant=0.35, height=0.002):
    """Diagonal colour-blocked stripes on a frame (scale cue / warning marking). n parts."""
    out = []
    w = f.w / n
    off = slant * f.h
    for k in range(n):
        x0 = -f.w / 2 + k * w
        pts = [(x0, -f.h / 2), (x0 + w, -f.h / 2), (x0 + w + off, f.h / 2), (x0 + off, f.h / 2)]
        # clip to frame width
        pts = [(max(-f.w / 2, min(f.w / 2, x)), y) for x, y in pts]
        if abs(pts[1][0] - pts[0][0]) + abs(pts[2][0] - pts[3][0]) < 1e-4:
            continue
        out.append(ctx.prism(f.at(0, 0, height / 2), pts, height, mat=mats[k % len(mats)],
                             orient=f, bevel=0, name="stripe"))
    return out


def hatch(ctx, f, fu=0.0, fv=0.0, w=None, h=None, mat="secondary", frame_mat="dark"):
    """Access hatch: recess frame (4) + door (1) + handle (1) + 2 hinges = 8 parts."""
    w = w or f.w * 0.35
    h = h or f.h * 0.35
    s = Frame(f.at(fu, fv), f.u, f.v, f.n, w, h)
    out = trim(ctx, s, width=min(w, h) * 0.1, mat=frame_mat)
    t = _thick(s, 0.05)
    door = ctx.box(s.at(0, 0, t * 0.6), (w * 0.8, h * 0.8, t * 1.2), mat=mat, orient=f, name="hatch_door")
    out.append(door)
    out.append(ctx.box(s.at(0.25, 0, t * 1.5), (w * 0.08, h * 0.3, t), mat="metal", orient=f, name="hatch_handle"))
    for fv_ in (-0.3, 0.3):
        out.append(ctx.cyl(s.at(-0.42, fv_, t), t * 0.8, h * 0.15, mat="metal", dir=tuple(f.v), name="hatch_hinge"))
    return out


def honeycomb(ctx, f, cols=6, rows=4, mat="dark", height=None, gap=0.15):
    """Hexagonal cells (armour mesh, intake grille, sensor array). ~cols*rows parts."""
    out = []
    cw = f.w / (cols + 0.5)
    r = cw / math.sqrt(3) * (1 - gap)
    rh = f.h / rows
    height = height or _thick(f, 0.04)
    for j in range(rows):
        for i in range(cols):
            du = -f.w / 2 + cw * (i + 0.5 + 0.5 * (j % 2))
            dv = -f.h / 2 + rh * (j + 0.5)
            if abs(du) > f.w / 2 - r * 0.8:
                continue
            out.append(ctx.cyl(f.at_abs(du, dv, height / 2), min(r, rh * 0.55), height, verts=6,
                               mat=mat, orient=f, spin=30, bevel=0, name="hex"))
    return out


def trench(ctx, f, along="u", width=0.3, depth=None, greeble_n=8, mat="dark", wall_mat="secondary"):
    """A channel running across the frame (built ON the surface: two walls + floor detail),
    the 'trench run' trick for giving long flat hulls depth. 3 + greeble_n parts."""
    depth = depth or _thick(f, 0.1, hi=0.08)
    out = []
    if along == "u":
        L, W = f.w, f.h * width
        for s in (-1, 1):
            out.append(ctx.box(f.at_abs(0, s * W / 2, depth / 2), (L, W * 0.18, depth), mat=wall_mat, orient=f, name="trench_wall"))
        floor = Frame(f.center, f.u, f.v, f.n, L, W * 0.8)
    else:
        L, W = f.h, f.w * width
        for s in (-1, 1):
            out.append(ctx.box(f.at_abs(s * W / 2, 0, depth / 2), (W * 0.18, L, depth), mat=wall_mat, orient=f, name="trench_wall"))
        floor = Frame(f.center, f.u, f.v, f.n, W * 0.8, L)
    out.append(ctx.box(floor.at(0, 0, depth * 0.05), (floor.w, floor.h, depth * 0.1), mat=mat, orient=f, name="trench_floor"))
    out += greebles(ctx, floor.offset(depth * 0.1), n=greeble_n, seed=len(ctx.parts), height=depth * 0.5)
    return out


def antenna(ctx, base, dir=(0, 0, 1), length=0.2, segments=3, r=0.008, tip_mat="accent", mat="metal"):
    """Telescoping antenna: base mount + tapering segments + tip ball (segments + 2 parts)."""
    b, d = Vector(base), Vector(dir).normalized()
    out = [ctx.cyl(tuple(b + d * r), r * 2.2, r * 2, mat="dark", dir=tuple(d), name="antenna_base")]
    seg = length / segments
    for k in range(segments):
        rr = r * (1 - 0.25 * k)
        a = b + d * (r * 2 + seg * k)
        out.append(ctx.between(tuple(a), tuple(a + d * seg * 1.02), rr, mat=mat, name="antenna"))
    out.append(ctx.sphere(tuple(b + d * (r * 2 + length)), r * 1.3, mat=tip_mat, name="antenna_tip"))
    return out


def truss(ctx, a, b, width=0.06, n=6, r=None, mat="dark", up=(0, 0, 1)):
    """Lattice girder from a to b: 2 rails + n zig-zag diagonals + n+1 rungs (exposed frame)."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = d.cross(Vector(up))
    if side.length < 1e-3:
        side = d.cross(Vector((1, 0, 0)))
    side = side.normalized() * width / 2
    r = r or width * 0.08
    out = [ctx.between(tuple(a + side), tuple(b + side), r, mat=mat, name="truss_rail"),
           ctx.between(tuple(a - side), tuple(b - side), r, mat=mat, name="truss_rail")]
    for k in range(n):
        p0 = a.lerp(b, k / n)
        p1 = a.lerp(b, (k + 1) / n)
        s0, s1 = (side, -side) if k % 2 == 0 else (-side, side)
        out.append(ctx.between(tuple(p0 + s0), tuple(p1 + s1), r * 0.7, mat=mat, name="truss_diag"))
    return out


def ladder(ctx, a, b, width=0.08, rungs=6, r=0.005, mat="metal", up=(0, -1, 0)):
    """Two rails + rungs (scale cue). rungs + 2 parts."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    side = d.cross(Vector(up)).normalized() * width / 2
    out = [ctx.between(tuple(a + side), tuple(b + side), r, mat=mat, name="ladder_rail"),
           ctx.between(tuple(a - side), tuple(b - side), r, mat=mat, name="ladder_rail")]
    for k in range(rungs):
        p = a.lerp(b, (k + 0.5) / rungs)
        out.append(ctx.between(tuple(p + side), tuple(p - side), r * 0.8, mat=mat, name="ladder_rung"))
    return out


def tank(ctx, center, dir, r, length, straps=2, mat="secondary", strap_mat="dark"):
    """Capsule tank with strap bands and an end valve (3 + straps + 1 parts)."""
    c, d = Vector(center), Vector(dir).normalized()
    body = length - 2 * r
    out = [ctx.cyl(tuple(c), r, max(body, 1e-3), mat=mat, dir=tuple(d), name="tank")]
    for s in (-1, 1):
        out.append(ctx.sphere(tuple(c + d * s * body / 2), r, mat=mat, hemi=True, dir=tuple(d * s), name="tank_cap"))
    for k in range(straps):
        p = c + d * (-body / 2 + body * (k + 1) / (straps + 1))
        out.append(ctx.tube(tuple(p), r * 1.06, r * 0.98, r * 0.25, mat=strap_mat, dir=tuple(d), name="tank_strap"))
    out.append(ctx.cyl(tuple(c + d * (length / 2 + r * 0.1)), r * 0.2, r * 0.3, mat="metal", dir=tuple(d), name="tank_valve"))
    return out


def wheel(ctx, center, axis, r, width, spokes=5, tread_n=0, mat="rubber", hub_mat="metal"):
    """Tyre + rim + hub + lug bolts (+ optional tread blocks): 'vehicle-mode kibble' that
    reads instantly as a car part on a robot. 3 + spokes (+ tread_n) parts."""
    c, ax = Vector(center), Vector(axis).normalized()
    out = [ctx.tube(tuple(c), r, r * 0.62, width, mat=mat, dir=tuple(ax), name="tyre"),
           ctx.cyl(tuple(c), r * 0.63, width * 0.7, mat=hub_mat, dir=tuple(ax), name="rim"),
           ctx.cyl(tuple(c + ax * width * 0.38), r * 0.2, width * 0.15, mat="dark", dir=tuple(ax), name="hub")]
    out += bolt_ring(ctx, tuple(c + ax * width * 0.35), tuple(ax), r * 0.34, spokes, r=r * 0.05)
    if tread_n:
        out += treads(ctx, tuple(c), tuple(ax), r, width, n=tread_n)
    return out


def indicator_row(ctx, f, n=4, fu0=-0.4, fu1=0.4, fv=0.35, r=None, mats=("glow", "accent")):
    """Row of small round status lights (cheap, high-contrast tertiary detail). n parts."""
    r = r or max(0.004, min(f.w, f.h) * 0.025)
    out = []
    for k in range(n):
        fu = fu0 + (fu1 - fu0) * k / max(1, n - 1)
        out.append(ctx.sphere(f.at(fu, fv, 0), r, mat=mats[k % len(mats)], hemi=True, orient=f, name="indicator"))
    return out


# "nurnies": tiny compound assemblies, each reading as a purposeful component
def _nurnie_stack(ctx, f, du, dv, s):
    t = s * 0.3
    return [ctx.box(f.at_abs(du, dv, t / 2), (s, s * 0.7, t), mat="dark", orient=f, name="nurnie"),
            ctx.cyl(f.at_abs(du, dv, t + t * 0.4), s * 0.25, t * 0.8, mat="metal", orient=f, name="nurnie")]


def _nurnie_valve(ctx, f, du, dv, s):
    t = s * 0.35
    return [ctx.cyl(f.at_abs(du, dv, t / 2), s * 0.35, t, mat="metal", orient=f, name="nurnie"),
            ctx.torus(f.at_abs(du, dv, t), s * 0.35, s * 0.06, mat="accent", orient=f, name="nurnie"),
            ctx.box(f.at_abs(du, dv, t * 1.4), (s * 0.6, s * 0.1, s * 0.08), mat="dark", orient=f, name="nurnie")]


def _nurnie_block(ctx, f, du, dv, s):
    t = s * 0.25
    out = [ctx.box(f.at_abs(du, dv, t / 2), (s, s * 0.5, t), mat="secondary", orient=f, name="nurnie")]
    for k in (-1, 0, 1):
        out.append(ctx.box(f.at_abs(du + k * s * 0.3, dv, t + t * 0.25), (s * 0.12, s * 0.4, t * 0.5), mat="dark", orient=f, name="nurnie"))
    return out


def _nurnie_pipes(ctx, f, du, dv, s):
    t = s * 0.12
    out = []
    for k in (-1, 1):
        a = f.at_abs(du - s * 0.45, dv + k * s * 0.15, t)
        b = f.at_abs(du + s * 0.45, dv + k * s * 0.15, t)
        out.append(ctx.between(a, b, t, mat="metal", name="nurnie"))
    out.append(ctx.box(f.at_abs(du, dv, t), (s * 0.15, s * 0.5, t * 2.4), mat="dark", orient=f, name="nurnie"))
    return out


NURNIES = (_nurnie_stack, _nurnie_valve, _nurnie_block, _nurnie_pipes)


def kitbash(ctx, f, n=6, seed=0, size=None):
    """Scatter n small compound 'model-kit' assemblies (2-4 parts each) on a jittered grid.
    Richer than greebles: each one reads as a functional component. ~3n parts."""
    import random
    rng = random.Random(f"{ctx.id}:kb:{seed}")
    cols = max(1, round(math.sqrt(n * f.w / max(f.h, 1e-6))))
    rows = max(1, math.ceil(n / cols))
    cw, ch = f.w / cols, f.h / rows
    s = size or min(cw, ch) * 0.7
    cells = [(i, j) for i in range(cols) for j in range(rows)]
    rng.shuffle(cells)
    out = []
    for i, j in cells[:n]:
        du = -f.w / 2 + cw * (i + 0.5)
        dv = -f.h / 2 + ch * (j + 0.5)
        out += rng.choice(NURNIES)(ctx, f, du, dv, s * rng.uniform(0.75, 1.0))
    return out
