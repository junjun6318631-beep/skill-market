"""Shared builders for the quadruped rigging example: an elliptical skin tube along a path and a
three-segment leg. Every skin is bound to the bones it bends with; hard plates ride rigidly."""
import math

from hmlib.anatomy import LimbSegment


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def _len(a):
    return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def _norm(a):
    l = _len(a)
    return (a[0] / l, a[1] / l, a[2] / l)


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def ellipse(rx, rz, n=28, flat=0.0):
    """A closed section, rx wide and rz tall; flat>0 flattens the underside a little."""
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n
        z = math.sin(a) * rz
        if z < 0:
            z *= 1.0 - flat
        pts.append((math.cos(a) * rx, z))
    return pts


def skin_tube(ctx, path, radii, mat="primary", name="skin", flat=0.15, n=28):
    """One smooth skin along path (world points) with (rx, rz) per point."""
    profs = [ellipse(rx, rz, n, flat) for rx, rz in radii]
    return ctx.loft(path, profs, 1.0, mat=mat, up=(0, 0, 1), cap=True, name=name, samples=3)


# leg points: shoulder/hip anchor, elbow/knee, wrist/ankle, toe tip; joints (type, limits)
FRONT = [(0.11, -0.2, 0.37), (0.21, -0.23, 0.22), (0.22, -0.2, 0.07), (0.24, -0.3, 0.025)]
HIND = [(0.11, 0.2, 0.36), (0.22, 0.15, 0.22), (0.23, 0.24, 0.07), (0.25, 0.14, 0.025)]
RADII = {"upper": (0.055, 0.05, 0.038), "lower": (0.038, 0.033, 0.026), "foot": (0.026, 0.024, 0.014)}
JOINTS = {
    "upper": ("ball", {"swing": 25, "twist": 10}),
    "lower": ("hinge", (-30, 30)),
    "foot": ("hinge", (-25, 25)),
}


def build_leg(ctx, pts):
    """Three skinned segments, each a LimbSegment bound to its bone, and three rigid claws."""
    side = _norm(_cross(_sub(pts[2], pts[1]), (0, 0, 1)))     # bend axis: across the leg's plane
    for i, seg in enumerate(("upper", "lower", "foot")):
        kind, lim = JOINTS[seg]
        if kind == "ball":
            ctx.bone(seg, head=pts[i], tail=pts[i + 1], parent=None, joint="ball", **lim)
        else:
            ctx.bone(seg, head=pts[i], tail=pts[i + 1], joint="hinge", axis=side, limits=lim)
    for i, seg in enumerate(("upper", "lower", "foot")):
        A, B = pts[i], pts[i + 1]
        d = _norm(_sub(B, A))
        e1 = side
        e2 = _cross(d, e1)
        limb = LimbSegment(A, B, list(RADII[seg]), e1, e2)
        # each segment reaches a little past its joints so the skins overlap there
        limb.build(ctx, mat="primary", sides=28, step=0.01, t0=-0.12, t1=1.12, name=f"{seg}_skin", bone=seg)
    # claws on the foot bone: spread around the toe tip
    with ctx.on_bone("foot"):
        tip = pts[3]
        fd = _norm(_sub(pts[3], pts[2]))
        for s in (-1, 0, 1):
            off = _mul(side, 0.022 * s)
            ctx.cyl(_add(_add(tip, off), _mul(fd, 0.015)), 0.008, 0.04, r2=0.001, mat="dark",
                    dir=_norm(_add(fd, (0, 0, -0.4))), name="claw")
