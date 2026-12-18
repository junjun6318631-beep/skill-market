"""Bones review: run once at the end of every zone build (and by `hm.py rig <dir> --review`).
It never changes the model; it leaves warnings for the zone builder to fix once:

    missing joint   a joint-looking part (knee_ball, hinge knuckles, hip_collar, socket, pin ...)
                    with no bone head within 2 cm of it
    odd position    a bone head that touches no part (nearest part surface > 2 cm away), or the
                    first bone of a zone more than 1 cm from the anchor it starts on
    axis            a hinge axis within 15 deg of its own bone (it would twist, not bend); a
                    _L/_R pair in one zone whose axes break the (x, -y, -z) mirror rule
    unbound / empty parts that follow no bone (they go to the nearest bone of the zone), bones
                    with no part on them, zero-length bones
    contract        the zone's rig.bones list (model.json) against the bones actually declared
A zone without ctx.bone is one bone; the review then lists the joint-looking parts it saw, as
places where bones would go.
"""
import json
import math
import os
import re

import numpy as np

JOINT_WORDS = ("knee", "elbow", "hinge", "knuckle", "joint", "socket", "collar", "ball", "pin",
               "hip", "shoulder", "ankle", "wrist", "axle", "pivot", "swivel")
NEAR = 0.02          # 2 cm
ANCHOR_TOL = 0.01    # 1 cm
AXIS_MIN_DEG = 15.0


def _base(name):
    return re.sub(r"(\.\d{3,4})+$", "", name).split(".")[-1].lower()


NOT_JOINT = ("piston", "bolt", "rivet", "guard", "eye")


def joint_like(name):
    """Whole words of the part's name: knee_ball, hip_collar, hinge_knuckle (not spine, piston_collar)."""
    toks = [t for t in re.split(r"[_\-\s]+", _base(name)) if t]
    if any(t.startswith(n) for t in toks for n in NOT_JOINT):
        return False
    return any(t == w or (t.startswith(w) and len(t) <= len(w) + 2) for t in toks for w in JOINT_WORDS)


def _bbox_dist(p, lo, hi):
    d = np.maximum(np.maximum(lo - p, 0.0), p - hi)
    return float(np.linalg.norm(d))


def _ang(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na < 1e-12 or nb < 1e-12:
        return 90.0
    return math.degrees(math.acos(min(1.0, abs(float(a @ b)) / (na * nb))))


def contract_of(spec, zid):
    z = next((z for z in spec.get("zones", []) if z["id"] == zid), {})
    c = (z.get("rig") or {}).get("bones")
    if c is None:
        c = ((spec.get("rig") or {}).get("bones") or {}).get(zid)
    return c


def review_zone(spec, zid, bones, parts, anchors, verts_of=None, all_anchors=None):
    """bones: dicts as saved (name 'zone:bone', head, tail, parent, joint); parts: Blender objects
    of the zone; anchors {name: xyz}: where the zone meets its parent zone (its first bone starts
    there; empty for the root zone); all_anchors: every anchor of the zone (joint-looking parts on
    them are the joints between zones, not missing bones); verts_of(ob) -> (N,3) world verts.
    Returns {"zone", "bones", "ok", "warn", "warnings": [{"bone"/"part", "kind", "text"}], ...}."""
    warns = []
    names = [b["name"] for b in bones]
    short = {b["name"]: b["name"].split(":", 1)[-1] for b in bones}
    boxes = []
    for ob in parts:
        if ob.type != "MESH":
            continue
        V = verts_of(ob) if verts_of else None
        if V is None or len(V) == 0:
            continue
        boxes.append((ob, V, V.min(axis=0), V.max(axis=0)))
    bad = set()

    def w(kind, text, bone=None, part=None):
        warns.append({"kind": kind, "bone": bone, "part": part, "text": text})
        if bone:
            bad.add(bone)

    zone_joints = [np.asarray(p, float) for p in (all_anchors or anchors or {}).values()]
    joint_parts = [(ob, lo, hi) for ob, V, lo, hi in boxes if joint_like(ob.name)
                   and not any(_bbox_dist(p, lo, hi) <= NEAR for p in zone_joints)]
    if not bones:
        out = {"zone": zid, "bones": 0, "ok": 0, "warn": 0, "warnings": [],
               "note": "no ctx.bone: the zone moves as one bone"}
        if joint_parts:
            out["joint_parts"] = [{"part": ob.name, "at": [round(float(c), 3) for c in (lo + hi) / 2]}
                                  for ob, lo, hi in joint_parts[:24]]
            out["note"] += f"; {len(joint_parts)} joint-looking part(s) suggest where bones would go"
        c = contract_of(spec, zid)
        if c:
            out["warnings"].append({"kind": "contract", "bone": None, "part": None,
                                    "text": f"rig.bones lists {', '.join(c)} but the zone declares no bone"})
            out["warn"] = 1
        return out

    heads = np.array([b["head"] for b in bones], float)
    # missing joints
    for ob, lo, hi in joint_parts:
        d = min(_bbox_dist(h, lo, hi) for h in heads)
        if d > NEAR:
            c = (lo + hi) / 2
            w("missing_joint", f"{ob.name} looks like a joint but no bone starts within 2 cm of it "
                               f"(nearest {d * 100:.1f} cm; it is at {tuple(round(float(x), 3) for x in c)})",
              part=ob.name)
    # positions
    for b in bones:
        h = np.asarray(b["head"], float)
        L = float(np.linalg.norm(np.asarray(b["tail"], float) - h))
        if L < 1e-5:
            w("zero_length", f"{short[b['name']]}: head and tail are the same point", bone=b["name"])
        if boxes:
            d = min(_bbox_dist(h, lo, hi) for _, _, lo, hi in boxes)
            if d > NEAR:
                w("odd_position", f"{short[b['name']]}: its head touches no part ({d * 100:.1f} cm from the "
                                  f"nearest one)", bone=b["name"])
        if b.get("parent") is None and anchors:
            da = min(float(np.linalg.norm(h - np.asarray(a, float))) for a in anchors.values())
            if da > ANCHOR_TOL:
                an = min(anchors, key=lambda k: np.linalg.norm(h - np.asarray(anchors[k], float)))
                w("anchor", f"{short[b['name']]}: the zone's first bone starts {da * 100:.1f} cm from anchor "
                            f"'{an}' (put its head on the anchor)", bone=b["name"])
        j = b.get("joint") or {}
        if j.get("type") == "hinge" and j.get("axis") is not None and L > 1e-5:
            a = _ang(j["axis"], np.asarray(b["tail"], float) - h)
            if a < AXIS_MIN_DEG:
                w("axis", f"{short[b['name']]}: hinge axis is {a:.0f} deg from the bone itself, so it would "
                          f"twist rather than bend (give the axis across the bend plane)", bone=b["name"])
    # mirror pairs inside one zone
    for b in bones:
        n = short[b["name"]]
        if not n.endswith("_L"):
            continue
        twin = next((x for x in bones if short[x["name"]] == n[:-2] + "_R"), None)
        if twin is None:
            continue
        ja, jb = b.get("joint") or {}, twin.get("joint") or {}
        if ja.get("axis") is not None and jb.get("axis") is not None:
            ax = ja["axis"]
            want = (ax[0], -ax[1], -ax[2])
            if _ang(want, jb["axis"]) > 5.0 or float(np.dot(want, jb["axis"])) < 0:
                w("mirror_axis", f"{n} / {n[:-2]}_R: axes break the mirror rule (x, -y, -z); limits will not "
                                 f"move the two sides alike", bone=twin["name"])
    # bound parts and empty bones
    used = {}
    unbound = []
    for ob, V, lo, hi in boxes:
        bn = ob.get("hm_bone")
        bs = [x for x in (ob.get("hm_bones") or "").split(",") if x]
        if bn:
            used[bn] = used.get(bn, 0) + 1
        for x in bs:
            used[x] = used.get(x, 0) + 1
        if not bn and not bs and not ob.get("hm_bind"):
            unbound.append(ob.name)
    if unbound and len(bones) > 1:
        w("unbound", f"{len(unbound)} part(s) follow no bone and will go to the nearest bone of the zone: "
                     + ", ".join(unbound[:6]) + (" ..." if len(unbound) > 6 else ""))
    for b in bones:
        if not used.get(b["name"]) and not (unbound and len(bones) == 1):
            near_auto = False
            if unbound:
                # an untagged part whose bbox holds the bone's middle will ride it: not empty
                m = (np.asarray(b["head"], float) + np.asarray(b["tail"], float)) / 2
                near_auto = any(_bbox_dist(m, lo, hi) < NEAR for ob, V, lo, hi in boxes if ob.name in unbound)
            if not near_auto:
                w("empty", f"{short[b['name']]}: no part is bound to it", bone=b["name"])
    # contract
    c = contract_of(spec, zid)
    if c is not None:
        have = {short[n] for n in names}
        want = set(c)
        if have != want:
            miss, extra = sorted(want - have), sorted(have - want)
            w("contract", "bones differ from rig.bones: " + "; ".join(
                ([f"missing {', '.join(miss)}"] if miss else []) + ([f"not in the contract {', '.join(extra)}"] if extra else [])))
    nb = len(bones)
    return {"zone": zid, "bones": nb, "ok": nb - len(bad & set(names)), "warn": len(warns), "warnings": warns}


def write(model_dir, zrep):
    """Merge one zone's review into out/rig_review.json."""
    p = os.path.join(model_dir, "out", "rig_review.json")
    data = {}
    if os.path.exists(p):
        try:
            with open(p) as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
    data.setdefault("zones", {})[zrep["zone"]] = zrep
    zs = data["zones"].values()
    data["ok"] = sum(z["ok"] for z in zs)
    data["warn"] = sum(z["warn"] for z in zs)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(data, f, indent=1)
    return p


def text(zrep):
    if not zrep.get("bones"):
        lines = [f"bones: none declared ({zrep.get('note', '')})"]
    else:
        lines = [f"bones review: {zrep['ok']} ok, {zrep['warn']} warn"]
    for x in zrep.get("warnings", []):
        lines.append("  warn " + x["text"])
    return lines
