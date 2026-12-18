"""The hm_rig armature and binding parts to it (runs in Blender).

rigid  object parented to its bone (parent_type BONE), world transform kept: the glb carries it
       as a child node of the bone's joint node, so shared meshes stay shared.
skin / flex
       own mesh (modifiers baked), one vertex group per bone, an Armature modifier first in the
       stack with use_deform_preserve_volume=False (linear blend skinning, as game engines do).
aim    rigid on its bone, origin moved to its pivot, Damped Track towards an empty that rides
       on the other bone; the glb gets extras.hm_aim on the part's node.
Joint data goes on the pose bones as custom properties (hm_joint), which the glTF exporter
writes to the joint nodes' extras: {"type", "axis" (glTF Y-up), "min", "max"} in radians/metres.
"""
import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .kin import armature_basis

NAME = "hm_rig"


def to_gltf(v):
    """Blender Z-up -> glTF Y-up."""
    return [round(float(v[0]), 6), round(float(v[2]), 6), round(-float(v[1]), 6)]


def joint_extras(j, d):
    t = j.get("type", "fixed")
    out = {"type": t}
    if t in ("hinge", "spin", "slide"):
        out["axis"] = to_gltf(j["axis"])
    if t == "hinge":
        out["min"] = round(math.radians(float(j["min"])), 6)
        out["max"] = round(math.radians(float(j["max"])), 6)
    elif t == "slide":
        out["min"], out["max"] = float(j["min"]), float(j["max"])
    elif t == "ball":
        out["axis"] = to_gltf(d)                    # twist axis = the bone
        out["swing"] = round(math.radians(float(j["swing"])), 6)
        out["twist"] = round(math.radians(float(j["twist"])), 6)
    return out


def build(plan, coll):
    """The armature object (at the origin), one bone per plan bone. A hinge bone's local X is
    turned onto its hinge axis (roll), so rotating it about X bends it like the joint."""
    arm = bpy.data.armatures.new(NAME)
    ob = bpy.data.objects.new(NAME, arm)
    coll.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for b in plan["bones"]:
        e = arm.edit_bones.new(b["name"])
        h, t = Vector(b["head"]), Vector(b["tail"])
        if (t - h).length < 1e-4:
            t = h + Vector((0, 0, 0.01))
        e.head, e.tail = h, t
        j = b["joint"]
        if j.get("axis") is not None and j.get("type") in ("hinge", "spin"):
            ax = Vector(j["axis"])
            y = (t - h).normalized()
            x = ax - y * ax.dot(y)
            if x.length > 1e-4:
                e.align_roll(x.normalized().cross(y))      # roll so that local X = hinge axis
        e.use_deform = b["name"] != "root"
        if b["parent"]:
            e.parent = eb[b["parent"]]
            e.use_connect = False
        eb[b["name"]] = e
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in plan["bones"]:
        pb = ob.pose.bones[b["name"]]
        pb.rotation_mode = "QUATERNION"
        d = np.asarray(b["tail"], float) - np.asarray(b["head"], float)
        pb["hm_joint"] = joint_extras(b["joint"], d)
        if b.get("zone"):
            pb["hm_zone"] = b["zone"]
    ob["hm_rig"] = json.dumps({"root_zone": plan["root_zone"], "mode": plan["mode"]})
    return ob


def _own_mesh(ob):
    if ob.data is not None and ob.data.users > 1:
        ob.data = ob.data.copy()


def _bake_modifiers(ob):
    if not len(ob.modifiers):
        return
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    new = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = new
    if old.users == 0:
        bpy.data.meshes.remove(old)


def prepare_skin(parts):
    """Skin/flex parts get their own mesh with modifiers baked, before weights are computed."""
    bpy.context.view_layer.update()
    for ob in parts:
        _own_mesh(ob)
        _bake_modifiers(ob)


def bind(arm, parts_by_name, assignment, weights, plan):
    """Parent rigid/aim parts to their bones and skin the rest. weights: {part: (idx, w)} over
    plan bone indices, in the order of the part's mesh vertices."""
    bpy.context.view_layer.update()
    saved = {n: ob.matrix_world.copy() for n, ob in parts_by_name.items()}
    names = [b["name"] for b in plan["bones"]]
    aims = []
    for n, ob in parts_by_name.items():
        a = assignment[n]
        if a["bind"] in ("skin", "flex"):
            ob.parent = arm
            ob.parent_type = "OBJECT"
            ob.vertex_groups.clear()
            idx, w = weights[n]
            groups = {}
            for bi in np.unique(idx[w > 0]):
                groups[int(bi)] = ob.vertex_groups.new(name=names[int(bi)])
            for k in range(idx.shape[1]):
                for bi, g in groups.items():
                    rows = np.nonzero((idx[:, k] == bi) & (w[:, k] > 0))[0]
                    if len(rows) == 0:
                        continue
                    # group the rows by weight value to keep the add() calls few
                    vals = np.round(w[rows, k], 6)
                    for val in np.unique(vals):
                        g.add([int(r) for r in rows[vals == val]], float(val), "REPLACE")
            md = ob.modifiers.new("hm_rig", "ARMATURE")
            md.object = arm
            md.use_deform_preserve_volume = False
            md.use_vertex_groups = True
            while ob.modifiers.find("hm_rig") > 0:
                _move_first(ob, "hm_rig")
        else:
            ob.parent = arm
            ob.parent_type = "BONE"
            ob.parent_bone = a["bone"]
            if a["bind"] == "aim":
                aims.append(n)
    bpy.context.view_layer.update()
    for n, ob in parts_by_name.items():
        ob.matrix_world = saved[n]
    bpy.context.view_layer.update()
    for n in aims:
        _aim(arm, parts_by_name[n], assignment[n])
    bpy.context.view_layer.update()


def _move_first(ob, name):
    i = ob.modifiers.find(name)
    if i > 0:
        ob.modifiers.move(i, 0)


def _aim(arm, ob, a):
    """Origin to the pivot, Damped Track along the local axis that points at the target, target
    = an empty riding on the other bone."""
    pivot, at = Vector(a["aim_pivot"]), Vector(a["aim_at"])
    _own_mesh(ob)
    mw = ob.matrix_world.copy()
    local_pivot = mw.inverted() @ pivot
    ob.data.transform(Matrix.Translation(-local_pivot))
    ob.matrix_world = mw @ Matrix.Translation(local_pivot)
    bpy.context.view_layer.update()
    d_local = (ob.matrix_world.inverted().to_3x3() @ (at - pivot)).normalized()
    axes = {"TRACK_X": Vector((1, 0, 0)), "TRACK_NEGATIVE_X": Vector((-1, 0, 0)),
            "TRACK_Y": Vector((0, 1, 0)), "TRACK_NEGATIVE_Y": Vector((0, -1, 0)),
            "TRACK_Z": Vector((0, 0, 1)), "TRACK_NEGATIVE_Z": Vector((0, 0, -1))}
    best = max(axes, key=lambda k: axes[k].dot(d_local))
    emp = bpy.data.objects.new(f"hm_aim_{ob.name}", None)
    for c in ob.users_collection[:1]:
        c.objects.link(emp)
    emp.empty_display_size = 0.02
    emp.parent = arm
    emp.parent_type = "BONE"
    emp.parent_bone = a["aim_bone"]
    bpy.context.view_layer.update()
    emp.matrix_world = Matrix.Translation(at)
    con = ob.constraints.new("DAMPED_TRACK")
    con.target = emp
    con.track_axis = best
    ob["hm_aim"] = {"pivot": to_gltf(pivot), "target": to_gltf(at), "target_bone": a["aim_bone"],
                    "bone": a["bone"], "axis": best.replace("TRACK_", "").replace("NEGATIVE_", "-").lower()}
    ob["hm_aim_empty"] = emp.name


def pose(arm, kin, values):
    """Set the armature pose from {bone: value} (see kin.py); None = rest."""
    W = {}
    for b in kin.bones:
        pb = arm.pose.bones[b["name"]]
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
    if values:
        for name, v in values.items():
            i = kin.index[name]
            D = kin.delta(i, v)
            rest = np.array(arm.data.bones[name].matrix_local)
            B = armature_basis(rest, D)
            pb = arm.pose.bones[name]
            M = Matrix([list(r) for r in B])
            pb.location = M.to_translation()
            pb.rotation_quaternion = M.to_quaternion()
            W[name] = D
    bpy.context.view_layer.update()
    return W


def normalize_weights(parts):
    """After --max-faces (decimation interpolates vertex groups): weights back to sum 1, at most
    4 per vertex. Returns the largest error found before fixing."""
    worst = 0.0
    for ob in parts:
        if ob.type != "MESH" or not ob.vertex_groups or ob.modifiers.find("hm_rig") < 0:
            continue
        for v in ob.data.vertices:
            gs = sorted(((g.weight, g.group) for g in v.groups), reverse=True)
            tot = sum(w for w, _ in gs[:4])
            worst = max(worst, abs(sum(w for w, _ in gs) - 1.0))
            for k, (w, gi) in enumerate(gs):
                vg = ob.vertex_groups[gi]
                if k >= 4 or tot <= 0:
                    vg.remove([v.index])
                else:
                    vg.add([v.index], w / tot, "REPLACE")
    return round(worst, 6)


def keyframe_poses(arm, kin, poses):
    """The pose-check poses as one action on the armature ("hm_pose_test"): frame 0 rest, then one
    pose per frame, so a glb carries them as a clip (assemble --rig-poses)."""
    arm.animation_data_create()
    act = bpy.data.actions.new("hm_pose_test")
    arm.animation_data.action = act
    frames = [("rest", {})] + list(poses)
    for f, (name, values) in enumerate(frames):
        pose(arm, kin, {k: (tuple(v) if isinstance(v, list) else v) for k, v in values.items()})
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
    pose(arm, kin, None)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, len(frames) - 1
    bpy.context.scene.frame_set(0)
    return len(frames)
