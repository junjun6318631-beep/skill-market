"""The rig plan: which bone each zone (and each declared bone) hangs from and how its joint
moves. Pure Python, so `hm.py rig --tree` and `validate` work without Blender.

Kinematic tree of zones: leaf zones are nodes; edges are model.json "connections" and anchors
two zones share by name (head "neck" <-> cephalothorax "neck"). The tree is grown breadth-first
from rig.root (default: the most connected zone, ties -> the larger box). A zone with no edge
hangs fixed from the zone it rests_on, else from the root bone.

Bones: "root" at the floor centre (bounds.min z) on top; each zone either declared bones
(ctx.bone, saved in out/zones/<id>.bones.json) or is one bone named after the zone, from the
anchor it meets its parent at towards its box centre. A declared bone with no parent hangs from
the parent zone's bone nearest the anchor it starts on.

Joints: rig.joints (by anchor name, bone name or zone id) > the bone's own declaration >
the connection's "joint" > the subject's default for the connection kind (subjects.py "rig").
A _R name with no entry of its own uses its _L entry, mirrored (axis (x, -y, -z), same limits).
Angles are degrees in the plan; axes are world vectors in the rest pose (Z up).
"""
import json
import math
import os

from .. import spec as S
from .. import subjects as SUB

JOINT_TYPES = ("fixed", "hinge", "ball", "slide", "spin")


# ---------------------------------------------------------------- small vector helpers
def _sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def _add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]


def _mul(a, k):
    return [a[0] * k, a[1] * k, a[2] * k]


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _len(a):
    return math.sqrt(_dot(a, a))


def _norm(a):
    n = _len(a)
    return [a[0] / n, a[1] / n, a[2] / n] if n > 1e-12 else [0.0, 0.0, 0.0]


def _seg_dist(p, a, b):
    ab = _sub(b, a)
    L2 = _dot(ab, ab)
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, _dot(_sub(p, a), ab) / L2))
    return _len(_sub(p, _add(a, _mul(ab, t))))


def _swap(name):
    return S.swap_side(name)


def _r(v, n=4):
    return [round(c, n) for c in v]


# ---------------------------------------------------------------- settings
def rig_block(spec):
    return spec.get("rig") or {}


def subject_rig(spec):
    return SUB.get(spec.get("subject"))["rig"]


def mode_of(spec):
    """rigid | skinned | off. 'auto' (or no mode) = the subject's default; a subject whose default
    is off is rigged rigid when model.json has a rig block."""
    rb = spec.get("rig")
    m = (rb or {}).get("mode", "auto")
    if m in ("rigid", "skinned"):
        return m
    if m == "off":
        return "off"
    d = subject_rig(spec)["mode"]
    if d == "off":
        return "rigid" if rb else "off"
    return d


def check_settings(spec):
    c = dict(penetration_pct=5.0, joint_pct=25.0, total_pct=0.5, random_poses=8, stretch=[0.7, 1.4],
             stretch_share=98.0, rest_drift_mm=0.01, contact_mm=2.0, contact_pct=0.2, seed=1)
    c.update((rig_block(spec).get("check") or {}))
    return c


# ---------------------------------------------------------------- zone graph
def leaf_anchors(spec, zid):
    """Anchors a leaf zone owns: its own, or (mirror zone) its source leaves' anchors mirrored."""
    byid = S.zones_by_id(spec)
    z = byid[zid]
    out = {k: list(v) for k, v in (z.get("anchors") or {}).items()}
    if z.get("mirror_of"):
        for l in S.leaves_under(spec, z["mirror_of"]):
            for k, v in (l.get("anchors") or {}).items():
                out.setdefault(_swap(k), [-v[0], v[1], v[2]])
    return out


def _leaf_for(spec, ref):
    """'zone.anchor' -> (leaf zone id, anchor name). A group zone maps to its leaf owning it."""
    zid, name = ref.split(".", 1) if "." in ref else (ref, None)
    byid = S.zones_by_id(spec)
    if zid not in byid:
        return None, name
    if S.is_leaf(spec, zid):
        return zid, name
    for l in S.leaves_under(spec, zid):
        if name in leaf_anchors(spec, l["id"]):
            return l["id"], name
    return S.leaves_under(spec, zid)[0]["id"], name


def zone_edges(spec):
    """[{a, b, anchors: [(name, pos)], kind, joint}] between leaf zones."""
    leaves = [z["id"] for z in S.leaves(spec)]
    anchors = {z: leaf_anchors(spec, z) for z in leaves}
    edges = {}
    for c in spec.get("connections") or []:
        za, na = _leaf_for(spec, c.get("a", ""))
        zb, nb = _leaf_for(spec, c.get("b", ""))
        if not za or not zb or za == zb:
            continue
        try:
            pos = S.resolve_anchor(spec, c["a"])
        except Exception:  # noqa: BLE001
            pos = anchors[za].get(na) or anchors[zb].get(nb)
        key = tuple(sorted((za, zb)))
        e = edges.setdefault(key, {"a": key[0], "b": key[1], "anchors": [], "kind": c.get("kind", "flow"),
                                   "joint": c.get("joint"), "explicit": True})
        e["anchors"].append((na or nb, list(pos)))
    for i, za in enumerate(leaves):
        for zb in leaves[i + 1:]:
            shared = sorted(set(anchors[za]) & set(anchors[zb]))
            if not shared:
                continue
            key = (za, zb) if za < zb else (zb, za)
            if key in edges and edges[key].get("explicit"):
                continue
            e = edges.setdefault(key, {"a": key[0], "b": key[1], "anchors": [], "kind": "flow", "joint": None,
                                       "explicit": False})
            for n in shared:
                e["anchors"].append((n, list(anchors[za][n])))
    return list(edges.values())


def _volume(z):
    b = z["bbox"]
    return max(1e-9, (b["max"][0] - b["min"][0]) * (b["max"][1] - b["min"][1]) * (b["max"][2] - b["min"][2]))


def choose_root(spec, edges):
    byid = S.zones_by_id(spec)
    leaves = [z["id"] for z in S.leaves(spec)]
    r = rig_block(spec).get("root")
    if r:
        if r in leaves:
            return r
        if r in byid:
            return max(S.leaves_under(spec, r), key=lambda z: _volume(z))["id"]
    deg = {z: 0 for z in leaves}
    for e in edges:
        deg[e["a"]] += 1
        deg[e["b"]] += 1
    return max(leaves, key=lambda z: (deg[z], _volume(byid[z])))


def zone_tree(spec, edges=None):
    """{zone: {"parent": zone|None, "edge": edge|None, "how": 'root'|'edge'|'rests_on'|'loose'}}, order"""
    edges = zone_edges(spec) if edges is None else edges
    root = choose_root(spec, edges)
    adj = {}
    for e in edges:
        adj.setdefault(e["a"], []).append((e["b"], e))
        adj.setdefault(e["b"], []).append((e["a"], e))
    tree = {root: {"parent": None, "edge": None, "how": "root"}}
    order, queue = [root], [root]
    while queue:
        z = queue.pop(0)
        for (o, e) in sorted(adj.get(z, []), key=lambda t: t[0]):
            if o not in tree:
                tree[o] = {"parent": z, "edge": e, "how": "edge"}
                order.append(o)
                queue.append(o)
    for z in [l["id"] for l in S.leaves(spec)]:
        if z in tree:
            continue
        ro = [r for r in S.rests_on(spec, z) if r in tree]
        tree[z] = {"parent": ro[0] if ro else None, "edge": None, "how": "rests_on" if ro else "loose"}
        order.append(z)
    return root, tree, order


# ---------------------------------------------------------------- bones
def load_declared(spec, model_dir):
    """{zone: [bone dicts]} from out/zones/<id>.bones.json (zones not built yet are missing)."""
    out = {}
    if not model_dir:
        return out
    for z in S.leaves(spec):
        p = os.path.join(model_dir, "out", "zones", f"{z['id']}.bones.json")
        if os.path.exists(p):
            with open(p) as f:
                out[z["id"]] = json.load(f).get("bones", [])
    return out


def _joint_entry(spec, keys):
    """First rig.joints entry among keys; a key found only under its _L/_R twin comes back mirrored."""
    jt = rig_block(spec).get("joints") or {}
    for k in keys:
        if k and k in jt:
            return dict(jt[k]), k, False
    for k in keys:
        if not k:
            continue
        tw = _twin(k)
        if tw != k and tw in jt:
            return dict(jt[tw]), tw, True
    return None, None, False


def _twin(name):
    """leg1_R:coxa -> leg1_L:coxa, hip1_R -> hip1_L."""
    if ":" in name:
        z, b = name.split(":", 1)
        return f"{_swap(z)}:{_swap(b)}"
    return _swap(name)


def _mirror_axis(j):
    if j and j.get("axis") is not None:
        x, y, z = j["axis"]
        j["axis"] = [x, -y, -z]
    return j


def _merge(base, over):
    if not over:
        return dict(base) if base else None
    if not base or (over.get("type") and over.get("type") != base.get("type")):
        return dict(over)
    m = dict(base)
    m.update(over)
    return m


def build_plan(spec, model_dir=None, declared=None):
    """The whole rig as a list of bones (parents first) with resolved joints, plus warnings and
    errors. declared: {zone: [bone dicts]} (default: read from out/zones)."""
    declared = load_declared(spec, model_dir) if declared is None else declared
    byid = S.zones_by_id(spec)
    sub = subject_rig(spec)
    defaults = dict(sub)
    defaults.update((rig_block(spec).get("defaults") or {}))
    warns, errs = [], []
    edges = zone_edges(spec)
    root_zone, tree, order = zone_tree(spec, edges)
    b = spec.get("bounds") or {"min": [-1, -1, 0], "max": [1, 1, 2]}
    H = max(1e-6, b["max"][2] - b["min"][2])
    floor = [(b["min"][0] + b["max"][0]) / 2, (b["min"][1] + b["max"][1]) / 2, b["min"][2]]
    bones = [{"name": "root", "zone": None, "head": floor, "tail": _add(floor, [0, 0, max(0.05, 0.15 * H)]),
              "parent": None, "joint": {"type": "fixed"}, "declared": False, "anchor": None, "kind": "root"}]
    by_name = {"root": bones[0]}
    zone_bones = {}

    for zid in order:
        z = byid[zid]
        info = tree[zid]
        par_zone = info["parent"]
        edge = info["edge"]
        zb = z["bbox"]
        centre = [(zb["min"][i] + zb["max"][i]) / 2 for i in range(3)]
        anchors = list(edge["anchors"]) if edge else []
        kind = edge["kind"] if edge else "flow"
        conn_joint = (edge or {}).get("joint")
        decl = declared.get(zid) or []
        mine = []
        if decl:
            for d in decl:
                bd = {"name": d["name"], "zone": zid, "head": list(d["head"]), "tail": list(d["tail"]),
                      "parent": d.get("parent"), "decl_joint": d.get("joint"), "declared": True,
                      "anchor": None, "kind": "inner", "source": d.get("source")}
                if not bd["parent"]:
                    # hangs from the parent zone at the anchor it starts on
                    if anchors:
                        an = min(anchors, key=lambda a: _len(_sub(a[1], bd["head"])))
                        bd["anchor"] = an[0]
                        dist = _len(_sub(an[1], bd["head"]))
                        if dist > 0.01:
                            warns.append(f"{bd['name']}: head is {dist * 100:.1f} cm from anchor '{an[0]}' "
                                         f"(the first bone of a zone should start on the anchor)")
                    bd["kind"] = kind if par_zone else "root"
                    bd["conn_joint"] = conn_joint
                    bd["parent_zone"] = par_zone
                mine.append(bd)
        else:
            if par_zone is None and info["how"] == "root":
                head = centre
                tail = _add(centre, [0, 0, max(0.05, 0.25 * (zb["max"][2] - zb["min"][2]))])
                an = None
            elif anchors:
                an = anchors[0][0]
                head = list(anchors[0][1])
                tail = centre if _len(_sub(centre, head)) > 0.01 else _add(head, [0, 0, 0.1])
            else:
                an = None
                head = [centre[0], centre[1], zb["min"][2]]
                tail = centre if _len(_sub(centre, head)) > 0.01 else _add(head, [0, 0, 0.1])
            mine.append({"name": zid, "zone": zid, "head": head, "tail": tail, "parent": None,
                         "decl_joint": None, "declared": False, "anchor": an,
                         "kind": (kind if par_zone else "root"), "conn_joint": conn_joint, "parent_zone": par_zone})
            if info["how"] == "loose":
                warns.append(f"zone {zid}: not connected to the others (no shared anchor or connection); "
                             f"fixed to the root bone")
            elif info["how"] == "rests_on":
                warns.append(f"zone {zid}: no shared anchor or connection; fixed to {par_zone} (rests_on)")
        zone_bones[zid] = mine

    # parents of zone-level bones
    for zid in order:
        for bd in zone_bones[zid]:
            if bd["parent"]:
                continue
            pz = bd.get("parent_zone")
            if pz is None:
                bd["parent"] = "root"
                if tree[zid]["how"] in ("loose",):
                    bd["kind"] = "loose"
                continue
            cands = zone_bones.get(pz) or []
            at = bd["head"]
            if bd.get("anchor"):
                for n, p in (tree[zid]["edge"] or {}).get("anchors", []):
                    if n == bd["anchor"]:
                        at = p
            best = min(cands, key=lambda c: (_seg_dist(at, c["head"], c["tail"]), cands.index(c)))
            bd["parent"] = best["name"]
            if tree[zid]["how"] == "rests_on":
                bd["kind"] = "rests_on"

    # flatten parents-first
    flat = [bd for zid in order for bd in zone_bones[zid]]
    names = {"root"} | {bd["name"] for bd in flat}
    for bd in flat:
        if bd["parent"] not in names:
            errs.append(f"{bd['name']}: parent bone '{bd['parent']}' does not exist")
            bd["parent"] = "root"
    placed = {"root"}
    pending = list(flat)
    while pending:
        moved = False
        for bd in list(pending):
            if bd["parent"] in placed:
                bones.append(bd)
                by_name[bd["name"]] = bd
                placed.add(bd["name"])
                pending.remove(bd)
                moved = True
        if not moved:
            errs.append("bone parents form a cycle: " + ", ".join(x["name"] for x in pending))
            for bd in pending:
                bd["parent"] = "root"
                bones.append(bd)
                by_name[bd["name"]] = bd
            break

    # joints
    for bd in bones[1:]:
        bd["joint"] = _resolve_joint(spec, bd, by_name, defaults, warns, errs)
        bd.pop("decl_joint", None)
        bd.pop("conn_joint", None)

    contract = rig_block(spec).get("bones") or {}
    return {"root_zone": root_zone, "mode": mode_of(spec), "bones": bones, "warnings": warns, "errors": errs,
            "zones": {z: {"parent": tree[z]["parent"], "how": tree[z]["how"],
                          "bones": [x["name"] for x in zone_bones[z]]} for z in order},
            "contract": contract, "height": H}


def _resolve_joint(spec, bd, by_name, defaults, warns, errs):
    kind = bd.get("kind") or "inner"
    if kind in ("root", "rests_on", "loose"):
        base = {"type": "fixed"}
    elif kind == "inner":
        base = dict(defaults.get("flow") or {"type": "fixed"})
    else:
        base = dict(defaults.get(kind) or defaults.get("flow") or {"type": "fixed"})
    if kind not in ("root", "rests_on", "loose"):
        if bd.get("conn_joint"):
            base = _merge(base, bd["conn_joint"])
        if bd.get("decl_joint"):
            base = _merge(base, bd["decl_joint"])
        elif bd.get("source") is None and bd.get("decl_joint") is None and bd["declared"] and kind == "inner":
            pass
    keys = [bd.get("anchor"), bd["name"], bd["zone"] if not bd["declared"] else None]
    src = bd.get("source")
    if src:
        keys.append(src)
    over, key, mirrored = _joint_entry(spec, keys)
    if over is not None:
        if mirrored:
            over = _mirror_axis(over)
        base = _merge(base, over)
    j = dict(base)
    t = j.get("type", "fixed")
    if t not in JOINT_TYPES:
        errs.append(f"{bd['name']}: joint type '{t}' unknown")
        j = {"type": "fixed"}
        t = "fixed"
    d = _norm(_sub(bd["tail"], bd["head"]))
    if t == "hinge":
        if j.get("axis") is None:
            par = by_name.get(bd["parent"])
            pd = _norm(_sub(par["tail"], par["head"])) if par else [0, 0, 1]
            n = _cross(pd, d)
            ang = math.degrees(math.asin(min(1.0, _len(n)))) if _len(n) > 0 else 0.0
            if ang < 5.0:
                errs.append(f"{bd['name']}: hinge has no axis and its bone is nearly parallel to its parent "
                            f"({ang:.1f} deg); give the axis (ctx.bone(..., axis=...) or rig.joints)")
                n = _cross(d, [0, 0, 1]) if abs(d[2]) < 0.95 else _cross(d, [1, 0, 0])
            j["axis"] = _r(_norm(n), 6)
            j["axis_from"] = "plane"
        hd = defaults.get("hinge") or {"min": -60, "max": 60}
        j.setdefault("min", hd.get("min", -60))
        j.setdefault("max", hd.get("max", 60))
        if float(j["min"]) >= float(j["max"]):
            errs.append(f"{bd['name']}: hinge min {j['min']} >= max {j['max']}")
        if abs(float(j["min"])) > 180 or abs(float(j["max"])) > 180:
            errs.append(f"{bd['name']}: hinge limits outside -180..180")
    elif t == "ball":
        bdft = defaults.get("branch") if (defaults.get("branch") or {}).get("type") == "ball" else {"swing": 30, "twist": 15}
        j.setdefault("swing", bdft.get("swing", 30))
        j.setdefault("twist", bdft.get("twist", 0))
    elif t in ("slide", "spin"):
        if j.get("axis") is None:
            j["axis"] = _r(d, 6)
        if t == "slide":
            L = _len(_sub(bd["tail"], bd["head"]))
            j.setdefault("min", 0.0)
            j.setdefault("max", round(0.5 * L, 4))
    if j.get("axis") is not None:
        a = _norm(j["axis"])
        if _len(a) < 1e-9:
            errs.append(f"{bd['name']}: joint axis has zero length")
            a = d
        j["axis"] = _r(a, 6)
    if key:
        j["from"] = f"rig.joints.{key}" + (" (mirrored)" if mirrored else "")
    return j


# ---------------------------------------------------------------- text
def joint_text(j):
    t = j.get("type", "fixed")
    if t == "hinge":
        return f"hinge {j['min']:g}..{j['max']:g} deg axis ({j['axis'][0]:.2f},{j['axis'][1]:.2f},{j['axis'][2]:.2f})"
    if t == "ball":
        return f"ball swing {j['swing']:g} twist {j['twist']:g}"
    if t == "slide":
        return f"slide {j['min']:g}..{j['max']:g} m"
    if t == "spin":
        return "spin"
    return "fixed"


def tree_text(plan):
    kids = {}
    for b in plan["bones"]:
        kids.setdefault(b["parent"], []).append(b)
    lines = []

    def walk(b, depth):
        lab = b["name"]
        extra = joint_text(b["joint"]) if b["parent"] else "floor centre"
        if b.get("anchor"):
            extra += f"  @ {b['anchor']}"
        lines.append("  " * depth + f"{lab}  [{extra}]")
        for c in kids.get(b["name"], []):
            walk(c, depth + 1)

    walk(plan["bones"][0], 0)
    return lines


def validate_rig(spec, model_dir=None):
    """(errors, warnings) for the rig block and the joints it implies (used by `validate`)."""
    errs, warns = [], []
    rb = spec.get("rig")
    if rb is None:
        return errs, warns
    if not isinstance(rb, dict):
        return ["rig: must be an object"], warns
    if rb.get("mode", "auto") not in ("auto", "rigid", "skinned", "off"):
        errs.append(f"rig.mode '{rb.get('mode')}': use auto, rigid, skinned or off")
    byid = S.zones_by_id(spec)
    if rb.get("root") and rb["root"] not in byid:
        errs.append(f"rig.root: no zone '{rb['root']}'")
    all_anchors = set()
    for z in S.leaves(spec):
        all_anchors |= set(leaf_anchors(spec, z["id"]))
    for k, j in (rb.get("joints") or {}).items():
        where = f"rig.joints.{k}"
        if not isinstance(j, dict):
            errs.append(f"{where}: must be an object")
            continue
        if ":" in k:
            if k.split(":", 1)[0] not in byid:
                errs.append(f"{where}: no zone '{k.split(':', 1)[0]}'")
        elif k not in all_anchors and k not in byid:
            errs.append(f"{where}: no anchor or zone named '{k}'")
        t = j.get("type")
        if t is not None and t not in JOINT_TYPES:
            errs.append(f"{where}: type '{t}' unknown ({', '.join(JOINT_TYPES)})")
        if "min" in j and "max" in j:
            try:
                if float(j["min"]) >= float(j["max"]):
                    errs.append(f"{where}: min {j['min']} >= max {j['max']}")
                if t in (None, "hinge") and (abs(float(j["min"])) > 180 or abs(float(j["max"])) > 180):
                    errs.append(f"{where}: limits outside -180..180 degrees")
            except (TypeError, ValueError):
                errs.append(f"{where}: min/max must be numbers")
        if "axis" in j:
            a = j["axis"]
            if not (isinstance(a, list) and len(a) == 3) or _len([float(c) for c in a]) < 1e-9:
                errs.append(f"{where}: axis must be [x, y, z] with non-zero length")
    for zid in (rb.get("bones") or {}):
        if zid not in byid:
            errs.append(f"rig.bones: no zone '{zid}'")
    if errs:
        return errs, warns
    try:
        plan = build_plan(spec, model_dir)
    except Exception as e:  # noqa: BLE001
        return [f"rig: could not build the plan: {e}"], warns
    errs += plan["errors"]
    warns += plan["warnings"]
    return errs, warns


def zone_contract(spec, zid, plan=None):
    """The rig part of a zone builder's contract (hm.py tasks): joints at this zone's anchors,
    the bones it should declare, how its parts bind by default. None when the model is not rigged."""
    if mode_of(spec) == "off":
        return None
    plan = plan or build_plan(spec, None, declared={})
    mine = set(S.zones_by_id(spec)[zid].get("anchors", {}))
    for anc in S.path_of(spec, zid):
        mine |= set(S.zones_by_id(spec)[anc].get("anchors", {}))
    joints = []
    for b in plan["bones"]:
        if b.get("anchor") in mine and b["zone"] != zid:
            j = b["joint"]
            joints.append({"anchor": b["anchor"], "child_zone": b["zone"], "parent_zone": b.get("parent_zone"),
                           "joint": j})
        elif b["zone"] == zid and b.get("anchor"):
            joints.append({"anchor": b["anchor"], "child_zone": zid, "parent_zone": b.get("parent_zone"),
                           "joint": b["joint"]})
    want = ((S.zones_by_id(spec)[zid].get("rig") or {}).get("bones")
            or (rig_block(spec).get("bones") or {}).get(zid) or [])
    mode = plan["mode"]
    return {"mode": mode, "bind_default": "skin for skins, rigid (ctx.on_bone) for hard parts" if mode == "skinned"
            else "rigid: every part follows one bone (ctx.on_bone)",
            "joints": joints, "bones": want,
            "guide": "references/rigging.md"}
