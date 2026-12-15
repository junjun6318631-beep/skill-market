---
name: hier-model
description: Build detailed 3D models of almost anything (creatures and robots, vehicles, buildings, props, furniture, rock and tree forms) with 1000-2000 parts in Blender by splitting the model into zones, having separate zone-builder subagents build each zone in parallel, then assembling, rendering (fast preview or physically based Cycles) and exporting (.glb/.blend/.fbx/.stl, plus an offline HTML viewer). 20 style presets (realistic hard-surface, mecha, low-poly, cel anime, vinyl toy, clay, voxel, PS1, steampunk, cyberpunk and more) set palette, form rules and detail density; a physical material library (glass with refraction and absorption, measured metals, coated paint, skin, wax, velvet ...) sets how light is absorbed, transmitted and reflected; texture recipes (fuse, displace, scatter, bump) make surfaces such as fried batter, rice, rock, bark, fur, scales and brushed metal without hundreds of loose parts. Use this whenever the user wants a 3D model with real detail, many parts, a model in a named 3D art style, realistic materials, a Blender model built from code, or says one-shot 3D output is too simple or low-detail - even if they don't mention zones, agents or Blender.
---

# Hierarchical 3D modelling

One agent writing one script produces ~100-300 parts and the detail looks blurred. This skill
splits the model into **zones** (and zones into subzones), gives each leaf zone a fixed box,
part budget and anchor points, and hands each leaf to its own **hm-zone-builder** subagent.
You are the orchestrator: you own the plan, the contracts and the assembly.

Default target: **1000-2000 parts** total, 40-200 per leaf zone.

`HM` below means `python3 <this skill's base directory>/scripts/hm.py`. Use the absolute path,
and give that same absolute path to every subagent.

## 0. Setup (once)

Run `HM doctor`. If Blender is missing, show the user its install options (a Blender 4.2+
binary on PATH or `HM_BLENDER`, or `pip install bpy` on the matching Python with `HM_PYTHON`).
Headless Linux previews also need `libegl1`.

## 1. Understand the subject and pick a style

Get from the user (or decide and state): what it is, overall size in metres, pose (keep it a
neutral standing / resting pose), colour scheme, materials, style, and the part target if not
1000-2000. If they gave reference images, list the distinctive features you see, zone by zone.
Find the subject family in `references/detailing.md` section 2 (characters, animals and
arthropods, vehicles, architecture, props, nature, machines): it suggests the zone split, the
primary forms and the detail that sells that kind of subject. Organic subjects are built as
segmented forms (primitives cannot make one smooth skin); tell the user that up front.

**Style.** Run `HM styles` and map the user's words to one preset ("Gundam-like" -> `real_robot`,
"cute toy" -> `vinyl_toy`, "Minecraft-like" -> `voxel`, "retro game" -> `ps1`, "Borderlands /
anime" -> `cel_anime`). If nothing is said, use `hard_surface_real`. Read that preset's section in
`references/styles.md` before planning: it changes the part target and budgets, not just colours.
Toy, product, clay and low-poly styles want far fewer, larger parts (often 200-600 in total);
say so to the user instead of padding to 1000+.

## 2. Write the spec

`HM init <model_dir> --name <name> --style <preset>` (`--example` copies the bundled 1200-part
realistic horror spider robot; `--example tendon` a tempura rice bowl that uses texture recipes).
Then edit `<model_dir>/model.json`. Read `references/spec.md` for the format. The essentials:

- Conventions: metres, **Z up, the model faces -Y, +X is the model's left (`_L`)**.
- Every zone has a `bbox`. Leaves have `budget` and a concrete `brief` (nouns: "pauldron with
  three stacked plates, exhaust stack, elbow piston" - not "make it cool").
- Split anything over ~200 parts into subzones under a group zone. This is the "divide again"
  step; subagents cannot spawn their own subagents, so all splitting happens here in the spec.
- Mirror symmetric halves with `mirror_of` (build `arm_L` only; `arm_R` is generated).
- Put `anchors` where zones touch and list them in `connections`.
- Things that sit on other things get `"rests_on": [...]` (food on rice, furniture on a floor):
  they are built after it and place their parts on its real surface (`ctx.place_on`).
- Work that spans several zones' surfaces (sauce, snow, dust, rust, cables) is a `"finish"`
  pass that runs after assembly (`references/spec.md`).
- `style.preset` sets palette, bevel, shape rules and detail targets. Override single colours in
  `style.palette` (`"#rrggbb"` or linear `[r,g,b]`), or give a role a physical material:
  `{"material": "glass"}`, `{"material": "car_paint", "color": "#123456"}` (`HM materials` lists
  them; fields: transmission, ior, absorb, coat, sheen, sss, alpha, emit). Add roles for anything
  special (`"bone"`, `"fur"`). `HM validate` warns about physically impossible values.
- Leave `style.language` empty to use the preset's sentence, or write your own: the shape motif,
  one real-world reference source, one anatomy/engineering source (`references/detailing.md`
  U6, U7), in the preset's vocabulary.
- Plan texture separately from parts (`references/textures.md`): for each surface decide the
  method - scatter (separate things: grains, hairs, scales), fuse (flowed or piled: batter,
  icing, snow), displace (relief: rock, bark, wrinkles), bump (finer than 1/200: pores, grain,
  weave), coat (dipped or covered all over: batter on vegetables, moss, snow), glaze (poured
  on top: sauce, syrup, honey) - and name it in the zone brief ("veg: coat + glaze tare").
  Budgets count parts; a fused crust or a scattered layer of 2600 grains is ONE part.
- Repeated structures (legs, columns, wheels, windows) can share code: put a builder function in
  `<model_dir>/shared.py` and call it from several zone modules (`from shared import build_leg`).
  Inside a zone, build a repeated thing once and copy it: `with ctx.group() as g: ...`, then
  `ctx.radial(g, 8, ...)`, `ctx.array(g, 6, move=...)`, `ctx.copy(g, mirror="x")` (linked
  meshes, references/api.md "Repeat").
- Organic shapes (fruit, vegetables, fish, leaves, horns, blades) come from `ctx.loft` (a
  profile swept along a path with varying width), not from stacked boxes or prisms: check the
  silhouette against the real thing before adding detail.
- Weight budgets by attention, not volume: faces, hands, entrances and control areas ~1.5-2x
  per volume, front over back (detailing.md U3, U10).

Then `HM validate <model_dir>` until there are no errors, and `HM tree <model_dir>` to show
the user the plan (zones, budgets) in a few lines before spending tokens on building.

## 3. Dispatch zone builders

`HM tasks <model_dir> --json` prints one contract per buildable leaf (bbox, budget, anchors,
connections, brief, parent briefs, mirrored_by, rests_on) with its `wave`, then the finish passes.

Launch one **hm-zone-builder** subagent per leaf of **wave 1**, several in the same message so
they run in parallel (`tasks --max-wave 3` splits each wave into launch groups of 3, so a usage
limit stops few builders at once); start wave 2 when wave 1's zones are built (they
need its surfaces), and so on. Finish passes go last, to the same agent type, with the
finish entry from `tasks` and "write only `finish/<id>.py`". If the hm-zone-builder agent type is not available, use a
general-purpose agent and paste `agents/hm-zone-builder.md`'s body (from the plugin root) into
its prompt. Each prompt must contain:

1. the absolute path of `hm.py` and of `<model_dir>`
2. the zone id and its full contract JSON from `tasks` (it includes a `style` block: preset,
   language, material roles, shape rules, tier targets, bolt limit, guide section)
3. `style.language`, the preset id with "read `references/styles.md#<preset>`", and the overall
   subject ("a 1.9 m red mining mech with a drill arm")
4. what neighbours look like where they meet (one line each), so seams match
5. "write only `zones/<zone>.py`; do not edit model.json, shared.py or other zones"

Write `<model_dir>/shared.py` (helpers several zones use, e.g. one leg builder) yourself
**before** dispatch: builders run in parallel and only read it.

**When a builder stops** (usage limit, error, cut-off): do not launch a fresh agent for the zone.
`HM tree` shows it as "written, not built yet". Resume the same agent with SendMessage
("continue: finish zones/<zone>.py, build it, report"), using the agent id from its launch
result; only if it cannot be resumed, start a new one and tell it the file exists and to finish
it rather than rewrite it. Never re-run whole waves after a limit: built zones are cached.

Builders reply with a short report: parts/budget, files, issues, or a **SPLIT REQUEST**.
On a split request, add the proposed subzones to the spec (zone becomes a group), validate,
and dispatch the new leaves. Zone code is independent, so re-dispatching one zone never
disturbs the others.

## 4. Assemble and review

```
HM build <model_dir> -j 2                   # every zone not built yet or changed, wave by wave
HM assemble <model_dir> --render            # all zones (cached) + finish passes -> out/assembled.png
```

Built zones are cached (`out/zones/*.parts.blend`); assemble only rebuilds zones whose code or
spec changed, so review rounds cost seconds. A zone with `rests_on` reports its lowest gap and
deepest sink; a gap of more than a few mm means it floats.

Look at `out/assembled.png` (front, left, iso, iso_back). Check:
- seams: parts meet at every connection, no floating pieces or gaps between zones
- proportions and silhouette against the subject
- consistency: colours, plate style and detail density feel like one model
- style: does it read as the preset? (edges, shape family, colour proportions; styles.md section)
- part total near target; zones far under budget are usually under-detailed
- the report's size tiers against the preset's targets (printed as "aim ..."), the bolt/rivet
  share, and zones with hints (`HM build <dir> <zone>` prints them);
  for fixes, quote the matching rule from `references/styles.md` or `references/detailing.md`

For fixes, send the specific zone's builder (resume it if possible, else a new one with the
contract) concrete instructions: "forearm armour is 3 cm too far forward; move it to y=0",
"add 40 parts of detail to the shin back". Rebuild with `HM build <model_dir> <zone> --render`
to check one zone without assembling everything. Two review rounds is usually enough.

To show the user other looks for the same model without rebuilding zones, render with
`HM assemble <model_dir> --render --preset <other>`; it does not change model.json.

Materials: Workbench previews show colour only. Before delivering, check glass, coat, metal and
subsurface once with `HM assemble <model_dir> --render --views iso --engine cycles` (about a
minute for 1200 parts at 900 px on 2 CPU cores); set `style.render.world` darker for moody
subjects.

## 5. Deliver

```
HM assemble <model_dir> --render --export glb,blend,html
```

Formats: `glb` (web, game engines, viewers), `blend`, `fbx`, `obj`, `stl` (3D printing), and
`html`: `out/<name>_viewer.html`, a single offline file (three.js inlined) with orbit, views,
explode, zone toggles and a style panel that previews all 20 presets live (palette, toon/flat/
painted/PS1/hologram materials, outlines, hiding small parts). `HM viewer <model_dir>` makes it
on its own. Give the user the paths, the final part count per zone, the render and the viewer.

For web delivery add `--max-faces 150000 --bake`:
- `--max-faces N` decimates the export (not the .blend or renders) to N triangles, taking faces
  from the meshes with the most faces per visible area; shared meshes stay shared.
- `--bake` bakes shader-only bump and noise colour into per-part normal/colour maps so the glb and
  viewer show them (largest parts first, 512 px per 10 cm, at most `--tex-budget` 8 MB).
- The viewer stores the glb gzip-compressed and uses AgX like the Cycles render.
  `HM swatch <model_dir>` measures render-vs-viewer colour per material (Lab dE, > 10 flagged);
  run it when a model's look depends on exact colours.
Give zones a `"label"` in model.json (any language) to name the viewer's zone buttons.

## Cost control

- Zone builders run on a smaller model (sonnet) by default; you review.
- Each builder gets at most 3 render checks. Renders are one contact sheet per build.
- `HM tree` / the reports are text; read images only when judging looks.
- Before a big model, pilot one zone, read its token use, and extrapolate for the user:
  `HM tasks <dir> --estimate --tokens-per-part N` prints the per-builder and total estimate
  (default 30k + 150 tokens per budgeted part). Tell the user the total before dispatch.
- More parts come cheaply from detail helpers (`panelize`, `bolts`, `greebles`, `vent`,
  `radial_array`) - a few lines each - not from hand-placing parts.

## Files

- `scripts/hm.py` - CLI (plain Python; launches Blender). `HM selftest [--quick]` checks the
  whole pipeline (synthetic model + both examples, viewer, reference renders) after changes
- `scripts/hmlib/cache.py`, `zonehash.py`, `neighbors.py` - build cache, surface proxies,
  rests_on placement and finish-pass access
- `scripts/hm_runner.py` - runs inside Blender
- `scripts/hmlib/` - `ctx` (zone API), `detail` (helpers), `shapes`, `render`, `spec`, `styles` (20 presets),
  `materials` (physical library)
- `references/api.md` - the zone-module API; builders read it, you need it only to fix code
- `references/spec.md` - model.json format and planning rules
- `references/detailing.md` - how to add form and detail to any subject: 10 universal principles,
  subject notes (characters, arthropods, vehicles, architecture, props, nature, machines), a
  checklist, the 12 hard-surface rules from 33 famous models, and the size-tier metrics
- `references/styles.md` - 20 styles: form rules for any subject, colour and physical materials,
  detail budget, pitfalls (section id = preset id)
- `scripts/hmlib/materials.py` - physical material library (IOR, measured metal reflectance,
  absorption, coat, sheen, subsurface) and plausibility checks
- `references/textures.md`, `scripts/hmlib/textures.py`, `texture_ops.py` - texture methods
  (fuse, displace, scatter, bump, coat, glaze) and 39 recipes (`HM textures`)
- `examples/tendon/` - food example: fused batter crusts, scattered rice, recipe textures
  (before/after comparison image)
- `assets/viewer.html`, `assets/three/` - viewer template and a three.js r170 bundle (MIT)
- `examples/spider_bot/` - a complete 1200-part realistic horror spider robot (3 body zones,
  4 legs from a shared builder + their mirror, physical materials; preview, Cycles render and
  a 20-style comparison)
