"""Blueprint: the plan of a model drawn and checked BEFORE any zone is built.

Pure Python (no Blender). Each zone may give `proxy`: the simple masses it promises to fill -
the agreed silhouette. The blueprint draws front / side / top orthographic views of every zone's
proxies, bboxes and anchors on a metre grid, and checks the plan:

  - every connection's two anchors are the same point
  - at every connection BOTH zones' proxies reach the anchor and overlap each other there
    (a jaw that stops short of the throat, a leg that floats off the hip, are caught here)
  - proxies stay inside their zone box; anchors inside their zone (or its group)
  - standing subjects touch the ground; overall proportions against measured references
  - leaves without a proxy (their builder will invent the mass)

Proxy shapes (world metres, any number per zone):
  {"ellipsoid": {"c": [x,y,z], "r": [rx,ry,rz]}}
  {"box":       {"c": [x,y,z], "size": [sx,sy,sz]}}
  {"capsule":   {"a": [x,y,z], "b": [x,y,z], "r": r, "r2": r_at_b}}        tapered limb, horn, neck
  {"tube":      {"points": [[x,y,z], ...], "r": r | [r per point]}}        spine, tail, curved horn
  {"plane":     {"points": [[x,y,z], ...], "t": thickness}}                wing membrane, fin, sail
Mirror zones get their source group's proxies mirrored in X.
"""
import math

from . import spec as S

# proportions measured on reference models (references/style_references.md)
REF_PROPORTIONS = {
    "creature": [("quadruped mammal (fox, horse)", 1.76, 1.87), ("fish", 2.1, 2.3),
                 ("winged dragon standing, wings raised", 1.3, 2.0)],
    "character": [("standing human (bbox depth / height)", 0.15, 0.3)],
}


# ------------------------------------------------------------------ vector helpers
def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]


def _mul(a, k):
    return [a[0] * k, a[1] * k, a[2] * k]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _len(a):
    return math.sqrt(_dot(a, a))


# ------------------------------------------------------------------ shapes
def _mirror_shape(sh):
    out = {}
    for kind, d in sh.items():
        d2 = {}
        for k, v in d.items():
            if k in ("c", "a", "b"):
                d2[k] = [-v[0], v[1], v[2]]
            elif k == "points":
                d2[k] = [[-p[0], p[1], p[2]] for p in v]
            else:
                d2[k] = v
        out[kind] = d2
    return out


def zone_proxies(spec):
    """{zone_id: [shape, ...]} for every leaf, mirrors included."""
    byid = S.zones_by_id(spec)
    out = {}
    for z in spec["zones"]:
        if not S.is_leaf(spec, z["id"]):
            continue
        if z.get("mirror_of"):
            shapes = []
            for leaf in S.leaves_under(spec, z["mirror_of"]):
                shapes += [_mirror_shape(sh) for sh in byid[leaf["id"]].get("proxy", [])]
            # a mirror of a group is one leaf here; keep its own proxy too if it has one
            out[z["id"]] = shapes + list(z.get("proxy", []))
        else:
            out[z["id"]] = list(z.get("proxy", []))
    return out


def fill_samples(sh):
    """Points used to measure how much of a proxy the built parts fill: (point, tolerance).
    Round shapes use their sample centres; a box is sampled over its whole surface (a 5x5 grid
    per face), so an open structure (a shelter, a yard) that puts walls, roof and floor where the
    box is reads as filled, and one part hung at the centre does not."""
    kind, d = next(iter(sh.items()))
    if kind == "plane":
        # a membrane/sail/banner: it sags, follows curved bones and has a scalloped or torn rim,
        # so judge the interior of the outline (not its rim) with a tolerance that grows with size
        pts = d["points"]
        c = _mul([sum(p[i] for p in pts) for i in range(3)], 1 / len(pts))
        diam = max(math.dist(p, q) for p in pts for q in pts)
        tol = max(d.get("t", 0.02), 0.015 * diam)
        out = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            for i in range(6):
                for j in range(6 - i):
                    u, v = i / 6, j / 6
                    if u + v > 0.84:
                        continue
                    out.append((_add(c, _add(_mul(_sub(p, c), u), _mul(_sub(q, c), v))), tol, c))
        return out
    if kind != "box":
        return [(c, min(r) * 0.6, c) for _, c, r in _samples(sh)]
    c = d["c"]
    h = [s / 2 for s in d["size"]]
    n = 5
    out = []
    for ax in range(3):
        u, v = [i for i in range(3) if i != ax]
        tol = max(0.12 * min(h[u], h[v]), 0.35 * max(h[u], h[v]) * 2 / n)
        for sgn in (-1, 1):
            for i in range(n):
                for j in range(n):
                    p = list(c)
                    p[ax] = c[ax] + sgn * h[ax]
                    p[u] = c[u] + h[u] * (-1 + 2 * (i + 0.5) / n)
                    p[v] = c[v] + h[v] * (-1 + 2 * (j + 0.5) / n)
                    out.append((p, tol, c))
    return out


def _samples(sh):
    """A shape as a list of spheres/ellipsoids (c, (rx, ry, rz)) or boxes ("box", c, half)."""
    kind, d = next(iter(sh.items()))
    if kind == "ellipsoid":
        return [("ell", d["c"], d["r"])]
    if kind == "box":
        return [("box", d["c"], [s / 2 for s in d["size"]])]
    if kind == "capsule":
        a, b = d["a"], d["b"]
        r1 = d["r"]
        r2 = d.get("r2", r1)
        L = _len(_sub(b, a))
        n = max(2, int(L / max(min(r1, r2) * 0.5, 1e-3)) + 1)
        n = min(n, 60)
        return [("seg", _add(a, _mul(_sub(b, a), i / (n - 1))), [r1 + (r2 - r1) * i / (n - 1)] * 3) for i in range(n)]
    if kind == "tube":
        pts = d["points"]
        rr = d["r"] if isinstance(d["r"], list) else [d["r"]] * len(pts)
        out = []
        for (p, q), (r1, r2) in zip(zip(pts, pts[1:]), zip(rr, rr[1:])):
            L = _len(_sub(q, p))
            n = min(40, max(2, int(L / max(min(r1, r2) * 0.5, 1e-3)) + 1))
            for i in range(n):
                f = i / (n - 1)
                out.append(("seg", _add(p, _mul(_sub(q, p), f)), [r1 + (r2 - r1) * f] * 3))
        return out
    if kind == "plane":
        pts = d["points"]
        t = d.get("t", 0.02)
        c = _mul([sum(p[i] for p in pts) for i in range(3)], 1 / len(pts))
        out = []
        for p, q in zip(pts, pts[1:] + pts[:1]):           # fan triangles from the centroid
            for i in range(7):
                for j in range(7 - i):
                    u, v = i / 6, j / 6
                    x = _add(c, _add(_mul(_sub(p, c), u), _mul(_sub(q, c), v)))
                    out.append(("ell", x, [t / 2 + 0.0] * 3))
        return out
    raise ValueError(f"unknown proxy shape '{kind}' (ellipsoid, box, capsule, tube, plane)")


def _depth(sample, p):
    """How deep p is inside the sample (m, > 0 inside, < 0 outside: approximate distance)."""
    kind, c, r = sample
    d = _sub(p, c)
    if kind == "box":
        q = [abs(d[i]) - r[i] for i in range(3)]
        if max(q) <= 0:
            return -max(q)
        return -_len([max(x, 0) for x in q])
    k = math.sqrt(sum((d[i] / max(r[i], 1e-6)) ** 2 for i in range(3)))
    return (1 - k) * min(r)


def depth_in(samples, p):
    return max((_depth(s, p) for s in samples), default=-1e9)


def bounds_of(samples):
    lo, hi = [1e9] * 3, [-1e9] * 3
    for kind, c, r in samples:
        for i in range(3):
            lo[i] = min(lo[i], c[i] - r[i])
            hi[i] = max(hi[i], c[i] + r[i])
    return lo, hi


# ------------------------------------------------------------------ checks
_AXDIR = {"x": {"-": "out to the right of", "+": "out to the left of"},
          "y": {"-": "in front of", "+": "behind"},
          "z": {"-": "below", "+": "above"}}


def _section(ss, p, d):
    """Envelope (lo, hi) of a side's samples that cut the plane through p normal to d."""
    lo, hi = [1e9] * 3, [-1e9] * 3
    hit = False
    near = min(ss, key=lambda s: _len(_sub(s[1], p)) - max(s[2]))
    reach = _len(_sub(near[1], p)) + max(near[2]) * 2.5      # this limb only, not its twin across the body
    for kd, c, r in ss:
        rr = max(r)
        if _len(_sub(c, p)) - rr > reach:
            continue
        t = _dot(_sub(c, p), d)
        if abs(t) > rr * 1.05:
            continue
        k = (max(0.0, 1 - (t / rr) ** 2)) ** 0.5 if kd != "box" else 1.0   # sphere slice radius
        for i in range(3):
            w = r[i] * (k if abs(d[i]) < 0.6 else 1.0)
            lo[i] = min(lo[i], c[i] - w); hi[i] = max(hi[i], c[i] + w)
        hit = True
    return (lo, hi) if hit else None


def _centre(ss, p):
    near = sorted(ss, key=lambda s: _len(_sub(s[1], p)) - max(s[2]))[:6]
    return [sum(c[i] for _, c, _ in near) / len(near) for i in range(3)]


def seam_step(sa, sb, p, frac=0.3):
    """Compare the two cross-sections that meet at a join (cut through the anchor, across the
    join direction). A continuation (neck into head, tail base into tail tip) should match in size
    and position; a branch (leg into body, horn into skull) must stay inside the bigger section.
    Returns {"section", "steps": [(axis, side, who_juts)], "amount"} or None."""
    if not sa or not sb:
        return None
    d = _sub(_centre(sb, p), _centre(sa, p))
    L = _len(d)
    if L < 1e-6:
        return None
    d = _mul(d, 1 / L)
    A, B = _section(sa, p, d), _section(sb, p, d)
    if not A or not B:
        return None
    perp = [i for i in range(3) if abs(d[i]) < 0.6]
    ea = {i: A[1][i] - A[0][i] for i in perp}
    eb = {i: B[1][i] - B[0][i] for i in perp}
    ratio = (sum(ea.values()) + 1e-9) / (sum(eb.values()) + 1e-9)
    branch = ratio > 1.8 or ratio < 1 / 1.8
    small = "b" if ratio > 1 else "a"
    steps, amount, sec = [], {}, {}
    for i in perp:
        ax = "xyz"[i]
        sec[ax] = [round(ea[i], 2), round(eb[i], 2)]
        ext = min(ea[i], eb[i])
        for side, ja, jb in (("-", B[0][i] - A[0][i], A[0][i] - B[0][i]),
                             ("+", A[1][i] - B[1][i], B[1][i] - A[1][i])):
            # ja > 0: a sticks out past b on this side; jb > 0: b sticks out past a
            for who, j in (("a", ja), ("b", jb)):
                if j <= 0.02:
                    continue
                if j > (0.15 if branch else frac) * ext:
                    steps.append((ax, side, who)); amount[ax + side] = j
    return {"section": sec, "steps": steps, "amount": amount, "branch": branch, "small": small}


def check(spec):
    """(errors, warnings, info lines, data) for the plan."""
    errs, warns, info = [], [], []
    prox = zone_proxies(spec)
    samp = {}
    for zid, shapes in prox.items():
        try:
            samp[zid] = [s for sh in shapes for s in _samples(sh)]
        except (ValueError, KeyError, TypeError, IndexError) as e:
            errs.append(f"{zid}: bad proxy ({e})")
            samp[zid] = []
    byid = S.zones_by_id(spec)
    blo, bhi = spec["bounds"]["min"], spec["bounds"]["max"]
    size = max(bhi[i] - blo[i] for i in range(3))
    tol = max(0.01, size * 0.004)
    missing = [z for z, s in samp.items() if not s and not byid[z].get("mirror_of")]
    if missing:
        warns.append(f"no proxy for {len(missing)} leaf zone(s): {', '.join(missing)} "
                     "(their builders will invent the mass; give each the shape it must fill)")

    def leaf_samples(zid):
        out = []
        for lf in S.leaves_under(spec, zid):
            out += samp.get(lf["id"], [])
        return out

    # proxies inside their zone bbox
    for zid, ss in samp.items():
        if not ss:
            continue
        z = byid[zid]
        # tubes and capsules: their centre line must stay inside (their round ends are meant to
        # overlap the neighbour at a seam); ellipsoids, boxes and planes: their whole extent
        k = {"seg": 0.0}
        lo = [min(c[i] - r[i] * k.get(kd, 1.0) for kd, c, r in ss) for i in range(3)]
        hi = [max(c[i] + r[i] * k.get(kd, 1.0) for kd, c, r in ss) for i in range(3)]
        bb = z["bbox"]
        over = max([bb["min"][i] - lo[i] for i in range(3)] + [hi[i] - bb["max"][i] for i in range(3)])
        if over > tol * 2:
            warns.append(f"{zid}: proxy sticks out of the zone bbox by {over:.2f} m")
    # connections
    seams = []
    for c in spec.get("connections", []):
        try:
            pa = S.resolve_anchor(spec, c["a"])
            pb = S.resolve_anchor(spec, c["b"])
        except S.SpecError as e:
            errs.append(str(e))
            continue
        za, zb = c["a"].split(".")[0], c["b"].split(".")[0]
        d = _len(_sub(pa, pb))
        row = {"a": c["a"], "b": c["b"], "p": pa, "offset": round(d, 3)}
        if d > tol:
            errs.append(f"connection {c['a']} - {c['b']}: anchors are {d:.3f} m apart (must be the same point)")
        sa, sb = leaf_samples(za), leaf_samples(zb)
        if sa and sb:
            da, db = depth_in(sa, pa), depth_in(sb, pa)
            row.update(depth_a=round(da, 3), depth_b=round(db, 3))
            # does the overlap region exist: a point near the anchor inside both
            if da < -tol:
                warns.append(f"seam {c['a']} - {c['b']}: {za}'s proxy stops {-da:.2f} m short of the anchor")
            if db < -tol:
                warns.append(f"seam {c['a']} - {c['b']}: {zb}'s proxy stops {-db:.2f} m short of the anchor")
            if da >= -tol and db >= -tol:
                row["ok"] = True
            # "flow" joins (the default between two parts of one body: neck into head, tail into
            # tail tip, jaw into throat) must match in size; "branch" (a horn on a skull, a leg
            # out of a body) and "hinge" joins are allowed to stick out
            st = seam_step(sa, sb, pa) if c.get("kind", "flow") == "flow" else None
            if st and st["branch"]:
                st["steps"] = [x for x in st["steps"] if x[2] == st["small"]]
            if st:
                row["section"] = st["section"]
                if st["steps"]:
                    row["ok"] = False
                    row["step"] = True
                for ax, side, by in st["steps"]:
                    warns.append(f"seam {c['a']} - {c['b']}: {za if by == 'a' else zb} juts {st['amount'][ax + side]:.2f} m "
                                 f"{_AXDIR[ax][side]} {zb if by == 'a' else za} where they meet "
                                 + ("(much smaller than its neighbour here: keep it inside the bigger outline, or mark the join "
                                    "\"kind\": \"branch\" if it is meant to stick out)" if st["branch"] else
                                    "(a ledge: match the two sections' size and centre, or taper one into the other)"))
        seams.append(row)
    # neighbours that share space but have no declared join: nobody owns the seam between them
    linked = set()
    for c in spec.get("connections", []):
        a, b = c["a"].split(".")[0], c["b"].split(".")[0]
        for x in [lf["id"] for lf in S.leaves_under(spec, a)]:
            for y in [lf["id"] for lf in S.leaves_under(spec, b)]:
                linked.add((x, y)); linked.add((y, x))
    for z in spec["zones"]:                       # resting on a zone is a planned contact too
        for r in z.get("rests_on", []):
            for x in [lf["id"] for lf in S.leaves_under(spec, z["id"])]:
                for y in [lf["id"] for lf in S.leaves_under(spec, r)]:
                    linked.add((x, y)); linked.add((y, x))
    leaves = [z for z in spec["zones"] if S.is_leaf(spec, z["id"]) and not z.get("mirror_of")]
    for i, za in enumerate(leaves):
        for zb in leaves[i + 1:]:
            if (za["id"], zb["id"]) in linked or zb["id"] in za.get("overlaps", []) or za["id"] in zb.get("overlaps", []):
                continue
            a0, a1, b0, b1 = za["bbox"]["min"], za["bbox"]["max"], zb["bbox"]["min"], zb["bbox"]["max"]
            ov = [min(a1[k], b1[k]) - max(a0[k], b0[k]) for k in range(3)]
            if min(ov) <= 0:
                continue
            va = max(1e-9, (a1[0] - a0[0]) * (a1[1] - a0[1]) * (a1[2] - a0[2]))
            vb = max(1e-9, (b1[0] - b0[0]) * (b1[1] - b0[1]) * (b1[2] - b0[2]))
            frac = ov[0] * ov[1] * ov[2] / min(va, vb)
            if frac > 0.08:
                warns.append(f"{za['id']} and {zb['id']} share {frac:.0%} of the smaller box but have no connection: "
                             "if their surfaces meet, add anchors and a connection so the seam is planned and checked; "
                             "if they are meant to interpenetrate, list one in the other's \"overlaps\"")
    # mirrored connections are implied; skip
    # ground contact for standing subjects
    allsamp = [s for ss in samp.values() for s in ss]
    if allsamp:
        lo, hi = bounds_of(allsamp)
        subj = spec.get("subject")
        if subj in ("creature", "character", "building", "machine", "prop") and lo[2] > tol * 3:
            warns.append(f"lowest proxy point is {lo[2]:.2f} m above the ground (z=0): nothing stands on it")
        if lo[2] < -tol * 3:
            warns.append(f"proxies go {-lo[2]:.2f} m below the ground")
        dim = [hi[i] - lo[i] for i in range(3)]
        L, W, H = max(dim[0], dim[1]), min(dim[0], dim[1]), dim[2]
        info.append(f"planned size {dim[0]:.2f} x {dim[1]:.2f} x {dim[2]:.2f} m  "
                    f"(length/height {L / max(H, 1e-6):.2f}, width/height {W / max(H, 1e-6):.2f})")
        for name, a, b in REF_PROPORTIONS.get(subj or "", []):
            info.append(f"  measured reference: {name} length/height {a}-{b}")
    return errs, warns, info, {"samples": samp, "seams": seams}


# ------------------------------------------------------------------ drawing
PALETTE = [(231, 76, 60), (52, 152, 219), (46, 204, 113), (241, 196, 15), (155, 89, 182), (230, 126, 34),
           (26, 188, 156), (236, 112, 160), (149, 165, 166), (52, 73, 94), (192, 57, 43), (41, 128, 185),
           (39, 174, 96), (243, 156, 18), (142, 68, 173), (211, 84, 0), (22, 160, 133), (127, 140, 141)]

VIEWS = {  # name: (horizontal axis, vertical axis, title); h grows right, v grows up
    "front": (0, 2, "FRONT (seen from the front: the model's left, +X, is on the right)"),
    "side": (1, 2, "LEFT SIDE (the model's front, -Y, is on the left)"),
    "top": (0, 1, "TOP (the model's front, -Y, is at the bottom)"),
}


JOINT_COL = {"hinge": (30, 90, 200), "ball": (200, 110, 20), "slide": (30, 150, 60), "spin": (150, 40, 160),
             "fixed": (110, 110, 110)}


def draw(spec, data, out_png, px=1400, built=None, rig=None):
    """Three orthographic views on one sheet. built: {zone: [[x,y,z],...]} silhouette points from
    an assembled model, drawn in grey behind the plan. rig: a rigging plan (rigging.plan.build_plan),
    drawn as bone lines, joint dots coloured by type and hinge axis arrows."""
    from PIL import Image, ImageDraw, ImageFont
    blo, bhi = spec["bounds"]["min"], spec["bounds"]["max"]
    pad = 0.05 * max(bhi[i] - blo[i] for i in range(3))
    lo = [blo[i] - pad for i in range(3)]
    hi = [bhi[i] + pad for i in range(3)]
    lo[2] = min(lo[2], -pad)
    ext = [hi[i] - lo[i] for i in range(3)]
    # layout: front | side on top row, top view below front
    wf, hf = ext[0], ext[2]
    ws, hs = ext[1], ext[2]
    wt, ht = ext[0], ext[1]
    scale = px / (wf + ws)
    W = int((wf + ws) * scale) + 30
    H = int((hf + ht) * scale) + 90 + (18 if rig else 0)
    img = Image.new("RGB", (W, H), (250, 249, 245))
    try:
        font = ImageFont.load_default(size=13)
    except TypeError:
        font = ImageFont.load_default()
    panels = {"front": (10, 30, wf, hf), "side": (20 + int(wf * scale), 30, ws, hs),
              "top": (10, 60 + int(hf * scale), wt, ht)}
    zones = [z["id"] for z in spec["zones"] if S.is_leaf(spec, z["id"])]
    col = {z: PALETTE[i % len(PALETTE)] for i, z in enumerate(zones)}
    byid = S.zones_by_id(spec)

    for vname, (ox, oy, pw, ph) in panels.items():
        ha, va, title = VIEWS[vname]

        def P(p, ha=ha, va=va, ox=ox, oy=oy):
            return ox + (p[ha] - lo[ha]) * scale, oy + (hi[va] - p[va]) * scale

        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        d = ImageDraw.Draw(img)
        d.rectangle([ox, oy, ox + pw * scale, oy + ph * scale], outline=(200, 200, 200))
        # metre grid
        step = _nice_step(max(pw, ph) / 12)
        for axis, (a0, a1) in ((ha, (lo[ha], hi[ha])), (va, (lo[va], hi[va]))):
            g = math.ceil(a0 / step) * step
            while g <= a1:
                pt = [0, 0, 0]
                pt[axis] = g
                for o in range(3):
                    if o != axis:
                        pt[o] = lo[o]
                x, y = P(pt)
                if axis == ha:
                    d.line([(x, oy), (x, oy + ph * scale)], fill=(228, 228, 222))
                else:
                    d.line([(ox, y), (ox + pw * scale, y)], fill=(228, 228, 222))
                g += step
        if vname in ("front", "side"):          # ground
            x0, y0 = P([lo[0], lo[1], 0])
            x1, y1 = P([hi[0], hi[1], 0])
            d.line([(ox, y0), (ox + pw * scale, y0)], fill=(120, 100, 80), width=2)
        # built silhouette
        if built:
            for zid, pts in built.items():
                for p in pts:
                    x, y = P(p)
                    d.point((x, y), fill=(150, 150, 150))
        # proxies
        for zid in zones:
            c = col[zid]
            for kind, cc, r in data["samples"].get(zid, []):
                x, y = P(cc)
                if kind == "box":
                    rx, ry = r[ha] * scale, r[va] * scale
                    dl.rectangle([x - rx, y - ry, x + rx, y + ry], fill=c + (70,), outline=c + (200,))
                else:
                    rx, ry = r[ha] * scale, r[va] * scale
                    dl.ellipse([x - rx, y - ry, x + rx, y + ry], fill=c + (45,))
        img.paste(layer, (0, 0), layer)
        d = ImageDraw.Draw(img)
        # zone boxes and labels
        for zid in zones:
            z = byid[zid]
            bb = z["bbox"]
            x0, y0 = P(bb["min"])
            x1, y1 = P(bb["max"])
            d.rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], outline=col[zid])
            d.text((min(x0, x1) + 2, min(y0, y1) + 1), zid, fill=col[zid], font=font)
        # anchors and seams
        for s in data["seams"]:
            x, y = P(s["p"])
            bad = not s.get("ok") or s["offset"] > 0.02
            cc = (220, 30, 30) if bad else (30, 30, 30)
            d.ellipse([x - 4, y - 4, x + 4, y + 4], outline=cc, width=2)
            if bad:
                d.text((x + 5, y - 6), s["a"].split(".")[1], fill=cc, font=font)
        if rig:
            for b in rig["bones"]:
                jt = (b.get("joint") or {}).get("type", "fixed")
                cc = JOINT_COL.get(jt, (110, 110, 110))
                x0, y0 = P(b["head"])
                x1, y1 = P(b["tail"])
                d.line([(x0, y0), (x1, y1)], fill=(70, 70, 70), width=2)
                r = 5 if jt != "fixed" else 3
                d.ellipse([x0 - r, y0 - r, x0 + r, y0 + r], fill=cc, outline=(20, 20, 20))
                ax = (b.get("joint") or {}).get("axis")
                if jt == "hinge" and ax:
                    L = 0.06 * max(ext)
                    tip = [b["head"][i] + ax[i] * L for i in range(3)]
                    xt, yt = P(tip)
                    if abs(xt - x0) + abs(yt - y0) > 3:
                        d.line([(x0, y0), (xt, yt)], fill=cc, width=2)
                        d.ellipse([xt - 2, yt - 2, xt + 2, yt + 2], fill=cc)
        d.text((ox + 4, oy - 18), f"{title}   grid {step:g} m", fill=(40, 40, 40), font=font)
    d = ImageDraw.Draw(img)
    legend = "  ".join(zones)
    d.text((10, H - (40 if rig else 22)), f"{spec.get('name', '')}: coloured = planned proxy masses, boxes = zone bboxes, "
           f"circles = anchors (red = seam problem), grey dots = built geometry", fill=(60, 60, 60), font=font)
    if rig:
        d.text((10, H - 22), "rig: lines = bones, dots = joints (blue = hinge with its axis, orange = ball, "
               "green = slide, purple = spin, grey = fixed)", fill=(60, 60, 60), font=font)
    img.save(out_png)
    return out_png


def _nice_step(x):
    for s in (0.01, 0.02, 0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 5, 10, 20):
        if s >= x:
            return s
    return 50
