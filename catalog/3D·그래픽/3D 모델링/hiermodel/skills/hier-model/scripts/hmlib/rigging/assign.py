"""Which bone(s) each part follows, and how (rigid / skin / flex / aim).

Explicit tags from zone code win (ctx.on_bone, ctx.bind, D.piston bones=). A part with no tag
follows the bone of its own zone whose segment is nearest to (at least 95% of) its vertices; a part
split between bones "crosses a joint": skinned in a skinned rig, reported (and kept rigid on the
bone with most of it) in a rigid rig, where it is usually a modelling slip.
"""
import numpy as np

from .geom import seg_dist

RIGID_SHARE = 0.95


def bone_index(plan):
    return {b["name"]: i for i, b in enumerate(plan["bones"])}


def neighbours(plan, name):
    """A bone, its parent and its children (the bones a skin bound to it may blend into)."""
    out = [name]
    for b in plan["bones"]:
        if b["name"] == name and b["parent"]:
            out.append(b["parent"])
        if b["parent"] == name:
            out.append(b["name"])
    return out


def zone_candidates(plan, zid):
    """Bones a part of zone zid may follow: the zone's bones, the bones they hang from in the
    parent zone, and the first bones of zones hanging from it."""
    z = plan["zones"].get(zid)
    if z is None:
        return [b["name"] for b in plan["bones"][1:]]
    own = list(z["bones"])
    ownset = set(own)
    extra = []
    for b in plan["bones"]:
        if b["name"] in ownset and b["parent"] and b["parent"] not in ownset and b["parent"] != "root":
            extra.append(b["parent"])
        elif b["parent"] in ownset and b["name"] not in ownset:
            extra.append(b["name"])
    return own + [e for e in dict.fromkeys(extra) if e not in ownset]


def nearest_bones(P, plan, names):
    idx = bone_index(plan)
    D = np.empty((len(P), len(names)))
    for k, n in enumerate(names):
        b = plan["bones"][idx[n]]
        D[:, k] = seg_dist(P, b["head"], b["tail"])[0]
    return D


def assign(parts, plan, mode, verts_of):
    """parts: list of (name, zone, tags dict). verts_of(name) -> world verts (N,3).
    Returns {name: {"bind", "bone", "bones", "auto", "crossing", "share"}} and notes."""
    idx = bone_index(plan)
    out, notes = {}, []
    for name, zone, tags in parts:
        bind = tags.get("hm_bind") or None
        bone = tags.get("hm_bone") or None
        bones = [b for b in (tags.get("hm_bones") or "").split(",") if b]
        if bone and bone not in idx:
            notes.append(f"{name}: bone '{bone}' is not in the rig; following the nearest bone instead")
            bone = None
        bones = [b for b in bones if b in idx]
        rec = {"bind": bind or "rigid", "bone": bone, "bones": bones, "auto": False, "crossing": False, "share": 1.0}
        if bind == "aim":
            ab = tags.get("hm_aim_bone")
            if not bone or ab not in idx:
                rec["bind"] = "rigid"
                notes.append(f"{name}: aim needs both bones in the rig; kept rigid")
            else:
                rec["aim_bone"] = ab
                rec["aim_at"] = list(tags.get("hm_aim_at"))
                rec["aim_pivot"] = list(tags.get("hm_aim_pivot"))
        if rec["bind"] in ("skin", "flex"):
            if not bones:
                bones = neighbours(plan, bone) if bone else zone_candidates(plan, zone)
            elif rec["bind"] == "skin":
                # a skin also blends into the bone its chain hangs from (the tail's base into the
                # pelvis), so the joint bends instead of the skin pivoting through the body
                have = set(bones)
                for b in list(bones):
                    par = plan["bones"][idx[b]]["parent"]
                    if par and par != "root" and par not in have:
                        bones.append(par)
                        have.add(par)
            rec["bones"] = bones
            if mode == "rigid" and rec["bind"] == "skin" and not tags.get("hm_bind_forced"):
                pass  # an explicit skin bind is honoured in a rigid rig too
            if bone is None:
                rec["bone"] = bones[0]
            out[name] = rec
            continue
        if bone:
            out[name] = rec
            continue
        # no tag: nearest bone of the zone's own bones (the bones of neighbouring zones are only
        # for skins to blend into; a body part next to a hip stays on the body)
        z = plan["zones"].get(zone)
        cands = list(z["bones"]) if z and z["bones"] else [b["name"] for b in plan["bones"][1:]]
        if len(cands) == 1:
            rec.update(bone=cands[0], auto=True)
            out[name] = rec
            continue
        P = verts_of(name)
        if len(P) == 0:
            rec.update(bone=cands[0], auto=True)
            out[name] = rec
            continue
        D = nearest_bones(P, plan, cands)
        near = np.argmin(D, axis=1)
        counts = np.bincount(near, minlength=len(cands))
        top = int(np.argmax(counts))
        share = counts[top] / len(P)
        rec.update(bone=cands[top], auto=True, share=round(float(share), 3))
        if share < RIGID_SHARE:
            rec["crossing"] = True
            if mode == "skinned":
                used = [cands[k] for k in np.nonzero(counts)[0]]
                rec.update(bind="skin", bones=list(dict.fromkeys(used + neighbours(plan, cands[top]))))
        out[name] = rec
    return out, notes
