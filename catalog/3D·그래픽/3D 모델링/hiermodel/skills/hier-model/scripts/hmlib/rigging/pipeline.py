"""Rig an assembled model: plan -> assign -> weights -> armature + bind (runs in Blender).

    res = rig_model(spec, model_dir, parts, bones_by_zone)
    res.report    counts, notes, rest drift, weight health
    res.kin, res.data ...   what posecheck needs
"""
import time

import bpy
import numpy as np
from mathutils.kdtree import KDTree

from . import plan as P
from . import assign as A
from . import weights as W
from . import armature as ARM
from .geom import mesh_arrays, transform
from .kin import Kin

TAG_KEYS = ("hm_bone", "hm_bind", "hm_bones", "hm_aim_bone", "hm_aim_at", "hm_aim_pivot")


class Part:
    __slots__ = ("name", "ob", "zone", "stage", "V", "F", "bind", "bone", "bi", "idx", "w", "rec", "kind", "wfn")


class RigResult:
    pass


def _tags(ob):
    t = {}
    for k in TAG_KEYS:
        v = ob.get(k)
        if v is not None:
            t[k] = list(v) if k in ("hm_aim_at", "hm_aim_pivot") else v
    return t


def rig_model(spec, model_dir, parts, bones_by_zone=None, mode=None, log=print):
    t0 = time.time()
    plan = P.build_plan(spec, model_dir, declared=bones_by_zone)
    if mode:
        plan["mode"] = mode
    if plan["mode"] == "off":
        plan["mode"] = "rigid"
    res = RigResult()
    res.plan = plan
    rep = {"mode": plan["mode"], "bones": len(plan["bones"]), "plan_warnings": plan["warnings"],
           "errors": list(plan["errors"]), "notes": []}
    res.report = rep
    if plan["errors"]:
        return res
    meshes = [ob for ob in parts if ob.type == "MESH" and ob.data is not None]
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    arrays = {ob.name: mesh_arrays(ob, dg) for ob in meshes}
    items = [(ob.name, ob.get("hm_zone", ""), _tags(ob)) for ob in meshes]
    # finish parts that are not tagged follow whatever they lie on (below)
    finish = {ob.name for ob in meshes if ob.get("hm_stage") == "finish"}
    assignment, notes = A.assign([it for it in items if it[0] not in finish or it[2]], plan, plan["mode"],
                                 lambda n: arrays[n][0])
    rep["notes"] += notes
    bi = A.bone_index(plan)

    # weights of everything already decided, to hand on to finish layers
    if finish:
        _assign_finish(finish, items, arrays, assignment, plan, bi)

    # section radius at each joint, from the parts riding on the two bones
    vb = {}
    for n, a in assignment.items():
        V = arrays[n][0]
        if len(V) > 400:
            V = V[:: len(V) // 400]
        vb.setdefault(a["bone"], []).append(V)
    vb = {k: np.concatenate(v) for k, v in vb.items()}
    joint_r = W.joint_radii(plan, vb)

    by_name = {ob.name: ob for ob in meshes}
    skin_names = [n for n, a in assignment.items() if a["bind"] in ("skin", "flex")]
    ARM.prepare_skin([by_name[n] for n in skin_names])
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for n in skin_names:
        arrays[n] = mesh_arrays(by_name[n], dg)
    wts, wfns = {}, {}
    for n in skin_names:
        a = assignment[n]
        V = arrays[n][0]
        ob = by_name[n]
        if a.get("transfer") is not None:
            fn = a.pop("transfer_fn")
        elif ob.get("hm_limb") is not None and a["bind"] == "skin" and a["bone"]:
            l = list(ob["hm_limb"])
            r = list(ob.get("hm_limb_r") or [0.05, 0.05])
            fn = (lambda bone, l, r: lambda X: W.limb(X, plan, bone, l[:3], l[3:], max(1e-3, r[0]),
                                                       max(1e-3, r[1])))(a["bone"], l, r)
        elif a["bind"] == "flex":
            fn = (lambda bones: lambda X: W.flex(X, plan, bones, joint_r))(a["bones"])
        else:
            fn = (lambda bones: lambda X: W.segment(X, plan, bones, joint_r))(a["bones"])
        wts[n] = fn(V)
        wfns[n] = fn
        a.pop("transfer_fn", None)
    for n in list(assignment):
        assignment[n].pop("transfer_fn", None)

    # the armature, then bind
    coll = bpy.data.collections.new("hm_rig")
    bpy.context.scene.collection.children.link(coll)
    before = {n: by_name[n].matrix_world.copy() for n in assignment}
    arm = ARM.build(plan, coll)
    ARM.bind(arm, {n: by_name[n] for n in assignment}, assignment, wts, plan)
    res.arm = arm

    # rest drift: rigid parts by their transform, skinned parts by their evaluated vertices
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    drift = 0.0
    for n, a in assignment.items():
        ob = by_name[n]
        if a["bind"] in ("skin", "flex"):
            V2 = mesh_arrays(ob, dg)[0]
            if len(V2) == len(arrays[n][0]):
                drift = max(drift, float(np.abs(V2 - arrays[n][0]).max()))
            else:
                rep["notes"].append(f"{n}: vertex count changed by binding")
        else:
            V = arrays[n][0]
            c = np.array([V.min(axis=0), V.max(axis=0)]) if len(V) else np.zeros((2, 3))
            M0 = np.array(before[n])
            M1 = np.array(ob.matrix_world)
            if a["bind"] == "aim":
                continue           # origin moved on purpose; the mesh moved with it (same world verts)
            loc = transform(np.linalg.inv(M0), c)
            drift = max(drift, float(np.abs(transform(M1, loc) - c).max()))
    rep["rest_drift_mm"] = round(drift * 1000, 4)

    # weight health
    worst, infl = 0.0, 0
    for n, (idx, w) in wts.items():
        s, k = W.health(idx, w)
        worst, infl = max(worst, s), max(infl, k)
    rep["weights"] = {"sum_error": round(worst, 6), "max_influences": infl}
    counts = {"rigid": 0, "skin": 0, "flex": 0, "aim": 0}
    for a in assignment.values():
        counts[a["bind"]] += 1
    rep["binds"] = counts
    rep["auto"] = sum(1 for a in assignment.values() if a["auto"])
    crossing = [n for n, a in assignment.items() if a["crossing"]]
    rep["crossing"] = crossing
    if crossing and plan["mode"] == "rigid":
        rep["notes"].append(f"{len(crossing)} rigid part(s) cross a joint (kept on the bone with most of the part): "
                            + ", ".join(crossing[:8]) + (" ..." if len(crossing) > 8 else ""))
    zb = sum(1 for b in plan["bones"][1:] if not b["declared"])
    rep["bone_summary"] = f"{len(plan['bones'])} bones (root, {zb} zone bones, " \
                          f"{len(plan['bones']) - 1 - zb} declared)"
    rep["seconds"] = round(time.time() - t0, 1)

    # what posecheck needs
    res.kin = Kin(plan)
    res.joint_r = joint_r
    res.parts = []
    for n, a in assignment.items():
        p = Part()
        p.name, p.ob, p.zone = n, by_name[n], by_name[n].get("hm_zone", "")
        p.stage = by_name[n].get("hm_stage", "")
        p.V, p.F = arrays[n]
        p.bind, p.bone, p.bi, p.rec = a["bind"], a["bone"], bi[a["bone"]], a
        p.kind = by_name[n].get("hm_kind", "")
        p.idx, p.w = wts.get(n, (None, None))
        p.wfn = wfns.get(n)
        res.parts.append(p)
    res.assignment = assignment
    res.weights = wts
    return res


def _assign_finish(finish, items, arrays, assignment, plan, bi):
    """Finish layers (coats, glazes, liquids, scatters) follow what they lie on: each vertex takes
    the weights of the nearest vertices of the parts already bound (inverse distance, 3 nearest);
    a layer that ends up on one bone is rigid on it."""
    src_pts, src_idx, src_w = [], [], []
    for n, a in assignment.items():
        V = arrays[n][0]
        if len(V) == 0:
            continue
        step = max(1, len(V) // 300)
        src_pts.append(V[::step])
        m = len(V[::step])
        ix = np.zeros((m, 4), np.int64)
        ix[:, 0] = bi[a["bone"]]
        ww = np.zeros((m, 4))
        ww[:, 0] = 1.0
        src_idx.append(ix)
        src_w.append(ww)
    if not src_pts:
        return
    S = np.concatenate(src_pts)
    SI = np.concatenate(src_idx)
    SW = np.concatenate(src_w)
    kd = KDTree(len(S))
    for i, p in enumerate(S):
        kd.insert(p, i)
    kd.balance()
    nb = len(plan["bones"])

    def transfer(V):
        acc = np.zeros((len(V), nb))
        for r, p in enumerate(V):
            hits = kd.find_n(p, 3)
            for (_, i, d) in hits:
                acc[r, SI[i]] += SW[i] / max(d, 1e-6)
        s = acc.sum(axis=1, keepdims=True)
        s[s == 0] = 1
        acc /= s
        cols = list(np.nonzero(acc.sum(axis=0))[0])
        return W._pack(acc[:, cols], cols)

    for n, zone, tags in items:
        if n not in finish or n in assignment:
            continue
        V = arrays[n][0]
        step = max(1, len(V) // 2000)
        idx, w = transfer(V[::step])
        share = np.zeros(nb)
        np.add.at(share, idx.ravel(), w.ravel())
        top = int(np.argmax(share))
        frac = share[top] / max(1e-9, share.sum())
        rec = {"bind": "rigid", "bone": plan["bones"][top]["name"], "bones": [], "auto": True,
               "crossing": False, "share": round(float(frac), 3)}
        if frac < A.RIGID_SHARE:
            rec["crossing"] = True
            if plan["mode"] == "skinned":
                rec.update(bind="skin", bones=[plan["bones"][k]["name"] for k in np.nonzero(share)[0]],
                           transfer=True, transfer_fn=transfer)
        assignment[n] = rec
