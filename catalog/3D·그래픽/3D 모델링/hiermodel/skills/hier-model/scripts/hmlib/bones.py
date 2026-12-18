"""Bones declared by zone code (rigging, phase 1): ctx.bone, ctx.on_bone, ctx.bind.

    def build(ctx):
        hip = ctx.anchor("hip1_L")
        coxa = ctx.bone("coxa", head=hip, tail=knee, joint="ball", swing=40, twist=10)
        with ctx.on_bone(coxa):                 # parts made here follow the coxa bone (rigid)
            ctx.between(hip, knee, 0.05)
        femur = ctx.bone("femur", head=knee, tail=ankle, joint="hinge", axis=side, limits=(-30, 95))
        with ctx.on_bone(femur):
            ...
        ctx.bind(cable, "flex")                 # bends across the joints it spans

Bone names are "zone:bone" (leg1_L:femur); a zone that declares no bone is one bone named after
the zone. `parent` left out = the bone declared just before; the first bone of a zone (or
parent=None) hangs from the parent zone at the anchor it starts on. Joint types:
    fixed                         no motion
    hinge  axis, limits=(min,max) degrees, about `axis` (world, rest pose)
    ball   swing, twist           degrees: cone half-angle and twist about the bone
    slide  axis, limits=(min,max) metres along `axis`
    spin   axis                   endless rotation (wheels, rotors)
joint=None leaves the joint to model.json "rig.joints" or the subject's defaults.

Bind modes (ob["hm_bind"]):
    rigid  follows one bone unchanged (plates, bolts, shells; the default)
    skin   vertex weights across the bones it spans (loft skins, muscles)
    flex   like skin, blended widely across the bones it spans (cables, hoses)
    aim    rigid on one bone, turned to keep pointing at a point on another (piston body / rod)

Everything here only tags parts and records bones; the armature is made by `hm.py rig` /
`assemble --rig` (hmlib/rigging). Bones are saved next to the zone cache as <id>.bones.json.
"""
import math
import re

from mathutils import Matrix, Vector

JOINT_TYPES = ("fixed", "hinge", "ball", "slide", "spin")
BIND_MODES = ("rigid", "skin", "flex", "aim")
_NAME = re.compile(r"^[A-Za-z0-9_\-]+(~\d+)?$")
_AUTO = object()


class Bone:
    """A declared bone. str(bone) is its local name, bone.full its model-wide name."""
    __slots__ = ("name", "full", "head", "tail", "parent", "joint", "zone")

    def __init__(self, name, full, head, tail, parent, joint, zone):
        self.name, self.full, self.head, self.tail = name, full, tuple(head), tuple(tail)
        self.parent, self.joint, self.zone = parent, joint, zone

    def __str__(self):
        return self.name

    def __repr__(self):
        return f"Bone({self.full})"

    @property
    def length(self):
        return (Vector(self.tail) - Vector(self.head)).length

    def at(self, t):
        """Point at fraction t along the bone (0 = head, 1 = tail)."""
        return tuple(Vector(self.head).lerp(Vector(self.tail), t))

    def to_dict(self):
        return {"name": self.full, "zone": self.zone, "head": [round(c, 6) for c in self.head],
                "tail": [round(c, 6) for c in self.tail], "parent": self.parent, "joint": self.joint}


def make_joint(joint, axis=None, limits=None, swing=None, twist=None, where=""):
    """Normalise a joint declaration to a dict (or None = default). Raises ValueError on nonsense."""
    if joint is None and axis is None and limits is None and swing is None and twist is None:
        return None
    if isinstance(joint, dict):
        j = dict(joint)
        t = j.get("type")
    else:
        t = joint or ("hinge" if limits is not None else "ball" if swing is not None else None)
        j = {"type": t}
        if axis is not None:
            j["axis"] = [float(c) for c in axis]
        if limits is not None:
            j["min"], j["max"] = float(limits[0]), float(limits[1])
        if swing is not None:
            j["swing"] = float(swing)
        if twist is not None:
            j["twist"] = float(twist)
    if t not in JOINT_TYPES:
        raise ValueError(f"{where}joint type '{t}' unknown; use one of {', '.join(JOINT_TYPES)}")
    if "axis" in j and j["axis"] is not None:
        a = Vector(j["axis"])
        if a.length < 1e-9:
            raise ValueError(f"{where}joint axis has zero length")
        j["axis"] = [round(c, 6) for c in a.normalized()]
    if "min" in j and "max" in j and float(j["min"]) >= float(j["max"]):
        raise ValueError(f"{where}joint limits min {j['min']} >= max {j['max']}")
    if t in ("hinge",) and ("min" in j) and (abs(float(j["min"])) > 180 or abs(float(j["max"])) > 180):
        raise ValueError(f"{where}hinge limits must be within -180..180 degrees")
    return j


def _full(ctx, name):
    s = str(name.full if isinstance(name, Bone) else name)
    return s if ":" in s else f"{ctx.id}:{s}"


def bone(ctx, name, head, tail, parent=_AUTO, joint=None, axis=None, limits=None, swing=None, twist=None):
    """Declare a bone from head to tail (world, rest pose). Returns a Bone.
    parent: a bone (or its name) of this zone or 'zone:bone'; left out = the previous bone of this
    zone (none yet = hang from the parent zone); None = hang from the parent zone."""
    name = str(name)
    if not _NAME.match(name):
        raise ValueError(f"bone name '{name}': use letters, digits, _ or - (no '.' or ':')")
    full = f"{ctx.id}:{name}"
    if full in ctx._bones:
        raise ValueError(f"bone '{name}' declared twice in zone '{ctx.id}'")
    if parent is _AUTO:
        par = ctx._bone_order[-1] if ctx._bone_order else None
    elif parent is None or parent == "":
        par = None
    else:
        par = _full(ctx, parent)
        if par.split(":", 1)[0] == ctx.id and par not in ctx._bones:
            raise ValueError(f"bone '{name}': parent '{parent}' is not declared (yet) in zone '{ctx.id}'")
    j = make_joint(joint, axis, limits, swing, twist, where=f"bone '{name}': ")
    b = Bone(name, full, tuple(float(c) for c in head), tuple(float(c) for c in tail), par, j, ctx.id)
    ctx._bones[full] = b
    ctx._bone_order.append(full)
    for g in ctx._bone_groups:
        g.append(full)
    return b


class _OnBone:
    def __init__(self, ctx, name, mode):
        self.ctx, self.name, self.mode = ctx, name, mode

    def __enter__(self):
        self._before = set(id(p) for p in self.ctx.parts)
        return self.ctx._bones.get(self.name)

    def __exit__(self, *exc):
        for p in self.ctx.parts:
            if id(p) in self._before:
                continue
            try:
                if p.get("hm_bone"):
                    continue          # a nested on_bone / bind already decided
                p["hm_bone"] = self.name
                if self.mode and not p.get("hm_bind"):
                    p["hm_bind"] = self.mode
            except ReferenceError:
                continue
        return False


def on_bone(ctx, name, mode=None):
    """Parts made inside the `with` block follow this bone (rigid unless mode='skin'/'flex')."""
    full = _full(ctx, name)
    if full.split(":", 1)[0] == ctx.id and full not in ctx._bones:
        raise ValueError(f"on_bone('{name}'): no such bone in zone '{ctx.id}' (declare it with ctx.bone first)")
    if mode is not None and mode not in BIND_MODES:
        raise ValueError(f"on_bone mode '{mode}' unknown; use one of {', '.join(BIND_MODES)}")
    return _OnBone(ctx, full, mode)


def _as_list(parts):
    if parts is None:
        return []
    if hasattr(parts, "matrix_world"):
        return [parts]
    return list(parts)


def bind(ctx, parts, mode="rigid", bone=None, to=None, at=None, pivot=None, bones=None):
    """Say how parts follow the skeleton.
        ctx.bind(plate, "rigid", bone="femur")
        ctx.bind(skin, "skin")                         weights from the bones near it
        ctx.bind(cable, "flex", bones=["femur", "tibia"])
        ctx.bind(body, "aim", bone="femur", to="tibia", pivot=a, at=b)   (D.piston does this)
    """
    if mode not in BIND_MODES:
        raise ValueError(f"bind mode '{mode}' unknown; use one of {', '.join(BIND_MODES)}")
    obs = _as_list(parts)
    for ob in obs:
        ob["hm_bind"] = mode
        if bone is not None:
            ob["hm_bone"] = _full(ctx, bone)
        if bones:
            ob["hm_bones"] = ",".join(_full(ctx, b) for b in bones)
        if mode == "aim":
            if bone is None or to is None or at is None or pivot is None:
                raise ValueError("bind(..., 'aim') needs bone=, to=, pivot= and at=")
            ob["hm_aim_bone"] = _full(ctx, to)
            ob["hm_aim_at"] = [float(c) for c in at]
            ob["hm_aim_pivot"] = [float(c) for c in pivot]
    return obs


# ---------------------------------------------------------------- copies (ctx.copy / array / radial)

def _base_name(full):
    return re.sub(r"~\d+$", "", full)


def copy_bones(ctx, src_parts, new_parts, M, extra=()):
    """Called by ctx.copy: duplicate the bones the copied parts use (and those declared inside a
    copied group) with the same transform M, named bone~1, bone~2 ..., and retag the copies.
    Returns the new bone names."""
    used = []
    for ob in src_parts:
        for key in ("hm_bone", "hm_aim_bone"):
            n = ob.get(key)
            if n and n in ctx._bones and n not in used:
                used.append(n)
        for n in (ob.get("hm_bones") or "").split(","):
            if n and n in ctx._bones and n not in used:
                used.append(n)
    for n in extra:
        if n in ctx._bones and n not in used:
            used.append(n)
    if not used:
        return []
    used.sort(key=lambda n: ctx._bone_order.index(n))
    R = M.to_3x3()
    det = R.determinant()
    Rn = R.normalized()
    mapping = {}
    for n in used:
        base = _base_name(n)
        k = ctx._bone_copies.get(base, 0) + 1
        ctx._bone_copies[base] = k
        mapping[n] = f"{base}~{k}"
    out = []
    for n in used:
        b = ctx._bones[n]
        j = None
        if b.joint is not None:
            j = dict(b.joint)
            if j.get("axis") is not None:
                a = Rn @ Vector(j["axis"])
                if det < 0:
                    a = -a
                j["axis"] = [round(c, 6) for c in a.normalized()]
        par = mapping.get(b.parent, b.parent)
        nm = mapping[n]
        nb = Bone(nm.split(":", 1)[1], nm, tuple(M @ Vector(b.head)), tuple(M @ Vector(b.tail)), par, j, ctx.id)
        ctx._bones[nm] = nb
        ctx._bone_order.append(nm)
        for g in ctx._bone_groups:
            g.append(nm)
        out.append(nm)
    for ob in new_parts:
        for key in ("hm_bone", "hm_aim_bone"):
            n = ob.get(key)
            if n in mapping:
                ob[key] = mapping[n]
        if ob.get("hm_bones"):
            ob["hm_bones"] = ",".join(mapping.get(n, n) for n in ob["hm_bones"].split(","))
        for key in ("hm_aim_at", "hm_aim_pivot"):
            if ob.get(key) is not None:
                ob[key] = [float(c) for c in (M @ Vector(tuple(ob[key])))]
    return out


# ---------------------------------------------------------------- mirror zones

_FLIP = Matrix.Diagonal((-1, 1, 1, 1))


def _swap(name):
    for a, b in (("_L", "_R"), ("_R", "_L")):
        if name.endswith(a):
            return name[: -len(a)] + b
    return name


def mirror_name(full, target_zone):
    """leg1_L:femur -> leg1_R:femur; a source zone without a side suffix -> target:zone_bone."""
    z, b = full.split(":", 1)
    base, suffix = re.match(r"^(.*?)(~\d+)?$", b).groups()
    b2 = _swap(base) + (suffix or "")
    z2 = _swap(z)
    if z2 == z:
        return f"{target_zone}:{z}_{b2}" if z != target_zone else f"{target_zone}:{b2}"
    return f"{z2}:{b2}"


def mirror_bones(bones, target_zone):
    """Mirror bone dicts (from bones.json) across X for a mirror zone: head/tail X negated, axes
    turned as pseudovectors (x, -y, -z) so the same limits move symmetrically, _L/_R swapped.
    Returns (new bone dicts, {old name: new name})."""
    mapping = {b["name"]: mirror_name(b["name"], target_zone) for b in bones}
    out = []
    for b in bones:
        j = None
        if b.get("joint"):
            j = dict(b["joint"])
            if j.get("axis") is not None:
                x, y, z = j["axis"]
                j["axis"] = [x, -y, -z]
        out.append({"name": mapping[b["name"]], "zone": target_zone,
                    "head": [-b["head"][0], b["head"][1], b["head"][2]],
                    "tail": [-b["tail"][0], b["tail"][1], b["tail"][2]],
                    "parent": mapping.get(b.get("parent"), b.get("parent")) if b.get("parent") else None,
                    "joint": j, "source": b["name"]})
    return out, mapping


def mirror_part_tags(src, dst, mapping, target_zone):
    """Copy the rig tags of a part onto its mirror copy."""
    for key in ("hm_bone", "hm_aim_bone"):
        n = src.get(key)
        if n:
            dst[key] = mapping.get(n) or mirror_name(n, target_zone)
    if src.get("hm_bones"):
        dst["hm_bones"] = ",".join(mapping.get(n) or mirror_name(n, target_zone) for n in src["hm_bones"].split(","))
    if src.get("hm_bind"):
        dst["hm_bind"] = src["hm_bind"]
    for key in ("hm_aim_at", "hm_aim_pivot"):
        if src.get(key) is not None:
            p = list(src[key])
            dst[key] = [-p[0], p[1], p[2]]


# ---------------------------------------------------------------- install

def _bones_list(ctx):
    return [ctx._bones[n] for n in ctx._bone_order]


def install(cls):
    orig_init = cls.__init__

    def __init__(self, *a, **k):
        orig_init(self, *a, **k)
        self._bones = {}
        self._bone_order = []
        self._bone_copies = {}
        self._bone_groups = []

    cls.__init__ = __init__
    cls.bone = bone
    cls.on_bone = on_bone
    cls.bind = bind
    cls.bones = property(_bones_list)
