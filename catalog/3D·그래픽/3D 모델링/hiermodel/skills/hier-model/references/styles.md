# Style guide: 20 presets (form, colour, materials)

`detailing.md` says how to add form and detail to any subject. This file says how that subject
should look in 20 well-known 3D styles: how masses, edges, proportions and detail behave, how to
colour it, which physical materials fit, and how much detail the style wants. Each style has
examples for several kinds of subject (characters and creatures, vehicles and machines,
buildings and props, nature), because a style is a way of shaping things, not a kind of thing.
Each section id is the preset id used in `model.json`.

Techniques only: never copy a specific copyrighted design (a named character, vehicle or logo).

## Contents
- How presets work
- Shared form rules
- Shared colour and material rules
- Quick table
- Realistic / engineered: hard_surface_real, real_robot, super_robot, used_future, military
- Stylized / NPR: low_poly, cel_anime, ligne_claire, hand_painted, animated_film
- Toys and materials: vinyl_toy, clay, voxel, ps1, tin_toy
- Genre aesthetics: steampunk, cyberpunk, product_minimal, art_deco, hologram
- Sources

---

## How presets work

```json
"style": {"preset": "hard_surface_real",
          "palette": {"primary": {"material": "chitin"}, "glass": {"material": "red_lens"},
                      "secondary": "#3a3530"},
          "language": ""}
```

- The preset supplies the palette (8 roles plus extras such as `yellow`, `glow2`, `chrome`), bevel
  width/segments, cylinder density, shape rules, size-tier targets, the bolt/rivet limit and a
  default `style.language`. Anything written in the spec wins over the preset.
- A palette value is `"#rrggbb"` (sRGB), `[r, g, b]` (linear 0-1), or a dict. A dict may start
  from a physical material, `{"material": "car_paint", "color": "#123456"}`; `hm.py materials`
  lists the library (glass, water, metals with measured reflectance, paints with clear coat,
  rubber, skin, wax, velvet, chitin, ...). Fields: `metal`, `rough`, `ior`, `transmission`,
  `absorb`/`absorb_dist`/`thickness`, `coat`, `sheen`, `sss`, `alpha`, `emit`.
- Shape rules are applied by the build itself: `shape.flat` (faceted shading), `shape.max_verts`
  (caps round parts, e.g. 8 = octagons), `shape.voxel` (every part becomes an axis-aligned box on
  a grid of that fraction of the model height).
- `hm.py build/assemble --preset <id>` tries another style on a finished model without editing
  it; `--engine cycles` renders the physical materials (refraction, coat, subsurface);
  `hm.py viewer <dir>` makes an offline HTML viewer whose style panel restyles the model live.
- The build report checks size tiers against the preset's targets and warns when bolts/rivets
  pass `fastener_max_pct`. Calm styles turn the "bare large part" check off.

## Shared form rules

These hold for every style and subject; the sections below say how a style bends them.

1. **Mass.** How many big forms and how big relative to the whole. Detailed styles: a few big
   masses carry many medium and small parts. Calm styles (toys, product, low-poly, clay): the big
   masses are most of the model.
2. **Edges.** The edge treatment is the fastest style signal. Sharp chamfer (bevel segments 1):
   engineered, anime, architectural. Rounded (3-5 segments, `bevel_ratio` 0.25+): toy, film,
   clay, product. None: low-poly, voxel, PS1, comic line art.
3. **Proportion.** Realistic styles keep real proportions; stylized ones push them (heads, hands,
   feet, doors, wheels bigger; joints, waists, supports thinner). Push the parts that carry
   character or function, and push them consistently across zones.
4. **Shape family.** Round = friendly, square = sturdy, pointed = fast or threatening (U7 in
   detailing.md). Each style has a default family; the subject can override it (a horror
   creature in a friendly style is still pointed, only softer).
5. **Detail density and scale.** Detailed styles want many small parts (size tiers S 50-75%);
   calm styles few (S 5-40%), and their details are larger, graphic and fewer.
6. **Where detail goes.** Every style keeps rest areas and focal points (U3); calm styles just
   have more rest.

## Shared colour and material rules

1. **Value first, hue second.** A model reads by light/dark pattern: one dominant value, one
   contrasting value for major blocks, small extremes (glow, black gaps) at focal points.
2. **60 / 30 / 10.** About 60% of the surface in `primary`, 30% in `secondary` or `dark`, 10% in
   `accent`, `glow`, `metal` trim. Toy and comic styles push more saturated blocks on purpose.
3. **Roles mean jobs, not colours.** `primary` = main outer surface (shell, skin, cladding,
   bodywork), `secondary` = second surface colour or large panels, `dark` = inner structure,
   gaps, recesses, `metal` = bare metal, joints, fittings, `accent` = markings and small
   signals, `rubber` = soft or rough black parts (tyres, hoses, grips, soles), `glass` =
   transparent parts (windows, lenses, eyes), `glow` = light sources. The preset picks colours,
   so the same zone code works in every style.
4. **Physically plausible values** (checked by `hm.py validate`): a surface is either a
   dielectric (`metal` 0: paint, plastic, stone, skin, wood) or a conductor (`metal` 1: bare
   metal, whose colour is its measured reflectance, 0.5-0.97). Paint on metal is a dielectric.
   Non-metal albedo stays between charcoal (~0.02-0.04 linear) and fresh snow (~0.8-0.9).
   Transparent parts use `transmission` with an `ior` and get their colour from absorption, so
   thicker parts are darker - keep `absorb` light.
5. **Colour changes follow structure** (U9): at a seam, plate edge, segment border or joint.
6. **Gloss tells material.** Rough 0.6-0.9: concrete, rubber, matte paint, clay, cloth. 0.3-0.5:
   satin plastic, worn metal, skin. 0.0-0.2: glass, chrome, lacquer, wet surfaces. A clear `coat`
   gives a glossy layer over a rough base (car paint, varnish, chitin, glazed ceramic).

## Quick table

| id | Korean | edges | small parts | bolts/rivets max | palette and materials |
|---|---|---|---|---|---|
| hard_surface_real | 하드서피스 사실주의 | small chamfer | 50-75% | - | grey / off-white + orange; steel, painted metal |
| real_robot | 리얼 로봇 메카 | sharp chamfer | 45-70% | 15% | white + blue/red + yellow; satin plastic |
| super_robot | 슈퍼 로봇 | rounded | 35-60% | 8% | red / blue / yellow + chrome; coated paint |
| used_future | 유즈드 퓨처 | small | 55-80% | - | beige / grey-green + orange, amber; matte |
| military | 군용 장비 | sharp | 50-75% | - | olive drab + tan, stencils; painted metal |
| low_poly | 로우폴리 | none, flat | 10-40% | 3% | 5-7 flat colours; matte |
| cel_anime | 셀 셰이딩 | sharp | 35-60% | 8% | white + blue + red, blue shadows |
| ligne_claire | 리뉴 클레르 | none | 35-60% | 10% | cream / mint / coral / ochre / navy |
| hand_painted | 핸드페인티드 | thick rounded | 30-55% | 12% | warm red / parchment / brass |
| animated_film | 애니메이션 영화풍 | soft rounded | 25-50% | 8% | coral + cream + sky blue; glossy plastic |
| vinyl_toy | 비닐 토이 | very rounded | 5-30% | 2% | pastel blocks; soft vinyl (light subsurface) |
| clay | 클레이 | very rounded | 10-35% | 5% | warm plasticine; wax/clay (subsurface + sheen) |
| voxel | 복셀 | cubes on grid | 20-50% | 5% | flat limited palette |
| ps1 | PS1 레트로 | none, 8-sided | 10-35% | 5% | muddy desaturated + chrome |
| tin_toy | 양철 로봇 | rolled rounded | 25-50% | 12% | glossy red / blue / cream / tin; coated |
| steampunk | 스팀펑크 | small | 55-80% | - | brass / copper / varnished wood / leather |
| cyberpunk | 사이버펑크 | sharp | 50-75% | - | carbon fibre near-black + cyan + magenta glow |
| product_minimal | 미니멀 제품 | one radius | 10-35% | 1% | white / grey / alu + one accent; glossy plastic |
| art_deco | 아르데코 | small | 35-60% | 6% | navy / ivory + gold and chrome |
| hologram | 홀로그램 | none | 50-75% | - | one cyan hue, emissive |

---

# Realistic / engineered

## hard_surface_real

**What it is.** Film-VFX realism for anything constructed or armoured: it looks manufactured,
assembled, maintained and used. The plugin's default; `detailing.md` applies in full.

**Form (any subject)**
- Three passes: big masses, medium structure, small detail. Masses are boxes and tapered boxes
  with chamfered corners rather than spheres, unless the subject is organic.
- Every part shows how it was made: thin stamped or bent plates, thick rounded castings, crisp
  machined cylinders and flanges, extrusions with constant section.
- Inner structure under outer surface (U8): a `dark` frame or skeleton visible at gaps and joints.
- Functional clusters instead of random greebles: things connect (pipes from tanks to joints,
  cables across moving parts, hatches where something would be serviced).
- Edges: small bevel (≤ 6 mm), 2 segments.

**Applied to**
- *Creatures:* armoured or bio-mechanical animals with plates over a segmented frame, hydraulic
  tendons along limbs, sensor clusters as eyes.
- *Vehicles and machines:* panel gaps, access hatches, vents near engines, wiring along frames.
- *Buildings and props:* industrial structures with service ladders, ducts, junction boxes, labels.

**Colour and materials.** Mostly desaturated: `primary` grey painted metal, `secondary`
off-white, `dark` frame, one orange safety accent. Paint is a dielectric with roughness
0.45-0.55; bare `metal` steel at 0.3; small warm `glow`. Materials: `painted_metal`, `steel`,
`powder_coat`, `rubber`, `lens`.

**Detail budget.** L 3-12 / M 20-40 / S 50-75. Fasteners on borders and flanges, not mid-panel.

**Pitfalls.** Evenly spread greeble noise; no rest areas; rainbow accents; detail that has no reason.

## real_robot

**What it is.** The Japanese "real robot" mecha lineage and its plastic model kits: believable
machines with armour over an inner frame and crisp panel lines. Works for any mechanised design
(walkers, vehicles, powered suits, drones) that should read as a kit-built machine.

**Form (any subject)**
- Faceted, angular plates: corners cut at 30-45 degrees (`chamfer_plate`, `prism`), slanted faces
  (`taper=`), V shapes on the main front surfaces. No soft rounds.
- Inner frame in `dark` grey shows at every articulation; outer plates slide over joints.
- Panel lines instead of fasteners: split plates with `panelize`, step them in 2-3 layers
  (`layered_plates`), add `trim` strips. Very few bolts.
- Thrusters, vents and nozzles as functional accents (`lathe` bells, `vent`).
- Edges: 3 mm chamfer, 1 segment.

**Applied to**
- *Creatures:* a mechanised animal with faceted shell plates per segment and frame at every joint.
- *Vehicles:* aircraft, tanks and bikes in a "kit" look: cut corners, layered armour, panel lines.
- *Props:* weapons and tools as faceted shells over a grey mechanism.

**Colour and materials.** Hero tricolour: white `primary`, blue `secondary`, red `accent`
blocks, `yellow` for vents and rims; grey frame, never pure black. Satin moulded plastic (rough
0.45, metal 0); metal only on nozzles and pistons. Few asymmetric markings.

**Detail budget.** L 3-12 / M 25-45 / S 45-70; bolts/rivets ≤ 15%.

**Pitfalls.** Bolt grids (it is a moulded kit); soft rounded bevels; a black frame that hides structure.

## super_robot

**What it is.** Heroic 1970s-style anime design: impact over plausibility, a unique and nearly
indestructible hero object.

**Form (any subject)**
- Big, simple, chunky masses with a strong emblem shape on the main face (V-crest, star, chevron).
- Push the extremities 1.3-1.6x (fists, boots, wheels, cannons); narrow waists and supports.
- One bold graphic feature per zone instead of many small ones: fins, horns, crests.
- Joints and connectors as chrome cylinders and balls, not exposed frames.
- Edges: 1 cm rounded bevel, 3 segments.

**Applied to**
- *Creatures:* a guardian beast with a crest, oversized claws, armour in colour blocks.
- *Vehicles:* a hero car or jet with a big emblem, exaggerated wheels or wings, chrome bumpers.
- *Buildings:* a hero base with a giant emblem on the facade and bold blocky towers.

**Colour and materials.** Primary colour blocks (red, blue, yellow) with chrome joints; white or
black only as separators. Glossy paint with clear coat (`car_paint` feel); bright cyan `glow`.

**Detail budget.** L 8-18 / M 25-45 / S 35-60; bolts ≤ 8%; bare-part check off.

**Pitfalls.** Greeble noise; muted colours; small fussy extremities.

## used_future

**What it is.** The analogue, worn technology of 1970s-80s science fiction and its revival as
cassette futurism: everything chunky, functional, repaired.

**Form (any subject)**
- Boxy housings with rounded-rectangle screens, toggles, push buttons, knurled knobs, handles.
- Hoses, cable looms and ducts run outside the forms; panels look added later, some mismatched.
- Kitbash density is high: clusters that read as components (`kitbash`, `vent`, `hatch`).
- Asymmetry from repairs and additions.

**Applied to**
- *Creatures:* a cyborg or service animal with bolted-on boxes, cables and a CRT eye.
- *Vehicles and rooms:* cockpits, cargo haulers, consoles with rows of switches.
- *Props:* computers, radios, tools with labels and worn paint.

**Colour and materials.** Worn utilitarian paint: beige/khaki `primary`, grey-green
`secondary`, warm near-black `dark`, faded orange `accent`, amber `glow` readouts, smoked amber
glass. Everything matte (rough 0.6-0.7), dull metal.

**Pitfalls.** Clean surfaces; touch screens; neon colours.

## military

**What it is.** Military equipment as on real armoured vehicles and their scale models: welded,
cast, stowed and stencilled.

**Form (any subject)**
- Flat slab plates meeting at angles, weld seams along joints (fine `rivet_line` or thin rods).
- Cast parts as rounded, slightly lumpy masses.
- Stowage and fittings set the scale: crates, cans, tie-down rings, tool racks, antennas, ladders.
- Repetition from running gear: `treads`, `radial_array` of road wheels.
- Edges: 4 mm chamfer, 1 segment.

**Applied to**
- *Creatures:* armour-plated war beasts or walkers with stowage strapped to the body.
- *Vehicles:* tanks, trucks, boats, aircraft.
- *Buildings and props:* bunkers, crates, field equipment, radios.

**Colour and materials.** Matte olive drab `primary` and tan `secondary` camouflage blocks
(separate plates, soft-edged patterns), off-white stencils in `accent`, almost no glow. Painted
metal (metal 0, rough 0.8); colour modulation (lighter tops) is left to the lighting.

**Pitfalls.** Gloss; saturated colours; sci-fi glow lines.

---

# Stylized / NPR

## low_poly

**What it is.** Flat-shaded low-poly art: the facets are the style.

**Form (any subject)**
- Few, large, readable polygons. Build outlines from wedges, prisms, tapered boxes and 6-8
  sided cylinders; the preset caps round parts at 8 sides and makes every face flat.
- No detail smaller than a facet; replace it with a colour change on a separate part or one step.
- Silhouette and proportion carry everything: push angles (slanted faces, pointed tips).
- No bevel.

**Applied to**
- *Creatures:* animals as faceted chunks (a fox from 20-40 parts), eyes as single dark facets.
- *Vehicles:* toy-like cars and boats from tapered boxes.
- *Nature:* rocks as tilted prisms, trees as stacked cones on a hexagonal trunk.
- *Buildings:* houses as boxes with prism roofs, windows as flat colour quads.

**Colour and materials.** A strict palette of 5-7 flat colours, no metal or gloss (rough 0.9).
Faces differ in value because they face different ways: warm key light, cool ambient.

**Detail budget.** L 15-35 / M 35-55 / S 10-40; bolts ≤ 3%; bare check off.

**Pitfalls.** Smooth shading over low geometry; many tiny parts.

## cel_anime

**What it is.** Toon / cel shading that makes 3D look like 2D animation: 2-3 flat shade
levels, dark outlines, simplified forms.

**Form (any subject)**
- Fewer, bigger forms with crisp edges (3 mm chamfer). Outlines are drawn at silhouettes, so
  separate parts with small gaps; merged parts lose their lines.
- A few strong details instead of dense small ones; flat or gently curved faces so the shade
  bands stay clean.

**Applied to**
- *Characters and creatures:* simplified anatomy, big eyes or eye shapes, clear clothing panels.
- *Vehicles:* clean bodywork, few panel lines, bold lights.
- *Buildings and nature:* simple blocks with clear roof lines; trees as clumps of big shapes.

**Colour and materials.** Flat saturated colours, shadows tinted (blue-grey), not black. No real
metal: metals are painted grey. Final Blender renders: a toon (Shader-to-RGB) setup; the viewer
uses a 3-step ramp and outlines.

**Detail budget.** L 6-15 / M 30-50 / S 35-60; bolts ≤ 8%.

**Pitfalls.** Realistic metal; dense small parts that fill with outline ink.

## ligne_claire

**What it is.** The ligne claire comic tradition and Moebius-style science fiction: uniform
black outlines, flat colours without gradients, surreal pastel palettes.

**Form (any subject)**
- The design is drawn by edges: clear gaps and steps between parts; avoid clusters of tiny parts
  that turn into black blobs.
- Elegant, elongated, slightly organic shapes: long supports, domes, fins, gentle lathe curves.
- Fine detail is a line: thin `trim` strips and shallow `panelize` steps rather than bolts.

**Applied to**
- *Creatures:* long-legged, slender beasts with domed bodies and fins.
- *Vehicles:* elegant flyers and walkers with long struts and bulbous canopies.
- *Architecture:* desert towers, domes, arches; *nature:* smooth rounded rock forms.

**Colour and materials.** Flat pastel blocks (cream, mint, coral, ochre, deep blue). Almost no
shading, no gloss, no metal; a white highlight dot on round parts at most.

**Detail budget.** L 5-15 / M 30-50 / S 35-60; bolts ≤ 10%.

**Pitfalls.** Gradients, glossy reflections, dark saturated palettes.

## hand_painted

**What it is.** Stylized hand-painted game art (MMO / MOBA family): chunky exaggerated forms
with lighting and wear painted into the colour.

**Form (any subject)**
- Chunky proportions: thick plates, big trims and straps, oversized rivets and buckles instead of
  many small ones.
- Thick rounded bevels (2 cm, 3 segments, ratio 0.25) so every edge can carry a highlight.
- Slightly wonky shapes: taper and tilt parts a few degrees.

**Applied to**
- *Characters and creatures:* big hands and feet, chunky armour or fur clumps, big readable faces.
- *Buildings and props:* crooked timber houses, chunky barrels and chests with iron straps.
- *Nature:* rounded stylized rocks, trees with big leaf clumps.

**Colour and materials.** Warm saturated colours, no pure black; brighter at the top of each form
(the viewer's painted mode darkens towards the ground); metals painted as gold/brass colour with
low metalness.

**Detail budget.** L 8-20 / M 30-50 / S 30-55; bolts ≤ 12%.

**Pitfalls.** Thin sharp plates; realistic noise; cold desaturated palettes.

## animated_film

**What it is.** Modern animated features: appealing simplified design, believable materials,
soft light.

**Form (any subject)**
- Push-and-pull proportions with a clear line of action, simple base shapes, detail subordinate
  to shape language.
- Round for friendly, square for sturdy, pointed only for menace.
- Soft generous bevels (2.5 cm, 4 segments, ratio 0.3); sparse, purposeful detail.

**Applied to**
- *Characters and creatures:* big heads and eyes, simplified hands, soft overlapping forms.
- *Vehicles:* bubbly cars with big wheels and simple faces.
- *Buildings and props:* slightly exaggerated, leaning houses, chunky furniture with soft edges.

**Colour and materials.** Warm main colour with a complementary cool accent, cream secondary.
Glossy plastic and believable clean metal; warm key, cool rim light.

**Detail budget.** L 10-25 / M 30-50 / S 25-50; bolts ≤ 8%; bare check off.

**Pitfalls.** Sharp hard-surface noise; muddy multi-colour palettes.

---

# Toys and materials

## vinyl_toy

**What it is.** Designer vinyl / art toys: compact proportions, large simple masses, smooth
surfaces, controlled colour blocks.

**Form (any subject)**
- Few large rounded masses (4 cm bevel, 5 segments, ratio 0.35) that read at thumbnail size.
- Seams only where a toy would split for moulding; graphic features (eyes, visor, stripe) as
  simple inset shapes.
- No fasteners, greebles or vents; at most one decorative detail per zone.

**Applied to**
- *Characters and creatures:* big head, tiny limbs, simple dot or slit eyes.
- *Vehicles:* squashed chubby cars and planes.
- *Buildings and props:* playset houses, chunky everyday objects.

**Colour and materials.** 3-4 pastel or pop blocks. Soft vinyl (`vinyl`: satin, a little
subsurface so edges glow slightly); "metal" is painted silver plastic.

**Detail budget.** L 20-45 / M 30-55 / S 5-30; bolts ≤ 2%; bare check off. Often 15-40 parts
per zone.

**Pitfalls.** Any hard-surface greeble; sharp edges; more than four colours.

## clay

**What it is.** Claymation / plasticine: hand-sculpted, slightly uneven, matte and waxy.

**Form (any subject)**
- Everything rounded (3 cm, 4 segments, ratio 0.35); spheres, lathes, rounded boxes.
- Slight irregularity: vary sizes a few percent and tilt parts with `ctx.rng`.
- Simplified details: a bolt is a fat dot, a pipe a rolled snake, a vent three pressed grooves.

**Applied to**
- *Characters and creatures:* lumpy bodies, ball eyes, sausage limbs.
- *Buildings and props:* wobbly walls, thick window frames, soft furniture.
- *Nature:* blobby trees and rocks.

**Colour and materials.** Warm saturated plasticine colours; `wax_clay` (subsurface + slight
sheen, rough 0.7-0.9); no metal shine.

**Detail budget.** L 15-35 / M 35-55 / S 10-35; bolts ≤ 5%; bare check off.

**Pitfalls.** Thin plates, sharp edges, metallic shine, perfect symmetry.

## voxel

**What it is.** Voxel art: cubes on one 3D grid.

**Form (any subject)**
- The preset turns on `shape.voxel` (grid = 1/80 of model height): every part becomes the
  axis-aligned box on the grid that covers it; rotations and curves disappear. So build with
  axis-aligned boxes in whole cells, curves as stair-steps, details as one-cell steps or colour
  changes, one cell of clearance where parts must stay apart.

**Applied to**
- *Creatures:* blocky animals with 1-cell eyes; legs as columns.
- *Vehicles and buildings:* stepped shapes; windows as colour cells.
- *Nature:* terraced terrain, trees as cube clusters.

**Colour and materials.** A limited flat palette; shading by colour cells; no metal; glow cells.

**Detail budget.** L 10-30 / M 30-50 / S 20-50; bolts ≤ 5%; bare check off.

**Pitfalls.** Relying on rotated or round parts; details below one cell.

## ps1

**What it is.** Late-1990s console 3D: very low polygon counts, low resolution, wobbling
vertices, dithering and fog.

**Form (any subject)**
- Very low poly: round parts capped at 8 sides, boxes and wedges, no bevels, smooth (Gouraud)
  shading. Chunky simple blocks with detail implied by colour bands.

**Applied to**
- *Creatures and characters:* blocky limbs, faces suggested by colour patches.
- *Vehicles and buildings:* simple boxes, signage and windows as colour, not geometry.

**Colour and materials.** Slightly muddy, desaturated colours; shiny chrome metal. The look comes
from display: the viewer renders at low resolution with vertex snapping and fog.

**Detail budget.** L 15-35 / M 35-55 / S 10-35; bolts ≤ 5%.

**Pitfalls.** High-res bevels and small parts; clean modern PBR.

## tin_toy

**What it is.** 1950s-60s lithographed tin toys: pressed tinplate, printed graphics, wind-up
mechanisms.

**Form (any subject)**
- Boxy pressed-tin bodies with rolled, rounded edges (1.2 cm, 3 segments).
- Signature details: porthole windows, dials, a wind-up key, visible tab joints and a few rivets,
  simple wheels or block feet.
- Printed rather than modelled detail: thin colour bands for panels, controls and faces.

**Applied to**
- *Creatures:* a tin bird or frog with printed feathers and a key in its side.
- *Vehicles:* tin cars, trains, spaceships with printed windows and drivers.
- *Buildings and props:* tin garages, toy stations, money boxes.

**Colour and materials.** Glossy lithograph red, blue, yellow and cream over bare tin (metal 1,
rough 0.25); painted parts carry a clear coat. A warm bulb `glow`.

**Detail budget.** L 10-25 / M 30-50 / S 25-50; bolts ≤ 12%; bare check off.

**Pitfalls.** Grimy weathering; dense modern greebles; matte finish.

## steampunk

**What it is.** Victorian-era technology imagined with modern ambition: steam, brass,
clockwork, leather, wood.

**Form (any subject)**
- Mechanical systems that make sense: boilers, pipes with flanges and valves, gauges with glass
  faces, gears, flywheels, springs, pistons.
- Riveted plate along every seam; curled ornament on bracket ends; straps and wood panels.
- Round forms dominate (cylinder density 1.4).

**Applied to**
- *Creatures:* clockwork animals with gear joints, brass ribs and glass-domed hearts.
- *Vehicles:* airships, steam walkers, locomotives.
- *Buildings and props:* workshops, lamps, instruments, prosthetics.

**Colour and materials.** Brass and copper (metal 1, measured reflectance), iron, `wood_varnished`
panels, `leather` straps (sheen), verdigris accents, amber glass. Separate the metals clearly.

**Detail budget.** L 3-12 / M 20-40 / S 55-80; bolts unlimited.

**Pitfalls.** Decorative gears without function; saturated colours; everything one brown.

## cyberpunk

**What it is.** Dark sleek technology and exposed cybernetics, with light as the main colour.

**Form (any subject)**
- Sleek, sharp near-black shells (4 mm chamfer) over exposed mechanism: cables, pistons, ribs.
- Light lines tracing edges and seams; emissive parts are thin strips and rings, never big areas.
- Asymmetric augmentation is welcome.

**Applied to**
- *Creatures and characters:* augmented bodies, visor slits, glowing joint rings.
- *Vehicles:* low dark bikes and cars with light strips.
- *Buildings and props:* storefronts, terminals, signage frames.

**Colour and materials.** Near-black `carbon_fiber` shells, chrome `metal`, two neon hues only
(cyan `glow`, magenta `glow2`/`accent`), wet glossy highlights.

**Detail budget.** Default hard-surface tiers.

**Pitfalls.** Warm colours; large glowing panels; more than two neon hues.

## product_minimal

**What it is.** Minimal industrial design in the Braun / Dieter Rams lineage: as little design as
possible.

**Form (any subject)**
- Few precise volumes with one consistent corner radius (1 cm, 4 segments, ratio 0.25).
- Flush split lines, hidden fasteners; the only texture is functional (hole grids, vent slots).
- One key control or feature, everything else quiet and aligned.

**Applied to**
- *Creatures and characters:* sleek companion robots or stylized animals as smooth pebble forms.
- *Vehicles:* clean concept cars, scooters, drones.
- *Buildings and props:* appliances, speakers, furniture, minimalist pavilions.

**Colour and materials.** White and light grey `plastic_glossy`, black apertures, aluminium,
one small accent colour on the key control.

**Detail budget.** L 15-40 / M 30-55 / S 10-35; bolts ≤ 1%; bare check off.

**Pitfalls.** Decoration; several accents; visible screws.

## art_deco

**What it is.** Art Deco and Streamline Moderne: stepped geometric glamour and aerodynamic speed.

**Form (any subject)**
- Stepped ziggurat masses, vertical fins, sunburst fans, chevrons, strict symmetry.
- Streamline variant: teardrop forms with horizontal speed lines and porthole lights.
- Ornament is bands and fins, never greebles.

**Applied to**
- *Creatures:* stylised, symmetric animals with stepped plates and fins (hood-ornament style).
- *Vehicles:* streamlined trains, cars, airships.
- *Buildings and props:* skyscrapers, cinemas, radios, lamps.

**Colour and materials.** Deep navy/teal and ivory, polished gold and `chrome` bands, sparing red,
warm glow behind glass; trims glossy (rough 0.08-0.25).

**Detail budget.** L 6-15 / M 30-50 / S 35-60; bolts ≤ 6%.

**Pitfalls.** Asymmetry; random greebles; matte industrial finish.

## hologram

**What it is.** A hologram or blueprint display of any subject: glowing rims and edges in one hue.

**Form (any subject)**
- The form is read through edges and Fresnel rims: keep clear splits, gaps between parts and
  distinct layers. Merged or overlapping parts become noise.

**Applied to** anything shown on a sci-fi display: a creature scan, a vehicle schematic, a
building plan.

**Colour and materials.** Tints of one hue (cyan), emissive on every role, brighter for focal
parts. In Blender: emission with a facing mix and a wireframe overlay; in the viewer: additive
Fresnel, scanlines and edge lines.

**Detail budget.** Default hard-surface tiers.

**Pitfalls.** Designs that rely on colour differences; clustered tiny parts.

---

## Sources

Research notes behind the presets (paraphrased; techniques only):

- Hard-surface workflow and manufacturing logic: 80.lv "Hard surface modeling tips and tricks";
  GarageFarm "Hard Surface Modeling in Blender".
- Shape language (round / square / triangle) and stylization: 80.lv shape-language articles;
  Blender Studio "Sprite Fright: the illusion of simplicity"; Pixar RenderMan "Stylization at Pixar".
- Real vs super robot design: Mecha anime and manga (Wikipedia); MechaBay "Real robot vs super
  robot"; TV Tropes "Real Robot Genre". Panel lining and kit colours: Goonhammer Gunpla guides.
- Used future / cassette futurism: The Ringer on 70s sci-fi design; Kevin Kelly "The Used Future".
- Military finishing: Victrix painting guides; FineScale Modeler.
- Low-poly: bugnet "Low-poly 3D: a style guide for small teams"; Game Developer "How to make low
  poly look good".
- Toon / cel shading: Autodesk "Toon shader"; Unity Toon Shader manual; Cel shading (Wikipedia).
- Ligne claire / Moebius in 3D: Maxime Heckel "Moebius-style post-processing".
- Hand-painted: 80.lv hand-painted texture guides; Valve Dota 2 character texture guide.
- Vinyl toys: Art toys (Wikipedia). Clay: Creative Bloq on the look of clay.
- Voxel: MagicaVoxel wiki. PS1: playshader-one and Godot PSX style demo.
- Tin toys: Tin toy (Wikipedia); V&A and Science Museum Group collection records.
- Steampunk: Clip Studio "Steampunk: design tips". Cyberpunk: DaVinci Resolve cyberpunk grading guide.
- Minimal product: Dieter Rams (Wikipedia, Design Museum). Art Deco / Streamline Moderne:
  Streamline Moderne (Wikipedia); Smithsonian NASM.
- Hologram: three.js hologram shader lessons.
- Physical material values: physicallybased.info; Real-Time Rendering 4th ed.; Marmoset and Unreal
  Engine PBR guides; refractiveindex.info.
