"""Zone: pole - concrete utility pole with crossarms, insulators, transformer, lamp, mirror, signs (cel_anime)."""
import math
from hmlib import detail as D

PX, PY = 2.8, 1.78
Z0, Z1 = 0.15, 6.0
WALK = 0.15


def R(z):
    return 0.18 - 0.05 * (z - Z0) / (Z1 - Z0)


def wire(ctx, sx, y, z, dx, sag, n=4, r=0.009, mat="dark"):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((sx + dx * t, y, z - sag * t ** 1.6))
    out = []
    for a, b in zip(pts, pts[1:]):
        out.append(ctx.between(a, b, r, mat=mat, name="wire"))
    return out


def insulator(ctx, x, y, z, mat="tin"):
    ctx.cyl((x, y, z + 0.02), 0.012, 0.05, mat="metal", name="ins_pin")
    ctx.lathe((x, y, z + 0.03), [(0, 0), (0.03, 0), (0.032, 0.025), (0.05, 0.03), (0.05, 0.05),
                                  (0.034, 0.06), (0.042, 0.085), (0.042, 0.105), (0.02, 0.115), (0, 0.115)],
              mat=mat, smooth=3, name="insulator")


def crossarm(ctx, z, half, nins, mats=("tin", "primary", "tin")):
    r = R(z)
    ctx.box((PX, PY, z), (0.09, half * 2, 0.085), mat="wood", bevel=0.008, name="crossarm")
    ctx.box((PX, PY, z - 0.0), (0.04, half * 2 + 0.03, 0.06), mat="pole", bevel=0.005, name="arm_core")
    for s in (1, -1):
        ctx.between((PX, PY + s * (r + 0.01), z - 0.38), (PX, PY + s * (half - 0.05), z - 0.04), 0.014,
                    mat="wood", name="brace")
        ctx.cyl((PX, PY + s * (half - 0.04), z), 0.016, 0.12, mat="metal", dir=(1, 0, 0), name="arm_bolt")
    ctx.tube((PX, PY, z), r + 0.012, r - 0.002, 0.07, mat="dark", name="arm_band")
    ctx.tube((PX, PY, z - 0.4), r + 0.01, r - 0.002, 0.04, mat="dark", name="brace_band")
    ys = [PY] if nins == 1 else ([PY - half + 0.06, PY + half - 0.06] if nins == 2 else [PY - half + 0.06, PY, PY + half - 0.06])
    for i, y in enumerate(ys):
        insulator(ctx, PX, y, z + 0.043, mats[i % len(mats)])
    return ys


def build(ctx):
    # ------------------------------------------------------------ 1. primary: tapered pole
    n = 7
    zs = [Z0 + (Z1 - Z0) * i / n for i in range(n + 1)]
    for a, b in zip(zs, zs[1:]):
        ctx.cyl((PX, PY, (a + b) / 2), R(a), b - a + 0.002, r2=R(b), mat="pole", verts=20, bevel=0, name="pole_seg")
    ctx.cyl((PX, PY, Z1 + 0.04), R(Z1), 0.08, r2=0.09, mat="concrete", verts=20, name="pole_cap")
    ctx.sphere((PX, PY, Z1 + 0.08), 0.06, mat="concrete", hemi=True, name="pole_dome")
    for z in (0.5, 1.7, 2.9, 4.1, 5.3):          # concrete casting joints
        ctx.tube((PX, PY, z), R(z) + 0.006, R(z) - 0.004, 0.025, mat="concrete", verts=20, name="cast_ring")
    # plinth
    ctx.cyl((PX, PY, WALK + 0.04), 0.25, 0.08, r2=0.2, mat="concrete", verts=20, name="plinth")
    ctx.cyl((PX, PY, WALK + 0.09), 0.2, 0.03, mat="primary", verts=20, name="plinth_cap")
    # anime-style striped guard band (red / white)
    for i in range(5):
        z = 0.38 + i * 0.12
        ctx.tube((PX, PY, z), R(z) + 0.012, R(z) - 0.002, 0.06, mat="red" if i % 2 == 0 else "primary", verts=20,
                 name="guard_band")
    ctx.tube((PX, PY, 0.35), R(0.35) + 0.014, R(0.35) - 0.002, 0.02, mat="dark", verts=20, name="guard_edge")
    ctx.tube((PX, PY, 0.92), R(0.92) + 0.014, R(0.92) - 0.002, 0.02, mat="dark", verts=20, name="guard_edge")

    # ------------------------------------------------------------ crossarms, insulators, wires
    top = 5.78
    ys1 = crossarm(ctx, top, 0.31, 3)
    for y in ys1:
        wire(ctx, PX, y, top + 0.043 + 0.03 + 0.1, 0.30, 0.10)
        wire(ctx, PX, y, top + 0.043 + 0.03 + 0.1, -0.39, 0.14)
    arm2 = 5.3
    ys2 = crossarm(ctx, arm2, 0.26, 2, mats=("primary", "primary"))
    for y in ys2:
        wire(ctx, PX, y, arm2 + 0.043 + 0.03 + 0.1, 0.30, 0.12)
        wire(ctx, PX, y, arm2 + 0.043 + 0.03 + 0.1, -0.39, 0.16)

    # secondary spool rack on the back (+Y), three low-voltage lines
    zr = 3.95
    ry = PY + R(zr) + 0.05
    ctx.box((PX, PY + R(zr) + 0.02, zr), (0.05, 0.025, 0.62), mat="metal", bevel=0.005, name="rack")
    for s in (1, -1):
        ctx.tube((PX, PY, zr + s * 0.3), R(zr) + 0.01, R(zr) - 0.002, 0.04, mat="dark", verts=20, name="rack_band")
    for i in range(3):
        zz = zr - 0.2 + i * 0.2
        ctx.cyl((PX, ry + 0.03, zz), 0.02, 0.07, mat="metal", dir=(0, 1, 0), name="spool_pin")
        ctx.cyl((PX, ry + 0.07, zz), 0.036, 0.07, mat="primary" if i == 1 else "tin", dir=(0, 1, 0), verts=12, name="spool")
        ctx.cyl((PX, ry + 0.105, zz), 0.042, 0.012, mat="secondary", dir=(0, 1, 0), verts=12, name="spool_cap")
        wire(ctx, PX, ry + 0.07, zz, 0.30, 0.08 + i * 0.02, n=3, r=0.008)
        wire(ctx, PX, ry + 0.07, zz, -0.39, 0.10 + i * 0.02, n=3, r=0.008)

    # ------------------------------------------------------------ step bolts (alternating, back side)
    k = 0
    z = 2.55
    while z < 5.0:
        if not (3.55 < z < 4.4):
            ang = math.radians(55 if k % 2 == 0 else 125)
            d = (math.cos(ang), math.sin(ang), 0)
            p0 = (PX + d[0] * (R(z) - 0.01), PY + d[1] * (R(z) - 0.01), z)
            p1 = (PX + d[0] * (R(z) + 0.13), PY + d[1] * (R(z) + 0.13), z)
            ctx.between(p0, p1, 0.013, mat="metal", name="step_bolt")
            ctx.sphere(p1, 0.022, mat="red", name="step_cap")
            k += 1
        z += 0.3

    # ------------------------------------------------------------ transformer drum (-X side)
    tz = 4.5
    tx = PX - R(tz) - 0.115 - 0.025
    for dz in (-0.2, 0.2):
        ctx.box(((tx + PX - R(tz)) / 2 + 0.01, PY, tz + dz), (0.07, 0.07, 0.04), mat="metal", name="tf_arm")
        ctx.tube((PX, PY, tz + dz), R(tz) + 0.012, R(tz) - 0.002, 0.035, mat="dark", verts=20, name="tf_band")
    ctx.cyl((tx, PY, tz), 0.115, 0.56, mat="secondary", verts=20, name="tf_body")
    ctx.cyl((tx, PY, tz + 0.3), 0.125, 0.04, r2=0.1, mat="primary", verts=20, name="tf_lid")
    ctx.cyl((tx, PY, tz + 0.335), 0.1, 0.03, r2=0.07, mat="secondary", verts=20, name="tf_top")
    ctx.cyl((tx, PY, tz - 0.3), 0.125, 0.04, mat="primary", verts=20, name="tf_base")
    for z_ in (tz - 0.15, tz, tz + 0.15):
        ctx.tube((tx, PY, z_), 0.12, 0.112, 0.022, mat="primary", verts=20, name="tf_band_white")
    for s in (1, -1):
        ctx.lathe((tx, PY + s * 0.045, tz + 0.35), [(0, 0), (0.02, 0), (0.02, 0.03), (0.032, 0.04), (0.032, 0.06),
                                                    (0.02, 0.07), (0.02, 0.1), (0, 0.11)],
                  mat="tin", smooth=2, name="bushing")
        ctx.sphere((tx, PY + s * 0.045, tz + 0.465), 0.016, mat="metal", name="bush_cap")
    with ctx.group() as fin:
        ctx.box((tx - 0.12, PY, tz), (0.02, 0.02, 0.4), mat="primary", bevel=0.004, name="tf_fin")
    ctx.radial(fin, 5, axis=(0, 0, 1), center=(tx, PY, tz), angle=220)
    # label plate front (-Y) with bolt symbol
    ctx.box((tx, PY - 0.115, tz - 0.02), (0.16, 0.014, 0.2), mat="primary", bevel=0.004, name="tf_label")
    ctx.box((tx, PY - 0.124, tz + 0.06), (0.16, 0.006, 0.04), mat="red", bevel=0.002, name="tf_label_bar")
    bolt = [(-0.015, 0.05), (0.025, 0.05), (0.002, 0.005), (0.03, 0.005), (-0.025, -0.06), (-0.005, -0.012), (-0.03, -0.012)]
    ctx.prism((tx, PY - 0.126, tz - 0.035), [(a, b) for a, b in bolt], 0.004, mat="accent", rot=(90, 0, 0), name="hv_mark")
    # drop wires bushing -> arm2 insulator
    for s in (1, -1):
        ctx.between((tx, PY + s * 0.045, tz + 0.47), (PX, PY + s * 0.2, arm2 + 0.15), 0.008, mat="dark", name="drop_wire")

    # ------------------------------------------------------------ conduit (+X side)
    pa = (PX + R(0.3) + 0.03, PY, 0.3)
    pb = (PX + R(3.6) + 0.03, PY, 3.6)
    ctx.between(pa, pb, 0.022, mat="metal", name="conduit")
    for z_ in (0.55, 1.2, 1.9, 2.6, 3.3):
        x_ = pa[0] + (pb[0] - pa[0]) * (z_ - 0.3) / 3.3
        ctx.box(((x_ + PX + R(z_)) / 2, PY, z_), (R(z_) + 0.03 - (R(z_) - 0.0) * 0.0 + 0.0, 0.07, 0.035), mat="dark",
                bevel=0.004, name="strap") if False else ctx.box((x_ - 0.012, PY, z_), (0.05, 0.075, 0.035),
                                                                  mat="dark", bevel=0.004, name="strap")
    ctx.sphere(pb, 0.034, mat="metal", name="conduit_head")
    ctx.box((PX + R(1.05) + 0.045, PY, 1.05), (0.05, 0.16, 0.22), mat="tin", bevel=0.01, name="meter_box")
    ctx.box((PX + R(1.05) + 0.075, PY, 1.05), (0.012, 0.11, 0.14), mat="screen", bevel=0.003, name="meter_window")

    # ------------------------------------------------------------ street lamp arm (-Y)
    lz = 4.95
    yf = PY - R(lz)
    path = [(yf + 0.01, lz - 0.1), (yf - 0.02, lz + 0.04), (yf - 0.07, lz + 0.11), (yf - 0.13, lz + 0.1), (yf - 0.17, lz + 0.04)]
    for a, b in zip(path, path[1:]):
        ctx.between((PX, a[0], a[1]), (PX, b[0], b[1]), 0.02, mat="metal", name="lamp_arm")
    ctx.tube((PX, PY, lz - 0.1), R(lz) + 0.012, R(lz) - 0.002, 0.04, mat="dark", verts=20, name="lamp_band")
    lx, ly = PX, path[-1][0] - 0.0
    ctx.lathe((lx, ly, lz + 0.0), [(0.0, 0.06), (0.07, 0.05), (0.12, 0.0), (0.13, -0.03), (0.0, -0.03)], mat="primary",
              smooth=2, name="lamp_hood")
    ctx.cyl((lx, ly, lz - 0.045), 0.09, 0.03, mat="glow", name="lamp_lens", verts=14)
    ctx.tube((lx, ly, lz - 0.03), 0.132, 0.1, 0.02, mat="red", verts=14, name="lamp_rim")
    ctx.sphere((lx, ly, lz + 0.065), 0.025, mat="metal", name="lamp_knob")

    # ------------------------------------------------------------ convex traffic mirror (-Y)
    mz = 3.0
    my0 = PY - R(mz)
    ctx.tube((PX, PY, mz), R(mz) + 0.012, R(mz) - 0.002, 0.05, mat="dark", verts=20, name="mirror_band")
    ctx.between((PX, my0 + 0.01, mz), (PX, 1.5, mz), 0.022, mat="metal", name="mirror_arm")
    ctx.box((PX, 1.5, mz - 0.1), (0.03, 0.03, 0.2), mat="metal", name="mirror_post")
    ctx.cyl((PX, 1.455, mz), 0.2, 0.03, mat="dark", dir=(0, -1, 0), verts=24, name="mirror_back")
    ctx.torus((PX, 1.42, mz), 0.2, 0.017, mat="red", dir=(0, -1, 0), verts=24, minor=8, name="mirror_rim")
    ctx.lathe((PX, 1.45, mz), [(0, 0), (0.19, 0), (0.18, 0.015), (0.12, 0.04), (0, 0.055)], mat="glass",
              dir=(0, -1, 0), smooth=3, name="mirror_glass")
    ctx.torus((PX, 1.405, mz), 0.2, 0.01, mat="primary", dir=(0, -1, 0), verts=24, minor=6, name="mirror_rim2")
    for i in range(4):
        a = math.radians(45 + 90 * i)
        ctx.box((PX + 0.2 * math.cos(a), 1.41, mz + 0.2 * math.sin(a)), (0.05, 0.03, 0.025), mat="primary",
                rot=(0, -math.degrees(a), 0), name="mirror_stripe")
    ctx.box((PX - 0.07, 1.385, mz + 0.07), (0.07, 0.006, 0.014), mat="primary", rot=(0, -40, 0), name="mirror_glint")
    ctx.box((PX - 0.1, 1.385, mz + 0.03), (0.03, 0.006, 0.012), mat="primary", rot=(0, -40, 0), name="mirror_glint")

    # ------------------------------------------------------------ address plate + small sign (-Y)
    az = 2.4
    ay = PY - R(az)
    ctx.box((PX, ay - 0.03, az), (0.2, 0.014, 0.12), mat="primary", bevel=0.004, name="addr_plate")
    ctx.box((PX, ay - 0.04, az + 0.045), (0.2, 0.01, 0.025), mat="secondary", bevel=0.002, name="addr_top")
    for i, x_ in enumerate((-0.05, 0.0, 0.05)):
        ctx.box((PX + x_, ay - 0.04, az - 0.015), (0.03, 0.008, 0.05), mat="red" if i == 1 else "dark", bevel=0.002,
                name="addr_digit")
    ctx.box((PX, ay - 0.04, az - 0.05), (0.17, 0.008, 0.01), mat="secondary", bevel=0.002, name="addr_line")
    for s in (1, -1):
        ctx.cyl((PX + s * 0.07, ay - 0.012, az), 0.01, 0.03, mat="metal", dir=(0, -1, 0), name="addr_spacer")
    sz = 3.65
    sy = PY - R(sz)
    ctx.tube((PX, PY, sz + 0.2), R(sz + 0.2) + 0.012, R(sz + 0.2) - 0.002, 0.03, mat="dark", verts=20, name="sign_band")
    ctx.tube((PX, PY, sz - 0.2), R(sz - 0.2) + 0.012, R(sz - 0.2) - 0.002, 0.03, mat="dark", verts=20, name="sign_band")
    ctx.box((PX, sy - 0.02, sz), (0.025, 0.03, 0.44), mat="metal", name="sign_strip")
    ctx.box((PX, sy - 0.045, sz), (0.26, 0.016, 0.3), mat="secondary", bevel=0.01, name="sign_plate")
    ctx.box((PX, sy - 0.056, sz), (0.22, 0.008, 0.26), mat="primary", bevel=0.006, name="sign_inner")
    ctx.box((PX, sy - 0.062, sz), (0.18, 0.008, 0.22), mat="secondary", bevel=0.005, name="sign_field")
    arrow = [(-0.07, 0.015), (0.0, 0.015), (0.0, 0.055), (0.075, -0.0), (0.0, -0.055), (0.0, -0.015), (-0.07, -0.015)]
    ctx.prism((PX, sy - 0.068, sz + 0.0), arrow, 0.006, mat="primary", rot=(90, 0, -90), name="sign_arrow")
    for s in (1, -1):
        ctx.cyl((PX + s * 0.1, sy - 0.07, sz + 0.12), 0.009, 0.01, mat="metal", dir=(0, -1, 0), name="sign_screw")
        ctx.cyl((PX + s * 0.1, sy - 0.07, sz - 0.12), 0.009, 0.01, mat="metal", dir=(0, -1, 0), name="sign_screw")
    ctx.box((PX, sy - 0.062, sz - 0.115), (0.12, 0.008, 0.025), mat="red", bevel=0.002, name="sign_red")

    # ------------------------------------------------------------ tertiary: ties, ground wire, plates
    for (zz, ys) in ((top, ys1), (arm2, ys2)):
        for y in ys:
            ctx.torus((PX, y, zz + 0.043 + 0.03 + 0.1), 0.026, 0.007, mat="metal", verts=10, minor=5, name="wire_tie")
    gang = math.radians(235)
    gp = [(0.3, 0), (1.1, 0), (2.0, 0), (3.0, 0), (4.0, 0), (5.2, 0)]
    gpts = [(PX + math.cos(gang) * (R(z) + 0.012), PY + math.sin(gang) * (R(z) + 0.012), z) for z, _ in gp]
    for a, b in zip(gpts, gpts[1:]):
        ctx.between(a, b, 0.008, mat="metal", name="ground_wire")
    for q in gpts[1:-1]:
        ctx.sphere(q, 0.017, mat="dark", name="ground_staple")
    ctx.box((PX + math.cos(gang) * (R(0.3) + 0.02), PY + math.sin(gang) * (R(0.3) + 0.02), 0.22), (0.06, 0.06, 0.1),
            mat="dark", bevel=0.008, name="ground_box")
    # warning plate on the +X side
    wz = 1.75
    wx = PX + R(wz)
    ctx.box((wx + 0.02, PY, wz), (0.016, 0.16, 0.2), mat="accent", bevel=0.006, name="warn_plate")
    ctx.box((wx + 0.03, PY, wz), (0.008, 0.13, 0.17), mat="primary", bevel=0.004, name="warn_inner")
    tri = [(-0.05, -0.04), (0.05, -0.04), (0.0, 0.05)]
    ctx.prism((wx + 0.037, PY, wz - 0.005), tri, 0.006, mat="red", rot=(90, 0, 90), name="warn_tri")
    ctx.box((wx + 0.04, PY, wz + 0.0), (0.006, 0.01, 0.04), mat="dark", name="warn_mark")
    # pole number and reflector strip on the -Y side
    nz = 1.5
    ny = PY - R(nz)
    ctx.box((PX, ny - 0.015, nz), (0.12, 0.012, 0.07), mat="tin", bevel=0.003, name="pole_no")
    ctx.box((PX, ny - 0.024, nz), (0.1, 0.006, 0.03), mat="primary", bevel=0.002, name="pole_no_face")
    ctx.box((PX, ny - 0.015, 2.05), (0.05, 0.01, 0.12), mat="accent", bevel=0.003, name="reflector")
    for i in range(3):
        ctx.box((PX, ny - 0.02, 2.05 - 0.04 + i * 0.04), (0.04, 0.006, 0.016), mat="primary", name="reflector_band")
    # lamp photocell and driver box
    ctx.cyl((PX, ly, lz + 0.09), 0.018, 0.04, mat="dark", verts=10, name="lamp_cell")
    ctx.box((PX, PY - R(lz + 0.05) - 0.03, lz - 0.02), (0.07, 0.06, 0.09), mat="tin", bevel=0.01, name="lamp_driver")
    # insulator caps on arm ends
    for s in (1, -1):
        ctx.cyl((PX, PY + s * 0.33, top), 0.02, 0.01, mat="primary", dir=(0, 1, 0), name="arm_end")
    ctx.box((PX, PY, top + 0.0), (0.12, 0.05, 0.1), mat="tin", bevel=0.01, name="arm_saddle")
    ctx.box((PX, PY, arm2), (0.12, 0.05, 0.1), mat="tin", bevel=0.01, name="arm_saddle")
