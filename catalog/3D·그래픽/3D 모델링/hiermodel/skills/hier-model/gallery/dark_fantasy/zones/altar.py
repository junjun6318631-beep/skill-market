"""Zone: altar - Gothic altar, candles, kneeling knight statue on a stepped plinth, pew, bowl, helmet, chains."""
import math
from mathutils import Vector
from hmlib import detail as D

ELL = [(math.cos(a * math.pi / 6), math.sin(a * math.pi / 6)) for a in range(12)]


def V(*a):
    return Vector(a)


def lerp(a, b, t):
    return Vector(a) * (1 - t) + Vector(b) * t


def build(ctx):
    rng = ctx.rng
    R = rng.uniform
    hit = ctx.surface_top(0.0, 0.5)
    FZ = hit[0][2] if hit else 0.29

    # ------------------------------------------------------------------ helpers
    def seg(p, q, r0, r1, mat, t0=0.0, t1=1.0, name="seg", e=1.0, mid=None):
        """loft between two points; r = radius (e = depth/width ratio)."""
        a, b = lerp(p, q, t0), lerp(p, q, t1)
        d = (b - a).normalized()
        up = (0, 1, 0) if abs(d.y) < 0.8 else (0, 0, 1)
        path, sc = [a], [(r0, r0 * e)]
        if mid is not None:
            path.append(lerp(a, b, 0.5)); sc.append((mid, mid * e))
        path.append(b); sc.append((r1, r1 * e))
        return ctx.loft(path, ELL, scales=sc, mat=mat, up=up, samples=3 if mid else 1, name=name)

    def ring(zc, hw, hd, h, mat, y=0.68, flare=1.06, name="lame"):
        return ctx.loft([V(0, y, zc + h / 2), V(0, y, zc - h / 2)], ELL,
                        scales=[(hw, hd), (hw * flare, hd * flare)], mat=mat, name=name)

    def rivet(p, n, size=0.012):
        ctx.kit.fastener(Vector(p), n, size=size)

    # ------------------------------------------------------------------ plinth
    base = ctx.box((0, 0.48, FZ - 0.02 + 0.11), (1.40, 1.86, 0.22), mat="primary", name="plinth_base")
    mid = ctx.box((0, 0.5, FZ + 0.20 + 0.07), (1.20, 1.66, 0.14), mat="primary", name="plinth_mid")
    top = ctx.box((0, 0.5, FZ + 0.34 + 0.08), (1.00, 1.46, 0.16), mat="primary", name="plinth_top")
    ZT = FZ + 0.50
    # inscription band on the base front
    fb = ctx.frame((0, 0.48 - 0.93, FZ + 0.12), dir=(0, -1, 0), w=1.2, h=0.12)
    ctx.box(fb.at(0, 0, 0.003), (1.24, 0.12, 0.012), orient=fb, mat="dark", name="band")
    for i in range(13):
        fu = -0.44 + i * 0.073
        ctx.box(fb.at(fu, 0, 0.012), (R(0.014, 0.03), R(0.05, 0.08), 0.008), orient=fb, mat="primary", name="rune")
    # chipped corners / moss on the plinth
    ctx.box((-0.58, -0.40, FZ + 0.13), (0.30, 0.22, 0.10), mat="dark", rot=(0, 0, 25), name="plinth_chip")
    ctx.sphere((0.55, -0.34, FZ + 0.205), 0.12, hemi=True, mat="moss", rot=(0, 0, 0), name="moss")
    ctx.sphere((-0.46, 1.1, ZT - 0.0), 0.1, hemi=True, mat="moss", name="moss")
    ctx.sphere((0.4, 0.3, FZ + 0.27), 0.08, hemi=True, mat="moss", name="moss")
    # plinth top edge trim (rolled mouldings between steps)
    for z in (FZ + 0.20, FZ + 0.34):
        ctx.box((0, 0.5, z + 0.012), (1.24 if z < FZ + 0.3 else 1.04, 1.70 if z < FZ + 0.3 else 1.50, 0.025),
                mat="dark", name="moulding")

    # ------------------------------------------------------------------ knight
    def Z(h):
        return ZT + h

    # legs: down (right, x<0) and forward (left, x>0)
    Hd, Kd, Ad = V(-0.20, 0.68, Z(0.78)), V(-0.20, 0.50, Z(0.12)), V(-0.20, 1.02, Z(0.09))
    Hf, Kf, Af = V(0.20, 0.68, Z(0.78)), V(0.22, 0.06, Z(0.64)), V(0.22, 0.14, Z(0.11))
    for (H, K, A, down) in ((Hd, Kd, Ad, True), (Hf, Kf, Af, False)):
        seg(H, K, 0.105, 0.082, "dark", name="thigh_core", mid=0.11)
        seg(H, K, 0.128, 0.105, "primary", 0.12, 0.84, name="cuisse", mid=0.135)
        seg(K, A, 0.082, 0.062, "dark", name="shin_core")
        seg(K, A, 0.1, 0.082, "primary", 0.22, 0.86, name="greave")
        # poleyn (knee cop) + wing + two articulated lames
        kn = (K - H).normalized() * -1 + (A - K).normalized()
        kn = Vector((0, -0.4, 0.9)) if down else (Vector((0, -1, 0.35)).normalized())
        ctx.sphere(K + kn * 0.03, 0.105, mat="primary", name="poleyn")
        ctx.cyl(K + Vector((0.095 if not down else -0.095, 0, 0)) * (1 if not down else 1) + kn * 0.02, 0.05, 0.03,
                mat="primary", dir=(1, 0, 0), r2=0.035, name="knee_wing")
        seg(H, K, 0.12, 0.118, "primary", 0.82, 0.9, name="lame_k")
        seg(K, A, 0.1, 0.098, "primary", 0.1, 0.18, name="lame_k")
        ctx.kit.joint(K + Vector((0.12 if not down else -0.12, 0, 0)) * 1.0, axis=(1, 0, 0), r=0.025, length=0.04)
        ctx.kit.fastener(K + kn * 0.13, kn, size=0.012)
        # fluted greave plate on the front / top of the shin
        sm = lerp(K, A, 0.5)
        if down:
            fr = ctx.frame(sm + V(0, 0, 0.083), dir=(0, 0, 1), w=0.11, h=0.3)
        else:
            fr = ctx.frame(sm + V(0, -0.10, 0), dir=(0, -1, 0), w=0.11, h=0.3)
        ctx.kit.panel(fr, thick=0.012)
        ctx.kit.fastener(fr.at(0, 0.35, 0.0), fr.n, size=0.011)
        ctx.kit.fastener(fr.at(0, -0.35, 0.0), fr.n, size=0.011)
    # cuisse fluting (front leg, top)
    ff = ctx.frame(lerp(Hf, Kf, 0.5) + V(0, 0, 0.13), dir=(0, 0, 1), w=0.14, h=0.3)
    ctx.kit.inset(ff, "flute")
    # sabatons
    ctx.loft([V(0.22, 0.22, Z(0.075)), V(0.22, 0.0, Z(0.05)), V(0.22, -0.17, Z(0.04))], ELL,
             scales=[(0.065, 0.06), (0.07, 0.05), (0.04, 0.03)], mat="primary", up=(0, 0, 1), samples=3, name="sabaton")
    for t in (0.2, 0.5, 0.75):
        ctx.box((0.22, 0.12 - t * 0.3, Z(0.095 - t * 0.03)), (0.1, 0.045, 0.012), mat="primary", name="sabaton_lame")
    ctx.loft([V(-0.20, 1.02, Z(0.08)), V(-0.20, 1.17, Z(0.045)), V(-0.20, 1.24, Z(0.02))], ELL,
             scales=[(0.06, 0.05), (0.065, 0.045), (0.04, 0.03)], mat="primary", up=(0, 0, 1), samples=3, name="sabaton")
    for t in (0.0, 0.5):
        ctx.box((-0.20, 1.1 + t * 0.1, Z(0.1 - t * 0.04)), (0.1, 0.04, 0.012), mat="primary", name="sabaton_lame")

    # pelvis / torso core, cuirass, faulds
    ctx.loft([V(0, 0.68, Z(0.66)), V(0, 0.68, Z(1.0)), V(0, 0.67, Z(1.3)), V(0, 0.66, Z(1.52))], ELL,
             scales=[(0.2, 0.15), (0.2, 0.14), (0.24, 0.16), (0.16, 0.12)], mat="dark", samples=3, name="torso_core")
    cu = ctx.loft([V(0, 0.68, Z(0.93)), V(0, 0.67, Z(1.12)), V(0, 0.66, Z(1.28)), V(0, 0.66, Z(1.38)), V(0, 0.67, Z(1.44))],
                  ELL, scales=[(0.215, 0.165), (0.26, 0.185), (0.295, 0.195), (0.27, 0.17), (0.2, 0.13)],
                  mat="primary", samples=3, name="cuirass")
    for i, h in enumerate((0.78, 0.7, 0.62)):
        ring(Z(h), 0.235 + 0.01 * i, 0.17 + 0.008 * i, 0.105, "primary", name="fauld")
    ctx.box((0, 0.685, Z(0.86)), (0.5, 0.36, 0.045), mat="dark", name="belt", bevel=0.005)
    ctx.kit.emblem(ctx.frame((0, 0.5, Z(0.86)), dir=(0, -1, 0), w=0.07, h=0.06))
    # breastplate: ridge, flutes, edge rivets
    fc = ctx.frame((0, 0.47, Z(1.18)), dir=(0, -1, 0), w=0.42, h=0.32)
    ctx.kit.inset(fc, "flute")
    ctx.box((0, 0.462, Z(1.14)), (0.03, 0.03, 0.34), mat="primary", rot=(0, 0, 0), taper=(0.6, 1), name="keel")
    ctx.kit.edge(ctx.frame((0, 0.48, Z(1.13)), dir=(0, -1, 0), w=0.30, h=0.34), "rivets")
    # gorget + neck
    ctx.cyl((0, 0.665, Z(1.55)), 0.075, 0.12, mat="dark", name="neck")
    ctx.lathe((0, 0.665, Z(1.4)), [(0.0, 0.0), (0.16, 0.0), (0.19, 0.03), (0.15, 0.08), (0.11, 0.13), (0.0, 0.13)],
              mat="primary", smooth=3, name="gorget")
    ctx.lathe((0, 0.665, Z(1.46)), [(0.0, 0.0), (0.145, 0.0), (0.12, 0.05), (0.0, 0.05)], mat="primary", name="gorget_lame")

    # tabard (cloth under gravity): chest front, skirt between the legs, back tail, side drapes
    ctx.box((0, 0.452, Z(0.99)), (0.33, 0.012, 0.42), mat="cloth", name="tabard_chest", bevel=0)
    skirt_path = [V(0, 0.49, Z(0.84)), V(0, 0.36, Z(0.56)), V(0, 0.27, Z(0.3)), V(0, 0.2, Z(0.03))]
    ctx.loft(skirt_path, [(-1, -0.03), (1, -0.03), (1, 0.03), (-1, 0.03)], scales=[(0.16, 0.4), (0.15, 0.5), (0.16, 0.5), (0.13, 0.4)],
             mat="cloth", up=(0, 1, 0), samples=4, name="tabard_skirt")
    ctx.loft([V(0, 0.9, Z(0.84)), V(0, 0.98, Z(0.45)), V(0, 1.02, Z(0.06))], [(-1, -0.03), (1, -0.03), (1, 0.03), (-1, 0.03)],
             scales=[(0.17, 0.4), (0.16, 0.5), (0.12, 0.3)], mat="cloth", up=(0, 1, 0), samples=4, name="tabard_back")
    ctx.loft([V(0.30, 0.68, Z(0.8)), V(0.34, 0.7, Z(0.5)), V(0.33, 0.7, Z(0.28))], [(-1, -0.03), (1, -0.03), (1, 0.03), (-1, 0.03)],
             scales=[(0.07, 0.4), (0.08, 0.5), (0.05, 0.3)], mat="cloth", up=(1, 0, 0), samples=4, name="tabard_side")
    ctx.kit.emblem(ctx.frame((0, 0.444, Z(1.02)), dir=(0, -1, 0), w=0.16, h=0.16))
    ctx.kit.joint(V(0, 0.45, Z(0.86)), axis=(1, 0, 0), r=0.02, length=0.05)

    # shoulders (layered lames), arms
    SH, WR = {}, {}
    for s in (1, -1):
        S = V(s * 0.33, 0.66, Z(1.36))
        E = V(s * 0.37, 0.42, Z(1.0))
        W = V(s * 0.07, 0.05, Z(1.28 if s == 1 else 1.20))
        seg(S, E, 0.075, 0.062, "dark", name="arm_core")
        seg(S, E, 0.09, 0.075, "primary", 0.25, 0.85, name="rerebrace")
        seg(E, W, 0.063, 0.05, "dark", name="forearm_core")
        seg(E, W, 0.078, 0.06, "primary", 0.18, 0.88, name="vambrace", mid=0.075)
        # shoulder: dome + 3 articulated lames stepping down
        for i, (r, dz) in enumerate(((0.13, 0.03), (0.12, -0.02), (0.11, -0.07), (0.1, -0.12))):
            ctx.loft([V(s * (0.22), 0.66, Z(1.36) + dz + 0.02), V(s * 0.33, 0.66, Z(1.36) + dz + r * 0.7),
                      V(s * 0.43, 0.66, Z(1.36) + dz - 0.01)], ELL, scales=[(0.095, 0.115), (0.1, 0.13), (0.085, 0.115)],
                     mat="primary", up=(0, 1, 0), samples=4, name="pauldron_lame")
        rivet((s * 0.43, 0.6, Z(1.36)), (s, -0.3, 0), 0.012)
        rivet((s * 0.36, 0.56, Z(1.44)), (0, -0.7, 0.7), 0.012)
        # elbow: couter (cop + wing), hinge
        ctx.sphere(E, 0.085, mat="primary", name="couter")
        ctx.cyl(E + V(s * 0.07, 0.0, 0), 0.055, 0.03, r2=0.035, mat="primary", dir=(s, 0, 0), name="couter_wing")
        ctx.kit.joint(E + V(s * 0.1, 0, 0), axis=(1, 0, 0), r=0.022, length=0.04)
        # gauntlet: cuff, fist, thumb, finger lames
        ctx.cyl(lerp(E, W, 0.98), 0.06, 0.05, r2=0.068, mat="primary", dir=(W - E), name="gauntlet_cuff")
        hz = Z(1.19) if s == -1 else Z(1.33)
        hx = s * 0.0
        ctx.box((0, -0.02, hz), (0.12, 0.12, 0.11), mat="primary", taper=(0.95, 0.9), name="fist", bevel=0.01)
        for j in range(3):
            ctx.box((s * 0.0 + (j - 1) * 0.036, -0.088, hz + 0.003 - 0.0), (0.034, 0.03, 0.095), mat="primary", name="finger", bevel=0.004)
        ctx.box((s * 0.055, -0.04, hz + 0.02), (0.035, 0.07, 0.04), mat="primary", rot=(0, 0, 15 * s), name="thumb", bevel=0.005)
        WR[s] = W
    # head: helm
    HC = V(0, 0.665, Z(1.60))
    ctx.lathe(HC, [(0.0, -0.01), (0.11, 0.0), (0.15, 0.03), (0.17, 0.11), (0.165, 0.2), (0.14, 0.28), (0.08, 0.33), (0.0, 0.35)],
              mat="primary", smooth=3, name="helm")
    # visor plate on the front with slit, breaths and ridge
    fv = ctx.frame(HC + V(0, -0.157, 0.13), dir=(0, -1, 0), w=0.3, h=0.2)
    ctx.box(fv.at(0, 0, 0.0), (0.27, 0.19, 0.03), orient=fv, mat="primary", taper=(0.95, 0.98), name="visor", bevel=0.006)
    ctx.box(fv.at(0, 0.12, 0.018), (0.2, 0.022, 0.012), orient=fv, mat="dark", name="slit", bevel=0)
    for i in range(5):
        ctx.box(fv.at(0.18 + 0.0 + (i - 2) * 0.08 * 0.8 - 0.18 + 0.0, -0.25, 0.018), (0.012, 0.022, 0.012), orient=fv, mat="dark", name="breath", bevel=0)
    ctx.box(HC + V(0, 0.0, 0.34), (0.03, 0.26, 0.05), mat="primary", rot=(0, 0, 0), taper=(1.0, 0.9), name="comb", bevel=0.006)
    ctx.torus(HC + V(0, 0, 0.06), 0.166, 0.012, mat="dark", name="helm_band")
    rivet(HC + V(0.15, -0.07, 0.11), (1, -0.4, 0), 0.01)
    rivet(HC + V(-0.15, -0.07, 0.11), (-1, -0.4, 0), 0.01)

    # ------------------------------------------------------------------ greatsword
    SX, SY = 0.0, -0.01
    ctx.loft([V(SX, SY, Z(1.1)), V(SX, SY, Z(0.7)), V(SX, SY, Z(0.35)), V(SX, SY, ZT - 0.03)],
             [(-1, 0), (0, 0.18), (1, 0), (0, -0.18)], scales=[(0.042, 0.04), (0.04, 0.04), (0.03, 0.03), (0.002, 0.002)],
             mat="metal", up=(0, 1, 0), samples=2, name="blade")
    ctx.box((SX, SY - 0.012, Z(0.65)), (0.014, 0.01, 0.9), mat="dark", name="fuller", bevel=0)
    ctx.box((SX, SY, Z(1.1)), (0.13, 0.04, 0.12), mat="metal", name="ricasso", taper=(1, 1))
    ctx.box((SX, SY, Z(1.2)), (0.5, 0.032, 0.04), mat="metal", name="crossguard")
    for s in (1, -1):
        ctx.box((SX + s * 0.27, SY, Z(1.17)), (0.05, 0.03, 0.09), mat="metal", rot=(0, s * -25, 0), name="quillon")
        ctx.sphere((SX + s * 0.255, SY, Z(1.2)), 0.025, mat="metal", name="quillon_knob")
    ctx.cyl((SX, SY, Z(1.38)), 0.022, 0.3, mat="secondary", name="grip", verts=8)
    for z in (1.27, 1.35, 1.43):
        ctx.torus((SX, SY, Z(z)), 0.024, 0.006, mat="dark", name="grip_wrap", minor=6)
    ctx.sphere((SX, SY, Z(1.56)), 0.045, mat="metal", name="pommel")
    ctx.cyl((SX, SY, Z(1.6)), 0.014, 0.02, mat="metal", name="pommel_nut", verts=6)

    # ------------------------------------------------------------------ altar
    AY, AX = 1.98, 1.1
    TOPZ = FZ + 1.14
    ctx.box((0, AY, FZ + 0.07), (2.40, 1.02, 0.14), mat="primary", name="altar_base")
    ctx.box((0, AY, FZ + 0.14 + 0.46), (2.16, 0.90, 0.92), mat="primary", name="altar_body")
    ctx.box((0, AY - 0.02, TOPZ - 0.05), (2.44, 1.08, 0.10), mat="primary", name="altar_top")
    ctx.box((0, AY - 0.46, TOPZ - 0.15), (2.30, 0.05, 0.06), mat="dark", name="altar_cornice")
    ctx.box((-0.9, AY - 0.1, TOPZ + 0.005), (0.4, 0.3, 0.012), mat="dark", rot=(0, 0, 14), name="stain")
    # front: 3 lancet niches with inset panels, pilasters
    fa = ctx.frame((0, AY - 0.45, FZ + 0.62), dir=(0, -1, 0), w=2.1, h=0.9)
    lancet = [(-0.27, -0.38), (0.27, -0.38), (0.27, 0.12), (0.18, 0.3), (0.0, 0.43), (-0.18, 0.3), (-0.27, 0.12)]
    for i, fu in enumerate((-0.32, 0.0, 0.32)):
        ctx.prism(fa.at(fu, -0.02, 0.0), lancet, 0.04, orient=fa, mat="dark", name="niche")
        inner = [(x * 0.78, y * 0.8 - 0.02) for x, y in lancet]
        ctx.prism(fa.at(fu, -0.02, 0.012), inner, 0.03, orient=fa, mat="primary", name="niche_panel")
    ctx.kit.emblem(fa.sub(-0.08, -0.15, 0.08, 0.05).offset(0.03))
    ctx.kit.inset(fa.sub(0.18, -0.4, 0.5, 0.4).offset(0.012), "flute")
    ctx.kit.inset(fa.sub(-0.5, -0.4, -0.18, 0.4).offset(0.012), "flute")
    for s in (1, -1):
        ctx.box((s * 1.1, AY - 0.47, FZ + 0.6), (0.1, 0.06, 0.8), mat="primary", name="pilaster", bevel=0.01)
        ctx.cyl((s * 1.1, AY - 0.5, FZ + 1.04), 0.06, 0.07, mat="dark", name="pilaster_cap", verts=8)
    # broken top corner, cracks
    ctx.box((1.18, AY - 0.5, TOPZ - 0.04), (0.22, 0.14, 0.14), mat="dark", rot=(0, 0, 12), name="chip")
    ctx.box((-0.35, AY - 0.505, FZ + 0.9), (0.012, 0.01, 0.4), mat="dark", rot=(0, 0, 8), name="crack", bevel=0)
    # cloth runner + hanging front
    ctx.box((0, AY - 0.05, TOPZ + 0.012), (0.95, 0.92, 0.014), mat="cloth", name="runner", rot=(0, 0, 0), bevel=0)
    ctx.box((0, AY - 0.51, TOPZ - 0.28), (0.9, 0.012, 0.52), mat="cloth", rot=(-3, 0, 0), name="runner_front", bevel=0)
    ctx.box((0, AY - 0.52, TOPZ - 0.08), (0.9, 0.014, 0.03), mat="gold", name="runner_trim", bevel=0)
    ctx.prism((0, AY - 0.516, TOPZ - 0.56), [(-0.45, 0.0), (0.45, 0.0), (0.4, -0.07), (0.3, -0.03), (0.2, -0.09), (0.05, -0.04), (-0.1, -0.1), (-0.25, -0.04), (-0.4, -0.08)],
              0.012, orient=ctx.frame((0, AY - 0.516, TOPZ - 0.56), dir=(0, -1, 0), w=0.9, h=0.1), mat="cloth", name="runner_hem")

    # candles
    def pool(x, y, z, r):
        ctx.cyl((x, y, z + 0.004), r, 0.008, mat="wax", name="wax_pool", verts=12, bevel=0)

    def candle(x, y, z, h, r, lit, name="candle"):
        ctx.cyl((x, y, z + h / 2), r, h, mat="wax", name=name, verts=8, bevel=0.003)
        if lit:
            ctx.lathe((x, y, z + h), [(0.0, 0.0), (0.007, 0.006), (0.009, 0.016), (0.005, 0.03), (0.0, 0.045)], mat="glow", name="flame")

    def cluster(cx, cy, z, n, spread, lit_n, pools):
        for (px, py, pr) in pools:
            pool(cx + px, cy + py, z, pr)
        pts = []
        for k in range(n):
            a = k * 2.4
            rr = spread * math.sqrt((k + 0.5) / n)
            pts.append((cx + rr * math.cos(a) + R(-0.015, 0.015), cy + rr * math.sin(a) * 0.8 + R(-0.015, 0.015)))
        for k, (x, y) in enumerate(pts):
            h = R(0.05, 0.3)
            r = R(0.016, 0.026)
            candle(x, y, z, h, r, k < lit_n)
            if k % 3 == 0:
                ctx.cyl((x + r * 0.9, y, z + h - 0.05), 0.005, 0.07, mat="wax", name="drip", verts=5, bevel=0)
    cluster(-0.78, AY - 0.12, TOPZ, 10, 0.2, 3, [(0, 0, 0.26), (0.18, 0.1, 0.1), (-0.14, -0.14, 0.08)])
    cluster(0.8, AY - 0.05, TOPZ, 9, 0.2, 3, [(0, 0, 0.24), (-0.14, 0.12, 0.09)])
    cluster(0.02, AY + 0.2, TOPZ + 0.014, 4, 0.1, 1, [(0, 0, 0.14)])

    # candelabra
    for s in (1, -1):
        cx, cy = s * 1.72, 1.75
        ctx.lathe((cx, cy, FZ), [(0.0, 0.0), (0.2, 0.0), (0.21, 0.03), (0.14, 0.07), (0.07, 0.1), (0.04, 0.2), (0.05, 0.25), (0.03, 0.3),
                                 (0.035, 0.6), (0.06, 0.65), (0.03, 0.7), (0.03, 1.2), (0.06, 1.25), (0.0, 1.27)],
                  mat="metal", name="candelabrum_stem")
        for k in range(3):
            a = math.radians(90 + k * 120)
            d = V(math.cos(a), math.sin(a), 0)
            ctx.between(V(cx, cy, FZ + 0.1) + d * 0.04, V(cx, cy, FZ + 0.02) + d * 0.22, 0.016, mat="metal")
        for k in range(3):
            a = math.radians(-90 + (k - 1) * 70)
            d = V(math.cos(a), math.sin(a), 0)
            p0 = V(cx, cy, FZ + 1.12)
            pa = p0 + d * 0.16 + V(0, 0, 0.0)
            pb = p0 + d * 0.26 + V(0, 0, 0.14)
            ctx.loft([p0, pa, pb], ELL, scales=0.012, mat="metal", up=(0, 0, 1), samples=4, name="candelabrum_arm")
            ctx.cyl(pb + V(0, 0, 0.005), 0.034, 0.02, mat="metal", r2=0.025, name="cup", verts=8)
            candle(pb.x, pb.y, pb.z + 0.015, R(0.1, 0.22), 0.02, k != 1)
            pool(pb.x, pb.y, pb.z + 0.015, 0.03)
        ctx.cyl(V(cx, cy, FZ + 1.29), 0.034, 0.02, mat="metal", r2=0.025, name="cup", verts=8)
        candle(cx, cy, FZ + 1.30, 0.2, 0.021, s == 1)

    # ------------------------------------------------------------------ floor props
    # broken pew
    ang = 10
    with ctx.group() as pew:
        ctx.box((-1.45, -0.35, 0.58), (1.25, 0.34, 0.05), mat="secondary", rot=(0, 0, ang), name="pew_seat")
        ctx.box((-2.0, -0.45, 0.4), (0.06, 0.36, 0.78), mat="secondary", rot=(0, 0, ang), name="pew_end")
        ctx.box((-0.87, -0.2, 0.3), (0.06, 0.36, 0.6), mat="secondary", rot=(0, -50, ang), name="pew_end_broken")
        ctx.box((-1.5, -0.55, 0.93), (1.2, 0.04, 0.3), mat="secondary", rot=(8, 0, ang), name="pew_back")
        ctx.prism((-1.0, -0.68, 0.55), [(-0.2, 0), (0.2, 0), (0.15, 0.1), (0.08, 0.04), (0.0, 0.14), (-0.1, 0.05), (-0.18, 0.12)],
                  0.04, mat="secondary", rot=(70, 0, 10), name="pew_splinters")
        ctx.box((-1.3, -0.35, 0.62), (0.7, 0.02, 0.014), mat="dark", rot=(0, 0, ang), name="pew_crack", bevel=0)
    ctx.place_on(pew, at=(-1.45, -0.4), sink=0.02)
    ctx.box((-1.97, -0.46, 0.76), (0.07, 0.38, 0.06), mat="secondary", rot=(0, 0, ang), name="pew_end_top")

    # offering bowl on a stone drum
    with ctx.group() as bowl:
        ctx.cyl((1.5, 0.75, 0.22), 0.2, 0.44, r2=0.15, mat="primary", name="drum", verts=10)
        ctx.lathe((1.5, 0.75, 0.44), [(0.0, 0.0), (0.08, 0.0), (0.14, 0.05), (0.2, 0.12), (0.19, 0.125), (0.12, 0.06), (0.0, 0.04)],
                  mat="metal", name="bowl")
        ctx.cyl((1.5, 0.75, 0.49), 0.1, 0.012, mat="wax", name="oil", verts=10, bevel=0)
        for k in range(3):
            ctx.cyl((1.46 + k * 0.04, 0.73 + k * 0.03, 0.495), 0.016, 0.004, mat="gold", name="coin", verts=8, bevel=0, rot=(R(-10, 10), R(-10, 10), 0))
    ctx.place_on(bowl, at=(1.5, 0.75), sink=0.02)
    # fallen helmet with visor slit
    with ctx.group() as helm:
        c = V(1.0, -0.55, 0.45)
        ctx.lathe(c, [(0.0, -0.01), (0.11, 0.0), (0.15, 0.03), (0.17, 0.11), (0.165, 0.2), (0.14, 0.28), (0.08, 0.33), (0.0, 0.35)],
                  mat="primary", smooth=3, rot=(-90, 0, 30), name="fallen_helm")
        ctx.box(c + V(-0.07, -0.07, 0.0), (0.2, 0.012, 0.025), mat="dark", rot=(0, 0, 30), name="fallen_slit", bevel=0)
    ctx.place_on(helm, at=(1.0, -0.55), sink=0.01)
    # skull (scale cue) near the pew
    with ctx.group() as sk:
        ctx.sphere((-0.82, -0.78, 0.4), 0.075, mat="bone", name="skull")
        ctx.box((-0.82, -0.84, 0.36), (0.07, 0.05, 0.04), mat="bone", name="jaw")
    ctx.place_on(sk, at=(-0.82, -0.78), sink=0.015)

    # chain lying on the floor from the helmet towards the bowl
    P = [V(1.18, -0.5, 0), V(1.35, -0.42, 0), V(1.55, -0.45, 0), V(1.7, -0.25, 0), V(1.68, 0.0, 0), V(1.72, 0.2, 0)]
    n = 16
    for i in range(n):
        t = i / (n - 1) * (len(P) - 1)
        k = min(int(t), len(P) - 2)
        p = lerp(P[k], P[k + 1], t - k)
        tg = (P[k + 1] - P[k]).normalized()
        sideways = V(-tg.y, tg.x, 0)
        if i % 2 == 0:
            ctx.torus((p.x, p.y, FZ + 0.012), 0.026, 0.006, mat="metal", minor=6, dir=(0, 0, 1), spin=0, name="chain")
        else:
            ctx.torus((p.x, p.y, FZ + 0.02), 0.026, 0.006, mat="metal", minor=6, dir=sideways, name="chain")
