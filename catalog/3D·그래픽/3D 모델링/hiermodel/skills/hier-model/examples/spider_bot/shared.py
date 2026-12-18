"""Shared geometry for the spider: leg layout and leg builder.

Zones import this (`from shared import ...`): the model folder is on sys.path during builds.
Coordinates: metres, Z up, the spider faces -Y, +X is its left side.
"""
import math

HIP_Z = 0.58
# leg -> (hip point on the left side, heading in degrees from +X toward +Y, reach scale)
LEGS = {
    1: ((0.30, -0.50, HIP_Z), -58.0, 1.12),   # front legs: longest, reach forward
    2: ((0.34, -0.36, HIP_Z), -22.0, 1.00),
    3: ((0.34, -0.20, HIP_Z), 16.0, 0.90),    # shortest
    4: ((0.30, -0.06, HIP_Z), 50.0, 1.06),    # rear legs reach back
}
# joints along the leg in its vertical plane: (reach r, height above the hip dz)
# coxa, trochanter, femur (up to the knee), patella, tibia (down), metatarsus, tarsus (to the ground)
PROFILE = [(0.0, 0.0), (0.09, 0.03), (0.17, 0.08), (0.62, 0.47), (0.73, 0.49),
           (1.08, -0.02), (1.27, -0.45), (1.36, -HIP_Z)]
SEGMENTS = ["coxa", "trochanter", "femur", "patella", "tibia", "metatarsus", "tarsus"]
# shell half-size (width, height) at the start of each segment, tapering toward the tip
SHELL = [(0.075, 0.07), (0.06, 0.055), (0.055, 0.05), (0.05, 0.05), (0.045, 0.042), (0.03, 0.03), (0.02, 0.02)]


def leg_points(n, side=1):
    (hx, hy, hz), head, k = LEGS[n]
    a = math.radians(head)
    ux, uy = math.cos(a) * side, math.sin(a)
    hip = (hx * side, hy, hz)
    pts = []
    for r, dz in PROFILE:
        rr = r * k
        pts.append((hip[0] + ux * rr, hip[1] + uy * rr, hz + dz))
    return pts


def leg_bbox(n, margin=0.09):
    p = leg_points(n)
    lo = [min(q[i] for q in p) - margin for i in range(3)]
    hi = [max(q[i] for q in p) + margin for i in range(3)]
    lo[2] = 0.0
    hi[2] = max(hi[2], p[3][2] + 0.2)          # spines above the knee
    return [round(v, 3) for v in lo], [round(v, 3) for v in hi]


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _len(a):
    return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def _norm(a):
    l = _len(a) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


# joint at the start of each segment: (type, limits in degrees). Hinges turn about the leg's
# side axis (the knee-bend axis, horizontal, across the leg's vertical plane); the coxa is a ball
# in its hip socket. model.json "rig.joints" can override any of these without a rebuild.
JOINTS = {
    "coxa": ("ball", {"swing": 9, "twist": 6}),
    "trochanter": ("hinge", (-20, 25)),
    "femur": ("hinge", (-25, 30)),
    "patella": ("hinge", (-6, 24)),
    "tibia": ("hinge", (-15, 20)),
    "metatarsus": ("hinge", (-20, 25)),
    "tarsus": ("hinge", (-20, 25)),
}


def leg_bones(ctx, p, side_n):
    """The 7 leg bones, coxa (from the hip anchor) to tarsus (to the claw tip)."""
    bones = {}
    for i, seg in enumerate(SEGMENTS):
        kind, lim = JOINTS[seg]
        if kind == "ball":
            bones[seg] = ctx.bone(seg, head=p[i], tail=p[i + 1], parent=None, joint="ball", **lim)
        else:
            bones[seg] = ctx.bone(seg, head=p[i], tail=p[i + 1], joint="hinge", axis=side_n, limits=lim)
    return bones


def build_leg(ctx, n):
    """One left leg: 7 segments, each a steel core under a tapered chitin shell, hydraulic pistons
    on the long segments, cables across the knee, spines, a hooked claw. ~75 parts.
    Rig: 7 bones coxa..tarsus; every part is made on the bone it rides on (ctx.on_bone), joint
    hardware on the bone before the joint, the knee cables bend across it (flex)."""
    from hmlib import detail as D
    p = leg_points(n)
    rng = ctx.rng
    side_n = _norm(_cross(_norm(_sub(p[3], p[2])), (0, 0, 1)))     # femur's side axis
    leg_bones(ctx, p, side_n)
    for i, seg in enumerate(SEGMENTS):
        a, b = p[i], p[i + 1]
        d = _sub(b, a)
        L = _len(d)
        mid = _lerp(a, b, 0.5)
        f = ctx.frame(mid, dir=d, w=0.1, h=0.1)
        w, h = SHELL[i]
        with ctx.on_bone(seg):
            ctx.between(a, b, max(0.012, w * 0.35), mat="dark", name=f"{seg}_core")         # steel core / frame
            ctx.box(mid, (w * 2, h * 2, L * 0.86), mat="primary", taper=(0.72, 0.72), orient=f,
                    name=f"{seg}_shell")
            if seg in ("femur", "tibia", "metatarsus"):
                # dorsal ridge plate: a second, narrower chitin layer on top (U8 layering)
                up = f.v
                ctx.box(_add(mid, _mul(up, h * 0.95)), (w * 0.9, h * 0.35, L * 0.7), mat="secondary",
                        taper=(0.6, 0.8), orient=f, name=f"{seg}_ridge")
                # hydraulic piston under the segment (exposed muscle of the machine)
                down = _mul(up, -(h + 0.03))
                D.piston(ctx, _add(_lerp(a, b, 0.12), down), _add(_lerp(a, b, 0.82), down),
                         r=max(0.011, w * 0.28), mat="metal", rod_mat="metal")
                # spines: thin hooked cones along the top, leaning toward the tip
                ns = {"femur": 5, "tibia": 4, "metatarsus": 3}[seg]
                dn = _norm(d)
                for k in range(ns):
                    # (the femur's stop short of the knee, where the tendon cables bend)
                    t = 0.2 + (0.5 if seg == "femur" else 0.65) * k / max(1, ns - 1)
                    base = _add(_lerp(a, b, t), _mul(up, h * 1.05))
                    tipdir = _norm(_add(up, _mul(dn, 0.8 + rng.uniform(-0.1, 0.2))))
                    ln = (0.07 if seg == "femur" else 0.055) * rng.uniform(0.75, 1.2)
                    ctx.cyl(_add(base, _mul(tipdir, ln / 2)), 0.006, ln, r2=0.0005, mat="metal", verts=6,
                            dir=tipdir, name="spine")
            if seg == "femur":
                # armour bands where the shell would flex
                for t in (0.3, 0.55):
                    c = _lerp(a, b, t)
                    ctx.tube(c, w * 1.15, w * 0.9, 0.02, mat="dark", dir=d, name="band")
    # joints: sockets, hinges, the big knee (each on the bone before the joint)
    with ctx.on_bone("coxa"):
        ctx.tube(p[0], 0.068, 0.05, 0.06, mat="metal", dir=_sub(p[1], p[0]), name="hip_collar")   # inside the bolt ring, so the hip can swing
        ctx.sphere(p[1], 0.06, mat="dark", name="coxa_ball")
    with ctx.on_bone("trochanter"):
        D.hinge(ctx, p[2], side_n, 0.04, 0.12, knuckles=3, mat="metal")
    knee = p[3]
    with ctx.on_bone("femur"):
        ctx.sphere(knee, 0.062, mat="dark", name="knee_ball")
        ctx.torus(knee, 0.062, 0.012, mat="metal", dir=side_n, name="knee_ring")
        D.bolt_ring(ctx, _add(knee, _mul(side_n, 0.03)), side_n, 0.045, 6, r=0.007)
    with ctx.on_bone("patella"):
        ctx.cyl(p[4], 0.05, 0.08, mat="metal", dir=side_n, name="patella_pin")
    with ctx.on_bone("tibia"):
        D.hinge(ctx, p[5], side_n, 0.032, 0.1, knuckles=3, mat="metal")
    with ctx.on_bone("metatarsus"):
        ctx.sphere(p[6], 0.028, mat="dark", name="ankle_ball")
    # tendon cables over the knee, from femur to tibia (like the muscles they replace): flex
    up_knee = (0, 0, 1)
    c0 = _add(_lerp(p[2], p[3], 0.55), _mul(up_knee, 0.05))
    c1 = _add(knee, _mul(up_knee, 0.085))
    c2 = _add(_lerp(p[4], p[5], 0.3), _mul(up_knee, 0.05))
    cables = D.cable_bundle(ctx, [c0, c1, c2], n=3, r=0.007, mat="rubber")
    ctx.bind(cables, "flex", bones=["femur", "patella", "tibia"])
    # claw: a long hook and two small barbs, polished from use
    foot = p[7]
    fd = _norm(_sub(p[7], p[6]))
    with ctx.on_bone("tarsus"):
        ctx.cyl(_add(foot, _mul(fd, -0.03)), 0.016, 0.07, r2=0.001, mat="metal", dir=fd, name="claw")
        for s in (-1, 1):
            bd = _norm(_add(fd, _mul(side_n, 0.6 * s)))
            ctx.cyl(_add(foot, _mul(bd, -0.05)), 0.008, 0.045, r2=0.0005, mat="metal", dir=bd, name="barb")
    # rust / damage on one leg only: asymmetry makes it look used, and unsettling
    if n == 2:
        with ctx.on_bone("tibia"):
            ctx.box(_lerp(p[4], p[5], 0.45), (0.05, 0.03, 0.12), mat="accent", orient=ctx.frame(
                _lerp(p[4], p[5], 0.45), dir=_sub(p[5], p[4])), name="rust_patch")
