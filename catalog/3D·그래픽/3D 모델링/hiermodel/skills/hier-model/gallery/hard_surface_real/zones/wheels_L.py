"""Zone: wheels_L - three off-road wheels, beadlock rims, wishbone suspension, coil-overs, fender arches."""
import math
from mathutils import Vector
from hmlib import detail as D

CX = 1.3          # wheel centre plane (tyre x 1.15..1.45)
R_TYRE = 0.75
HUB_Z = 0.75


def _wheel(ctx, y0):
    c = (CX, y0, HUB_Z)
    ax = (1, 0, 0)
    # ---- tyre carcass (lathe: profile r, z along axis) and tread blocks
    ctx.lathe(c, [(0.40, -0.14), (0.45, -0.145), (0.62, -0.15), (0.69, -0.13), (0.705, -0.08), (0.705, 0.08),
                  (0.69, 0.13), (0.62, 0.15), (0.45, 0.145), (0.40, 0.14)], dir=ax, mat="rubber", name="tyre")
    for side, ph in ((-1, 0.0), (1, math.pi / 11)):
        D.radial_array(ctx, 11, (CX + side * 0.075, y0, HUB_Z), ax, 0.7225,
                       lambda p, fr, k: ctx.box(p, (0.2, 0.13, 0.055), mat="rubber", orient=fr, name="tread"),
                       phase=ph)
    # ---- beadlock rim
    ctx.lathe(c, [(0.0, -0.12), (0.45, -0.12), (0.47, -0.10), (0.44, -0.04), (0.44, 0.08), (0.47, 0.13),
                  (0.0, 0.13)], dir=ax, mat="metal", name="rim_barrel")
    ctx.tube((CX + 0.145, y0, HUB_Z), 0.495, 0.37, 0.03, mat="metal", dir=ax, name="beadlock_ring")
    ctx.tube((CX - 0.13, y0, HUB_Z), 0.485, 0.40, 0.025, mat="dark", dir=ax, name="beadlock_inner")
    D.radial_array(ctx, 12, (CX + 0.16, y0, HUB_Z), ax, 0.435,
                   lambda p, fr, k: ctx.kit.fastener(p, ax, size=0.016, kind="hex"))
    ctx.cyl((CX + 0.07, y0, HUB_Z), 0.37, 0.03, mat="primary", dir=ax, name="rim_disc")
    # hub cap
    ctx.cyl((CX + 0.115, y0, HUB_Z), 0.15, 0.05, mat="secondary", dir=ax, name="hub_cap")
    ctx.sphere((CX + 0.14, y0, HUB_Z), 0.08, mat="accent", hemi=True, dir=ax, name="hub_dome")
    D.radial_array(ctx, 6, (CX + 0.145, y0, HUB_Z), ax, 0.115,
                   lambda p, fr, k: ctx.kit.fastener(p, ax, size=0.014, kind="hex"))
    # brake caliper seen behind web
    ctx.box((CX + 0.0, y0 + 0.24, HUB_Z - 0.22), (0.08, 0.14, 0.12), mat="accent", rot=(0, 0, 0), name="caliper")

    # ---- suspension (inboard of the tyre, to the hull side)
    ctx.cyl((1.1, y0, HUB_Z), 0.08, 0.2, mat="dark", dir=ax, name="hub_stub")
    for dy in (-1, 1):
        # lower wishbone arm
        ctx.between((1.11, y0, 0.66), (1.03, y0 + dy * 0.36, 0.62), 0.028, mat="secondary")
        ctx.cyl((1.03, y0 + dy * 0.36, 0.62), 0.04, 0.06, mat="dark", dir=(0, 1, 0), name="bushing")
        ctx.kit.fastener((1.03, y0 + dy * 0.36 + dy * 0.032, 0.62), (0, dy, 0), size=0.014, kind="hex")
        # upper wishbone arm
        ctx.between((1.11, y0, 0.9), (1.03, y0 + dy * 0.33, 0.98), 0.022, mat="secondary")
        ctx.cyl((1.03, y0 + dy * 0.33, 0.98), 0.035, 0.06, mat="dark", dir=(0, 1, 0), name="bushing")
        ctx.kit.fastener((1.03, y0 + dy * 0.33 + dy * 0.032, 0.98), (0, dy, 0), size=0.012, kind="hex")
    ctx.kit.joint((1.12, y0, HUB_Z), axis=(1, 0, 0), r=0.1)
    # coil-over damper
    a, b = Vector((1.105, y0 + 0.52, 0.64)), Vector((1.105, y0 + 0.3, 1.34))
    d = (b - a).normalized()
    ctx.between(a, a + d * 0.3, 0.032, mat="dark")
    ctx.between(a + d * 0.3, b, 0.016, mat="metal")
    for k in range(4):
        ctx.torus(a + d * (0.12 + 0.14 * k), 0.052, 0.011, mat="accent", dir=tuple(d), name="spring")
    ctx.cyl(tuple(a), 0.032, 0.07, mat="metal", dir=(1, 0, 0), name="damper_eye")
    ctx.cyl(tuple(b), 0.028, 0.07, mat="metal", dir=(1, 0, 0), name="damper_eye")

    # ---- fender arch
    def arc(R, x, w, th, mat, a0=-70, a1=70, n=6):
        pts = [(x, y0 + R * math.sin(math.radians(a0 + (a1 - a0) * i / (n - 1))),
                HUB_Z + R * math.cos(math.radians(a0 + (a1 - a0) * i / (n - 1)))) for i in range(n)]
        hw, ht = w / 2, th / 2
        return ctx.loft(pts, [(-ht, -hw), (ht, -hw), (ht, hw), (-ht, hw)], mat=mat, up=(1, 0, 0), samples=3,
                        name="fender")
    arc(0.79, CX, 0.36, 0.022, "primary")
    arc(0.775, CX + 0.178, 0.03, 0.045, "dark", -72, 72)
    arc(0.775, CX - 0.178, 0.03, 0.045, "dark", -72, 72)
    for t in (-56, -34, -12, 12, 34, 56):
        tr = math.radians(t)
        p = (CX, y0 + 0.8 * math.sin(tr), HUB_Z + 0.8 * math.cos(tr))
        ctx.kit.fastener(p, (0, math.sin(tr), math.cos(tr)), size=0.013, kind="hex")
    for t in (-62, 62):
        tr = math.radians(t)
        p = Vector((1.17, y0 + 0.79 * math.sin(tr), HUB_Z + 0.79 * math.cos(tr)))
        ctx.box(tuple(p), (0.1, 0.05, 0.06), mat="dark", name="fender_bracket")


def build(ctx):
    for key in ("hub_f_L", "hub_m_L", "hub_r_L"):
        _wheel(ctx, ctx.anchor(key)[1])
