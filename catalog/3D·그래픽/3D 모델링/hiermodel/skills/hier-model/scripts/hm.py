#!/usr/bin/env python3
"""hm - hierarchical modelling pipeline CLI (runs on plain Python; launches Blender).

  hm.py doctor                         find Blender / bpy
  hm.py styles [id] [--json]           list the 20 style presets / show one
  hm.py materials [name]               physical material library (glass, metals, skin, ...)
  hm.py textures [name]                texture recipes: which method (fuse/displace/scatter/bump) per surface
  hm.py init <dir> [--name N] [--example [spider_bot|tendon]] [--style id]   new model folder
  hm.py validate <dir> [--strict]      check the spec (bboxes, budgets, anchors, mirrors)
  hm.py tree <dir>                     zone hierarchy with budgets and build status
  hm.py tasks <dir> [--json]           leaf zones to hand to zone-builder agents
  hm.py new-zone <dir> <zone>          write a zones/<zone>.py skeleton with its contract
  hm.py build <dir> <zone> [--render] [--views front,left,iso] [--res 512] [--blend] [--preset id]
  hm.py build <dir> [all] [-j 2] [--force]      every out-of-date zone, wave by wave (rests_on order)
  hm.py build <dir> <group> --children          the leaves of a group zone
  hm.py build <dir> <finish_id>                 one finish pass over the (cached) assembled zones
  hm.py assemble <dir> [--render] [--views ...] [--res 640] [--export glb,blend,html] [--only a,b] [--preset id]
                       [--no-cache]             reuses cached zones (out/zones/*.parts.blend) whose hash matches
  hm.py selftest [--quick] [--keep]             build the examples and check the pipeline end to end
  hm.py viewer <dir> [--out file.html] [--preset id] [--no-build]   self-contained 3D viewer with a style panel

--preset tries another style on an existing model without editing model.json.
--engine cycles renders with physically based light (glass, coat, subsurface); slower than workbench.

Blender is found via $HM_BLENDER (blender binary), $HM_PYTHON (a python that can
`import bpy`), `blender` on PATH, or this python if it has bpy.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from hmlib import spec as S  # noqa: E402
from hmlib import styles as ST  # noqa: E402

SKILL_DIR = os.path.dirname(HERE)


# ------------------------------------------------------------------ blender
def _py_has_bpy(py):
    try:
        r = subprocess.run([py, "-c", "import bpy"], capture_output=True, timeout=120)
        return r.returncode == 0
    except Exception:
        return False


def find_blender():
    """-> (kind, path) with kind 'blender' or 'python'."""
    if os.environ.get("HM_BLENDER"):
        return "blender", os.environ["HM_BLENDER"]
    if os.environ.get("HM_PYTHON"):
        return "python", os.environ["HM_PYTHON"]
    b = shutil.which("blender")
    if b:
        return "blender", b
    if _py_has_bpy(sys.executable):
        return "python", sys.executable
    return None, None


def run_blender(args, timeout=1800, fatal=True):
    kind, path = find_blender()
    if not kind:
        sys.exit("Blender not found. Run `hm.py doctor` for install options.")
    runner = os.path.join(HERE, "hm_runner.py")
    if kind == "blender":
        cmd = [path, "-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "-P", runner, "--"] + args
    else:
        cmd = [path, runner] + args
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    rep = None
    for line in r.stdout.splitlines():
        if line.startswith("HM_REPORT "):
            rep = json.loads(line[len("HM_REPORT "):])
    if rep is None:
        tail = "\n".join((r.stdout + "\n" + r.stderr).strip().splitlines()[-30:])
        msg = ("Blender stopped before writing a report (crash, out of memory, or killed). "
               "Last output:\n" + tail)
        if fatal:
            print(msg)
            sys.exit(2)
        return {"ok": False, "zone": args[2] if len(args) > 2 else "?", "error": msg}, r.returncode
    return rep, r.returncode


# ------------------------------------------------------------------ commands
def cmd_doctor(a):
    kind, path = find_blender()
    if kind:
        print(f"OK: using {kind} at {path}")
        rep = subprocess.run(([path, "-b", "--factory-startup", "--version"] if kind == "blender"
                              else [path, "-c", "import bpy;print('Blender', bpy.app.version_string)"]),
                             capture_output=True, text=True, timeout=300)
        print((rep.stdout.strip().splitlines() or ["?"])[0])
        return 0
    print("""Blender not found. Pick one:
  1) Install Blender 4.2+ and put `blender` on PATH, or set HM_BLENDER=/path/to/blender
     (Linux: download from blender.org, or `snap install blender --classic`;
      macOS: HM_BLENDER=/Applications/Blender.app/Contents/MacOS/Blender;
      Windows: HM_BLENDER="C:\\Program Files\\Blender Foundation\\Blender 4.x\\blender.exe")
  2) pip install bpy  (needs the exact Python version that bpy release targets:
     bpy 5.x -> Python 3.13, bpy 4.x -> 3.11), then set HM_PYTHON to that python.
Headless Linux also needs libEGL for previews:  apt-get install -y libegl1 libgl1""")
    return 1


BLANK = {
    "name": "model", "units": "m", "part_budget": 60, "seed": 1,
    "bounds": {"min": [-0.5, -0.5, 0.0], "max": [0.5, 0.5, 1.0]},
    "style": {"preset": "hard_surface_real", "palette": {}, "language": ""},
    "zones": [{"id": "main", "bbox": {"min": [-0.5, -0.5, 0.0], "max": [0.5, 0.5, 1.0]}, "budget": 60,
               "brief": "Describe what this zone builds."}],
}

EXAMPLES = {"spider_bot": "1200-part realistic horror spider robot (hard surface, shared leg builder)",
            "tendon": "tempura rice bowl (food: coat batter, loft eggplant, radial copies, 2600 rice grains)"}


def cmd_init(a):
    """New model folder. --example [spider_bot|tendon] copies a bundled example (spec, shared.py, zones)."""
    import shutil
    os.makedirs(os.path.join(a.dir, "zones"), exist_ok=True)
    p = os.path.join(a.dir, "model.json")
    if os.path.exists(p) and not a.force:
        sys.exit(f"{p} exists (use --force to overwrite)")
    if a.example:
        if a.example not in EXAMPLES:
            sys.exit(f"unknown example '{a.example}': " + ", ".join(EXAMPLES))
        EXAMPLE_DIR = os.path.join(SKILL_DIR, "examples", a.example)
        with open(os.path.join(EXAMPLE_DIR, "model.json"), encoding="utf-8") as f:
            data = json.load(f)
        for fn in os.listdir(os.path.join(EXAMPLE_DIR, "zones")):
            if fn.endswith(".py"):
                shutil.copy(os.path.join(EXAMPLE_DIR, "zones", fn), os.path.join(a.dir, "zones", fn))
        shutil.copy(os.path.join(EXAMPLE_DIR, "shared.py"), os.path.join(a.dir, "shared.py"))
    else:
        data = json.loads(json.dumps(BLANK))
    if a.name:
        data["name"] = a.name
    if a.style:
        if a.style not in ST.STYLES:
            sys.exit(f"unknown style '{a.style}'. Run `hm.py styles` for the list.")
        # the preset supplies palette, bevel, shape and language; keep only overrides in the spec
        data["style"] = {"preset": a.style, "palette": {}, "language": ""}
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"wrote {p}" + (f" ({a.example} example: spec, shared.py and zones/)" if a.example else ""))
    return 0


def cmd_styles(a):
    if a.json:
        print(json.dumps(ST.STYLES if not a.id else ST.STYLES.get(a.id), indent=1, ensure_ascii=False))
        return 0
    if not a.id:
        for pid, ko, en, summ in ST.summary_rows():
            print(f"{pid:<18} {ko} / {en}\n{'':<18} {summ}")
        print("\nShow one: hm.py styles <id>.  Full guide: references/styles.md#<id>.  "
              "Use: \"style\": {\"preset\": \"<id>\"} in model.json")
        return 0
    st = ST.STYLES.get(a.id)
    if not st:
        sys.exit(f"unknown style '{a.id}'. Run `hm.py styles` for the list.")
    k = st["ko"]
    print(f"{a.id}: {st['name_ko']} / {st['name_en']}\n  {k['summary']}")
    print("  shape:  " + "\n          ".join(k["shape"]))
    print("  colour: " + "\n          ".join(k["color"]))
    print("  avoid:  " + "\n          ".join(k["avoid"]))
    print(f"  language: {st['language']}")
    print("  palette: " + ", ".join(
        f"{r} " + (v.get("material") or str(v.get("color"))) + (f" emit {v['emit']}" if v.get("emit") else "")
        for r, v in st["palette"].items()))
    t = st["tiers"]
    print(f"  bevel {st['bevel']} m x{st['bevel_segments']} seg, shape {st['shape']}, "
          f"tiers L{t['L']} M{t['M']} S{t['S']}, bolts/rivets max {st['fastener_max_pct']}%")
    print(f"  guide: references/styles.md#{a.id}")
    return 0


def cmd_textures(a):
    sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))
    src = open(os.path.join(HERE, "hmlib", "textures.py"), encoding="utf-8").read()
    # textures.py imports mathutils (Blender); read the table without importing it
    import re
    rows = re.findall(r'"(\w+)":\s+\{"ko": "([^"]+)", "method": "([^"]+)",\s*"use": "([^"]+)"', src)
    for k, ko, meth, use in rows:
        if a.name and a.name != k:
            continue
        print(f"{k:<16} {ko:<16} {meth:<36} {use}")
    print('\nuse in a zone: ctx.texture(part, "rock") / ctx.texture([core] + lumps, "fried_batter")'
          '\nguide: references/textures.md')
    return 0


def cmd_materials(a):
    from hmlib import materials as M
    if a.name:
        d = M.get(a.name)
        if not d:
            sys.exit(f"unknown material '{a.name}'")
        print(json.dumps({k: v for k, v in d.items()}, ensure_ascii=False, indent=1))
        if d.get("ior"):
            print(f"normal-incidence reflectance F0 = {100 * M.f0_of_ior(float(d['ior'])):.1f}%")
        return 0
    for n, d in M.LIBRARY.items():
        tags = [t for t in ("transmission", "coat", "sheen", "sss", "emit") if d.get(t)]
        kind = "metal" if d.get("metal") else ("transparent" if d.get("transmission") else "dielectric")
        print(f"{n:<16} {d['ko']:<14} {kind:<11} {' '.join(tags):<22} {d['use']}")
    print('\nuse in model.json: "palette": {"glass": {"material": "lens", "absorb": "#b0100c"}}')
    return 0


def _load(d):
    try:
        return S.load(d)
    except S.SpecError as e:
        sys.exit(f"spec error: {e}")


def cmd_validate(a):
    spec = _load(a.dir)
    errs, warns = S.validate(spec, a.dir, a.strict)
    for e in errs:
        print("ERROR  ", e)
    for w in warns:
        print("warning", w)
    if not errs:
        total = sum(S.budget_of(spec, z["id"]) for z in S.leaves(spec))
        print(f"OK: {len(spec['zones'])} zones, {len(S.build_leaves(spec))} to build, "
              f"{len([z for z in S.leaves(spec) if z.get('mirror_of')])} mirrored, planned parts {total}")
    return 1 if errs else 0


def _zone_status(d, zid):
    mod = os.path.exists(os.path.join(d, "zones", f"{zid}.py"))
    rp = os.path.join(d, "out", "zones", f"{zid}.json")
    rep = json.load(open(rp)) if os.path.exists(rp) else None
    return mod, rep


def cmd_tree(a):
    from hmlib import zonehash as Z
    spec = _load(a.dir)
    st = Z.status(spec, os.path.abspath(a.dir))

    def walk(z, depth):
        zid = z["id"]
        b = S.budget_of(spec, zid)
        tag = ""
        if z.get("mirror_of"):
            tag = f"mirror of {z['mirror_of']}"
        elif S.is_leaf(spec, zid):
            mod, rep = _zone_status(a.dir, zid)
            if rep and rep.get("ok") and st.get(zid) == "stale":
                tag = "STALE (changed since built)"
            elif rep and rep.get("ok"):
                tag = f"built {rep['parts']} parts" + (f", {rep['bounds']['outside_count']} outside bbox" if rep['bounds']['outside_count'] else "")
            elif rep:
                tag = "BUILD FAILED"
            else:
                tag = "written, not built yet (builder stopped? resume it)" if mod else "todo"
        ro = S.zones_by_id(spec)[zid].get("rests_on")
        print(f"{'  ' * depth}{zid:<{24 - 2 * depth}} budget {b:>5}  {tag}" + (f"  (rests on {', '.join(ro)})" if ro else ""))
        for c in S.children(spec, zid):
            walk(c, depth + 1)

    for z in spec["zones"]:
        if not z.get("parent"):
            walk(z, 0)
    for f in S.finishes(spec):
        mod = os.path.exists(os.path.join(a.dir, "finish", f"{f['id']}.py"))
        print(f"finish {f['id']:<17} budget {int(f.get('budget', 0)):>5}  {'module written' if mod else 'todo'}")
    total = sum(S.budget_of(spec, z["id"]) for z in S.leaves(spec)) + sum(int(f.get("budget", 0)) for f in S.finishes(spec))
    print(f"planned total {total} (target {spec.get('part_budget')})")
    return 0


def zone_contract(spec, z):
    zid = z["id"]
    anchors = {}
    for anc in S.path_of(spec, zid):           # own anchors + inherited from parent groups
        for an in S.zones_by_id(spec)[anc]["anchors"]:
            anchors.setdefault(an, S.resolve_anchor(spec, f"{anc}.{an}"))
    conns = [c for c in spec.get("connections", [])
             if any(c[s].split(".")[0] in S.path_of(spec, zid) for s in ("a", "b"))]
    neigh = []
    for c in conns:
        for s, o in (("a", "b"), ("b", "a")):
            if c[s].split(".")[0] in S.path_of(spec, zid):
                neigh.append({"my_anchor": c[s], "meets": c[o], "at": S.resolve_anchor(spec, c[o])})
    parent_briefs = [S.zones_by_id(spec)[p].get("brief", "") for p in S.path_of(spec, zid)[:-1]]
    st = spec["style"]
    style = {"preset": st.get("preset"), "language": st.get("language", ""),
             "materials": sorted(st["palette"]), "shape": st.get("shape"), "tiers": st.get("tiers"),
             "fastener_max_pct": st.get("fastener_max_pct"),
             "guide": f"references/styles.md#{st['preset']}" if st.get("preset") else "references/detailing.md"}
    return {
        "zone": zid, "path": "/".join(S.path_of(spec, zid)), "budget": S.budget_of(spec, zid),
        "style": style,
        "bbox": z["bbox"], "anchors": anchors, "connections": neigh,
        "brief": z.get("brief", ""), "parent_briefs": [b for b in parent_briefs if b],
        "mirrored_by": [m["id"] for m in spec["zones"] if m.get("mirror_of") in S.path_of(spec, zid)],
        "rests_on": S.rests_on(spec, zid),
    }


EST_BASE = 30000   # a builder reads the brief, api.md excerpts, writes code, 2-3 builds + renders


def cmd_tasks(a):
    """Leaf zones grouped into waves: a wave may be built in parallel (one agent per zone) once the
    previous waves are built, because its zones rest on them. Finish passes come last."""
    from hmlib import zonehash as Z
    spec = _load(a.dir)
    errs, _ = S.validate(spec, a.dir)
    if errs:
        sys.exit("spec has errors; run validate first")
    st = Z.status(spec, os.path.abspath(a.dir))
    build = {z["id"]: z for z in S.build_leaves(spec)}
    out = []
    for wi, wave in enumerate(S.build_waves(spec)):
        for zid in wave:
            if zid not in build:
                continue                         # mirrors are produced from their source
            mod, rep = _zone_status(a.dir, zid)
            c = zone_contract(spec, build[zid])
            c["wave"] = wi + 1
            c["status"] = {"cached": "built", "stale": "stale (changed since built)"}.get(
                st.get(zid), "failed" if rep and not rep.get("ok") else ("written" if mod else "todo"))
            out.append(c)
    for f in S.finishes(spec):
        fz = S.finish_zone(spec, f["id"])
        mod = os.path.exists(os.path.join(a.dir, "finish", f"{f['id']}.py"))
        out.append({"zone": f["id"], "finish": True, "wave": "finish", "budget": fz["budget"],
                    "targets": fz["targets"], "brief": fz["brief"], "bbox": fz["bbox"],
                    "status": "written" if mod else "todo",
                    "module": f"finish/{f['id']}.py", "api": "ctx.find / ctx.zone_parts / ctx.surface_top"})
    if a.max_wave:
        # split each wave into launch groups of at most N agents, so a usage limit stops few at once
        regrouped, n = [], {}
        for c in out:
            if c["wave"] == "finish":
                regrouped.append(c); continue
            k = n.setdefault(c["wave"], 0); n[c["wave"]] += 1
            c["wave"] = f"{c['wave']}.{k // a.max_wave + 1}"
            regrouped.append(c)
        out = regrouped
    if a.estimate:
        for c in out:
            c["est_tokens"] = int(EST_BASE + a.tokens_per_part * c["budget"])
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        cur = None
        for c in out:
            if c["wave"] != cur:
                cur = c["wave"]
                print(f"wave {cur}:" if cur != "finish" else "finish (after assembly):")
            ro = f"  rests on {', '.join(c['rests_on'])}" if c.get("rests_on") else ""
            est = f"  ~{c['est_tokens'] // 1000}k tok" if a.estimate else ""
            print(f"  - {c['zone']:<18} budget {c['budget']:>4}  [{c['status']}]{est}{ro}  {c['brief'][:60]}")
        if a.estimate:
            todo = [c for c in out if c["status"] not in ("built",)]
            print(f"estimate: ~{sum(c['est_tokens'] for c in todo) // 1000}k tokens for {len(todo)} unbuilt zones/passes "
                  f"({EST_BASE // 1000}k + {a.tokens_per_part}/part each; calibrate with --tokens-per-part from a pilot zone's /cost)")
    return 0


FINISH_TEMPLATE = '''"""Finish pass: {fid}   (runs after every zone is assembled)
Budget: {budget} parts   targets: {targets}
Brief: {brief}

Read other zones' parts, never change them: build new parts on top.
  ctx.find("veg.*batter*")   ctx.find(zone="prawns", kind="fused")   ctx.zone_parts("rice")
  ctx.surface_top(x, y, onto="rice")   ctx.glaze(parts, mat=...)   ctx.coat(parts, ...)
"""


def build(ctx):
    pass
'''


TEMPLATE = '''"""Zone: {zid}   (path {path})
Budget: {budget} parts   bbox min {bmin} max {bmax}
Anchors (must line up with neighbours):
{anchors}
Connections:
{conns}
Brief: {brief}
Style: {style}
{mirror}"""
from hmlib import detail as D


def build(ctx):
    # 1. primary forms (big masses, 5-15 parts) - fill the bbox, respect anchors
    # 2. secondary forms (plates, frames, joints) - split masses with panelize/trim
    # 3. tertiary detail (bolts, vents, greebles, pipes) until ctx.remaining ~ 0
    pass
'''


def cmd_new_zone(a):
    spec = _load(a.dir)
    byid = S.zones_by_id(spec)
    fin = S.finish_by_id(spec)
    if a.zone in fin and a.zone not in byid:
        p = os.path.join(a.dir, "finish", f"{a.zone}.py")
        if os.path.exists(p) and not a.force:
            sys.exit(f"{p} exists")
        fz = S.finish_zone(spec, a.zone)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(FINISH_TEMPLATE.format(fid=a.zone, budget=fz["budget"], targets=", ".join(fz["targets"]),
                                           brief=fz["brief"]))
        print(f"wrote {p}")
        return 0
    if a.zone not in byid or not S.is_leaf(spec, a.zone) or byid[a.zone].get("mirror_of"):
        sys.exit(f"{a.zone} is not a buildable leaf zone")
    p = os.path.join(a.dir, "zones", f"{a.zone}.py")
    if os.path.exists(p) and not a.force:
        sys.exit(f"{p} exists")
    c = zone_contract(spec, byid[a.zone])
    if c["rests_on"]:
        c["brief"] += (f"\nRests on: {', '.join(c['rests_on'])} (built first). Place things on it with "
                       "ctx.place_on(parts, at=(x, y)) / ctx.surface_top(x, y) instead of guessing heights.")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(TEMPLATE.format(
            zid=a.zone, path=c["path"], budget=c["budget"], bmin=c["bbox"]["min"], bmax=c["bbox"]["max"],
            anchors="\n".join(f"  {k}: {v}" for k, v in c["anchors"].items()) or "  (none)",
            conns="\n".join(f"  {n['my_anchor']} meets {n['meets']} at {n['at']}" for n in c["connections"]) or "  (none)",
            brief=c["brief"],
            style=(f"{c['style']['preset']} - read {c['style']['guide']}" if c["style"]["preset"] else "default hard-surface")
                  + f"\n  materials: {', '.join(c['style']['materials'])}",
            mirror=("Mirrored automatically to: " + ", ".join(c["mirrored_by"]) + " (build only this side)\n") if c["mirrored_by"] else ""))
    print(f"wrote {p}")
    return 0


def _print_zone_report(rep):
    if not rep.get("ok"):
        print(f"FAILED {rep['zone']}:\n  {rep.get('error')}")
        if rep.get("traceback") and os.environ.get("HM_DEBUG"):
            print(rep["traceback"])
        elif rep.get("traceback"):
            print("  (full traceback: out/zones/" + rep["zone"] + ".json, or set HM_DEBUG=1)")
        return
    items = rep.get("items", 0)
    extra = f" ({items} items incl. fused/scattered)" if items and items != rep.get("parts") else ""
    print(f"zone {rep['zone']}: {rep['budget_use']} parts{extra}, {rep['base_faces']} faces, {rep['seconds']}s")
    print("  by kind: " + ", ".join(f"{k} {v}" for k, v in list(rep["by_kind"].items())[:10]))
    b = rep["bounds"]
    if b["outside_count"]:
        print(f"  WARNING {b['outside_count']} parts stick out of the zone bbox; worst:")
        for w in b["worst"]:
            print(f"    {w['part']}  by {w['outside_by_m']} m")
    else:
        print("  all parts inside the zone bbox")
    d = rep.get("detail") or {}
    if d:
        t = d["size_tiers_pct"]
        tg = d.get("tier_targets") or {"L": [3, 12], "M": [20, 40], "S": [50, 75]}
        aim = " / ".join(f"{tg[k][0]}-{tg[k][1]}" for k in "LMS")
        print(f"  size tiers: large {t['L']}%  medium {t['M']}%  small {t['S']}%  (aim ~{aim}"
              + (f", style {rep.get('preset')})" if rep.get("preset") else ")"))
        print(f"  bolts/rivets: {d.get('fastener_pct', 0)}% of parts")
        for h in d["hints"]:
            print(f"  hint: {h}")
        for b_ in d["bare_large"]:
            print(f"    bare: {b_['part']} ({b_['attached_parts']} parts on it)")
    c = rep.get("contact")
    if c:
        on = ", ".join(c["on"])
        if c.get("gap_mm") is None:
            print(f"  rests on {on}: nothing of it lies under this zone's parts")
        else:
            print(f"  rests on {on}: lowest gap {c['gap_mm']} mm, deepest sink {c['sink_mm']} mm")
            if c["gap_mm"] > 2:
                print("  hint: the zone floats above what it rests on - ctx.place_on(parts) drops it down")
        if c.get("stale"):
            print(f"  WARNING {', '.join(c['stale'])} changed since its surface was saved: rebuild it, then this zone")
    if rep.get("context"):
        n = sum(1 for v in rep["context"].values() if v == "built")
        print(f"  context: {len(rep['context'])} zones ({n} rebuilt, the rest from cache)")
    if rep.get("render"):
        print(f"  render: {rep['render']}  (views: {rep['render_views']}; magenta = zone bbox + anchors)")


def _build_one(a, zid):
    args = ["build-zone", os.path.abspath(a.dir), zid, "--views", a.views, "--res", str(a.res)]
    if a.render:
        args.append("--render")
    if a.blend:
        args.append("--blend")
    if a.preset:
        args += ["--preset", a.preset]
    if a.engine != "workbench":
        args += ["--engine", a.engine, "--samples", str(a.samples)]
    rep, rc = run_blender(args, fatal=False)
    return rep


def cmd_build_many(a, zids, label):
    """Build zones wave by wave (rests_on order), -j at a time. Skips zones whose cache is
    current unless --force."""
    from concurrent.futures import ThreadPoolExecutor
    from hmlib import zonehash as Z
    spec = _load(a.dir)
    want = set(zids)
    st = Z.status(spec, os.path.abspath(a.dir))
    failed = []
    for wi, wave in enumerate(S.build_waves(spec)):
        todo = [z for z in wave if z in want and (a.force or st.get(z) != "cached")]
        skip = [z for z in wave if z in want and z not in todo]
        if skip:
            print(f"wave {wi + 1}: up to date: {', '.join(skip)}")
        if not todo:
            continue
        bad_dep = [z for z in todo if set(S.rests_on(spec, z)) & set(failed)]
        for z in bad_dep:
            print(f"SKIP {z}: rests on a zone that failed")
        todo = [z for z in todo if z not in bad_dep]
        print(f"wave {wi + 1}: building {', '.join(todo)}" + (f"  (-j {a.jobs})" if a.jobs > 1 else ""))
        with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
            for rep in ex.map(lambda z: _build_one(a, z), todo):
                _print_zone_report(rep)
                if not rep.get("ok"):
                    failed.append(rep.get("zone"))
    if S.finishes(spec):
        print("finish passes run in `hm.py assemble` (or build one alone: hm.py build <dir> <finish id>)")
    print(f"{label}: {len(failed)} failed" + (f" ({', '.join(failed)})" if failed else ""))
    return 1 if failed else 0


def cmd_build(a):
    spec = _load(a.dir)
    byid = S.zones_by_id(spec)
    if a.zone in ("all", None, ""):
        return cmd_build_many(a, [z["id"] for z in S.leaves(spec)], "all zones")
    if a.zone in byid and not S.is_leaf(spec, a.zone) and a.children:
        return cmd_build_many(a, [z["id"] for z in S.leaves_under(spec, a.zone)], f"group {a.zone}")
    rep = _build_one(a, a.zone)
    _print_zone_report(rep)
    return 0 if rep.get("ok") else 1


def cmd_assemble(a):
    args = ["assemble", os.path.abspath(a.dir), "--views", a.views, "--res", str(a.res)]
    if a.render:
        args.append("--render")
    if a.export:
        args += ["--export", a.export]
    if a.only:
        args += ["--only", a.only]
    if a.preset:
        args += ["--preset", a.preset]
    if a.engine != "workbench":
        args += ["--engine", a.engine, "--samples", str(a.samples)]
    if a.no_cache:
        args.append("--no-cache")
    if a.max_faces:
        args += ["--max-faces", str(a.max_faces)]
    if a.bake:
        args += ["--bake", "--tex-budget", str(a.tex_budget)]
    fmts = [x for x in (a.export or "").split(",") if x]
    want_html = "html" in fmts
    fmts = [x for x in fmts if x != "html"]
    if want_html and "glb" not in fmts:
        fmts.append("glb")
    if fmts:
        i = args.index("--export") if "--export" in args else None
        if i is not None:
            args[i + 1] = ",".join(fmts)
        else:
            args += ["--export", ",".join(fmts)]
    elif "--export" in args:
        i = args.index("--export")
        del args[i:i + 2]
    rep, rc = run_blender(args)
    tgt = rep.get("target")
    print(f"assembled {rep['model']}" + (f" [style {rep['preset']}]" if rep.get("preset") else "")
          + f": {rep['total_parts']} parts" + (f" (target {tgt})" if tgt else "")
          + (f" ({rep['items']} items incl. fused/scattered)" if rep.get("items") and rep.get("items") != rep.get("total_parts") else "")
          + f", {rep.get('base_faces', 0)} faces, {rep['seconds']}s")
    for zid, z in rep["zones"].items():
        flag = f"  {z['outside']} outside bbox" if z["outside"] else ""
        t = z.get("tiers") or {}
        tiers = f"  L/M/S {t.get('L')}/{t.get('M')}/{t.get('S')}%" if t else ""
        bare = f"  {z['bare']} bare large" if z.get("bare") else ""
        nh = len(z.get("hints") or [])
        hint = f"  {nh} hint{'s' if nh > 1 else ''} (hm.py build {a.dir} {zid})" if nh else ""
        print(f"  {zid:<20} {z['parts']:>5}/{z['budget']}{tiers}{bare}{flag}{hint}")
    for fid, f in (rep.get("finish") or {}).items():
        it = f" ({f['items']} items)" if f["items"] != f["parts"] else ""
        print(f"  finish {fid:<13} {f['parts']:>5}/{f['budget']}{it}")
    cl = rep.get("cache") or {}
    if cl:
        built = [z for z, v in cl.items() if v == "built"]
        print(f"cache: {len(cl) - len(built)} zones reused" + (f", rebuilt {', '.join(built)}" if built else ""))
    for zid, e in rep["errors"].items():
        print(f"  ERROR {zid}: {e}")
    if rep.get("bake"):
        bk = rep["bake"]
        print(f"bake: {bk['parts']} parts, {bk['maps']} maps (~{bk['est_mb']} MB)"
              + (f", {bk['skipped_over_cap']} smaller parts left procedural" if bk.get("skipped_over_cap") else "")
              + (f", {len(bk['errors'])} failed: {bk['errors'][0]}" if bk.get("errors") else ""))
    if rep.get("faces"):
        fc = rep["faces"]
        print(f"faces: {fc['before_tris']} -> {fc['after_tris']} triangles in the export (budget {fc['max_tris']}, "
              f"{fc['decimated']} meshes decimated)")
    d = rep.get("detail") or {}
    if d:
        t = d["size_tiers_pct"]
        tg = d.get("tier_targets") or {"L": [3, 12], "M": [20, 40], "S": [50, 75]}
        aim = " / ".join(f"{tg[k][0]}-{tg[k][1]}" for k in "LMS")
        print(f"size tiers (per zone, summed): large {t['L']}%  medium {t['M']}%  small {t['S']}%  (aim ~{aim})")
        for h in d["hints"]:
            print(f"hint: {h}")
    if rep.get("render"):
        print(f"render: {rep['render']} (views: {rep['render_views']})")
    for e in rep.get("exports", []):
        print(f"exported: {e}")
    if want_html and not rep["errors"]:
        print(f"exported: {write_viewer(a.dir, preset=a.preset or None)}")
    return 0 if not rep["errors"] else 1


# ------------------------------------------------------------------ viewer
ASSETS = os.path.join(SKILL_DIR, "assets")


def _hexify(c):
    f = lambda x: x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    return "#" + "".join(f"{round(max(0.0, min(1.0, f(v))) * 255):02x}" for v in c[:3])


def _viewer_palette(resolved):
    """Resolved (linear) palette -> viewer palette: sRGB hex colours + physical fields."""
    out = {}
    for r, d in resolved.items():
        e = {k: v for k, v in d.items() if k not in ("color", "absorb", "sss_radius") and not k.startswith("_")}
        e["color"] = _hexify(d["color"])
        if d.get("absorb") is not None:
            e["absorb"] = _hexify(d["absorb"])
        out[r] = e
    return out


def _viewer_styles():
    out = {}
    for pid, st in ST.STYLES.items():
        e = {k: st[k] for k in ("name_ko", "name_en", "viewer", "ko", "language")}
        e["palette"] = _viewer_palette(S.resolve_style({"preset": pid})["palette"])
        out[pid] = e
    return out


# viewer light balance, matched to the Cycles check render with `hm.py swatch` (AgX both sides)
VIEWER_TUNE = {"exposure": 1.0, "light_k": 3.14, "env_k": 0.15}
if os.environ.get("HM_VIEWER_TUNE"):
    VIEWER_TUNE.update(json.loads(os.environ["HM_VIEWER_TUNE"]))


def write_viewer(model_dir, preset=None, out=None, glb=None):
    """Self-contained HTML viewer: three.js r170 + the model's .glb inlined, plus a style panel
    that restyles the model live (palette, material mode, outline, lights, hidden part kinds)."""
    import base64
    spec = _load(model_dir) if not preset else S.load(model_dir, preset)
    name = spec.get("name", "model")
    glb = glb or os.path.join(model_dir, "out", f"{name}.glb")
    if not os.path.exists(glb):
        sys.exit(f"{glb} not found; run `hm.py assemble {model_dir} --export glb` first")
    with open(os.path.join(ASSETS, "viewer.html"), encoding="utf-8") as f:
        html = f.read()
    libs = []
    for fn in ("three.bundle.min.js",):
        with open(os.path.join(ASSETS, "three", fn), encoding="utf-8") as f:
            js = f.read()
        if "</script" in js.lower():
            sys.exit(f"{fn} contains </script>; cannot inline it")
        libs.append(f"<script>/* three.js r170 + OrbitControls, GLTFLoader, RoomEnvironment (MIT) */\n{js}\n</script>")
    pid = spec["style"].get("preset")
    vstyles = _viewer_styles()
    if pid in vstyles:
        # the model's own preset shows its real palette, including model.json overrides
        vstyles[pid] = dict(vstyles[pid])
        vstyles[pid]["palette"] = _viewer_palette(spec["style"]["palette"])
        vstyles[pid]["language"] = spec["style"].get("language", "")
    data = {
        "styles": vstyles, "order": ST.ORDER, "preset": pid, "initial": pid or "original",
        "language": spec["style"].get("language", ""),
        **VIEWER_TUNE,
        "zone_names": {z["id"]: z.get("label") or z["id"] for z in spec["zones"] if S.is_leaf(spec, z["id"])},
    }
    import gzip
    with open(glb, "rb") as f:
        b64 = base64.b64encode(gzip.compress(f.read(), 9, mtime=0)).decode("ascii")
    data["gz"] = True
    title = name.replace("<", "").replace(">", "").replace("&", "")
    data_js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    for ph, val in (("<!--__THREE__-->", "\n".join(libs)), ("__GLB__", b64), ("__DATA__", data_js)):
        if html.count(ph) != 1:
            sys.exit(f"viewer template: placeholder {ph} must appear exactly once")
        html = html.replace(ph, val)
    html = html.replace("__TITLE__", title)
    out = os.path.abspath(out or os.path.join(model_dir, "out", f"{name}_viewer.html"))
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    md = os.path.abspath(model_dir)
    return os.path.relpath(out, md) if out.startswith(md + os.sep) else out


SWATCH_JS = r"""
const {chromium} = require('playwright');
(async () => {
  const [,, file, png] = process.argv;
  const b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
  const p = await b.newPage({viewport: {width: 1100, height: 900}, deviceScaleFactor: 1});
  await p.route(/^https?:/, r => r.abort());
  await p.goto('file://' + file);
  await p.waitForFunction(() => window.__viewer && window.__viewer.ready, null, {timeout: 120000});
  await p.evaluate(() => { window.__viewer.setView('front', true); });
  await p.waitForTimeout(800);
  const spots = await p.evaluate(() => window.__viewer.spots());
  await (await p.$('#c')).screenshot({path: png});
  console.log(JSON.stringify(spots));
  await b.close();
})();
"""


def _lab(rgb):
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(float(v)) for v in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def _disc_mean(img, cx, cy, rad):
    px, n, acc = img.load(), 0, [0.0, 0.0, 0.0]
    R = max(1, int(rad))
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            if dx * dx + dy * dy <= R * R:
                x, y = int(cx + dx), int(cy + dy)
                if 0 <= x < img.width and 0 <= y < img.height:
                    c = px[x, y]
                    acc = [acc[i] + c[i] for i in range(3)]
                    n += 1
    return [v / max(n, 1) for v in acc]


def cmd_swatch(a):
    """Cycles render vs the html viewer, one sphere per palette role: mean colour of each sphere's
    centre (a disc of 0.35 radius) in both, compared as CIE76 dE in Lab. dE < 10 reads as the
    same material at a glance; > 10 is flagged."""
    from PIL import Image, ImageDraw
    args = ["swatch", os.path.abspath(a.dir), "--res", str(a.res)]
    if a.preset:
        args += ["--preset", a.preset]
    out = os.path.join(a.dir, "out", "swatch")
    rj = os.path.join(out, "swatch.json")
    if a.reuse and os.path.exists(rj):
        with open(rj) as f:
            rep = json.load(f)
    else:
        rep, rc = run_blender(args)
        with open(rj, "w") as f:
            json.dump(rep, f)
    html = os.path.join(out, "swatch_viewer.html")
    write_viewer(a.dir, preset=a.preset or None, out=html, glb=os.path.join(a.dir, rep["glb"]))
    node = _node_playwright()
    if not node:
        sys.exit("swatch needs Playwright (Node: npm i playwright, or Python: pip install playwright)")
    js = os.path.join(out, "swatch.js")
    with open(js, "w") as f:
        f.write(SWATCH_JS)
    vpng = os.path.join(out, "viewer.png")
    r = subprocess.run([node, js, os.path.abspath(html), os.path.abspath(vpng)], capture_output=True, text=True,
                       timeout=300)
    if r.returncode:
        sys.exit("viewer screenshot failed:\n" + r.stderr[-2000:])
    vspots = json.loads(r.stdout.strip().splitlines()[-1])
    cimg = Image.open(os.path.join(a.dir, rep["cycles"])).convert("RGB")
    vimg = Image.open(vpng).convert("RGB")
    rows, worst = [], 0.0
    for role in rep["roles"]:
        cs = rep["spots"][role]
        vs = vspots.get(role)
        if not vs:
            continue
        c = _disc_mean(cimg, cs[0], cs[1], cs[2] * 0.35)
        v = _disc_mean(vimg, vs[0], vs[1], vs[2] * 0.35)
        lc, lv = _lab(c), _lab(v)
        de = sum((lc[i] - lv[i]) ** 2 for i in range(3)) ** 0.5
        worst = max(worst, de)
        rows.append((role, c, v, de, lc[0] - lv[0]))
    # side-by-side sheet: swatch chips (cycles | viewer) per role
    W = 420
    sheet = Image.new("RGB", (W, 22 * len(rows) + 24), (24, 26, 30))
    d = ImageDraw.Draw(sheet)
    d.text((8, 4), "role                cycles  viewer   dE", fill=(220, 220, 220))
    for i, (role, c, v, de, dl) in enumerate(rows):
        y = 24 + i * 22
        d.text((8, y + 4), role[:18], fill=(220, 220, 220))
        d.rectangle((160, y, 220, y + 18), fill=tuple(int(x) for x in c))
        d.rectangle((226, y, 286, y + 18), fill=tuple(int(x) for x in v))
        d.text((300, y + 4), f"{de:5.1f}", fill=(255, 120, 120) if de > 10 else (160, 220, 160))
    sp = os.path.join(out, "swatch_compare.png")
    sheet.save(sp)
    print(f"{'role':<20} {'dE':>5}  {'dL':>6}   (dL > 0: viewer darker)")
    for role, c, v, de, dl in sorted(rows, key=lambda x: -x[3]):
        print(f"{role:<20} {de:5.1f}  {dl:+6.1f}" + ("   <- over 10" if de > 10 else ""))
    mean = sum(x[3] for x in rows) / max(1, len(rows))
    print(f"mean dE {mean:.1f}, worst {worst:.1f}; sheet {os.path.relpath(sp, a.dir)}, "
          f"renders {rep['cycles']} and out/swatch/viewer.png")
    return 0 if worst <= a.max_de else 1


def cmd_viewer(a):
    if not a.no_build:
        args = ["assemble", os.path.abspath(a.dir), "--export", "glb"]
        if a.preset:
            args += ["--preset", a.preset]
        rep, rc = run_blender(args)
        if rep["errors"]:
            for zid, e in rep["errors"].items():
                print(f"ERROR {zid}: {e}")
            return 1
        print(f"built {rep['total_parts']} parts" + (f" with style {rep['preset']}" if rep.get("preset") else ""))
    p = write_viewer(a.dir, preset=a.preset or None, out=a.out or None)
    print(f"viewer: {p}  (open in a browser; works offline)")
    return 0


# ------------------------------------------------------------------ selftest
SELFTEST_VIEWER = r"""
import asyncio, json, sys
from playwright.async_api import async_playwright
async def main(path, styles, shot):
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=swiftshader', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 900, 'height': 640})
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:300]))
        pg.on('console', lambda m: errs.append(m.text[:300]) if m.type == 'error' else None)
        await pg.route('**/*', lambda r: r.abort() if r.request.url.startswith('http') else r.continue_())
        await pg.goto('file://' + path)
        await pg.wait_for_function('window.__viewer && window.__viewer.ready', timeout=90000)
        for s in styles:
            await pg.evaluate(f"window.__viewer.applyStyle('{s}')")
            await pg.wait_for_timeout(400)
        await pg.evaluate("window.__viewer.applyStyle('original')")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=shot)
        await b.close()
        print(json.dumps(errs))
asyncio.run(main(sys.argv[1], sys.argv[2].split(','), sys.argv[3]))
"""


class _T:
    def __init__(self):
        self.ok, self.bad, self.skipped = 0, [], []

    def check(self, name, cond, detail=""):
        if cond:
            self.ok += 1
            print(f"  ok    {name}")
        else:
            self.bad.append(name)
            print(f"  FAIL  {name}" + (f"\n        {detail}" if detail else ""))
        return cond

    def skip(self, name, why):
        self.skipped.append(name)
        print(f"  skip  {name} ({why})")


def _hm(*args, timeout=1800):
    r = subprocess.run([sys.executable, os.path.join(HERE, "hm.py")] + [str(x) for x in args],
                       capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout + r.stderr


def _glb_json(path):
    import struct
    with open(path, "rb") as f:
        b = f.read()
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n])


def _img_diff(a, b, grid=16):
    """(mean, worst tile) absolute difference (0-255) of two images at the reference's size, or
    None without PIL. The mean alone misses a whole missing limb (0.6 of 255 for one spider leg
    at 512 px); the worst of 16 x 16 tiles does not (16; identical renders give under 1)."""
    try:
        from PIL import Image, ImageChops, ImageStat
    except ImportError:
        return None
    ia = Image.open(a).convert("RGB")
    ib = Image.open(b).convert("RGB").resize(ia.size)
    d = ImageChops.difference(ia, ib).convert("L")
    mean = ImageStat.Stat(d).mean[0]
    w, h = d.size
    worst = 0.0
    for i in range(grid):
        for j in range(grid):
            box = (i * w // grid, j * h // grid, (i + 1) * w // grid, (j + 1) * h // grid)
            worst = max(worst, ImageStat.Stat(d.crop(box)).mean[0])
    return mean, worst


IMG_MEAN_MAX, IMG_TILE_MAX = 4.0, 8.0


SELFTEST_VIEWER_JS = r"""
const {chromium} = require('playwright');
(async () => {
  const [path, styles, shot] = process.argv.slice(2);
  const b = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
  const pg = await b.newPage({viewport: {width: 900, height: 640}});
  const errs = [];
  pg.on('pageerror', e => errs.push(String(e).slice(0, 300)));
  pg.on('console', m => { if (m.type() === 'error') errs.push(m.text().slice(0, 300)); });
  await pg.route('**/*', r => r.request().url().startsWith('http') ? r.abort() : r.continue());
  await pg.goto('file://' + path);
  await pg.waitForFunction('window.__viewer && window.__viewer.ready', null, {timeout: 90000});
  for (const s of styles.split(',')) { await pg.evaluate(x => window.__viewer.applyStyle(x), s); await pg.waitForTimeout(400); }
  await pg.evaluate(() => window.__viewer.applyStyle('original'));
  await pg.waitForTimeout(800);
  await pg.screenshot({path: shot});
  await pg.setViewportSize({width: 390, height: 844});
  await pg.waitForTimeout(300);
  const side = await pg.evaluate(() => { const a = document.querySelector('aside'); return a ? a.getBoundingClientRect().height : 999; });
  if (side < 200) errs.push('phone layout: style panel squashed to ' + Math.round(side) + 'px');
  await b.close();
  console.log(JSON.stringify(errs));
})().catch(e => { console.log(JSON.stringify(['viewer check crashed: ' + String(e).slice(0, 300)])); });
"""


def _node_playwright():
    """Node + its playwright module, or None. Many machines (and cloud sandboxes) have the Node
    package but not the Python one."""
    node = shutil.which("node")
    if not node:
        return None
    r = subprocess.run([node, "-e", "require('playwright')"], capture_output=True, timeout=60)
    return node if r.returncode == 0 else None


def _viewer_check(t, html, tag, work):
    shot = os.path.join(os.path.dirname(html), "viewer_check.png")
    styles = "cel_anime,voxel,hologram"
    node = _node_playwright()
    try:
        import playwright  # noqa: F401
        py_ok = True
    except ImportError:
        py_ok = False
    if node:
        scr = os.path.join(work, "_viewer_check.js")
        with open(scr, "w") as f:
            f.write(SELFTEST_VIEWER_JS)
        cmd = [node, scr, os.path.abspath(html), styles, shot]
    elif py_ok:
        scr = os.path.join(work, "_viewer_check.py")
        with open(scr, "w") as f:
            f.write(SELFTEST_VIEWER)
        cmd = [sys.executable, scr, os.path.abspath(html), styles, shot]
    else:
        t.skip(f"{tag}: viewer opens without errors",
               "no Playwright (npm i playwright, or pip install playwright && playwright install chromium)")
        return
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    try:
        errs = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        t.check(f"{tag}: viewer opens without errors", False, (r.stdout + r.stderr)[-600:])
        return
    t.check(f"{tag}: viewer opens, switches styles and fits a phone, without errors", not errs, "; ".join(errs[:3]))


def _selftest_synthetic(t, work):
    src = os.path.join(SKILL_DIR, "examples", "_selftest")
    d = os.path.join(work, "synthetic")
    shutil.copytree(src, d)
    print("synthetic model (rests_on, place_on, copies, finish, cache, errors):")
    rc, out = _hm("validate", d)
    t.check("validate", rc == 0, out[-400:])
    rc, out = _hm("build", d, "-j", "2")
    t.check("build all in waves (zone code asserts copies, place_on, surface_top)", rc == 0 and "0 failed" in out,
            out[-1200:])
    t.check("waves: table before cups/lamp_L, mirror after", out.find("building table") < out.find("building cups")
            < out.find("building lamp_R"), out[:400])
    rc, out = _hm("build", d, "dust")
    t.check("finish pass builds alone (find / zone_parts / target filter)", rc == 0 and "zone dust:" in out, out[-800:])
    rc, out = _hm("assemble", d, "--export", "glb,html")
    t.check("assemble with finish + export", rc == 0 and "exported" in out, out[-800:])
    t.check("assemble reuses every cached zone", "cache: 4 zones reused" in out and "rebuilt" not in out, out[-400:])
    glb = os.path.join(d, "out", "selftest.glb")
    if os.path.exists(glb):
        J = _glb_json(glb)
        names = [n.get("name", "") for n in J.get("nodes", [])]
        t.check("glb has no render staging (floor)", not any(n.startswith("hm_floor") for n in names), str(names[:5]))
        mats = [m["name"] for m in J.get("materials", [])]
        dup = [m for m in mats if m.rsplit(".", 1)[-1].isdigit()]
        t.check("cached zones share materials (no .001 copies)", not dup, ", ".join(dup))
        t.check("finish parts exported", any(n.startswith("dust.") for n in names))
        t.check("linked copies stored once (meshes < nodes)", len(J["meshes"]) < len(J["nodes"]),
                f"{len(J['meshes'])} meshes, {len(J['nodes'])} nodes")
    from hmlib import zonehash as Z
    with open(os.path.join(d, "zones", "table.py"), "a") as f:
        f.write("\n# changed\n")
    st = Z.status(S.load(d), d)
    t.check("editing a zone makes it and everything resting on it stale",
            st == {"table": "stale", "cups": "stale", "lamp_L": "stale", "lamp_R": "stale"}, str(st))
    rc, out = _hm("assemble", d)
    t.check("assemble rebuilds only stale zones", rc == 0 and "rebuilt" in out, out[-400:])
    # error reporting
    with open(os.path.join(d, "zones", "cups.py"), "a") as f:
        f.write("\n\ndef _broken(ctx):\n    pass\n")
    p = os.path.join(d, "zones", "cups.py")
    with open(p) as f:
        code = f.read()
    with open(p, "w") as f:
        f.write(code.replace("        dz = ctx.place_on(cup)", "        ctx.box((0, 0, 0.9), (0.1, 0.1, 0.1), mat='no_such_role')\n        dz = ctx.place_on(cup)"))
    rc, out = _hm("build", d, "cups")
    t.check("errors point at the zone file and line", rc != 0 and "zones/cups.py:" in out and "no_such_role" in out,
            out[-600:])
    rc, out = _hm("build", d, "nope")
    t.check("unknown zone names the real zones", rc != 0 and "unknown zone 'nope'" in out and "table" in out, out[-400:])
    return d


def _selftest_example(t, work, name, lo, hi, update_refs):
    d = os.path.join(work, name)
    print(f"example {name}:")
    rc, out = _hm("init", d, "--example", name)
    if not t.check(f"{name}: init", rc == 0, out[-300:]):
        return
    rc, out = _hm("validate", d)
    t.check(f"{name}: validate", rc == 0, out[-400:])
    rc, out = _hm("build", d, "-j", "2", timeout=3600)
    t.check(f"{name}: build all", rc == 0 and "0 failed" in out, out[-1200:])
    rc, out = _hm("assemble", d, "--render", "--views", "iso", "--res", "512", "--export", "glb,html", timeout=3600)
    t.check(f"{name}: assemble from cache + export", rc == 0 and "exported" in out and "rebuilt" not in out, out[-800:])
    import re
    m = re.search(r": (\d+) parts", out)
    n = int(m.group(1)) if m else -1
    t.check(f"{name}: part count {n} in {lo}-{hi}", lo <= n <= hi)
    html = [f for f in os.listdir(os.path.join(d, "out")) if f.endswith("_viewer.html")]
    if html:
        _viewer_check(t, os.path.join(d, "out", html[0]), name, work)
    png = os.path.join(d, "out", "assembled.png")
    ref = os.path.join(SKILL_DIR, "examples", name, "ref_iso.png")
    if update_refs and os.path.exists(png):
        shutil.copy(png, ref)
        print(f"  ref   updated {os.path.relpath(ref, SKILL_DIR)}")
    elif os.path.exists(ref) and os.path.exists(png):
        diff = _img_diff(ref, png)
        if diff is None:
            t.skip(f"{name}: render matches reference", "Pillow not installed")
        else:
            mean, worst = diff
            t.check(f"{name}: render matches reference (mean {mean:.1f} < {IMG_MEAN_MAX:.0f}, "
                    f"worst tile {worst:.1f} < {IMG_TILE_MAX:.0f})", mean < IMG_MEAN_MAX and worst < IMG_TILE_MAX,
                    f"compare {png} with {ref}; if the change is intended: hm.py selftest --update-refs")
    else:
        t.skip(f"{name}: render matches reference", "no reference image")
    if name == "tendon":
        _selftest_web_export(t, d)


def _selftest_web_export(t, d):
    """--max-faces and --bake on the tendon (bump on eggplant, shiitake, batter)."""
    import re
    html = os.path.join(d, "out", "tendon_viewer.html")
    before = os.path.getsize(html) if os.path.exists(html) else 0
    rc, out = _hm("assemble", d, "--export", "glb,html", "--max-faces", "60000", "--bake", timeout=3600)
    m = re.search(r"faces: (\d+) -> (\d+) triangles", out)
    t.check("web export: --max-faces 60000 keeps the export within 10%",
            rc == 0 and m and int(m.group(2)) <= 66000 and int(m.group(1)) > int(m.group(2)), out[-600:])
    m = re.search(r"bake: (\d+) parts", out)
    ok = False
    try:
        J = _glb_json(os.path.join(d, "out", "tendon.glb"))
        ok = bool(J.get("images")) and any(mt.get("normalTexture") for mt in J.get("materials", []))
    except Exception as e:
        out += f"\n{e}"
    t.check("web export: --bake puts normal maps in the glb", rc == 0 and m and int(m.group(1)) >= 3 and ok, out[-600:])
    after = os.path.getsize(html) if os.path.exists(html) else 0
    t.check(f"web export: viewer html {before / 1e6:.1f} -> {after / 1e6:.1f} MB", 0 < after < before)


def cmd_selftest(a):
    """End-to-end check of the pipeline. --quick: synthetic model only (about a minute)."""
    import tempfile
    import time
    t0 = time.time()
    kind, path = find_blender()
    if not kind:
        sys.exit("Blender not found (hm.py doctor)")
    work = tempfile.mkdtemp(prefix="hm_selftest_")
    t = _T()
    try:
        _selftest_synthetic(t, work)
        if not a.quick:
            _selftest_example(t, work, "tendon", 120, 160, a.update_refs)
            _selftest_example(t, work, "spider_bot", 1150, 1250, a.update_refs)
            sp = os.path.join(work, "spider_bot")
            if os.path.exists(sp):
                rc, out = _hm("build", sp, "legs_L")
                t.check("group zone: explains and suggests --children", rc != 0 and "group zone" in out, out[-400:])
    finally:
        if not a.keep:
            shutil.rmtree(work, ignore_errors=True)
        else:
            print(f"kept: {work}")
    print(f"\nselftest: {t.ok} passed, {len(t.bad)} failed, {len(t.skipped)} skipped, {time.time() - t0:.0f}s")
    for b in t.bad:
        print(f"  FAILED: {b}")
    if a.strict and t.skipped:
        print("--strict: skipped checks count as failures:")
        for b in t.skipped:
            print(f"  SKIPPED: {b}")
        return 1
    return 1 if t.bad else 0


def main():
    p = argparse.ArgumentParser(prog="hm.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    s = sub.add_parser("styles"); s.add_argument("id", nargs="?"); s.add_argument("--json", action="store_true")
    s = sub.add_parser("materials"); s.add_argument("name", nargs="?")
    s = sub.add_parser("textures"); s.add_argument("name", nargs="?")
    s = sub.add_parser("init"); s.add_argument("dir"); s.add_argument("--name"); s.add_argument("--example", nargs="?", const="spider_bot", default=None); s.add_argument("--force", action="store_true")
    s.add_argument("--style", default="")
    s = sub.add_parser("validate"); s.add_argument("dir"); s.add_argument("--strict", action="store_true")
    s = sub.add_parser("tree"); s.add_argument("dir")
    s = sub.add_parser("tasks"); s.add_argument("dir"); s.add_argument("--json", action="store_true")
    s.add_argument("--estimate", action="store_true", help="rough token cost per builder")
    s.add_argument("--tokens-per-part", type=int, default=150)
    s.add_argument("--max-wave", type=int, default=0, help="launch at most N builders at a time")
    s = sub.add_parser("new-zone"); s.add_argument("dir"); s.add_argument("zone"); s.add_argument("--force", action="store_true")
    s = sub.add_parser("build"); s.add_argument("dir"); s.add_argument("zone", nargs="?", default="all"); s.add_argument("--render", action="store_true")
    s.add_argument("-j", "--jobs", type=int, default=1); s.add_argument("--force", action="store_true")
    s.add_argument("--children", action="store_true")
    s.add_argument("--views", default="front,left,iso"); s.add_argument("--res", type=int, default=512); s.add_argument("--blend", action="store_true")
    s.add_argument("--preset", default="")
    s.add_argument("--engine", default="workbench", choices=["workbench", "cycles"]); s.add_argument("--samples", type=int, default=48)
    s = sub.add_parser("assemble"); s.add_argument("dir"); s.add_argument("--render", action="store_true")
    s.add_argument("--views", default="front,left,iso,iso_back"); s.add_argument("--res", type=int, default=640)
    s.add_argument("--export", default=""); s.add_argument("--only", default=""); s.add_argument("--preset", default="")
    s.add_argument("--no-cache", action="store_true")
    s.add_argument("--engine", default="workbench", choices=["workbench", "cycles"]); s.add_argument("--samples", type=int, default=48)
    s.add_argument("--max-faces", type=int, default=0, help="triangle budget for exported files (decimates where least visible)")
    s.add_argument("--bake", action="store_true", help="bake procedural bump/colour into textures so glb and the viewer show them")
    s.add_argument("--tex-budget", type=float, default=8.0, help="MB of baked textures at most")
    s = sub.add_parser("selftest"); s.add_argument("--quick", action="store_true"); s.add_argument("--keep", action="store_true")
    s.add_argument("--update-refs", action="store_true"); s.add_argument("--strict", action="store_true", help="skipped checks fail")
    s = sub.add_parser("swatch"); s.add_argument("dir"); s.add_argument("--preset", default="")
    s.add_argument("--res", type=int, default=768); s.add_argument("--max-de", type=float, default=10.0)
    s.add_argument("--reuse", action="store_true", help="reuse the last Cycles render (viewer changes only)")
    s = sub.add_parser("viewer"); s.add_argument("dir"); s.add_argument("--out", default="")
    s.add_argument("--preset", default=""); s.add_argument("--no-build", action="store_true")
    a = p.parse_args()
    fn = {"doctor": cmd_doctor, "styles": cmd_styles, "materials": cmd_materials, "textures": cmd_textures, "viewer": cmd_viewer, "init": cmd_init, "validate": cmd_validate, "tree": cmd_tree, "tasks": cmd_tasks,
          "new-zone": cmd_new_zone, "build": cmd_build, "assemble": cmd_assemble, "selftest": cmd_selftest, "swatch": cmd_swatch}[a.cmd]
    sys.exit(fn(a))


if __name__ == "__main__":
    main()
