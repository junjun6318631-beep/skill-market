"""Cache keys for built zones. Pure Python (no bpy), so hm.py can tell which zones are up to
date without starting Blender."""
import glob
import hashlib
import json
import os

_LIB = None


def _zdir(model_dir):
    return os.path.join(model_dir, "out", "zones")


def meta_path(model_dir, zid):
    return os.path.join(_zdir(model_dir), f"{zid}.cache.json")


def _lib_digest():
    """Hash of the pipeline code itself: an upgraded plugin invalidates every cache."""
    global _LIB
    if _LIB is None:
        here = os.path.dirname(os.path.abspath(__file__))
        files = sorted(glob.glob(os.path.join(here, "*.py"))) + [os.path.join(os.path.dirname(here), "hm_runner.py")]
        h = hashlib.sha1()
        for f in files:
            with open(f, "rb") as fh:
                h.update(fh.read())
        _LIB = h.hexdigest()
    return _LIB


def _model_code_digest(model_dir):
    """Every .py under the model folder except zones/ (hashed per zone) and out/: shared.py,
    a shared/ package, or any other helper module the zones import."""
    h = hashlib.sha1()
    files = []
    for root, dirs, fns in os.walk(model_dir):
        rel = os.path.relpath(root, model_dir)
        if rel == ".":
            dirs[:] = [d for d in dirs if d not in ("zones", "out") and not d.startswith((".", "__"))]
        else:
            dirs[:] = [d for d in dirs if not d.startswith((".", "__"))]
        files += [os.path.join(root, f) for f in fns if f.endswith(".py")]
    for f in sorted(files):
        h.update(os.path.relpath(f, model_dir).replace(os.sep, "/").encode())
        with open(f, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()


_RIG_KEYS = ("rig", "joint", "joints")


def _strip_rig(entry):
    """Joint limits and rig settings never change a zone's parts: leave them out of its hash."""
    if not isinstance(entry, dict):
        return entry
    return {k: v for k, v in entry.items() if k not in _RIG_KEYS}


def zone_hash(spec, model_dir, zid, _memo=None):
    """Everything a leaf zone's result depends on: its module, the model's shared code, its
    spec entry (and its parents'), style, seed, bounds, the pipeline code, and the hashes of
    the zones it rests on or mirrors."""
    from . import spec as S
    memo = {} if _memo is None else _memo
    if zid in memo:
        return memo[zid]
    byid = S.zones_by_id(spec)
    z = byid[zid]
    h = hashlib.sha1()
    h.update(_lib_digest().encode())
    h.update(_model_code_digest(model_dir).encode())
    for anc in S.path_of(spec, zid):
        h.update(json.dumps(_strip_rig(byid[anc]), sort_keys=True, default=str).encode())
    h.update(json.dumps(spec["style"], sort_keys=True, default=str).encode())
    conns = [_strip_rig(c) for c in (spec.get("connections") or [])] if spec.get("connections") else spec.get("connections")
    h.update(json.dumps([spec.get("seed"), spec.get("bounds"), conns], sort_keys=True).encode())
    if z.get("mirror_of"):
        for l in S.leaves_under(spec, z["mirror_of"]):
            h.update(zone_hash(spec, model_dir, l["id"], memo).encode())
    else:
        p = os.path.join(model_dir, "zones", f"{zid}.py")
        if os.path.exists(p):
            with open(p, "rb") as fh:
                h.update(fh.read())
    for r in S.rests_on(spec, zid):
        h.update(zone_hash(spec, model_dir, r, memo).encode())
    memo[zid] = h.hexdigest()
    return memo[zid]


def is_valid(model_dir, zid, digest):
    meta = meta_path(model_dir, zid)
    if not (os.path.exists(meta) and os.path.exists(os.path.join(_zdir(model_dir), f"{zid}.parts.blend"))):
        return False
    try:
        with open(meta) as f:
            return json.load(f).get("hash") == digest
    except Exception:
        return False


def status(spec, model_dir):
    """{zone id: 'cached' | 'stale' | 'none'} for every leaf zone."""
    from . import spec as S
    memo, out = {}, {}
    for z in S.leaves(spec):
        zid = z["id"]
        if not os.path.exists(meta_path(model_dir, zid)):
            out[zid] = "none"
        else:
            out[zid] = "cached" if is_valid(model_dir, zid, zone_hash(spec, model_dir, zid, memo)) else "stale"
    return out
