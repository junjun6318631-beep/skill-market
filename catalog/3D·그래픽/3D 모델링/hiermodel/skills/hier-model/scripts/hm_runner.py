"""Runs INSIDE Blender (blender -b -P hm_runner.py -- ...) or with the bpy module
(python hm_runner.py ...). Called by hm.py; not meant to be run by hand.

  build-zone <model_dir> <zone_or_finish_id> [--render] [--views a,b] [--res N] [--blend] [--preset id]
  assemble   <model_dir> [--render] [--views ...] [--res N] [--export glb,blend] [--only z1,z2] [--exclude ids/globs] [--tag t] [--preset id]
             [--no-cache]

Built zones are cached in out/zones/<id>.parts.blend (+ .cache.json hash, .proxy.npz surface);
assemble reuses them while their hash matches (hmlib/zonehash.py).
"""
import argparse
import importlib.util
import json
import math
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from hmlib import spec as S  # noqa: E402
from hmlib import shapes, render  # noqa: E402
from hmlib.ctx import ZoneContext, BudgetExceeded, Frame  # noqa: E402
from hmlib import cache as C  # noqa: E402
from hmlib.neighbors import NeighbourError  # noqa: E402


class UserError(Exception):
    """A problem in the model (spec, zone code) with a message meant for the user."""


def user_error(e, model_dir):
    """Short, located message for an exception raised by model code: the deepest frame that is
    in the model folder (zones/, finish/, shared.py), plus the exception."""
    if isinstance(e, (UserError, NeighbourError, BudgetExceeded)):
        return str(e)
    md = os.path.abspath(model_dir)
    where = ""
    if isinstance(e, SyntaxError) and e.filename:
        where = f"{os.path.relpath(e.filename, md)}:{e.lineno}: {(e.text or '').strip()}"
    else:
        for fr in reversed(traceback.extract_tb(e.__traceback__)):
            if os.path.abspath(fr.filename).startswith(md):
                where = f"{os.path.relpath(fr.filename, md)}:{fr.lineno} in {fr.name}(): {fr.line}"
                break
    msg = f"{type(e).__name__}: {e}"
    if isinstance(e, KeyError) and "palette has" not in str(e):
        msg += "  (unknown material role or dict key?)"
    return (where + "\n    " + msg) if where else msg


def argv():
    a = sys.argv
    return a[a.index("--") + 1:] if "--" in a else a[1:]


def fresh_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def load_zone_module(model_dir, zid, folder="zones"):
    if model_dir not in sys.path:
        sys.path.insert(0, model_dir)          # lets zones do `from shared import ...`
    path = os.path.join(model_dir, folder, f"{zid}.py")
    if not os.path.exists(path):
        raise UserError(f"{folder}/{zid}.py not found (hm.py new-zone {model_dir} {zid} writes a skeleton)")
    spec = importlib.util.spec_from_file_location(f"hm_{folder}_{zid}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "build"):
        raise UserError(f"{folder}/{zid}.py has no build(ctx) function")
    return mod


def new_collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def make_ctx(spec, model_dir, zone, coll, mats):
    ctx = ZoneContext(spec, zone, coll, mats)
    ctx.model_dir = os.path.abspath(model_dir)
    return ctx


def build_leaf(spec, model_dir, zone, coll, mats, want_ctx=False):
    ctx = make_ctx(spec, model_dir, zone, coll, mats)
    mod = load_zone_module(model_dir, zone["id"])
    mod.build(ctx)
    _check_bone_tags(ctx)
    return ctx if want_ctx else ctx.parts


def _check_bone_tags(ctx):
    """A part tagged with a bone of its own zone that was never declared is a typo."""
    for ob in ctx.parts:
        for key in ("hm_bone", "hm_aim_bone"):
            n = ob.get(key)
            if n and n.split(":", 1)[0] == ctx.id and n not in ctx._bones:
                raise UserError(f"part {ob.name}: bone '{n}' is not declared in zone '{ctx.id}' (ctx.bone)")


class Builder:
    """Gets each leaf zone's parts from the cache when its hash matches, else builds (and caches)
    it. log: {zone: 'cached' | 'built'}."""

    def __init__(self, spec, model_dir, mats, use_cache=True):
        self.spec, self.model_dir, self.mats, self.use_cache = spec, os.path.abspath(model_dir), mats, use_cache
        self.memo, self.log = {}, {}
        self.bones = {}            # zone id -> [bone dicts] (declared with ctx.bone, or mirrored)

    def _hash(self, zid):
        return C.zone_hash(self.spec, self.model_dir, zid, self.memo)

    def leaf(self, zone, coll, force=False):
        zid = zone["id"]
        h = self._hash(zid)
        if self.use_cache and not force and C.is_valid(self.model_dir, zid, h):
            self.log[zid] = "cached"
            self.bones[zid] = C.load_bones(self.model_dir, zid)
            return C.load(self.model_dir, zid, coll, self.mats)
        if zone.get("mirror_of"):
            parts = self._mirror(zone, coll)
        else:
            ctx = build_leaf(self.spec, self.model_dir, zone, coll, self.mats, want_ctx=True)
            parts = ctx.parts
            self.bones[zid] = [b.to_dict() for b in ctx.bones]
        C.save(self.model_dir, zid, parts, h, self.bones.get(zid, []))
        self.log[zid] = "built"
        return parts

    def _mirror(self, zone, coll):
        from hmlib import bones as BN
        src_parts, src_bones = [], []
        tmp = new_collection("_tmp_" + zone["id"])
        for leaf in S.leaves_under(self.spec, zone["mirror_of"]):
            src_parts += self.leaf(leaf, tmp)
            src_bones += self.bones.get(leaf["id"], [])
        self.bones[zone["id"]], mapping = BN.mirror_bones(src_bones, zone["id"])
        parts = mirror_parts(src_parts, zone["id"], coll, mapping)
        for ob in src_parts:
            me = ob.data
            bpy.data.objects.remove(ob)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        bpy.data.collections.remove(tmp)
        return parts


def run_finish(spec, model_dir, fid, mats, all_parts):
    """A finish pass: its own collection, the whole model as its box, read access to the target
    zones' parts (ctx.find / ctx.zone_parts) and their surfaces (ctx.surface_top ...)."""
    z = S.finish_zone(spec, fid)
    coll = new_collection(fid)
    ctx = make_ctx(spec, model_dir, z, coll, mats)
    tg = set()
    for t in z["targets"]:
        # a group id (legs_L) stands for its leaves: parts carry their leaf's id, or the mirror's
        tg.add(t)
        if t in S.zones_by_id(spec):              # a finish id (an earlier pass) is its own tag
            tg.update(l["id"] for l in S.leaves_under(spec, t))
    ctx.all_parts = [p for p in all_parts if p.get("hm_zone") in tg]
    mod = load_zone_module(model_dir, fid, folder="finish")
    mod.build(ctx)
    for ob in ctx.parts:
        ob["hm_stage"] = "finish"
    return ctx.parts, coll


def mirror_parts(parts, target_zone_id, coll, bone_map=None):
    """Bake each part's transform into its mesh, mirror across X, flip normals. Rig tags
    (hm_bone, hm_bind, aim points) follow, with bone names mapped by bone_map (mirror_bones)."""
    from hmlib import bones as BN
    flip = Matrix.Diagonal((-1, 1, 1, 1))
    out = []
    for ob in parts:
        mw = Matrix.LocRotScale(ob.location, ob.rotation_quaternion if ob.rotation_mode == "QUATERNION"
                                else ob.rotation_euler.to_quaternion(), ob.scale)
        me = ob.data.copy()
        me.transform(flip @ mw)
        me.flip_normals()
        nm = C._base(ob.name).replace(ob["hm_zone"] + ".", target_zone_id + ".", 1)
        nob = bpy.data.objects.new(nm, me)
        for md in ob.modifiers:
            if md.type == "BEVEL":
                n = nob.modifiers.new(md.name, "BEVEL")
                n.width, n.segments, n.limit_method, n.angle_limit = md.width, md.segments, md.limit_method, md.angle_limit
        nob["hm_zone"] = target_zone_id
        nob["hm_kind"] = ob.get("hm_kind", "")
        for key in ("hm_limb_r",):
            if ob.get(key) is not None:
                nob[key] = ob[key]
        if ob.get("hm_limb") is not None:
            l = list(ob["hm_limb"])
            nob["hm_limb"] = [-l[0], l[1], l[2], -l[3], l[4], l[5]]
        BN.mirror_part_tags(ob, nob, bone_map or {}, target_zone_id)
        coll.objects.link(nob)
        out.append(nob)
    return out


def voxel_grid(spec):
    b = spec.get("bounds")
    h = (b["max"][2] - b["min"][2]) if b else 2.0
    return float((spec["style"].get("shape") or {}).get("voxel") or 0) * h


def bounds_report(parts, zone, extra_tol=0.0):
    """extra_tol: voxel styles snap parts outwards by up to one grid cell."""
    bpy.context.view_layer.update()
    lo, hi = Vector(zone["bbox"]["min"]), Vector(zone["bbox"]["max"])
    size = hi - lo
    tol = Vector([max(0.01, s * 0.04) + extra_tol for s in size])
    bad = []
    for ob in parts:
        a, b = render.world_bounds([ob])
        over = max(max(lo[i] - a[i] - tol[i], b[i] - hi[i] - tol[i]) for i in range(3))
        if over > 0:
            bad.append((round(over, 3), ob.name))
    bad.sort(reverse=True)
    return {"outside_count": len(bad), "worst": [{"part": n, "outside_by_m": o} for o, n in bad[:8]]}


def stats(parts):
    kinds = {}
    faces = 0
    for ob in parts:
        k = ob.get("hm_kind", "?")
        kinds[k] = kinds.get(k, 0) + 1
        faces += len(ob.data.polygons)
    items = sum(int(ob.get("hm_items", 1)) for ob in parts)
    return {"parts": len(parts), "items": items, "base_faces": faces,
            "by_kind": dict(sorted(kinds.items(), key=lambda x: -x[1]))}


def part_name_kind(ob):
    """Semantic kind from the part name '<zone>.<name>.<n>' (bolt, rivet, panel, ...)."""
    bits = ob.name.split(".")
    return bits[1] if len(bits) >= 3 else ob.get("hm_kind", "?")


def detail_report(parts, zone=None, style=None):
    """Size hierarchy (large / medium / small parts), bare large parts and fastener share.
    Targets come from the style preset (style.tiers); the hard-surface default is
    L 3-12%, M 20-40%, S 50-75%. Calm styles (vinyl toy, product, low-poly) want far
    fewer small parts, so their presets lower S and may skip the bare-part check."""
    if not parts:
        return {}
    style = style or {}
    tg = style.get("tiers") or {"L": [3, 12], "M": [20, 40], "S": [50, 75]}
    bpy.context.view_layer.update()
    boxes = [(ob, *render.world_bounds([ob])) for ob in parts]
    if zone:
        ref = max(Vector(zone["bbox"]["max"]) - Vector(zone["bbox"]["min"]))
    else:
        lo, hi = render.world_bounds(parts)
        ref = max(hi - lo)
    from hmlib import subjects as SU
    sub = SU.get(style.get("subject"))
    tiers = {"L": 0, "M": 0, "S": 0}
    large = []
    covering = 0
    COVER = ("scale", "scute", "shingle", "feather", "tile")
    for ob, a, b in boxes:
        nm = ob.name.split(".")[1] if ob.name.count(".") >= 2 else ""
        if any(nm.startswith(w) or nm.endswith(w) for w in COVER):
            # a covering (scales, shingles, feathers) is surface texture made of parts: it says
            # nothing about the size hierarchy of the forms, so it is counted apart
            covering += 1
            continue
        d = sorted(b - a)
        m = (d[1] * d[2]) ** 0.5 / max(ref, 1e-6)   # visual size ~ sqrt of the largest face area
        items = int(ob.get("hm_items", 1))
        if items > 1 and ob.get("hm_kind") == "scatter":
            # a scattered heap (rice, gravel, sprinkles) is many small things, not one big part
            m /= items ** 0.5
        t = "L" if m >= 0.25 else ("M" if m >= 0.07 else "S")
        tiers[t] += 1
        if t == "L":
            large.append((ob, a, b))
    n = max(1, len(parts) - covering)
    pct = {k: round(100 * v / n) for k, v in tiers.items()}
    # a large part is "bare" if few small/medium parts sit on or near its surface
    bare = []
    pad = ref * 0.02
    centers = [((a + b) / 2, ob) for ob, a, b in boxes]
    for ob, a, b in large:
        near = 0
        for c, o2 in centers:
            if o2 is ob:
                continue
            if all(a[i] - pad <= c[i] <= b[i] + pad for i in range(3)):
                near += 1
        ext = b - a
        dims = sorted(ext)
        area = dims[1] * dims[2] * 2 + dims[0] * dims[2] * 2
        dens = near / max(area / (ref * ref), 1e-3)
        if dens < 6:
            bare.append({"part": ob.name, "attached_parts": near})
    hints = []
    if pct["S"] < tg["S"][0]:
        hints.append(f"too few small parts for this style (aim {tg['S'][0]}-{tg['S'][1]}%): {sub['small']}")
    if pct["S"] > tg["S"][1]:
        hints.append(f"too many small parts for this style (aim {tg['S'][0]}-{tg['S'][1]}%): "
                     "merge them into bigger readable forms")
    if pct["M"] < tg["M"][0] - 2:
        hints.append(f"too few medium parts (aim {tg['M'][0]}-{tg['M'][1]}%): {sub['medium']}")
    role = (zone or {}).get("role", "mass")
    # role "props"/"scatter": a zone of loose props or debris (a camp, a yard) has few big forms by
    # nature, so the large-form checks are skipped for it
    if pct["L"] > tg["L"][1] + 3 and role != "props":
        hints.append(f"too many large parts (aim {tg['L'][0]}-{tg['L'][1]}%): {sub['large']}")
    if pct["L"] < tg["L"][0] - 2 and tg["L"][0] >= 10 and role not in ("props", "scatter"):
        hints.append(f"too few large forms for this style (aim {tg['L'][0]}-{tg['L'][1]}%): "
                     "build with fewer, bigger masses")
    if not style.get("bare_check", True) or not sub["bare_check"]:
        bare = []
    if bare:
        hints.append(f"{len(bare)} large parts are bare: {sub['bare']}")
    fk = sum(1 for ob in parts if part_name_kind(ob) in ("bolt", "rivet"))
    fpct = round(100 * fk / n)
    fmax = style.get("fastener_max_pct") if sub["fasteners"] else None
    if fmax is not None and fpct > fmax:
        hints.append(f"bolts/rivets are {fpct}% of parts; this style allows ~{fmax}%: "
                     "remove bolt_border/rivet_line, use seams, trims or colour blocks instead")
    return {"size_tiers_pct": pct, "tier_targets": tg, "fastener_pct": fpct, "tier_counts": tiers, "covering": covering, "bare_large": bare[:6], "bare_count": len(bare), "hints": hints}


def contact_report(spec, model_dir, zone, parts, mats):
    """How a zone that rests_on others meets them: lowest gap / deepest sink (mm), plus whether
    those zones' proxies are up to date."""
    deps = S.rests_on(spec, zone["id"])
    if not deps or not parts:
        return None
    memo = {}
    stale = [d for d in deps if not C.is_valid(model_dir, d, C.zone_hash(spec, model_dir, d, memo))]
    ctx = make_ctx(spec, model_dir, zone, None, mats)
    c = ctx.contact(parts)
    if c["gap"] is None:
        return {"on": deps, "stale": stale, "gap_mm": None, "sink_mm": None}
    return {"on": deps, "stale": stale, "gap_mm": round(1000 * max(0.0, c["gap"]), 1),
            "sink_mm": round(1000 * c["sink"], 1)}


def proxy_report(spec, zone, parts):
    """How well the built parts fill the zone's planned proxy masses: share of proxy sample
    points with built surface or volume around them, and share of built vertices far outside."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from hmlib import blueprint as BP
    shapes = zone.get("proxy") or []
    if not shapes:
        return None
    samples = [x for sh in shapes for x in BP._samples(sh)]
    verts, polys = [], []
    for ob in parts:
        if ob.type != "MESH":
            continue
        mw = ob.matrix_world
        base = len(verts)
        verts += [mw @ v.co for v in ob.data.vertices]
        polys += [[base + i for i in pl.vertices] for pl in ob.data.polygons]
    if not polys:
        return {"filled_pct": 0, "outside_pct": 0}
    tree = BVHTree.FromPolygons(verts, polys)
    fills = [x for sh in shapes for x in BP.fill_samples(sh)]
    filled = 0
    dirs = [Vector(v).normalized() for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1),
                                             (1, 1, 1), (1, 1, -1), (1, -1, 1), (1, -1, -1),
                                             (-1, 1, 1), (-1, 1, -1), (-1, -1, 1), (-1, -1, -1))]
    for c, tol, _ in fills:
        cv = Vector(c)
        loc, nrm, _, d = tree.find_nearest(cv)
        if loc is None:
            continue
        if d <= tol:
            filled += 1
            continue
        # inside a shell? Face normals are not trusted (lofts may face inward): count the
        # directions in which a ray hits a surface; a point enclosed by skin hits in most of them
        # (an open-ended tube lets only the two along its axis escape)
        hits = sum(1 for v in dirs if tree.ray_cast(cv, v)[0] is not None)
        if hits >= 11:
            filled += 1
    lo = Vector(spec["bounds"]["min"]); hi = Vector(spec["bounds"]["max"])
    tol = max(0.01, (hi - lo).length * 0.004)
    step = max(1, len(verts) // 4000)
    sv = verts[::step]
    out = sum(1 for v in sv if BP.depth_in(samples, list(v)) < -tol * 3)
    return {"filled_pct": round(100 * filled / max(1, len(fills))), "outside_pct": round(100 * out / max(1, len(sv)))}


def bones_review(spec, model_dir, zone, parts, bones):
    """The automatic review of the bones this zone declared (warnings only, see rigging/review.py)."""
    from hmlib.rigging import review as RV
    from hmlib.rigging.geom import mesh_arrays
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    from hmlib.rigging import plan as RPL
    all_anchors = {an: S.resolve_anchor(spec, an, zone["id"]) for an in zone.get("anchors", {})}
    _, tree, _ = RPL.zone_tree(spec)
    t = tree.get(zone["id"]) or {}
    start = {n: p for n, p in ((t.get("edge") or {}).get("anchors") or [])}
    zr = RV.review_zone(spec, zone["id"], bones, parts, start, lambda ob: mesh_arrays(ob, dg)[0], all_anchors)
    RV.write(os.path.abspath(model_dir), zr)
    return zr


def cmd_build_zone(a):
    """Always writes a report (out/zones/<id>.json + HM_REPORT line), also on errors."""
    out_dir = os.path.join(a.model_dir, "out", "zones")
    os.makedirs(out_dir, exist_ok=True)
    rep = {"zone": a.zone, "ok": False}
    t0 = time.time()
    try:
        spec = S.load(a.model_dir, a.preset or None)
        byid = S.zones_by_id(spec)
        fin = S.finish_by_id(spec)
        rep["preset"] = spec["style"].get("preset")
        if a.zone not in byid and a.zone not in fin:
            raise UserError(f"unknown zone '{a.zone}'. Zones: {', '.join(byid)}"
                            + (f"; finish passes: {', '.join(fin)}" if fin else ""))
        if a.zone in byid and not S.is_leaf(spec, a.zone):
            kids = [z["id"] for z in S.leaves_under(spec, a.zone)]
            rep["group"] = kids
            raise UserError(f"'{a.zone}' is a group zone (it has subzones); it has no module of its own. "
                            f"Build its leaves: {', '.join(kids)}  (hm.py build <dir> {a.zone} --children)")
        fresh_scene()
        mats = shapes.make_materials(spec["style"]["palette"])
        rep["budget"] = S.budget_of(spec, a.zone)
        is_finish = a.zone in fin and a.zone not in byid
        context_parts = []
        if is_finish:
            zone = S.finish_zone(spec, a.zone)
            bld = Builder(spec, a.model_dir, mats)
            for w in S.build_waves(spec):
                for zid in w:
                    if zid in zone["targets"]:
                        context_parts += bld.leaf(byid[zid], new_collection(zid))
            rep["context"] = bld.log
            parts, coll = run_finish(spec, a.model_dir, a.zone, mats, context_parts)
        else:
            zone = byid[a.zone]
            coll = new_collection(a.zone)
            bld = Builder(spec, a.model_dir, mats)
            parts = bld.leaf(zone, coll, force=True)
        rep.update(stats(parts))
        rep["bounds"] = bounds_report(parts, zone, voxel_grid(spec))
        rep["detail"] = detail_report(parts, zone, spec["style"])
        try:
            pr = proxy_report(spec, zone, parts)
            if pr:
                rep["proxy"] = pr
        except Exception as e:  # noqa: BLE001
            rep["proxy"] = {"error": str(e)[:150]}
        b = rep["budget"]
        rep["budget_use"] = f"{rep['parts']}/{b} ({100 * rep['parts'] // max(1, b)}%)"
        if not is_finish:
            rep["contact"] = contact_report(spec, os.path.abspath(a.model_dir), zone, parts, mats)
            if not zone.get("mirror_of"):
                try:
                    rep["bones_review"] = bones_review(spec, a.model_dir, zone, parts, bld.bones.get(a.zone, []))
                except Exception as e:  # noqa: BLE001
                    rep["bones_review"] = {"error": str(e)[:200]}
            else:
                rep["bones_review"] = {"zone": a.zone, "mirrored": len(bld.bones.get(a.zone, []))}
        rep["ok"] = True
        if a.render:
            anchors = {}
            for an in zone["anchors"]:
                anchors[an] = S.resolve_anchor(spec, an, a.zone)
            if zone.get("mirror_of"):
                for an in S.zones_by_id(spec)[zone["mirror_of"]]["anchors"]:
                    sw = S.swap_side(an)
                    anchors[sw] = S.resolve_anchor(spec, f"{a.zone}.{sw}")
            bb = (zone["bbox"]["min"], zone["bbox"]["max"])
            shown = parts + context_parts
            markers = render.add_marker_objects(coll, bb, anchors) if not is_finish else []
            lo, hi = render.world_bounds(shown + markers[:1])
            png = os.path.join(out_dir, f"{a.zone}.png")
            render.render_sheet(shown, png, views=a.views.split(","), res=a.res, frame_bounds=(lo, hi),
                                look=spec["style"].get("render"), engine=a.engine, samples=a.samples)
            rep["render"] = os.path.relpath(png, a.model_dir)
            rep["render_views"] = a.views
        if a.blend:
            p = os.path.join(out_dir, f"{a.zone}.blend")
            bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(p))
    except (S.SpecError,) as e:
        rep["error"] = f"spec error: {e}"
    except Exception as e:
        rep["error"] = user_error(e, a.model_dir)
        rep["traceback"] = traceback.format_exc(limit=12)
    rep["seconds"] = round(time.time() - t0, 1)
    with open(os.path.join(out_dir, f"{a.zone}.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print("HM_REPORT " + json.dumps(rep))
    return 0 if rep["ok"] else 1


def seam_report(spec, zone_parts):
    """Measured joins: for every connection, how far each zone's surface is from the anchor and
    the smallest gap between the two zones near it. A gap means the parts do not meet."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    blo, bhi = spec["bounds"]["min"], spec["bounds"]["max"]
    size = max(bhi[i] - blo[i] for i in range(3))
    R = max(0.1, size * 0.06)
    tol = max(0.005, size * 0.002)

    def near(zid, p):
        obs = []
        for lf in S.leaves_under(spec, zid):
            obs += zone_parts.get(lf["id"], [])
        verts, polys = [], []
        for ob in obs:
            if ob.type != "MESH":
                continue
            cs = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            lo = Vector([min(c[i] for c in cs) for i in range(3)])
            hi = Vector([max(c[i] for c in cs) for i in range(3)])
            if any(p[i] < lo[i] - R or p[i] > hi[i] + R for i in range(3)):
                continue
            mw = ob.matrix_world
            base = len(verts)
            verts += [mw @ v.co for v in ob.data.vertices]
            polys += [[base + i for i in pl.vertices] for pl in ob.data.polygons]
        if not polys:
            return None, []
        return BVHTree.FromPolygons(verts, polys), [v for v in verts if (v - p).length < R]

    out = []
    for c in spec.get("connections", []):
        try:
            p = Vector(S.resolve_anchor(spec, c["a"]))
        except S.SpecError:
            continue
        za, zb = c["a"].split(".")[0], c["b"].split(".")[0]
        if not all(any(lf["id"] in zone_parts for lf in S.leaves_under(spec, z)) for z in (za, zb)):
            continue            # `assemble --only`: a join to a zone left out is not checked
        ta, va = near(za, p)
        tb, vb = near(zb, p)
        row = {"a": c["a"], "b": c["b"]}
        if ta is None or tb is None:
            row["missing"] = za if ta is None else zb
            out.append(row)
            continue
        qa, _, _, da = ta.find_nearest(p)
        qb, _, _, db = tb.find_nearest(p)
        # gap: closest approach of the two surfaces near the anchor (their nearest points to the
        # anchor plus a sample of their vertices within reach)
        gap = min(tb.find_nearest(qa)[3], ta.find_nearest(qb)[3])
        src, tree = (va, tb) if len(va) <= len(vb) else (vb, ta)
        step = max(1, len(src) // 3000)
        for v in src[::step]:
            h = tree.find_nearest(v)
            if h[0] is not None:
                gap = min(gap, h[3])
        row.update(dist_a=round(da, 3), dist_b=round(db, 3), gap=round(gap if gap is not None else R, 3),
                   radius=round(R, 3), ok=(gap is not None and gap <= tol))
        out.append(row)
    return out


def cmd_assemble(a):
    spec = S.load(a.model_dir, a.preset or None)
    out_dir = os.path.join(a.model_dir, "out")
    os.makedirs(out_dir, exist_ok=True)
    fresh_scene()
    mats = shapes.make_materials(spec["style"]["palette"])
    only = set(a.only.split(",")) if a.only else None
    t0 = time.time()
    rep = {"model": spec.get("name"), "target": spec.get("part_budget"), "zones": {}, "errors": {}}
    all_parts = []
    tier_tot = {"L": 0, "M": 0, "S": 0}
    zone_parts = {}
    bld = Builder(spec, a.model_dir, mats, use_cache=not a.no_cache)
    byid = S.zones_by_id(spec)
    order = [byid[zid] for w in S.build_waves(spec) for zid in w]
    for z in order:
        if only and z["id"] not in only:
            continue
        try:
            parts = bld.leaf(z, new_collection(z["id"]))
            all_parts += parts
            zone_parts[z["id"]] = parts
            br = bounds_report(parts, z, voxel_grid(spec))
            if z.get("mirror_of"):
                # a mirror has the same detail as its source leaves; measuring it against the whole
                # group's box would misclassify every part as small
                src = [rep["zones"].get(l["id"]) for l in S.leaves_under(spec, z["mirror_of"])]
                src = [x for x in src if x]
                tc = {k: sum(x["_tier_counts"].get(k, 0) for x in src) for k in "LMS"}
                nn = max(1, sum(tc.values()))
                dr = {"size_tiers_pct": {k: round(100 * v / nn) for k, v in tc.items()}, "tier_counts": tc,
                      "bare_count": sum(x["bare"] for x in src), "hints": [],
                      "fastener_pct": round(sum(x["fasteners"] * x["parts"] for x in src) / max(1, sum(x["parts"] for x in src)))}
            else:
                dr = detail_report(parts, z, spec["style"])
            rep["zones"][z["id"]] = {"parts": len(parts), "budget": S.budget_of(spec, z["id"]),
                                     "outside": br["outside_count"], "tiers": dr.get("size_tiers_pct"),
                                     "bare": dr.get("bare_count", 0), "hints": dr.get("hints", []),
                                     "fasteners": dr.get("fastener_pct", 0), "_tier_counts": dr.get("tier_counts", {})}
            for k, v in dr.get("tier_counts", {}).items():
                tier_tot[k] += v
        except Exception as e:
            rep["errors"][z["id"]] = user_error(e, a.model_dir)
    rep["cache"] = bld.log
    try:
        rep["seams"] = seam_report(spec, zone_parts)
    except Exception as e:  # noqa: BLE001
        rep["seams_error"] = str(e)[:200]
    rep["finish"] = {}
    if not rep["errors"]:
        for f in S.finishes(spec):
            if only and f["id"] not in only:
                continue
            try:
                fparts, _ = run_finish(spec, a.model_dir, f["id"], mats, all_parts)
                all_parts += fparts
                rep["finish"][f["id"]] = {"parts": len(fparts), "budget": int(f.get("budget", 0)),
                                          "items": sum(int(p.get("hm_items", 1)) for p in fparts)}
            except Exception as e:
                rep["errors"]["finish " + f["id"]] = user_error(e, a.model_dir)
    if getattr(a, "exclude", ""):
        # a variant without some parts (no blood, no weapons, no props): zone/finish ids or
        # name globs ('*.wound*'); the cache and the full model are untouched
        import fnmatch
        pats = [x for x in a.exclude.split(",") if x]
        keep, gone = [], 0
        for ob in all_parts:
            z = ob.get("hm_zone", "")
            if any(z == pt or fnmatch.fnmatch(ob.name, pt) for pt in pats):
                bpy.data.objects.remove(ob, do_unlink=True)
                gone += 1
            else:
                keep.append(ob)
        all_parts = keep
        rep["excluded"] = gone
    rep["total_parts"] = len(all_parts)
    rep.update({k: v for k, v in stats(all_parts).items() if k != "parts"})
    rig = None
    if getattr(a, "rig", False) and not rep["errors"]:
        rig = run_rig(a, spec, bld, all_parts, rep)
    n = max(1, sum(tier_tot.values()))
    rep["detail"] = {"size_tiers_pct": {k: round(100 * v / n) for k, v in tier_tot.items()},
                     "tier_targets": spec["style"].get("tiers"), "hints": [], "bare_large": []}
    rep["preset"] = spec["style"].get("preset")
    if a.render and all_parts:
        png = os.path.join(out_dir, f"assembled{'_' + a.tag if getattr(a, 'tag', '') else ''}.png")
        render.render_sheet(all_parts, png, views=a.views.split(","), res=a.res,
                            cols=2 if len(a.views.split(",")) == 4 else None, look=spec["style"].get("render"),
                            engine=a.engine, samples=a.samples)
        rep["render"] = os.path.relpath(png, a.model_dir)
        rep["render_views"] = a.views
    rep["exports"] = []
    if a.export and (a.max_faces or a.bake):
        from hmlib import export_opt as X
        if a.bake:
            try:
                rep["bake"] = X.bake_textures(all_parts, out_dir, budget_mb=a.tex_budget)
            except Exception as e:
                rep["errors"]["bake"] = user_error(e, a.model_dir)
        if a.max_faces:
            rep["faces"] = X.reduce_faces(all_parts, a.max_faces)
            if rig is not None:
                from hmlib.rigging import armature as ARM
                rep["rig"]["weights_after_max_faces"] = ARM.normalize_weights(all_parts)
    # the check render adds a floor (Cycles); it is staging, not part of the model
    for nm in ("hm_floor",):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
    for fmt in [x for x in (a.export or "").split(",") if x]:
        tag = f"_{a.tag}" if getattr(a, "tag", "") else ""
        p = os.path.abspath(os.path.join(out_dir, f"{spec.get('name', 'model')}{tag}.{fmt}"))
        if fmt == "blend":
            bpy.ops.wm.save_as_mainfile(filepath=p)
        elif fmt in ("glb", "gltf"):
            kw = {}
            if rig is not None:
                kw = dict(export_skins=True, export_def_bones=False, export_rest_position_armature=True,
                          export_extras=True, export_animations=bool(getattr(a, "rig_poses", False)))
            bpy.ops.export_scene.gltf(filepath=p, export_format="GLB" if fmt == "glb" else "GLTF_SEPARATE",
                                      export_apply=True, **kw)
        elif fmt == "fbx":
            kw = dict(add_leaf_bones=False) if rig is not None else {}
            bpy.ops.export_scene.fbx(filepath=p, use_mesh_modifiers=True, **kw)
        elif fmt == "obj":
            bpy.ops.wm.obj_export(filepath=p, apply_modifiers=True)
        elif fmt == "stl":
            bpy.ops.wm.stl_export(filepath=p, apply_modifiers=True)
        else:
            rep["errors"]["export_" + fmt] = "unknown format"
            continue
        rep["exports"].append(os.path.relpath(p, os.path.abspath(a.model_dir)))
    rep["seconds"] = round(time.time() - t0, 1)
    with open(os.path.join(out_dir, getattr(a, "report_name", "") or "assembled.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print("HM_REPORT " + json.dumps(rep))
    if rep["errors"]:
        return 1
    if getattr(a, "fail_exit", False) and (rep.get("posecheck") or {}).get("failed"):
        return 1
    return 0


def run_rig(a, spec, bld, all_parts, rep):
    """assemble --rig: armature + binding (+ pose check unless --no-posecheck). Problems in the
    rig only warn here; `hm.py posecheck` is the command that fails on them."""
    from hmlib.rigging import pipeline as RP
    try:
        res = RP.rig_model(spec, os.path.abspath(a.model_dir), all_parts, bld.bones,
                           mode=getattr(a, "rig_mode", "") or None)
    except Exception as e:  # noqa: BLE001
        rep["rig"] = {"error": user_error(e, a.model_dir), "traceback": traceback.format_exc(limit=8)}
        return None
    rep["rig"] = res.report
    if res.report.get("errors"):
        return None
    if getattr(a, "posecheck", True):
        from hmlib.rigging import posecheck as PC
        try:
            rep["posecheck"] = PC.run(spec, res, only=getattr(a, "pose_only", ""), joint=getattr(a, "joint", ""),
                                      poses=getattr(a, "poses", ""), rig_poses=getattr(a, "rig_poses", False))
            pv = rep["posecheck"].pop("pose_values", [])
            if getattr(a, "rig_poses", False) and pv:
                from hmlib.rigging import armature as ARM
                rep["posecheck"]["clip_frames"] = ARM.keyframe_poses(res.arm, res.kin, pv)
            rep["posecheck"]["text"] = PC.text(res.report, rep["posecheck"])
        except Exception as e:  # noqa: BLE001
            rep["posecheck"] = {"error": user_error(e, a.model_dir), "traceback": traceback.format_exc(limit=8)}
    return res


KIT_DEMO_ZONE = {"id": "kit", "bbox": {"min": [-0.35, -0.3, 0.0], "max": [0.35, 0.3, 0.55]}, "budget": 900,
                 "anchors": {}, "parent": None, "brief": ""}


def kit_demo(ctx):
    """The same zone code for every style: a block dressed by the style's kit."""
    body = ctx.box((0, 0, 0.16), (0.4, 0.26, 0.3), mat="primary", name="body")
    front = ctx.face(body, "-Y")
    ctx.kit.dress(front.sub(-0.5, -0.5, 0.5, 0.15))
    top = ctx.face(body, "+Z")
    ctx.kit.dress(top.sub(-0.5, -0.5, 0.5, 0.5))
    ctx.kit.vent(front.sub(-0.42, 0.2, 0.05, 0.46))
    for fu in (0.18, 0.36):
        ctx.kit.light(front.at(fu, 0.33, 0.0), front.n, r=0.022)
    head = ctx.box((0, 0.02, 0.385), (0.18, 0.14, 0.12), mat="secondary", name="head")
    hf = ctx.face(head, "-Y")
    ctx.kit.dress(hf, split=(1, 1), inset="none")
    ctx.kit.emblem(Frame(Vector(hf.at(0, 0.25, ctx.kit.thick(hf) * 2 + 0.002)), hf.u, hf.v, hf.n, 0.09, 0.05))
    side = ctx.face(body, "+X")
    ctx.kit.dress(side.sub(-0.5, -0.5, 0.5, 0.5), split=(1, 1))
    for sgn in (-1, 1):
        ctx.kit.joint((sgn * 0.235, 0, 0.18), axis=(1, 0, 0), r=0.05, length=0.07)
        arm = ctx.box((sgn * 0.3, 0, 0.1), (0.06, 0.08, 0.2), mat="secondary", name="arm")
    ctx.kit.pipe([(-0.17, 0.14, 0.05), (-0.17, 0.16, 0.3), (0.05, 0.16, 0.3)], r=0.012)
    ctx.kit.greeble(ctx.face(body, "+Y").sub(-0.1, -0.4, 0.45, 0.4))
    for fu in (-0.3, -0.1, 0.1, 0.3):
        ctx.kit.fastener(top.at(fu, -0.47), top.n, size=0.007)


def cmd_kitsheet(a):
    """One render per style of the same zone code (kit_demo), for `hm.py kit-sheet`."""
    from hmlib import styles as ST
    from hmlib.ctx import Frame as _F  # noqa: F401
    out_dir = os.path.abspath(a.out)
    os.makedirs(out_dir, exist_ok=True)
    rep = {"styles": {}, "errors": {}}
    for pid in (a.styles.split(",") if a.styles else ST.ORDER):
        try:
            fresh_scene()
            spec = {"name": "kit", "bounds": {"min": [-0.4, -0.35, 0], "max": [0.4, 0.35, 0.6]}, "seed": 1,
                    "style": S.resolve_style({"preset": pid}), "zones": [dict(KIT_DEMO_ZONE)]}
            mats = shapes.make_materials(spec["style"]["palette"])
            ctx = make_ctx(spec, a.out, spec["zones"][0], new_collection("kit"), mats)
            kit_demo(ctx)
            png = os.path.join(out_dir, f"{pid}.png")
            render.render_sheet(ctx.parts, png, views=["iso"], res=a.res, look=spec["style"].get("render"))
            rep["styles"][pid] = {"parts": len(ctx.parts), "png": png, "kit": ctx.kit.info()}
        except Exception as e:
            rep["errors"][pid] = user_error(e, a.out)
    print("HM_REPORT " + json.dumps(rep))
    return 0 if not rep["errors"] else 1


def cmd_swatch(a):
    """One sphere per palette role, in rows facing the front camera: a Cycles render (front view)
    plus a .glb of the same spheres, and where each sphere lands in the render. `hm.py swatch`
    opens the glb in the viewer and compares the colours (Lab dE) sphere by sphere."""
    import bmesh
    from bpy_extras.object_utils import world_to_camera_view
    spec = S.load(a.model_dir, a.preset or None)
    out_dir = os.path.join(a.model_dir, "out", "swatch")
    os.makedirs(out_dir, exist_ok=True)
    fresh_scene()
    pal = spec["style"]["palette"]
    mats = shapes.make_materials(pal)
    roles = [r for r in pal if r in mats]
    cols = max(1, math.ceil(math.sqrt(len(roles) * 1.4)))
    r, step = 0.05, 0.13
    coll = new_collection("swatch")
    objs = []
    for i, role in enumerate(roles):
        me = bpy.data.meshes.new(f"sw_{role}")
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=r)
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mats[role])
        ob = bpy.data.objects.new(f"swatch.{role}.0001", me)
        ob.location = ((i % cols) * step, 0.0, -(i // cols) * step)
        coll.objects.link(ob)
        objs.append(ob)
    bpy.context.view_layer.update()
    png = os.path.join(out_dir, "cycles.png")
    render.render_sheet(objs, png, views=["front"], res=a.res, look=spec["style"].get("render"),
                        engine="cycles", samples=a.samples)
    sc = bpy.context.scene
    cam = sc.camera
    spots = {}
    for ob, role in zip(objs, roles):
        c = world_to_camera_view(sc, cam, ob.location)
        spots[role] = [c.x * a.res, (1 - c.y) * a.res, r / cam.data.ortho_scale * a.res]
    fl = bpy.data.objects.get("hm_floor")
    if fl is not None:
        bpy.data.objects.remove(fl, do_unlink=True)
    glb = os.path.join(out_dir, "swatch.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_apply=True, export_lights=False,
                              export_cameras=False)
    rep = {"roles": roles, "cycles": os.path.relpath(png, a.model_dir), "glb": os.path.relpath(glb, a.model_dir),
           "spots": spots, "res": a.res, "errors": {}}
    print("HM_REPORT " + json.dumps(rep))
    return 0


def cmd_silhouette(a):
    """World-space vertex samples per zone (from the build cache) for `hm.py blueprint --built`."""
    spec = S.load(a.model_dir)
    fresh_scene()
    mats = shapes.make_materials(spec["style"]["palette"])
    bld = Builder(spec, a.model_dir, mats)
    byid = S.zones_by_id(spec)
    rep = {"zones": {}, "errors": {}}
    for w in S.build_waves(spec):
        for zid in w:
            try:
                parts = bld.leaf(byid[zid], new_collection(zid))
            except Exception as e:  # noqa: BLE001
                rep["errors"][zid] = user_error(e, a.model_dir)
                continue
            pts = []
            for ob in parts:
                if ob.type != "MESH":
                    continue
                mw = ob.matrix_world
                vs = ob.data.vertices
                step = max(1, len(vs) // 60)
                pts += [list(mw @ vs[i].co) for i in range(0, len(vs), step)]
            k = max(1, len(pts) // a.max_points)
            rep["zones"][zid] = [[round(c, 4) for c in p] for p in pts[::k]]
    with open(a.out, "w") as f:
        json.dump(rep["zones"], f)
    print("HM_REPORT " + json.dumps({"errors": rep["errors"], "zones": len(rep["zones"])}))
    return 0


def cmd_refstat(a):
    """Measure reference models (.glb/.gltf/.vrm) the way build reports measure zones: parts,
    triangles, size tiers, flat shading, materials, textures, proportions; iso thumbnail each."""
    import colorsys
    from mathutils import Vector
    out_dir = os.path.abspath(a.out)
    os.makedirs(out_dir, exist_ok=True)
    rep = {"models": {}, "errors": {}}
    for f in a.files:
        name = os.path.splitext(os.path.basename(f))[0]
        try:
            fresh_scene()
            bpy.ops.import_scene.gltf(filepath=os.path.abspath(f))
            obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
            if not obs:
                raise ValueError("no meshes")
            dg = bpy.context.evaluated_depsgraph_get()
            boxes, tris, flat, faces, meshes, vcol = [], 0, 0, 0, set(), False
            for o in obs:
                e = o.evaluated_get(dg)
                me = e.to_mesh()
                pts = [e.matrix_world @ v.co for v in me.vertices]
                if pts:
                    boxes.append((Vector([min(p[i] for p in pts) for i in range(3)]),
                                  Vector([max(p[i] for p in pts) for i in range(3)]),
                                  sum(len(pl.vertices) - 2 for pl in me.polygons)))
                tris += sum(len(pl.vertices) - 2 for pl in me.polygons)
                faces += len(me.polygons)
                flat += sum(1 for pl in me.polygons if not pl.use_smooth)
                vcol = vcol or bool(o.data.color_attributes)
                meshes.add(o.data.name)
                e.to_mesh_clear()
            lo = Vector([min(b[0][i] for b in boxes) for i in range(3)])
            hi = Vector([max(b[1][i] for b in boxes) for i in range(3)])
            diag = (hi - lo).length or 1.0
            tiers = {"L": 0, "M": 0, "S": 0}
            for b0, b1, _ in boxes:
                m = (b1 - b0).length / diag
                tiers["L" if m >= 0.25 else ("M" if m >= 0.07 else "S")] += 1
            n = max(len(boxes), 1)
            mats = [m for m in bpy.data.materials if m.users]
            tex = 0
            for m in mats:
                if m.use_nodes and any(nd.type == "TEX_IMAGE" for nd in m.node_tree.nodes):
                    tex += 1
            dim = hi - lo
            per = sorted(b[2] for b in boxes)
            rep["models"][name] = {
                "file": f, "parts": len(obs), "unique_meshes": len(meshes), "tris": tris,
                "tris_per_part_median": per[len(per) // 2] if per else 0,
                "tiers_pct": {k: round(100 * v / n) for k, v in tiers.items()},
                "flat_pct": round(100 * flat / max(faces, 1)), "vertex_colours": vcol,
                "materials": len(mats), "textured_materials": tex,
                "dims": [round(x, 3) for x in dim],
                "proportions": {"length_over_height": round(max(dim.x, dim.y) / max(dim.z, 1e-6), 2),
                                "width_over_height": round(min(dim.x, dim.y) / max(dim.z, 1e-6), 2)},
            }
            png = os.path.join(out_dir, f"{name}.png")
            render.render_sheet(obs, png, views=["iso"], res=a.res)
            rep["models"][name]["png"] = png
        except Exception as e:  # noqa: BLE001
            rep["errors"][name] = f"{type(e).__name__}: {str(e)[:200]}"
    print("HM_REPORT " + json.dumps(rep))
    return 0 if not rep["errors"] else 1


def main():
    p = argparse.ArgumentParser(prog="hm_runner")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build-zone")
    b.add_argument("model_dir")
    b.add_argument("zone")
    b.add_argument("--render", action="store_true")
    b.add_argument("--views", default="front,left,iso")
    b.add_argument("--res", type=int, default=512)
    b.add_argument("--blend", action="store_true")
    b.add_argument("--preset", default="")
    b.add_argument("--engine", default="workbench", choices=["workbench", "cycles"])
    b.add_argument("--samples", type=int, default=48)
    k = sub.add_parser("kitsheet")
    k.add_argument("out")
    k.add_argument("--styles", default="")
    k.add_argument("--res", type=int, default=420)
    q = sub.add_parser("silhouette")
    q.add_argument("model_dir")
    q.add_argument("out")
    q.add_argument("--max-points", type=int, default=4000)
    r = sub.add_parser("refstat")
    r.add_argument("out")
    r.add_argument("files", nargs="+")
    r.add_argument("--res", type=int, default=320)
    w = sub.add_parser("swatch")
    w.add_argument("model_dir")
    w.add_argument("--preset", default="")
    w.add_argument("--res", type=int, default=768)
    w.add_argument("--samples", type=int, default=64)
    s = sub.add_parser("assemble")
    s.add_argument("model_dir")
    s.add_argument("--render", action="store_true")
    s.add_argument("--views", default="front,left,iso,iso_back")
    s.add_argument("--res", type=int, default=640)
    s.add_argument("--export", default="")
    s.add_argument("--only", default="")
    s.add_argument("--exclude", default="")
    s.add_argument("--tag", default="")
    s.add_argument("--preset", default="")
    s.add_argument("--engine", default="workbench", choices=["workbench", "cycles"])
    s.add_argument("--samples", type=int, default=48)
    s.add_argument("--no-cache", action="store_true")
    s.add_argument("--max-faces", type=int, default=0)
    s.add_argument("--bake", action="store_true")
    s.add_argument("--tex-budget", type=float, default=8.0)
    s.add_argument("--rig", action="store_true")
    s.add_argument("--rig-mode", default="", choices=["", "rigid", "skinned"])
    s.add_argument("--no-posecheck", dest="posecheck", action="store_false")
    s.add_argument("--pose-only", default="")
    s.add_argument("--joint", default="")
    s.add_argument("--poses", default="")
    s.add_argument("--rig-poses", action="store_true")
    s.add_argument("--fail-exit", action="store_true")
    s.add_argument("--report-name", default="")
    a = p.parse_args(argv())
    rc = {"build-zone": cmd_build_zone, "swatch": cmd_swatch, "kitsheet": cmd_kitsheet, "refstat": cmd_refstat, "silhouette": cmd_silhouette}.get(a.cmd, cmd_assemble)(a)
    sys.stdout.flush()
    os._exit(rc)  # bpy-as-module can hang on interpreter shutdown


if __name__ == "__main__":
    main()
