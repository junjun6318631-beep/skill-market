"""Runs INSIDE Blender (blender -b -P hm_runner.py -- ...) or with the bpy module
(python hm_runner.py ...). Called by hm.py; not meant to be run by hand.

  build-zone <model_dir> <zone_or_finish_id> [--render] [--views a,b] [--res N] [--blend] [--preset id]
  assemble   <model_dir> [--render] [--views ...] [--res N] [--export glb,blend] [--only z1,z2] [--preset id]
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
from hmlib.ctx import ZoneContext, BudgetExceeded  # noqa: E402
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


def build_leaf(spec, model_dir, zone, coll, mats):
    ctx = make_ctx(spec, model_dir, zone, coll, mats)
    mod = load_zone_module(model_dir, zone["id"])
    mod.build(ctx)
    return ctx.parts


class Builder:
    """Gets each leaf zone's parts from the cache when its hash matches, else builds (and caches)
    it. log: {zone: 'cached' | 'built'}."""

    def __init__(self, spec, model_dir, mats, use_cache=True):
        self.spec, self.model_dir, self.mats, self.use_cache = spec, os.path.abspath(model_dir), mats, use_cache
        self.memo, self.log = {}, {}

    def _hash(self, zid):
        return C.zone_hash(self.spec, self.model_dir, zid, self.memo)

    def leaf(self, zone, coll, force=False):
        zid = zone["id"]
        h = self._hash(zid)
        if self.use_cache and not force and C.is_valid(self.model_dir, zid, h):
            self.log[zid] = "cached"
            return C.load(self.model_dir, zid, coll, self.mats)
        if zone.get("mirror_of"):
            parts = self._mirror(zone, coll)
        else:
            parts = build_leaf(self.spec, self.model_dir, zone, coll, self.mats)
        C.save(self.model_dir, zid, parts, h)
        self.log[zid] = "built"
        return parts

    def _mirror(self, zone, coll):
        src_parts = []
        tmp = new_collection("_tmp_" + zone["id"])
        for leaf in S.leaves_under(self.spec, zone["mirror_of"]):
            src_parts += self.leaf(leaf, tmp)
        parts = mirror_parts(src_parts, zone["id"], coll)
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
    tg = set(z["targets"])
    ctx.all_parts = [p for p in all_parts if p.get("hm_zone") in tg]
    mod = load_zone_module(model_dir, fid, folder="finish")
    mod.build(ctx)
    for ob in ctx.parts:
        ob["hm_stage"] = "finish"
    return ctx.parts, coll


def mirror_parts(parts, target_zone_id, coll):
    """Bake each part's transform into its mesh, mirror across X, flip normals."""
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
    tiers = {"L": 0, "M": 0, "S": 0}
    large = []
    for ob, a, b in boxes:
        d = sorted(b - a)
        m = (d[1] * d[2]) ** 0.5 / max(ref, 1e-6)   # visual size ~ sqrt of the largest face area
        t = "L" if m >= 0.25 else ("M" if m >= 0.07 else "S")
        tiers[t] += 1
        if t == "L":
            large.append((ob, a, b))
    n = len(parts)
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
        hints.append(f"too few small parts for this style (aim {tg['S'][0]}-{tg['S'][1]}%): "
                     "add bolts/indicators/kitbash/greebles (tertiary pass)")
    if pct["S"] > tg["S"][1]:
        hints.append(f"too many small parts for this style (aim {tg['S'][0]}-{tg['S'][1]}%): "
                     "merge them into bigger readable forms")
    if pct["M"] < tg["M"][0] - 2:
        hints.append(f"too few medium parts (aim {tg['M'][0]}-{tg['M'][1]}%): "
                     "add plates, hatches, vents, pistons (secondary pass)")
    if pct["L"] > tg["L"][1] + 3:
        hints.append(f"too many large parts (aim {tg['L'][0]}-{tg['L'][1]}%): merge or shrink them")
    if pct["L"] < tg["L"][0] - 2 and tg["L"][0] >= 10:
        hints.append(f"too few large forms for this style (aim {tg['L'][0]}-{tg['L'][1]}%): "
                     "build with fewer, bigger masses")
    if not style.get("bare_check", True):
        bare = []
    if bare:
        hints.append(f"{len(bare)} large parts are bare: panelize/layer them or add a cluster of detail")
    fk = sum(1 for ob in parts if part_name_kind(ob) in ("bolt", "rivet"))
    fpct = round(100 * fk / n)
    fmax = style.get("fastener_max_pct")
    if fmax is not None and fpct > fmax:
        hints.append(f"bolts/rivets are {fpct}% of parts; this style allows ~{fmax}%: "
                     "remove bolt_border/rivet_line, use seams, trims or colour blocks instead")
    return {"size_tiers_pct": pct, "tier_targets": tg, "fastener_pct": fpct, "tier_counts": tiers, "bare_large": bare[:6], "bare_count": len(bare), "hints": hints}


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
            parts = Builder(spec, a.model_dir, mats).leaf(zone, coll, force=True)
        rep.update(stats(parts))
        rep["bounds"] = bounds_report(parts, zone, voxel_grid(spec))
        rep["detail"] = detail_report(parts, zone, spec["style"])
        b = rep["budget"]
        rep["budget_use"] = f"{rep['parts']}/{b} ({100 * rep['parts'] // max(1, b)}%)"
        if not is_finish:
            rep["contact"] = contact_report(spec, os.path.abspath(a.model_dir), zone, parts, mats)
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
    bld = Builder(spec, a.model_dir, mats, use_cache=not a.no_cache)
    byid = S.zones_by_id(spec)
    order = [byid[zid] for w in S.build_waves(spec) for zid in w]
    for z in order:
        if only and z["id"] not in only:
            continue
        try:
            parts = bld.leaf(z, new_collection(z["id"]))
            all_parts += parts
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
    rep["total_parts"] = len(all_parts)
    rep.update({k: v for k, v in stats(all_parts).items() if k != "parts"})
    n = max(1, sum(tier_tot.values()))
    rep["detail"] = {"size_tiers_pct": {k: round(100 * v / n) for k, v in tier_tot.items()},
                     "tier_targets": spec["style"].get("tiers"), "hints": [], "bare_large": []}
    rep["preset"] = spec["style"].get("preset")
    if a.render and all_parts:
        png = os.path.join(out_dir, "assembled.png")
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
    # the check render adds a floor (Cycles); it is staging, not part of the model
    for nm in ("hm_floor",):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
    for fmt in [x for x in (a.export or "").split(",") if x]:
        p = os.path.abspath(os.path.join(out_dir, f"{spec.get('name', 'model')}.{fmt}"))
        if fmt == "blend":
            bpy.ops.wm.save_as_mainfile(filepath=p)
        elif fmt in ("glb", "gltf"):
            bpy.ops.export_scene.gltf(filepath=p, export_format="GLB" if fmt == "glb" else "GLTF_SEPARATE",
                                      export_apply=True)
        elif fmt == "fbx":
            bpy.ops.export_scene.fbx(filepath=p, use_mesh_modifiers=True)
        elif fmt == "obj":
            bpy.ops.wm.obj_export(filepath=p, apply_modifiers=True)
        elif fmt == "stl":
            bpy.ops.wm.stl_export(filepath=p, apply_modifiers=True)
        else:
            rep["errors"]["export_" + fmt] = "unknown format"
            continue
        rep["exports"].append(os.path.relpath(p, os.path.abspath(a.model_dir)))
    rep["seconds"] = round(time.time() - t0, 1)
    with open(os.path.join(out_dir, "assembled.json"), "w") as f:
        json.dump(rep, f, indent=1)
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
    s.add_argument("--preset", default="")
    s.add_argument("--engine", default="workbench", choices=["workbench", "cycles"])
    s.add_argument("--samples", type=int, default=48)
    s.add_argument("--no-cache", action="store_true")
    s.add_argument("--max-faces", type=int, default=0)
    s.add_argument("--bake", action="store_true")
    s.add_argument("--tex-budget", type=float, default=8.0)
    a = p.parse_args(argv())
    rc = {"build-zone": cmd_build_zone, "swatch": cmd_swatch}.get(a.cmd, cmd_assemble)(a)
    sys.stdout.flush()
    os._exit(rc)  # bpy-as-module can hang on interpreter shutdown


if __name__ == "__main__":
    main()
