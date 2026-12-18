"""Zone: base - hand-painted cobblestone foundation, flagstone floor top z 0.45, front steps."""
from hmlib import detail as D

TOP = 0.45


def build(ctx):
    rng = ctx.rng
    # ---- 1. primary forms ------------------------------------------------
    ctx.box((0, -0.18, 0.195), (4.5, 3.9, 0.39), mat="dark", bevel=0.0, name="core")

    # flagstone floor: irregular rows of chunky slabs
    ys = [-2.15, -1.55, -0.95, -0.3, 0.3, 0.95, 1.55, 1.85]
    for r in range(len(ys) - 1):
        y0, y1 = ys[r] + rng.uniform(-0.05, 0.05) * (r > 0), ys[r + 1]
        x = -2.25
        while x < 2.2:
            w = rng.uniform(0.7, 1.15)
            if x + w > 2.0:
                w = 2.25 - x
            g = 0.035
            h = 0.055 + rng.uniform(0, 0.004)
            ctx.box((x + w / 2, (y0 + y1) / 2, 0.395 + h / 2),
                    (w - g, y1 - y0 - g, h), mat="stone", bevel=0.018, name="flag",
                    rot=(0, 0, rng.uniform(-1.5, 1.5)))
            x += w

    # rim: two courses of big rounded cobbles, running bond
    def course(z0, hh, off):
        runs = [
            ("x", -2.31, -2.52 + off, 2.52, 0.38),   # front
            ("x", 1.93, -2.52 + off, 2.52, 0.3),    # back
            ("y", -2.41, -2.15 + off, 1.8, 0.34),       # sides
            ("y", 2.41, -2.15 + off, 1.8, 0.34),
        ]
        for ax, c, a, b, th in runs:
            t = a
            while t < b - 0.2:
                w = rng.uniform(0.45, 0.72)
                if t + w > b:
                    w = b - t
                m = t + w / 2
                if ax == "x":
                    if abs(m) < 0.85 and z0 < 0.3 and c < 0:
                        t += w
                        continue
                    if abs(m) < 0.85 and c < 0:
                        t += w
                        continue
                    pos, size = (m, c + rng.uniform(-0.03, 0.03), z0 + hh / 2), (w - 0.012, th, hh)
                else:
                    pos, size = (c + rng.uniform(-0.02, 0.02), m, z0 + hh / 2), (th, w - 0.012, hh)
                ctx.box(pos, size, mat="stone", bevel=0.045, name="cobble",
                        rot=(rng.uniform(-2, 2), rng.uniform(-2, 2), rng.uniform(-3, 3)))
                t += w
    course(0.0, 0.25, 0.0)
    course(0.23, 0.25, -0.3)
    # corner towers of the rim: chunky corner stones
    for sx in (1, -1):
        for y in (-2.3, 1.93):
            ctx.box((sx * 2.4, y, 0.25), (0.46, 0.46, 0.5), mat="stone", bevel=0.07, name="corner",
                    rot=(0, 0, rng.uniform(-8, 8)))

    # ---- front steps (-Y centre) -----------------------------------------
    s1 = ctx.box((0, -2.36, 0.08), (1.7, 0.3, 0.16), mat="stone", bevel=0.05, name="step1")
    s2 = ctx.box((0, -2.18, 0.2), (1.5, 0.32, 0.4), mat="stone", bevel=0.05, name="step2")
    ctx.box((0, -2.1, 0.43), (1.5, 0.2, 0.05), mat="stone", bevel=0.02, name="step_nose")
    for sx in (1, -1):
        ctx.box((sx * 0.98, -2.3, 0.2), (0.3, 0.55, 0.4), mat="stone", bevel=0.06, name="step_cheek",
                rot=(0, 0, sx * 3))
    # kit: dressed riser plates with painted trim
    for s in (s1, s2):
        f = ctx.face(s, "-Y")
        ctx.kit.dress(f.sub(-0.45, -0.3, 0.45, 0.3).offset(0.01), mat="stone", fasteners=False)
    ctx.kit.fastener((0.7, -2.36, 0.1), (0, -1, 0))
    ctx.kit.fastener((-0.7, -2.36, 0.1), (0, -1, 0))

    # iron tie rings on the rim stones (kit joint) + lantern post
    for sx in (1, -1):
        ctx.kit.joint((sx * 2.0, -2.5, 0.3), axis=(0, 1, 0), r=0.05)
        ctx.kit.joint((sx * 2.62, -0.5, 0.3), axis=(1, 0, 0), r=0.05)
    ctx.kit.light((-1.15, -2.45, 0.43), normal=(0, -1, 0), r=0.07)
    ctx.kit.light((1.15, -2.45, 0.43), normal=(0, -1, 0), r=0.07)

    # ---- loose stones and grass tufts ---------------------------------------
    spots = [(-2.0, -2.45), (2.1, -2.42), (2.55, 0.9), (-2.55, 1.2), (-2.5, -1.2), (2.5, -1.7),
             (-1.9, 2.05), (1.4, 2.06), (0.3, 2.07), (-0.9, -2.5)]
    for i, (x, y) in enumerate(spots):
        r = rng.uniform(0.08, 0.12)
        x = max(-2.57 + r, min(2.57 - r, x))
        y = max(-2.47 + r, min(2.07 - r, y))
        ctx.sphere((x, y, r * 0.95), r, mat="stone", verts=8, name="pebble")
        if i % 2 == 0:
            ctx.sphere((x + (0.2 if x < 2.2 else -0.2), y + 0.04 * (1 if y < 1.9 else -1), 0.07), 0.07, mat="stone", verts=8, name="pebble")
    tufts = [(-2.45, -2.3), (2.5, -2.25), (-2.55, 0.2), (2.57, 1.4), (-2.2, 2.05), (2.0, 2.06),
             (-0.5, 2.06), (-1.5, -2.5), (1.6, -2.5), (2.57, -1.0), (-2.57, -0.4), (0.9, 2.06)]
    for x, y in tufts:
        for k in range(3):
            a = k * 2.1 + rng.uniform(0, 1)
            dx, dy = 0.06 * rng.uniform(0.5, 1) * (1 if k else 0), 0.05 * (k - 1)
            h = rng.uniform(0.28, 0.4)
            ctx.cyl((x + dx, y + dy, 0.07 + h / 2), 0.06, h, r2=0.006, mat="secondary", verts=5,
                    dir=(0.25 * (k - 1), 0.1 * (1 - k), 1), name="grass")
    # extra loose cobbles hugging the foundation
    for x, y, r in [(-2.2, -2.45, 0.1), (0.2, -2.43, 0.08), (2.57 - 0.1, 0.0, 0.1), (-2.47, 0.8, 0.09), (2.47, 1.9, 0.1), (-1.4, 2.0, 0.08)]:
        ctx.sphere((x, y, r * 0.9), r, mat="stone", verts=8, name="rubble")
        ctx.sphere((x + 0.12, y + 0.02, 0.05), 0.055, mat="stone", verts=8, name="rubble")
    # painted flowers on the tufts
    for i, (x, y) in enumerate(tufts):
        ctx.sphere((x + 0.03, y, 0.43), 0.045, mat=("cloth", "gold", "accent")[i % 3], verts=6, name="flower")
