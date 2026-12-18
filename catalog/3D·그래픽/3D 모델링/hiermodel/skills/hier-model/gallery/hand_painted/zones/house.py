"""Zone: house - timber-frame forge walls, arched stone door, forge chimney stack (+X)."""
import math
from hmlib import detail as D

PLASTER = "secondary"
TOP = 3.1            # level top of the wall plate ring
FL = 0.45            # floor
PL = 1.05            # plinth top
BX, FY, BY = 1.82, -0.72, 1.62    # wall centre planes: side x, front y, back y
HT = 0.12            # half plaster thickness


def stone_row(ctx, rng, axis, fixed, a, b, z0, h, depth, name="cobble"):
    t = a
    while t < b - 0.15:
        w = rng.uniform(0.42, 0.72)
        if t + w > b:
            w = b - t
        m = t + w / 2
        zz = z0 + h / 2
        j = rng.uniform(-0.01, 0.01)
        if axis == "x":
            pos, size = (m, fixed + j, zz), (w - 0.03, depth, h - 0.03)
            rot = (rng.uniform(-1.5, 1.5), 0, rng.uniform(-2, 2))
        else:
            pos, size = (fixed + j, m, zz), (depth, w - 0.03, h - 0.03)
            rot = (0, rng.uniform(-1.5, 1.5), rng.uniform(-2, 2))
        ctx.box(pos, size, mat="stone", bevel=0.04, name=name, rot=rot)
        t += w


def brace_x(ctx, y, x0, z0, x1, z1, depth=0.34, mat="darkwood"):
    L = math.hypot(x1 - x0, z1 - z0)
    ang = math.degrees(math.atan2(z1 - z0, x1 - x0))
    ctx.box(((x0 + x1) / 2, y, (z0 + z1) / 2), (L, depth, 0.15), mat=mat, bevel=0.03,
            rot=(0, -ang, 0), name="brace")


def brace_y(ctx, x, y0, z0, y1, z1, depth=0.34, mat="darkwood"):
    L = math.hypot(y1 - y0, z1 - z0)
    ang = math.degrees(math.atan2(z1 - z0, y1 - y0))
    ctx.box((x, (y0 + y1) / 2, (z0 + z1) / 2), (depth, L, 0.15), mat=mat, bevel=0.03,
            rot=(ang, 0, 0), name="brace")


def build(ctx):
    rng = ctx.rng
    # ================= 1. primary forms =================================
    # stone plinth cores
    ctx.box((0, 1.5, 0.75), (4.1, 0.4, 0.6), mat="stone", bevel=0.05, name="plinth_back")
    for s in (1, -1):
        ctx.box((s * 1.8, 0.45, 0.75), (0.4, 2.55, 0.6), mat="stone", bevel=0.05, name="plinth_side")
        ctx.box((s * 1.4, -0.72, 0.75), (1.28, 0.33, 0.6), mat="stone", bevel=0.05, name="plinth_front")

    # plaster wall cores
    wz0, wz1 = PL, 2.95
    wh = wz1 - wz0
    wc = (wz0 + wz1) / 2
    back = ctx.box((0, BY, wc), (4.0, 2 * HT, wh), mat=PLASTER, bevel=0.04, name="plaster_back")
    left = ctx.box((-BX, 0.45, wc), (2 * HT, 2.4, wh), mat=PLASTER, bevel=0.04, name="plaster_left")
    right = ctx.box((BX, 0.45, wc), (2 * HT, 2.4, wh), mat=PLASTER, bevel=0.04, name="plaster_right")
    frontL = ctx.box((1.3, FY, wc), (1.0, 2 * HT, wh), mat=PLASTER, bevel=0.04, name="plaster_frontL")
    frontR = ctx.box((-1.3, FY, wc), (1.0, 2 * HT, wh), mat=PLASTER, bevel=0.04, name="plaster_frontR")
    ctx.box((0, FY, 2.6), (1.6, 2 * HT, 0.7), mat=PLASTER, bevel=0.04, name="plaster_lintel")

    # hidden interior mass: closes the building under the roof
    ctx.box((0, 0.45, 1.7), (3.3, 1.95, 2.5), mat="dark", bevel=0.0, name="interior")

    # forge chimney stack on +X wall: firebox, corbel, shaft, cap
    ctx.box((1.99, 0.6, 1.2), (0.58, 1.1, 1.5), mat="stone", bevel=0.06, name="firebox", rot=(0, 0, 0.6))
    ctx.box((1.98, 0.6, 2.05), (0.52, 0.9, 0.3), mat="stone", bevel=0.05, name="corbel")
    ctx.box((1.97, 0.6, 2.75), (0.46, 0.7, 1.15), mat="stone", bevel=0.05, name="shaft", rot=(0, 0, -0.6))
    ctx.box((1.98, 0.6, 3.24), (0.56, 0.84, 0.12), mat="stone", bevel=0.04, name="chimney_cap")

    # ================= 2. timber frame ===================================
    # sills + wall plates (level ring at z 2.9..3.1)
    ctx.box((0, BY, 1.15), (4.1, 0.34, 0.2), mat="darkwood", bevel=0.03, name="sill_back")
    ctx.box((0, BY, 3.0), (4.1, 0.36, 0.2), mat="darkwood", bevel=0.03, name="plate_back")
    ctx.box((0, FY, 3.0), (4.1, 0.36, 0.2), mat="darkwood", bevel=0.03, name="plate_front")
    for s in (1, -1):
        ctx.box((s * BX, 0.45, 3.0), (0.36, 2.75, 0.2), mat="darkwood", bevel=0.03, name="plate_side")
        ctx.box((s * BX, 0.45, 1.15), (0.34, 2.75, 0.2), mat="darkwood", bevel=0.03, name="sill_side")
        ctx.box((s * 1.33, FY, 1.15), (1.3, 0.34, 0.2), mat="darkwood", bevel=0.03, name="sill_front")
    # corner posts (slightly wonky)
    for sx in (1, -1):
        for y in (BY, FY):
            ctx.box((sx * BX, y, 2.0), (0.36, 0.36, 2.0), mat="wood", bevel=0.04, name="corner_post",
                    rot=(rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0))
    # back wall: posts + diagonal braces
    bx = [-1.0, 0.0, 1.0]
    for x in bx:
        ctx.box((x, BY, 2.0), (0.28, 0.34, 1.75), mat="wood", bevel=0.04, name="back_post")
    edges = [-1.82] + bx + [1.82]
    for i in range(4):
        xa, xb = edges[i] + (0.14 if i else 0.18), edges[i + 1] - (0.14 if i < 3 else 0.18)
        if i % 2 == 0:
            brace_x(ctx, BY, xa, 1.2, xb, 2.9)
        else:
            brace_x(ctx, BY, xa, 2.9, xb, 1.2)
    # left wall
    ctx.box((-BX, 0.45, 2.0), (0.34, 0.28, 1.75), mat="wood", bevel=0.04, name="side_post")
    brace_y(ctx, -BX, -0.55, 1.2, 0.3, 2.9)
    brace_y(ctx, -BX, 0.6, 2.9, 1.45, 1.2)
    # right wall (stack covers the middle)
    brace_y(ctx, BX, -0.55, 1.2, -0.05, 2.0)

    # front: door-side posts, window posts
    for s in (1, -1):
        ctx.box((s * 0.9, FY - 0.0, 1.9), (0.22, 0.34, 1.75), mat="wood", bevel=0.04, name="door_post")
        ctx.box((s * 1.28, FY, 1.45), (0.5, 0.34, 0.16), mat="darkwood", bevel=0.03, name="win_rail")
    ctx.box((0, FY, 2.9), (1.8, 0.34, 0.16), mat="darkwood", bevel=0.03, name="lintel_rail")

    # ---- plaster panels via the kit (painted bays) ----
    def bay(cx, y, z, w, h, dirn):
        f = ctx.frame((cx, y, z), dir=dirn, w=w, h=h)
        ctx.kit.dress(f, mat=PLASTER, fasteners=False)
    for i in range(4):
        xa, xb = edges[i] + 0.16, edges[i + 1] - 0.16
        bay((xa + xb) / 2, BY + HT, 2.07, xb - xa, 1.5, (0, 1, 0))
    bay(-BX - HT, 0.45, 2.07, 2.0, 1.5, (-1, 0, 0))
    for s in (1, -1):
        bay(s * 1.33, FY - HT, 1.4, 0.55, 0.6, (0, -1, 0))
        bay(s * 1.33, FY - HT, 2.55, 0.55, 0.45, (0, -1, 0))
    bay(0, FY - HT, 2.8, 1.4, 0.25, (0, -1, 0))

    # ================= door ==============================================
    R = 0.6
    Z0 = 1.8
    prof = [(-R, FL + 0.05 - Z0), (R, FL + 0.05 - Z0)]
    for k in range(0, 13):
        a = k * math.pi / 12
        prof.append((R * math.cos(a), R * math.sin(a)))
    ctx.prism((0, -0.77, Z0), prof, 0.1, mat="wood", rot=(90, 0, 0), name="door")
    # vertical boards
    for i in range(-5, 6):
        x = i * 0.1
        if abs(x) < 0.04:
            continue
        top = Z0 + math.sqrt(max(R * R - x * x, 0.0)) - 0.04
        zc = (FL + 0.08 + top) / 2
        ctx.box((x, -0.835, zc), (0.085, 0.03, top - FL - 0.08), mat="darkwood" if i % 2 else "wood",
                bevel=0.012, name="board")
    ctx.box((0, -0.85, 1.3), (0.07, 0.05, 1.7), mat="darkwood", bevel=0.015, name="door_seam")
    # iron straps with kit rivets, hinges, rings
    for z in (0.8, 1.3, 1.75):
        for s in (1, -1):
            ctx.box((s * 0.33, -0.86, z), (0.64, 0.035, 0.1), mat="metal", bevel=0.012, name="strap")
            ctx.kit.joint((s * 0.62, -0.88, z), axis=(0, -1, 0), r=0.06)
            for u in (0.18, 0.45):
                ctx.kit.fastener((s * u, -0.88, z), (0, -1, 0))
    for s in (1, -1):
        ctx.torus((s * 0.17, -0.89, 1.15), 0.08, 0.016, mat="metal", rot=(90, 0, 0), name="ring")
        ctx.cyl((s * 0.17, -0.87, 1.23), 0.04, 0.03, mat="metal", rot=(90, 0, 0), name="ring_plate")
    ctx.box((0, -0.77, FL + 0.03), (1.6, 0.46, 0.06), mat="stone", bevel=0.02, name="threshold")
    # stone arch: jambs, voussoirs, keystone
    for s in (1, -1):
        ctx.box((s * 0.75, -0.74, 1.12), (0.3, 0.36, 1.34), mat="stone", bevel=0.05, name="jamb",
                rot=(0, 0, s * 0.8))
    N = 9
    for k in range(N):
        a = math.pi * (k + 0.5) / N
        r = 0.76
        key = (k == N // 2)
        ctx.box((r * math.cos(a), -0.74, Z0 + r * math.sin(a)),
                (0.3 if not key else 0.36, 0.36 if not key else 0.4, 0.3), mat="stone" if not key else "gold",
                bevel=0.05, rot=(0, -math.degrees(a), 0), name="voussoir" if not key else "keystone")

    # ================= windows ===========================================
    for s in (1, -1):
        cx, cz = s * 1.28, 1.95
        for dz in (-0.27, 0.27):
            ctx.box((cx, -0.85, cz + dz), (0.46, 0.1, 0.1), mat="darkwood", bevel=0.02, name="win_frame")
        for dx in (-0.2, 0.2):
            ctx.box((cx + dx, -0.85, cz), (0.1, 0.1, 0.5), mat="darkwood", bevel=0.02, name="win_frame")
        ctx.box((cx, -0.83, cz), (0.3, 0.04, 0.44), mat="glass", bevel=0, name="pane")
        ctx.box((cx, -0.86, cz), (0.3, 0.04, 0.05), mat="darkwood", bevel=0.01, name="mullion")
        ctx.box((cx, -0.9, cz - 0.33), (0.6, 0.17, 0.08), mat="stone", bevel=0.025, name="sill")
        for q in (1, -1):
            sxp = cx + q * 0.3
            ctx.box((sxp, -0.87, cz), (0.17, 0.05, 0.56), mat="cloth", bevel=0.02, name="shutter",
                    rot=(0, 0, q * 2.5))
            for dz in (-0.17, 0.17):
                ctx.box((sxp, -0.9, cz + dz), (0.17, 0.02, 0.05), mat="gold", bevel=0.01, name="shutter_strap")
            ctx.box((sxp, -0.9, cz), (0.07, 0.025, 0.12), mat="darkwood", bevel=0.01, name="shutter_cut")

    # ================= wall lantern & smithy sign ========================
    lx, lz = 1.0, 2.62
    ctx.box((lx, -0.9, lz + 0.18), (0.06, 0.2, 0.06), mat="metal", bevel=0.015, name="bracket_arm")
    ctx.box((lx, -0.88, lz - 0.02), (0.06, 0.05, 0.42), mat="metal", bevel=0.015, name="bracket_post")
    ctx.box((lx, -0.97, lz + 0.1), (0.2, 0.2, 0.05), mat="metal", bevel=0.015, name="lantern_top")
    ctx.cyl((lx, -0.97, lz), 0.07, 0.17, mat="glow", verts=6, name="lantern_flame")
    ctx.box((lx, -0.97, lz - 0.1), (0.2, 0.2, 0.04), mat="metal", bevel=0.015, name="lantern_base")
    for dx in (-0.085, 0.085):
        for dy in (-0.085, 0.085):
            ctx.box((lx + dx, -0.97 + dy, lz), (0.025, 0.025, 0.2), mat="metal", bevel=0.008, name="lantern_bar")
    sign = ctx.box((-1.0, -0.9, 2.62), (0.62, 0.06, 0.42), mat="wood", bevel=0.03, name="sign",
                   rot=(0, 0, 2))
    ctx.kit.emblem(ctx.face(sign, "-Y").offset(0.0))
    for dx in (-0.25, 0.25):
        ctx.kit.fastener((-1.0 + dx, -0.935, 2.62 + 0.15), (0, -1, 0))

    # ================= stonework: plinth cobbles =========================
    for z0, off in ((FL, 0.0), (FL + 0.3, 0.3)):
        stone_row(ctx, rng, "x", 1.72, -2.1 + off * 0.5, 2.1, z0, 0.3, 0.16)
        for s in (1, -1):
            if s == -1:
                stone_row(ctx, rng, "y", -2.0, -0.77 + off * 0.3, 1.66, z0, 0.3, 0.16)
            else:
                stone_row(ctx, rng, "y", 2.0, -0.77 + off * 0.3, 0.0, z0, 0.3, 0.16)
                stone_row(ctx, rng, "y", 2.0, 1.2, 1.66, z0, 0.3, 0.16)
        for s in (1, -1):
            a = 0.74 if s == 1 else 0.74
            stone_row(ctx, rng, "x", -0.85, s * 0.75 if s == 1 else -2.08, 2.08 if s == 1 else -0.75,
                      z0, 0.3, 0.16) if False else None
        stone_row(ctx, rng, "x", -0.85, 0.75, 2.1, z0, 0.3, 0.16)
        stone_row(ctx, rng, "x", -0.85, -2.1, -0.75, z0, 0.3, 0.16)
    # corner quoins
    for sx in (1, -1):
        for y in (-0.88, 1.72):
            ctx.box((sx * 2.0, y, 0.78), (0.3, 0.3, 0.66), mat="stone", bevel=0.06, name="quoin",
                    rot=(0, 0, rng.uniform(-4, 4)))

    # ---- chimney stonework ----
    for z0, hh, n in ((0.45, 0.5, 2), (0.95, 0.5, 2), (1.45, 0.5, 2)):
        stone_row(ctx, rng, "y", 2.28, 0.05, 1.15, z0, hh, 0.12, name="stack_stone") if z0 != 0.45 else None
    stone_row(ctx, rng, "y", 2.28, 0.05, 1.15, 0.45, 0.5, 0.12, name="stack_stone")
    for y in (0.04, 1.16):
        stone_row(ctx, rng, "x", y, 1.72, 2.28, 0.8, 0.5, 0.1, name="stack_stone")
        stone_row(ctx, rng, "x", y, 1.72, 2.28, 1.3, 0.5, 0.1, name="stack_stone")
    for zz in (2.4, 2.85):
        stone_row(ctx, rng, "y", 2.2, 0.28, 0.92, zz, 0.45, 0.08, name="shaft_stone")
    # iron bands round the shaft
    for zz in (2.55, 3.05):
        ctx.box((1.97, 0.6, zz), (0.5, 0.74, 0.08), mat="metal", bevel=0.02, name="band")
        for yy in (0.4, 0.8):
            ctx.kit.fastener((2.222, yy, zz), (1, 0, 0))
    # forge-mouth arch on the stack (fire glow)
    ctx.box((2.27, 0.6, 0.85), (0.1, 0.5, 0.45), mat="dark", bevel=0.04, name="fire_mouth")
    ctx.box((2.285, 0.6, 0.82), (0.05, 0.34, 0.25), mat="ember", bevel=0.02, name="fire_glow")

    # beam-end pegs and painted wooden pegs along posts
    for x in bx:
        for z in (1.5, 2.4):
            ctx.kit.fastener((x, BY + 0.17, z), (0, 1, 0))

    # ---- extra painted detail ----
    # flower boxes under the windows
    for s in (1, -1):
        cx = s * 1.28
        ctx.box((cx, -0.96, 1.5), (0.5, 0.16, 0.14), mat="wood", bevel=0.03, name="flowerbox")
        for k, dx in enumerate((-0.15, 0, 0.15)):
            ctx.sphere((cx + dx, -0.96, 1.63), 0.07, mat=("accent", "gold", "primary")[k], verts=6, name="flower")
        ctx.box((cx, -0.96, 1.575), (0.46, 0.12, 0.05), mat="secondary", bevel=0.01, name="leaves")
    # lucky horseshoe over the door
    ctx.torus((0, -0.93, 2.82), 0.09, 0.022, mat="gold", rot=(90, 0, 0), name="horseshoe")
    # roof-tie corbels under the plate ring
    for x in (-1.5, -0.5, 0.5, 1.5):
        ctx.box((x, BY + 0.05, 2.74), (0.2, 0.46, 0.18), mat="darkwood", bevel=0.03, name="corbel_back",
                rot=(0, 0, 0))
    for y in (-0.3, 0.45, 1.2):
        ctx.box((-BX - 0.05, y, 2.74), (0.46, 0.2, 0.18), mat="darkwood", bevel=0.03, name="corbel_side")
    # right wall visible bays
    bay(BX + HT, -0.2, 2.07, 0.6, 1.5, (1, 0, 0))
    bay(BX + HT, 1.3, 2.07, 0.3, 1.5, (1, 0, 0))
    # iron corner straps on the front posts
    for s in (1, -1):
        for z in (1.5, 2.5):
            ctx.box((s * 1.83, FY - 0.19, z), (0.4, 0.04, 0.1), mat="metal", bevel=0.015, name="corner_strap")
            ctx.kit.fastener((s * 1.7, FY - 0.215, z), (0, -1, 0))
