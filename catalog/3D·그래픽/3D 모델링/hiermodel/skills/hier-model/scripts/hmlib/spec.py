"""Model spec (model.json) loading and validation.

Pure Python: no bpy import, so it is shared by hm.py (system Python) and the
Blender-side runner.

Conventions (all zones share them):
  * unit: metres, Z up
  * the model FACES -Y (the front camera looks from -Y toward +Y)
  * +X is the model's LEFT side; zone ids use _L (+X) / _R (-X)
"""
import json
import os

# physically plausible defaults: paint is a dielectric (metal 0) with an optional clear coat,
# bare metal uses measured reflectance, glass transmits and takes its tint from absorption
DEFAULT_PALETTE = {
    "primary":   {"color": [0.80, 0.12, 0.10], "metal": 0.0, "rough": 0.45, "ior": 1.5, "coat": 0.4, "coat_rough": 0.1},
    "secondary": {"color": [0.80, 0.80, 0.82], "metal": 0.0, "rough": 0.5, "ior": 1.5},
    "dark":      {"color": [0.05, 0.05, 0.055], "metal": 0.0, "rough": 0.6, "ior": 1.5},
    "metal":     {"color": [0.56, 0.57, 0.58], "metal": 1.0, "rough": 0.3},
    "accent":    {"color": [0.95, 0.70, 0.10], "metal": 0.0, "rough": 0.35, "ior": 1.5, "coat": 0.4, "coat_rough": 0.1},
    "rubber":    {"color": [0.03, 0.03, 0.03], "metal": 0.0, "rough": 0.85, "ior": 1.52},
    "glass":     {"color": [1.0, 1.0, 1.0], "metal": 0.0, "rough": 0.03, "ior": 1.586, "transmission": 1.0,
                  "absorb": [0.30, 0.70, 1.00], "absorb_dist": 0.006, "thickness": 0.004},
    "glow":      {"color": [0.20, 0.80, 1.00], "metal": 0.0, "rough": 0.3, "emit": 4.0},
}

# used when neither a preset nor the spec sets a value (the original hard-surface behaviour)
DEFAULT_STYLE = {
    "bevel": 0.01, "bevel_ratio": 0.12, "bevel_segments": 2, "detail_density": 1.0,
    "fastener_max_pct": None, "bare_check": True,
    "shape": {"flat": False, "max_verts": 0, "voxel": 0},
    "tiers": {"L": [3, 12], "M": [20, 40], "S": [50, 75]},
    "render": {"world": [0.30, 0.32, 0.36], "light": "STUDIO", "outline": True, "cavity": True, "specular": True},
}

LEAF_SOFT_MAX = 250   # a leaf over this many parts should usually be split
TOL = 0.05            # bbox containment tolerance, fraction of the parent size


class SpecError(Exception):
    pass


def srgb_to_linear(c):
    c = max(0.0, min(1.0, float(c)))
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def parse_color(v):
    """'#rrggbb' (sRGB, as in colour pickers) or [r, g, b] (linear, 0-1) -> linear [r, g, b]."""
    if isinstance(v, str):
        h = v.strip().lstrip("#")
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        if len(h) != 6:
            raise SpecError(f"bad colour {v!r}: use '#rrggbb' or [r, g, b]")
        return [round(srgb_to_linear(int(h[i:i + 2], 16) / 255), 4) for i in (0, 2, 4)]
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        return [float(x) for x in v[:3]]
    raise SpecError(f"bad colour {v!r}: use '#rrggbb' or [r, g, b]")


def _mat_entry(v, base=None):
    """Palette value -> material dict.

    A bare colour keeps the base entry's other fields. {"material": "<library name>", ...} starts
    from that physical material (hmlib/materials.py) and then applies the entry's own fields."""
    from . import materials as M
    d = dict(base or {})
    if isinstance(v, dict):
        if v.get("material"):
            lib = M.get(v["material"])
            if lib is None:
                d["_unknown_material"] = v["material"]
            else:
                # a library material replaces the physical layer of the base, keeps nothing stale
                d = {k: (list(x) if isinstance(x, list) else x) for k, x in lib.items() if k not in ("ko", "use")}
        d.update(v)
    else:
        d["color"] = v
    d["color"] = parse_color(d.get("color", [0.5, 0.5, 0.5]))
    if d.get("absorb") is not None:
        d["absorb"] = parse_color(d["absorb"])
    return d


STYLE_KEYS = ("bevel", "bevel_ratio", "bevel_segments", "detail_density", "fastener_max_pct", "bare_check")


def resolve_style(style_in, preset_override=None):
    """Merge DEFAULT_PALETTE <- preset <- the spec's own style block.

    preset_override (from `--preset`) tries another look on an existing model: it replaces the
    spec's preset and ignores the spec's own palette/bevel/shape/language so the preset shows as is."""
    from . import styles as ST
    st = dict(style_in or {})
    if preset_override:
        from . import styles as _ST
        pre_o = _ST.get(preset_override) or {"palette": {}}
        # keep the model's own extra roles (e.g. "bone"): the other preset cannot know them
        extra = {k: v for k, v in (st.get("palette") or {}).items()
                 if k not in DEFAULT_PALETTE and k not in pre_o["palette"]}
        st = {"preset": preset_override, "palette": extra}
    pid = st.get("preset")
    pre = ST.get(pid) if pid else None
    pal = {k: dict(v) for k, v in DEFAULT_PALETTE.items()}
    if pre:
        for k, v in pre["palette"].items():
            pal[k] = _mat_entry(v)
    for k, v in (st.get("palette") or {}).items():
        pal[k] = _mat_entry(v, pal.get(k))
    out = dict(st)
    out["palette"] = pal
    for k in STYLE_KEYS:
        if k not in st:
            out[k] = (pre or {}).get(k, DEFAULT_STYLE[k])
    shape = dict(DEFAULT_STYLE["shape"])
    shape.update((pre or {}).get("shape", {}))
    shape.update(st.get("shape") or {})
    out["shape"] = shape
    out["tiers"] = st.get("tiers") or (pre or {}).get("tiers") or DEFAULT_STYLE["tiers"]
    if not (st.get("language") or "").strip():
        out["language"] = (pre or {}).get("language", "")
    r = dict(DEFAULT_STYLE["render"])
    r.update((pre or {}).get("render", {}))
    r.update(st.get("render") or {})
    out["render"] = r
    from . import style_kits as SK
    out["kit"] = SK.resolve(pid if pre else None, st.get("kit"))
    if pid and not pre:
        out["_unknown_preset"] = pid
    return out


def load(model_dir, preset_override=None):
    path = os.path.join(model_dir, "model.json")
    if not os.path.exists(path):
        raise SpecError(f"no model.json in {model_dir}")
    with open(path, encoding="utf-8") as f:
        try:
            spec = json.load(f)
        except json.JSONDecodeError as e:
            raise SpecError(f"model.json is not valid JSON: {e}")
    spec["style"] = resolve_style(spec.get("style", {}), preset_override)
    subj = spec.get("subject")
    if subj:
        from . import subjects as SU
        spec["style"]["subject"] = subj
        spec["style"]["tiers"] = SU.blend_tiers(spec["style"].get("tiers"), subj)
        # measured MagicaVoxel references: characters use ~1/20 grids, buildings ~1/125
        own_shape = (json.load(open(path, encoding="utf-8")).get("style") or {}).get("shape") or {}
        sh = spec["style"].get("shape") or {}
        if sh.get("voxel") and "voxel" not in own_shape and subj in ("character", "creature", "prop", "food"):
            spec["style"]["shape"] = dict(sh, voxel=1 / 24)
    for z in spec.get("zones", []):
        z.setdefault("parent", None)
        z.setdefault("anchors", {})
        z.setdefault("brief", "")
    return spec


def zones_by_id(spec):
    return {z["id"]: z for z in spec.get("zones", [])}


def children(spec, zid):
    return [z for z in spec["zones"] if z.get("parent") == zid]


def is_leaf(spec, zid):
    return not children(spec, zid)


def leaves(spec):
    return [z for z in spec["zones"] if is_leaf(spec, z["id"])]


def leaves_under(spec, zid):
    """Leaf zones in the subtree of zid (zid itself if it is a leaf)."""
    if is_leaf(spec, zid):
        return [zones_by_id(spec)[zid]]
    out = []
    for c in children(spec, zid):
        out += leaves_under(spec, c["id"])
    return out


def build_leaves(spec):
    """Leaves that need their own module (not produced by mirroring)."""
    return [z for z in leaves(spec) if not z.get("mirror_of")]


def path_of(spec, zid):
    byid = zones_by_id(spec)
    p = []
    while zid:
        p.append(zid)
        zid = byid[zid].get("parent")
    return list(reversed(p))


def finishes(spec):
    """Finish passes: run after every zone is assembled, may read all parts (sauce, snow, dirt)."""
    return spec.get("finish", [])


def finish_by_id(spec):
    return {f["id"]: f for f in finishes(spec)}


def finish_zone(spec, fid):
    """A finish pass as a zone dict: the whole model's bounds, its own budget."""
    f = finish_by_id(spec)[fid]
    b = spec["bounds"]
    return {"id": fid, "bbox": {"min": list(b["min"]), "max": list(b["max"])}, "budget": int(f.get("budget", 0)),
            "anchors": {}, "brief": f.get("brief", ""), "parent": None, "finish": True,
            "targets": f.get("targets") or [z["id"] for z in leaves(spec)]}


def rests_on(spec, zid):
    """Zones this leaf is placed on (their surfaces are available as proxies while it builds).
    Inherited from parent groups; a mirror zone rests on what its source rests on."""
    byid = zones_by_id(spec)
    out = []
    for anc in path_of(spec, zid):
        out += byid[anc].get("rests_on", [])
    z = byid[zid]
    if z.get("mirror_of"):
        for l in leaves_under(spec, z["mirror_of"]):
            out += rests_on(spec, l["id"])
    # a group name means all of its leaves
    leaves_out = []
    for r in out:
        if r in byid:
            leaves_out += [l["id"] for l in leaves_under(spec, r)]
    return list(dict.fromkeys(x for x in leaves_out if x != zid))


def build_waves(spec):
    """Leaves (mirrors included) in dependency order: each wave only rests on earlier waves.
    Zones in one wave can be built in parallel. Raises SpecError on a cycle."""
    deps = {z["id"]: set(rests_on(spec, z["id"])) for z in leaves(spec)}
    for z in leaves(spec):
        if z.get("mirror_of"):
            deps[z["id"]] |= {l["id"] for l in leaves_under(spec, z["mirror_of"])}
    done, waves = set(), []
    while len(done) < len(deps):
        w = [zid for zid, d in deps.items() if zid not in done and d <= done]
        if not w:
            raise SpecError("rests_on cycle among: " + ", ".join(sorted(set(deps) - done)))
        waves.append(w)
        done |= set(w)
    return waves


def budget_of(spec, zid):
    if zid in finish_by_id(spec) and zid not in zones_by_id(spec):
        return int(finish_by_id(spec)[zid].get("budget", 0))
    z = zones_by_id(spec)[zid]
    if z.get("mirror_of"):
        return sum(budget_of(spec, l["id"]) for l in leaves_under(spec, z["mirror_of"])) \
            if not is_leaf(spec, z["mirror_of"]) else budget_of(spec, z["mirror_of"])
    if is_leaf(spec, zid):
        return int(z.get("budget", 0))
    return sum(budget_of(spec, c["id"]) for c in children(spec, zid))


def mirror_box(bmin, bmax):
    return [-bmax[0], bmin[1], bmin[2]], [-bmin[0], bmax[1], bmax[2]]


def resolve_anchor(spec, ref, default_zone=None):
    """'zone.anchor' or 'anchor' (in default_zone) -> [x,y,z]. Mirror zones
    inherit their source's anchors with X negated and _L/_R swapped."""
    if "." in ref:
        zid, name = ref.split(".", 1)
    else:
        zid, name = default_zone, ref
    byid = zones_by_id(spec)
    if zid not in byid:
        raise SpecError(f"anchor '{ref}': unknown zone '{zid}'")
    z = byid[zid]
    if name in z["anchors"]:
        return list(z["anchors"][name])
    if z.get("mirror_of"):
        src = swap_side(name)
        p = resolve_anchor(spec, f"{z['mirror_of']}.{src}")
        return [-p[0], p[1], p[2]]
    # look in ancestors and descendants
    for other in spec["zones"]:
        if name in other["anchors"] and (zid in path_of(spec, other["id"]) or other["id"] in path_of(spec, zid)):
            return list(other["anchors"][name])
    raise SpecError(f"anchor '{ref}' not found")


def swap_side(name):
    for a, b in (("_L", "_R"), ("_R", "_L")):
        if name.endswith(a):
            return name[: -len(a)] + b
    return name


def _inside(bmin, bmax, pmin, pmax, tol):
    for i in range(3):
        pad = (pmax[i] - pmin[i]) * tol
        if bmin[i] < pmin[i] - pad or bmax[i] > pmax[i] + pad:
            return False
    return True


def validate(spec, model_dir=None, strict=False):
    """Returns (errors, warnings). strict also requires zone modules to exist."""
    errs, warns = [], []
    if not spec.get("name"):
        errs.append("missing 'name'")
    b = spec.get("bounds")
    if not b or "min" not in b or "max" not in b:
        errs.append("missing 'bounds' {min,max}")
        return errs, warns
    st = spec.get("style", {})
    if st.get("_unknown_preset"):
        from . import styles as ST
        errs.append(f"style.preset '{st['_unknown_preset']}' is unknown; choose one of: {', '.join(ST.ORDER)}")
    if spec.get("subject"):
        from . import subjects as SU
        if spec["subject"] not in SU.SUBJECTS:
            errs.append(f"subject '{spec['subject']}' is unknown; choose one of: {', '.join(SU.SUBJECTS)}")
    else:
        warns.append("no 'subject' (machine, creature, character, food, building, nature, prop): "
                     "build-report hints assume a machine")
    from . import materials as M
    for role, d in st.get("palette", {}).items():
        if d.get("_unknown_material"):
            errs.append(f"style.palette.{role}: material '{d['_unknown_material']}' is unknown "
                        "(hm.py materials lists them)")
            continue
        for k in d:
            if k not in M.FIELDS and k not in ("material", "_unknown_material"):
                warns.append(f"style.palette.{role}.{k} is not a material field ({', '.join(M.FIELDS)})")
        warns.extend(M.check(role, d))
    sh = st.get("shape", {})
    for k in sh:
        if k not in ("flat", "max_verts", "voxel"):
            warns.append(f"style.shape.{k} is not a known shape rule (flat, max_verts, voxel)")
    if sh.get("max_verts") and int(sh["max_verts"]) < 3:
        errs.append("style.shape.max_verts must be 0 (off) or >= 3")
    if sh.get("voxel") and not (0 < float(sh["voxel"]) <= 0.25):
        errs.append("style.shape.voxel is a fraction of the model height (e.g. 0.0125 = 1/80), 0 = off")
    zones = spec.get("zones", [])
    if not zones:
        errs.append("no zones")
        return errs, warns
    ids = [z.get("id") for z in zones]
    if len(set(ids)) != len(ids):
        errs.append("duplicate zone ids")
    byid = zones_by_id(spec)
    for z in zones:
        zid = z.get("id")
        if not zid or not zid.replace("_", "").isalnum():
            errs.append(f"bad zone id {zid!r} (use letters, digits, _)")
            continue
        p = z.get("parent")
        if p and p not in byid:
            errs.append(f"{zid}: parent '{p}' does not exist")
        # cycle check
        seen, cur = set(), zid
        while cur:
            if cur in seen:
                errs.append(f"{zid}: parent cycle")
                break
            seen.add(cur)
            cur = byid.get(cur, {}).get("parent")
        bb = z.get("bbox")
        if not bb or len(bb.get("min", [])) != 3 or len(bb.get("max", [])) != 3:
            errs.append(f"{zid}: bbox {{min:[x,y,z], max:[x,y,z]}} required")
            continue
        if any(bb["min"][i] >= bb["max"][i] for i in range(3)):
            errs.append(f"{zid}: bbox min must be < max on every axis")
        if not _inside(bb["min"], bb["max"], b["min"], b["max"], TOL):
            errs.append(f"{zid}: bbox leaves the model bounds")
        if p and p in byid and byid[p].get("bbox"):
            pb = byid[p]["bbox"]
            if not _inside(bb["min"], bb["max"], pb["min"], pb["max"], TOL):
                warns.append(f"{zid}: bbox sticks out of parent '{p}' bbox")
        for an, pos in z.get("anchors", {}).items():
            if len(pos) != 3:
                errs.append(f"{zid}.{an}: anchor must be [x,y,z]")
            elif not _inside(pos, pos, bb["min"], bb["max"], TOL):
                warns.append(f"{zid}.{an}: anchor lies outside the zone bbox")
        if z.get("role", "mass") not in ("mass", "props", "scatter"):
            errs.append(f"zone '{zid}': role must be mass, props or scatter")
        m = z.get("mirror_of")
        if m:
            if m not in byid:
                errs.append(f"{zid}: mirror_of '{m}' does not exist")
            elif byid[m].get("mirror_of"):
                errs.append(f"{zid}: cannot mirror a mirror zone ('{m}')")
            elif not is_leaf(spec, zid):
                errs.append(f"{zid}: a mirror zone must not have children")
            elif byid[m].get("bbox"):
                mn, mx = mirror_box(byid[m]["bbox"]["min"], byid[m]["bbox"]["max"])
                if any(abs(mn[i] - bb["min"][i]) > 1e-3 or abs(mx[i] - bb["max"][i]) > 1e-3 for i in range(3)):
                    warns.append(f"{zid}: bbox is not the X-mirror of '{m}' (expected min {mn} max {mx})")
        elif is_leaf(spec, zid):
            bud = z.get("budget")
            if not isinstance(bud, int) or bud <= 0:
                errs.append(f"{zid}: leaf zone needs an integer 'budget' > 0")
            elif bud > LEAF_SOFT_MAX:
                warns.append(f"{zid}: budget {bud} > {LEAF_SOFT_MAX}; consider splitting into subzones")
            if not z.get("brief"):
                warns.append(f"{zid}: empty 'brief' - the zone builder will have little to go on")
            if strict and model_dir and not os.path.exists(os.path.join(model_dir, "zones", f"{zid}.py")):
                errs.append(f"{zid}: zones/{zid}.py does not exist yet")
        elif "budget" in z and z["budget"] != budget_of(spec, zid):
            warns.append(f"{zid}: budget {z['budget']} != sum of children {budget_of(spec, zid)}")
    if errs:
        return errs, warns
    total = sum(budget_of(spec, z["id"]) for z in leaves(spec))
    target = spec.get("part_budget")
    ftot = sum(int(f.get("budget", 0)) for f in finishes(spec))
    if target:
        if abs(total + ftot - target) > 0.1 * target:
            warns.append(f"leaf + finish budgets sum to {total + ftot}, part_budget is {target}")
    for c in spec.get("connections", []):
        for side in ("a", "b"):
            try:
                resolve_anchor(spec, c[side])
            except (SpecError, KeyError) as e:
                errs.append(f"connection {c}: {e}")
    for z in zones:
        for r in z.get("rests_on", []):
            if r not in byid:
                errs.append(f"{z['id']}: rests_on '{r}' is not a zone")
            elif r == z["id"] or z["id"] in path_of(spec, r) or r in path_of(spec, z["id"]):
                errs.append(f"{z['id']}: cannot rest on itself or its own group ('{r}')")
    try:
        build_waves(spec)
    except SpecError as e:
        errs.append(str(e))
    fids = [f.get("id") for f in finishes(spec)]
    if len(set(fids)) != len(fids):
        errs.append("duplicate finish ids")
    for f in finishes(spec):
        fid = f.get("id")
        if not fid or not str(fid).replace("_", "").isalnum():
            errs.append(f"finish: bad id {fid!r} (use letters, digits, _)")
            continue
        if fid in byid:
            errs.append(f"finish '{fid}': id clashes with a zone")
        if not isinstance(f.get("budget"), int) or f["budget"] <= 0:
            errs.append(f"finish '{fid}': needs an integer 'budget' > 0")
        earlier = [g.get("id") for g in spec.get("finish", [])]
        earlier = earlier[:earlier.index(fid)] if fid in earlier else []
        for t in f.get("targets", []):
            if t not in byid and t not in earlier:
                errs.append(f"finish '{fid}': target '{t}' is not a zone or an earlier finish pass")
        if strict and model_dir and not os.path.exists(os.path.join(model_dir, "finish", f"{fid}.py")):
            errs.append(f"finish '{fid}': finish/{fid}.py does not exist yet")
    return errs, warns
