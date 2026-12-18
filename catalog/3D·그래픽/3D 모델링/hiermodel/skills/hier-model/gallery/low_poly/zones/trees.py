"""Zone: trees - back-half vegetation of the floating island (low_poly)."""
from hmlib import detail as D
import math

TARGET = 292


def gz(ctx, x, y):
    hit = ctx.surface_top(x, y)
    return hit[0][2] if hit else 0.15


def free(x, y):
    """keep clear of camp area, path and pond"""
    if abs(x) < 1.0 and -1.0 < y < 0.5:
        return False
    if abs(x) < 0.3 and y < 0.5:
        return False
    if (x + 0.95) ** 2 + (y - 0.15) ** 2 < 0.62 ** 2:
        return False
    return x * x + y * y < 1.3 ** 2


def pine(ctx, x, y, h, mats, layers=4, spin=0):
    z0 = gz(ctx, x, y)
    th = h * 0.22
    ctx.cyl((x, y, z0 + th / 2 - 0.02), 0.035 + 0.01 * h, th, mat="wood", verts=6, r2=0.03, name="pine_trunk")
    top = h - th
    for i in range(layers):
        f = i / layers
        r = (0.30 + 0.06 * h) * (1 - 0.72 * f)
        d = top / layers * 1.45
        zc = z0 + th + (top / layers) * i * 0.88 + d / 2 - 0.04
        ctx.cyl((x, y, zc), r, d, mat=mats[i % 2], verts=7, r2=0.0, spin=spin + 17 * i, name="pine_cone")


def oak(ctx, x, y, h, mats, spin=0):
    z0 = gz(ctx, x, y)
    th = h * 0.42
    ctx.cyl((x, y, z0 + th / 2 - 0.02), 0.05, th, mat="wood", verts=6, r2=0.035, name="oak_trunk")
    r = 0.25 + 0.04 * h
    ctx.sphere((x, y, z0 + th + r * 0.55), r, mat=mats[0], verts=6, spin=spin, name="crown")
    ctx.sphere((x + r * 0.55, y + 0.05, z0 + th + r * 0.15), r * 0.7, mat=mats[1], verts=6, spin=spin + 30, name="crown_b")
    ctx.sphere((x - r * 0.5, y - 0.05, z0 + th + r * 0.25), r * 0.65, mat=mats[1], verts=6, spin=spin + 50, name="crown_c")
    ctx.sphere((x + 0.02, y + 0.1, z0 + th + r * 1.2), r * 0.55, mat=mats[0], verts=5, spin=spin + 10, name="crown_top")


def bush(ctx, x, y, s, mats):
    z0 = gz(ctx, x, y)
    ctx.sphere((x, y, z0 + s * 0.45), s, mat=mats[0], verts=6, name="bush")
    ctx.sphere((x + s * 0.8, y + s * 0.2, z0 + s * 0.3), s * 0.7, mat=mats[1], verts=5, name="bush")
    ctx.sphere((x - s * 0.5, y - s * 0.5, z0 + s * 0.28), s * 0.6, mat=mats[1], verts=5, name="bush")


def flowers(ctx, x, y, n, cols, rng):
    for i in range(n):
        fx, fy = x + rng.uniform(-0.09, 0.09), y + rng.uniform(-0.09, 0.09)
        z0 = gz(ctx, fx, fy)
        h = rng.uniform(0.07, 0.12)
        ctx.cyl((fx, fy, z0 + h / 2), 0.008, h, mat="leaf", verts=4, name="stem")
        ctx.sphere((fx, fy, z0 + h + 0.015), 0.03, mat=cols[i % len(cols)], verts=5, name="bloom")


def mushrooms(ctx, x, y, n, rng):
    for i in range(n):
        mx, my = x + rng.uniform(-0.07, 0.07), y + rng.uniform(-0.07, 0.07)
        z0 = gz(ctx, mx, my)
        h = 0.04 + 0.025 * (i % 2)
        ctx.cyl((mx, my, z0 + h / 2), 0.015, h, mat="canvas", verts=5, name="shroom_stem")
        ctx.sphere((mx, my, z0 + h), 0.045 - 0.008 * (i % 2), mat="red" if i % 2 == 0 else "accent",
                   verts=6, hemi=True, name="shroom_cap")


def tuft(ctx, x, y, s, mats, rng):
    z0 = gz(ctx, x, y)
    for j in range(3):
        a = j * 120 + rng.uniform(0, 40)
        ctx.cyl((x + 0.02 * math.cos(math.radians(a)), y + 0.02 * math.sin(math.radians(a)), z0 + s * 0.45),
                0.02, s * (1.0 - 0.15 * j), mat=mats[j % 2], verts=4, r2=0.0,
                rot=(12 * math.sin(math.radians(a)), -12 * math.cos(math.radians(a)), 0), name="blade")


def build(ctx):
    rng = ctx.rng
    # ---- 1. primary: pines and oaks ----------------------------------------
    pine(ctx, -0.9, 0.95, 1.55, ("leaf", "grass2"), 4, 0)
    pine(ctx, 0.95, 0.85, 1.6, ("grass2", "leaf"), 4, 10)
    pine(ctx, 0.35, 1.2, 1.3, ("leaf", "grass2"), 4, 25)
    pine(ctx, 1.25, 0.1, 1.05, ("grass2", "leaf"), 3, 5)
    oak(ctx, -0.25, 1.0, 1.05, ("grass", "grass2"), 0)
    oak(ctx, -1.2, -0.22, 0.8, ("grass2", "grass"), 20)
    oak(ctx, 1.2, -0.22, 0.85, ("grass", "leaf"), 40)

    # ---- 2. secondary: bushes, fallen log, saplings --------------------------
    for (x, y, s) in [(-0.55, 0.75, 0.13), (0.65, 0.65, 0.12), (1.1, 0.5, 0.14), (-1.2, 0.65, 0.12),
                      (0.0, 0.62, 0.11), (-0.55, 1.15, 0.12), (1.05, 0.95, 0.1)]:
        bush(ctx, x, y, s, ("grass", "leaf"))
    # fallen log with stubs, cut rings and moss
    lx, ly = 0.55, 0.68
    ang = 25
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    z0 = gz(ctx, lx, ly) + 0.06
    with ctx.group() as lg:
        ctx.cyl((lx, ly, z0), 0.065, 0.55, mat="wood", verts=6, r2=0.055, rot=(0, 90, ang), name="log")
        ctx.cyl((lx + 0.28 * ca, ly + 0.28 * sa, z0), 0.058, 0.02, mat="dirt", verts=6, rot=(0, 90, ang), name="log_end")
        ctx.cyl((lx - 0.28 * ca, ly - 0.28 * sa, z0), 0.068, 0.02, mat="dirt", verts=6, rot=(0, 90, ang), name="log_end")
        ctx.cyl((lx - 0.05 * ca, ly - 0.05 * sa, z0 + 0.065), 0.025, 0.1, mat="wood", verts=5, r2=0.012,
                rot=(30, 0, 0), name="stub")
        ctx.cyl((lx + 0.12 * ca, ly + 0.12 * sa, z0 + 0.06), 0.02, 0.09, mat="wood", verts=5, r2=0.01,
                rot=(-25, 10, 0), name="stub")
        ctx.sphere((lx + 0.08 * ca, ly + 0.08 * sa, z0 + 0.06), 0.045, mat="grass2", verts=5, hemi=True, name="moss")
        ctx.sphere((lx - 0.15 * ca, ly - 0.15 * sa, z0 + 0.06), 0.035, mat="grass", verts=5, hemi=True, name="moss")
    ctx.place_on(lg, at=(lx, ly), sink=0.02)
    # saplings
    for (x, y) in [(-1.3, 0.2 + 0.55), (0.8, 0.55), (-0.7, 0.55), (1.3, -0.15)]:
        if free(x, y):
            z0 = gz(ctx, x, y)
            ctx.cyl((x, y, z0 + 0.04), 0.012, 0.08, mat="wood", verts=5, name="sap_trunk")
            ctx.cyl((x, y, z0 + 0.15), 0.07, 0.14, mat="leaf", verts=6, r2=0.0, name="sap_cone")
    # rocks among the trees
    for (x, y, s) in [(-0.35, 0.7, 0.06), (0.8, 1.15, 0.07), (1.2, 0.35, 0.06)]:
        z0 = gz(ctx, x, y)
        ctx.sphere((x, y, z0 + s * 0.2), s, mat="rock", verts=5, name="stone")

    # ---- 3. tertiary: flowers, mushrooms, tufts ------------------------------
    for (x, y, cols) in [(-0.45, 0.62, ("red", "accent")), (0.3, 0.6, ("accent", "canvas")),
                         (1.15, 0.65, ("red", "canvas")), (-1.25, -0.1, ("accent", "red")),
                         (-0.75, 0.92, ("canvas", "red")), (1.3, -0.2, ("accent", "canvas")),
                         (0.85, 0.42, ("red", "accent")), (-1.2, -0.45, ("canvas", "accent"))]:
        if free(x, y):
            flowers(ctx, x, y, 3, cols, rng)
    for (x, y, n) in [(0.7, 0.85, 3), (-0.6, 0.95, 3), (-0.3, 0.55, 2), (1.1, 1.0, 3), (-1.05, 0.9, 2), (0.15, 0.95, 3)]:
        mushrooms(ctx, x, y, n, rng)
    tries = 0
    while ctx.count < TARGET and tries < 600:
        tries += 1
        x, y = rng.uniform(-1.4, 1.4), rng.uniform(-0.6, 1.35)
        if not free(x, y):
            continue
        tuft(ctx, x, y, rng.uniform(0.08, 0.14), ("grass2", "leaf"), rng)
