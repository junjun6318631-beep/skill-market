# Rigging and the pose check (0.15)

A built model can be given a skeleton, bound to it and exported for animation (glTF 2.0, Godot 4
first). Two ways of binding, chosen per model by `subject` (or `rig.mode`):

| mode | for | how parts follow |
|---|---|---|
| `rigid` | machines, mecha, vehicles (subject `machine`) | every part follows one bone unchanged; cables bend (`flex`), pistons telescope (`aim`) |
| `skinned` | creatures, characters | skins get vertex weights across the bones they span (max 4, sum 1); plates, claws, eyes stay rigid on one bone |

food, building and nature are not rigged unless model.json has a `rig` block (then rigid).

Nothing about rigging changes a zone's parts, so **joint limits and the `rig` block are not in
the zone hash**: changing them never rebuilds a zone. Bones declared in zone code are code, so
adding a `ctx.bone` rebuilds that zone (cheap) and is best put in the contract before dispatch.

## Commands

```
HM rig <dir> --tree                 bone tree, joint types and limits (no Blender; built zones' bones + spec)
HM rig <dir> --review               the bone review of every built zone (also printed by every build)
HM rig <dir>                        armature + binding + pose check, exports out/<name>_rig.glb
        [--mode auto|rigid|skinned] [--export glb,fbx,blend] [--render] [--no-posecheck] [--rig-poses]
HM posecheck <dir>                  standard poses; exit 1 when any fails (the only rig command that does)
        [--only zone,zone] [--joint name] [--poses single,global,random:8] [--rig-poses] [--limit 40]
HM assemble <dir> --rig [--rig-mode ..] [--rig-poses]    the normal assembly plus rig and check (warns only)
HM blueprint <dir> --rig            bones, joint dots and hinge axes on the blueprint (before building)
```

Reports: `out/rig.json`, `out/posecheck.json` (every pose, every failure with the parts and numbers),
`out/rig_review.json`. `--rig-poses` adds the animation clip `hm_pose_test` to the glb: frame 0 is
the rest pose, then one check pose per frame, so an engine can play through the joints.

## model.json `rig` block

```json
"rig": {
  "mode": "auto",                       // auto (subject default) | rigid | skinned | off
  "root": "torso",                      // zone the tree grows from (default: most connected zone)
  "joints": {                           // overrides, by anchor, bone ("zone:bone") or zone id
    "neck":            {"type": "ball", "swing": 25, "twist": 10},
    "leg_f_L:lower":   {"min": -30, "max": 40},
    "leg2_L:coxa":     {"swing": 4}
  },
  "defaults": {"hinge": {"type": "hinge", "min": 0, "max": 40}},   // per connection kind: flow, branch, hinge
  "bones": {"leg_f_L": ["upper", "lower", "foot"]},               // contract: bones a zone must declare
  "check": {"penetration_pct": 5, "joint_pct": 25, "total_pct": 0.5, "stretch": [0.7, 1.4],
            "stretch_share": 98, "rest_drift_mm": 0.01, "random_poses": 8, "seed": 1}
}
```

- A zone entry may carry its own `"rig": {"bones": [...]}` contract instead of `rig.bones`.
- A `_R` key with no entry of its own uses its `_L` entry, mirrored. Give `_L` only.
- Joint precedence: `rig.joints` > the bone's own declaration in zone code > the connection's
  `"joint"` > the subject's default for the connection kind (`flow`, `branch`, `hinge`).
- `validate` checks the block: unknown anchors or zones, min >= max, hinge limits outside ±180°,
  zero axis, unknown root, zones the tree cannot reach.

### How the tree is made

Leaf zones are nodes; edges are `connections` and anchors two zones share by name (head `neck` -
cephalothorax `neck`). The tree grows breadth-first from `rig.root`. A zone with no edge hangs
fixed from the zone it `rests_on`, else from the root bone. `root` sits at the floor centre.
A zone that declares no bone is one bone named after the zone (from the anchor it meets its parent
at, towards its box centre). Mirror zones get mirrored copies of their source's bones.

Bone names are `zone:bone` (`leg1_L:femur`). Godot's glTF importer turns `:` into `_` in skeleton
bone names (`leg1_L_femur`); node names and the extras keep the original.

## Zone code

```python
def build(ctx):
    hip, knee, ankle = ctx.anchor("hip_L"), (...), (...)
    upper = ctx.bone("upper", head=hip, tail=knee, joint="ball", swing=25, twist=10)
    lower = ctx.bone("lower", head=knee, tail=ankle, joint="hinge", axis=side, limits=(-30, 30))
    with ctx.on_bone("upper"):                   # parts made here follow `upper` (rigid)
        ctx.sphere(hip, 0.05)
    LimbSegment(...).build(ctx, bone="lower")    # a limb skin weighted along its own A..B
    skin = ctx.loft(...)
    ctx.bind(skin, "skin", bones=["upper", "lower"])
    ctx.bind(cable, "flex", bones=["upper", "lower"])
    D.piston(ctx, a, b, 0.02, bones=("upper", "lower"))   # housing aims at b, rod at a
```

API details are in `api.md` ("Rigging"). The rules that make a pose check pass:

1. **Put each bone's head on the real centre of rotation**: the hinge knuckle's axis, the centre
   of a ball joint's sphere. Everything else follows from that point.
2. **Leave room to move.** Neighbouring segments need a gap over the whole range of the joint. A
   ring of bolts round a hip interleaved with a collar on the next segment locks the joint.
3. **Finish joint ends round the pivot**: a sphere, cylinder or knuckle centred on the rotation
   centre keeps the two sides touching while it turns (no gap opens, nothing pokes through).
4. **A skin crossing a joint is one loft** with at least 4 cross-section rings within ± the joint
   radius of the pivot (LimbSegment `step=0.01` does this). Few rings fold and collapse when bent.
5. **Hard parts on a skin** (plates, spikes, eyes) go `with ctx.on_bone(...)` of the bone under
   them, and stay clear of the next joint by about the joint radius.
6. **Hinge axes**: give `axis=` for every hinge that is not obvious; the review warns when an axis
   is within 15° of its bone (that hinge would twist the bone, not bend it).
7. **Declare `_L` only**; mirror zones mirror the bones (head/tail X flipped, axis (x, -y, -z)).

### Joint types

| type | arguments | moves |
|---|---|---|
| `fixed` | - | not at all |
| `hinge` | `axis`, `limits=(min, max)` degrees | about `axis` (world, rest pose) |
| `ball` | `swing`, `twist` degrees | cone of half-angle `swing`, twist about the bone |
| `slide` | `axis`, `limits=(min, max)` metres | along `axis` |
| `spin` | `axis` | endless (wheels, rotors) |

### Typical limits (starting points; the pose check tells you what the geometry allows)

| joint | creature | machine |
|---|---|---|
| neck / head | ball 20-30, twist 10 | hinge ±30 or ball 15 |
| spine / tail segment | ball 12-15, twist 6-8 | fixed or ball 10 |
| shoulder / hip | ball 25-45, twist 10-20 | ball 5-15 when bolted in a ring, else 30 |
| elbow / knee | hinge 0..120 (lizard sprawl ±30) | hinge -25..30 per spider segment |
| wrist / ankle | hinge ±25-40 | hinge ±20-25 |
| jaw | hinge 0..35 | hinge 0..30 |
| wheel / rotor | - | spin |
| piston | - | aim (not a joint: follows the two bones) |

Subject defaults when nothing is declared: machine flow fixed, branch ball 45, hinge ±60;
creature and character flow ball 20/15, branch ball 60/30, hinge 0..35.

## Bone review (after every zone build)

Runs on its own at the end of `HM build`; it never changes the model. It warns about: joint-looking
parts (hinge, knuckle, socket, joint, pivot ...) with no bone head near them, zero-length bones, a
bone head touching no part, a first bone far from the anchor it should start at, hinge axes along
the bone, `_L`/`_R` bones in one zone with axes that are not mirrors, parts bound to more than one
bone, bones with no part on them, and bones missing against the contract. A zone with no bones gets
a list of its joint-looking parts as places where bones would go.

## Pose check

Poses: every movable joint alone at min, max and middle (hinge, slide), at ± swing on two axes and
± twist (ball), at 90/180/270° (spin) - "single"; all joints together at 90% of min and of max -
"global" (`all_min`, `all_max`); and `random_poses` random poses inside the limits with a fixed seed.

Each pose fails on:

| check | limit (default) |
|---|---|
| new penetration of one pair of parts | 5% of the smaller part's volume (25% within the joint radius of a joint between them) |
| new penetration over the whole model | 0.5% of all parts' volume |
| detached | 0: no part may lose contact with what it touched at rest |
| stretch (skins, flex) | 98% of edges within 0.7..1.4 of their rest length |
| rest drift (whole rig) | 0.01 mm between the bound and the unbound rest pose |
| weights (whole rig) | sum 1 ± 0.001, at most 4 bones per vertex |

How it measures: each part is voxelised once (cell = model height / 256, finer for small parts;
three axis scanlines, a cell is inside when two of three agree), posed by the rig's kinematics
(same numbers Blender evaluates: the report prints the largest difference, `Blender vs check`),
and counted inside another part only when it lies deeper than max(2 mm, 0.6 cell) below its
surface. Penetration already present at rest is subtracted. Contact = touching (BVH overlap) or
within max(2 mm, 0.2% of the model) at rest; parts on the same bone count as one.

Joint radius: the size of the joint's cross-section, the larger of two estimates from the
geometry: the 60th percentile distance from the pivot of vertices within 0.4 of the shorter bone's
length, and the 90th percentile distance from the child bone of its vertices between -15% and +30%
of its length (capped at the longer bone's length). It also sets how far skin weights blend.

Reading a failure line:

```
FAIL leg_f_L:lower hinge max (+100°): leg_f_L.lower_skin.0002: only 92.6% of edges stay within 0.7..1.4
FAIL neck:neck ball swing +a (70°): torso.trunk.0001 x neck.plate.0009 +82.3% of the smaller part (limit 5%)
```

Fix the geometry (rule 2, 3, 4 or 5 above) or the limit (`rig.joints`); changing a limit costs no
rebuild. Run `HM posecheck <dir> --only <zone>` (text only) while fixing one zone.

## Export

- glb: one armature `hm_rig`, one skin. Rigid parts are children of their bone nodes (shared meshes
  stay shared); skinned and flex parts carry JOINTS_0/WEIGHTS_0. Bones are exported in the rest
  pose. Node extras on each joint: `hm_joint` {type; axis in glTF Y-up (a ball's axis is its bone);
  hinge min/max in radians, slide min/max in metres, ball swing/twist in radians} and `hm_zone`.
  Piston parts carry `hm_aim` {bone, target_bone, pivot, target, axis}. Engines do not read
  extras by themselves; a Godot import plugin that turns them into limits is planned (phase 4).
- `--rig-poses`: the clip `hm_pose_test` (see above). `examples/quadruped/poses_preview.jpg` is the
  exported glb imported back into Blender and played at frames rest, all_min, all_max, random 1.
- fbx and blend: Blender's own exporters with the same armature (not checked by the selftest).

Not yet (later versions): the viewer's joint panel and failure highlighting, poses.png,
`posecheck --suggest-limits` and `--render`, reading the exported glb back to compare, muscle-field
and scatter weights for big creatures (dragon), Unity/Mixamo bone names, the Godot import plugin.
