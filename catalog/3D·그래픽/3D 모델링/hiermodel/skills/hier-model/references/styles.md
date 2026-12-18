# Style guide: 21 presets (form, colour, materials)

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
- **Each preset also has a part kit**: the same zone code (`ctx.kit.dress(frame)`,
  `ctx.kit.joint(...)`, `ctx.kit.vent(...)`, ...) builds rivet-edged round boiler plates in
  `steampunk`, split chamfered armour with hex bolts in `real_robot`, stepped plaques in
  `art_deco` and seamless pillow shells in `vinyl_toy`. So choose the style FIRST, before zones
  are planned. `hm.py kit-sheet --out DIR --styles a,b,c` renders the kits side by side to show
  the user; each section's "Part kit" paragraph lists what the kit builds and the research
  behind it. Override single kit fields in `style.kit` (references/spec.md).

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

**Part kit (`ctx.kit`).** Panels `chamfer` (corner 0.15, split (2, 2), 1 layer(s)), edge `none`, inset `greeble`; fastener `hex`, joint `frame`, vent `honeycomb`, light `lens`, pipe `plain`, emblem `stencil`, greeble density 0.6.
- Film miniatures got their detail from commercial model-kit parts (a Revell V-8 engine on Star Wars ships); greebles imply function and create scale.
- Alien (1979): sets from retrofitted old technology and scrapped aircraft sections; standardized, colour-coded industrial signage.
- Kitbashed parts are cut and filed to fit, gaps filled: blocky composite forms.
- Studied: Alien (1979) Nostromo miniatures; Star Wars ship miniatures; Close Encounters mothership; Batman Begins Tumbler.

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

**Part kit (`ctx.kit`).** Panels `chamfer` (corner 0.22, split (2, 2), 1 layer(s)), edge `none`, inset `vent`; fastener `flush`, joint `frame`, vent `slats`, light `flat`, pipe `cable`, emblem `stencil`, greeble density 0.3.
- Real robots are mass-produced industrial machines that need maintenance and malfunction.
- RX-78 (1979): cockpit in the torso, head as a camera; the intended grey-white became a white/red/blue/yellow scheme.
- Model kits expose a detailed inner frame and separate parts by colour; Macross fighters transform between jet and robot, so plates fold and slide.
- Studied: RX-78-2 Gundam; Patlabor AV-98 Ingram; Macross VF-1; Gunpla Real Grade kits.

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

**Part kit (`ctx.kit`).** Panels `slab` (corner 0.3, split (1, 1), 1 layer(s)), edge `chrome`, inset `none`; fastener `none`, joint `ball`, vent `bold`, light `bulb`, pipe `chrome`, emblem `v_crest`, greeble density 0.05.
- Super robots are one-of-a-kind, superhero-like and implausibly huge; die-cast toys (Chogokin) followed them.
- Mazinger Z: a pilot craft docks into the head; Getter Robo: three jets combine into three forms.
- Special attacks are shouted, not operated: no service detail, bold graphic shapes.
- Studied: Mazinger Z; Getter Robo; Chogokin die-cast toys.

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

**Part kit (`ctx.kit`).** Panels `slab` (corner 0.08, split (2, 1), 1 layer(s)), edge `bolts`, inset `grime`; fastener `hex`, joint `bellows`, vent `slats`, light `cube`, pipe `bundle`, emblem `stencil`, greeble density 0.85.
- Alien (1979): a working tug, lived-in and worn; old technology retrofitted, chunky switches, low-resolution screens; repainted from yellow to grey.
- Patlabor: the future as a continuation of mundane everyday life.
- Industrial signage and warning labels everywhere; nothing pristine.
- Studied: Alien (1979) Nostromo; Patlabor (Used future / Cassette futurism pages were unavailable).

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

**Part kit (`ctx.kit`).** Panels `slab` (corner 0.12, split (1, 1), 2 layer(s)), edge `weld`, inset `zimmerit`; fastener `hex`, joint `hinge`, vent `slats`, light `porthole`, pipe `plain`, emblem `stencil`, greeble density 0.55.
- Main battle tanks: an angled frontal armour slab, composite armour on turret front and sides, a rear bustle; bolt-on reactive tile boxes along the hull sides.
- Smoke-grenade launcher clusters on the turret sides, machine guns at the hatches.
- WWII tanks carried Zimmerit: a ridged or waffle-patterned paste coat. Field vehicles get so dirty the camouflage disappears; finishes avoid shine.
- Studied: M1 Abrams and its TUSK kit; Panther / Tiger / StuG with Zimmerit; CARC paint standards.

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

**Part kit (`ctx.kit`).** Panels `facet` (corner 0.25, split (1, 1), 1 layer(s)), edge `none`, inset `none`; fastener `none`, joint `cube`, vent `bold`, light `cube`, pipe `none`, emblem `none`, greeble density 0.0.
- Blocky and simple while keeping the basic shape; a few connected points per form.
- Detail goes to the important objects (characters), backgrounds stay minimal.
- Polygons cannot represent curves: keep every surface a flat facet.
- Studied: Super Mario 64; Superhot; Totally Accurate Battle Simulator.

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

**Part kit (`ctx.kit`).** Panels `round` (corner 0.25, split (1, 1), 1 layer(s)), edge `none`, inset `none`; fastener `none`, joint `soft`, vent `bold`, light `bulb`, pipe `chrome`, emblem `star`, greeble density 0.1.
- Jet Set Radio drew thicker outlines on stand-out objects; Wind Waker used oversized eyes as gameplay hints.
- Guilty Gear Xrd: anime proportions, swappable parts instead of deforming one model, and shading that ignores environment light so facets never show.
- Shading is quantized into a few bands; details are few and legible.
- Studied: Jet Set Radio; The Legend of Zelda: The Wind Waker; Okami; Guilty Gear Xrd.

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

**Part kit (`ctx.kit`).** Panels `chamfer` (corner 0.1, split (1, 1), 1 layer(s)), edge `none`, inset `none`; fastener `dome`, joint `pin`, vent `slats`, light `flat`, pipe `plain`, emblem `badge`, greeble density 0.25.
- Tintin / Blake and Mortimer: cartoon characters against carefully researched, realistic machines and backgrounds.
- Clear lines of even weight, no hatching, flat colour secondary to line, lit shadows.
- Objects keep their real construction (rivets, hinges) but drawn cleanly and sparsely.
- Studied: The Adventures of Tintin (The Blue Lotus); Blake and Mortimer; Alix; Yoko Tsuno.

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

**Part kit (`ctx.kit`).** Panels `chamfer` (corner 0.3, split (1, 1), 1 layer(s)), edge `chrome`, inset `none`; fastener `dome`, joint `ball`, vent `bold`, light `bulb`, pipe `chrome`, emblem `badge`, greeble density 0.15.
- World of Warcraft: a blend of cartoon, fantasy art and realism; Arcane: 3D frames that read like hand-painted concept art.
- Chunky oversized trims and rivets, soft painted edges instead of ink lines, light painted into the texture.
- Exaggerated proportions: big shoulders, hands and weapons.
- Studied: World of Warcraft; Arcane.

**Pitfalls.** Thin sharp plates; realistic noise; cold desaturated palettes.

## dark_fantasy

**What it is.** Grim, realistic dark fantasy as in soulslike games and Diablo: Gothic ruins,
blackened iron, worn plate armour, candles in the dark. Realistic scale and materials, darker and
more decayed than `hard_surface_real`.

**Form (any subject)**
- Real-world proportions and tall, vertical silhouettes: pointed arches, buttresses, spires,
  pinnacles, statues on plinths, long blades and polearms.
- Gothic vocabulary for architecture: pointed (lancet) arches, rib vaults, flying buttresses,
  traceried windows, crockets and finials on the tops; thick walls with deep reveals.
- Plate armour logic for anything armoured (knights, golems, doors, chests): layered plates with
  articulated lames at the joints, fluted ridges that stiffen the plate, round rivet heads,
  straps and buckles; mail or cloth showing between plates.
- Decay is the main detail: chipped edges and missing stones (cut corners and leave gaps), broken
  statues, cracked slabs, rubble at the base, roots and moss, rusted chains and torn cloth hanging
  under gravity, candle clusters with melted wax, skulls and bones as scale cues.
- Small bevels (5 mm, 2 segments): edges read sharp but worn, not chunky.

**Applied to**
- *Characters and creatures:* gaunt or massive, never cute; armour over cloth; creatures with
  bone, horn and exposed sinew; long limbs and claws.
- *Buildings:* chapels, crypts, keeps, ruined towers, bridges, graveyards, shrines.
- *Props:* weapons, altars, coffins, candelabra, cages, gallows, banners.

**Colour and materials.** Desaturated stone grey `primary`, weathered wood/leather `secondary`,
near-black soot `dark`, blackened steel `metal` (metallic, rough 0.45), a deep blood-red `accent`
for cloth and wax seals, `bone`, tarnished `gold`, warm `glow` for candles and embers. Mostly
rough and matte; light comes from one warm source against cold dark surroundings.

**Detail budget.** L 4-14 / M 25-45 / S 45-70; bolts/rivets ≤ 10%.

**Part kit (`ctx.kit`).** Panels `chamfer` (corner 0.1, split (1, 2), 2 layers), edge `rivets`, inset `flute`; fastener `dome`, joint `hinge`, vent `slats`, light `bulb`, pipe `plain`, emblem `badge`, greeble density 0.25.
- Dark fantasy is horror's "aesthetic" cousin (Stableford); FromSoftware's Demon's Souls, Dark Souls, Bloodborne and Elden Ring are its best-known games; Berserk its best-known manga.
- Dark Souls: gloomy, decrepit environments and cycles of fire and its extinguishing. Elden Ring: former settlements as ruined, dungeon-like places. Bloodborne: a decrepit Gothic, Victorian city modelled on real Romanian and Czech architecture. Diablo IV: "a medieval city", war-ravaged ruins.
- Gothic architecture: pointed arches, rib vaults, flying buttresses, large traceried windows.
- Plate armour: articulated lames for flexible joints; fluting both decorates and stiffens the plate (Maximilian armour).
- Studied (Wikipedia): Dark fantasy, Demon's Souls, Dark Souls, Bloodborne, Elden Ring, Diablo IV, Blasphemous, Berserk, Gothic architecture, Plate armour. No free downloadable reference model of this style was found (see style_references.md).

**Pitfalls.** Cute or chunky proportions; thick bevels; clean new surfaces; saturated colours
everywhere; uniform lighting; symmetric perfect ruins (break things unevenly).

**Surface (learned from the gallery chapel).** Flat single-colour stone reads as plastic here,
however good the forms. Every big stone or iron surface needs two of these three:
- *Tone breakup:* split masses into blocks or courses and alternate `primary` / `secondary` /
  `dark` (soot at the base, under arches, inside openings); never one colour per wall.
- *Relief:* `ctx.texture(part, "rock")` or `"cliff_strata"` on 2-6 hero masses (cliff, broken wall
  end, plinth), `"rust_pitting"` / `"hammered_metal"` on iron, `"skin_wrinkle"` / `"scales"` on
  creatures. The palette's `bump` gives the rest pores in Cycles renders (export with `--bake` to
  keep them in the glb). Displace is heavy: keep each zone under ~150k faces (the build report warns).
- *Growth and grime:* `ctx.texture(part, "moss_cover", where=up-facing)` on tops and ledges,
  rubble and bones at bases, drips of wax, chains and cloth hanging under gravity.
Lighting is dark: give the focal object (a statue, a creature's head) a warm `glow` near it or
place it where the key light reaches; otherwise it vanishes in the Cycles render.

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

**Part kit (`ctx.kit`).** Panels `round` (corner 0.3, split (1, 1), 1 layer(s)), edge `none`, inset `none`; fastener `dome`, joint `soft`, vent `bold`, light `bulb`, pipe `chrome`, emblem `badge`, greeble density 0.2.
- Toy Story: 400 models; characters sculpted in clay first; the spacesuit drew on Apollo suits and action figures; 212 of Woody's 723 controls were in the face.
- Believable wear is designed in: banged-up doors, scuffed floors.
- Appealing simplified shapes; avoid near-human realism (uncanny valley).
- Studied: Toy Story; Spider-Man: Into the Spider-Verse.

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

**Part kit (`ctx.kit`).** Panels `pillow` (corner 0.45, split (1, 1), 1 layer(s)), edge `none`, inset `decal`; fastener `none`, joint `peg`, vent `none`, light `dot`, pipe `none`, emblem `printed`, greeble density 0.0.
- Designer toys (Bearbrick, Munny, Dunny, Qee): one standard mould reused, with the theme in the paint (deco), not the sculpt.
- A Bearbrick has nine separable parts (head, torso, hips, arms, hands, legs) and eight joints: simple cylinder pegs between soft masses.
- Rotocast PVC or resin with automotive paint; stubby limbs, pot belly, big head.
- Studied: Dunny; Munny; Be@rbrick; Qee.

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

**Part kit (`ctx.kit`).** Panels `lump` (corner 0.4, split (1, 1), 1 layer(s)), edge `none`, inset `none`; fastener `none`, joint `soft`, vent `bold`, light `bulb`, pipe `none`, emblem `none`, greeble density 0.0.
- Wallace and Gromit: simple deformable silhouettes; Gromit has no mouth and acts with his brow; a dog was chosen because it was easier to make in Plasticine.
- Characters sit on wire / ball-and-socket armatures; features use silicone and resin parts.
- Plasticine never hardens: fingerprints and small imperfections are the look.
- Studied: Wallace & Gromit.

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

**Part kit (`ctx.kit`).** Panels `box` (corner 0.0, split (1, 1), 1 layer(s)), edge `none`, inset `none`; fastener `none`, joint `cube`, vent `printed`, light `cube`, pipe `none`, emblem `none`, greeble density 0.0.
- Minecraft: cubes on a 1x1 grid drawn as polygon cubes; each voxel holds one colour.
- Vehicle games built from voxels plus a few premade components (Robocraft).
- Never rotate voxels off the grid: it aliases badly.
- Studied: Minecraft; 3D Dot Game Heroes; Cube World; C&C Tiberian Sun / Red Alert 2 vehicles; Robocraft; Teardown.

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

**Part kit (`ctx.kit`).** Panels `box` (corner 0.0, split (1, 1), 1 layer(s)), edge `none`, inset `decal`; fastener `none`, joint `cube`, vent `printed`, light `flat`, pipe `plain`, emblem `printed`, greeble density 0.1.
- PlayStation era (1995-2000): about 90,000 textured Gouraud-shaded polygons per second, 1 MB of video memory, affine textures that warp, no filtering, wobbling vertices.
- Detail lives in small textures and painted decals, not geometry; few, large polygons.
- Large polygons near the camera were subdivided to hide warping.
- Studied: Tomb Raider; Final Fantasy VII; Wipeout; Crash Bandicoot; Tekken; Resident Evil; Metal Gear Solid.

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

**Part kit (`ctx.kit`).** Panels `sheet` (corner 0.2, split (1, 1), 1 layer(s)), edge `rolled`, inset `decal`; fastener `tab`, joint `tab`, vent `printed`, light `dot`, pipe `chrome`, emblem `printed`, greeble density 0.1.
- 1950s tinplate robots and cars (Marx, Japanese makers): sheets lithographed while flat, then die-formed and joined with small bent tabs.
- All markings (dials, rivets, windows, panel lines) are printed, not modelled.
- Rolled edges, pressed bulges, wind-up keys and battery boxes.
- Studied: Robby the Robot tin toy; Mr. Atomic; Marx toys; 1950s Japanese tin toys.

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

**Part kit (`ctx.kit`).** Panels `round` (corner 0.12, split (2, 1), 1 layer(s)), edge `rivets`, inset `none`; fastener `brass`, joint `gear`, vent `porthole`, light `porthole`, pipe `flanged`, emblem `gear`, greeble density 0.7.
- Technology as the 19th century imagined it: Verne's Nautilus is a long cylinder with conical ends; screen versions add tumblehome hulls, rounded deckhouses, girderwork.
- Polished brass, iron, wood and leather; cogs, portholes, gauges; no chrome.
- Hulls stay simple; density goes into machinery and interiors.
- Studied: Nautilus (Verne, and the 1954/1969 films); Paris Metro Arts et Metiers station; TARDIS 1976 console room.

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

**Part kit (`ctx.kit`).** Panels `slab` (corner 0.1, split (2, 2), 1 layer(s)), edge `glow`, inset `decal`; fastener `hex`, joint `bellows`, vent `glow`, light `neon`, pipe `bundle`, emblem `sign`, greeble density 0.8.
- Blade Runner: flying cars, a dominating corporate tower, animated billboards; a high-tech but decaying future.
- Ghost in the Shell: streets based on Hong Kong, countless signs; neck ports on bodies.
- Dense street clutter, cables and signage; avoid utopian gleam.
- Studied: Blade Runner (spinner, Tyrell building); Akira; Ghost in the Shell.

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

**Part kit (`ctx.kit`).** Panels `round` (corner 0.08, split (1, 1), 1 layer(s)), edge `none`, inset `none`; fastener `none`, joint `pin`, vent `dots`, light `dot`, pipe `none`, emblem `logo`, greeble density 0.0.
- Braun under Dieter Rams: the SK 4 radiogram (1956) stopped appliances looking like furniture; T3 radio, ET66 calculator, the cylinder lighter.
- Austere rectilinear bodies and cylinders; speaker holes as a regular dot grid; one accent colour on a control.
- 'As little design as possible': no decoration, nothing fashionable.
- Studied: Braun SK 4, T2, T3, ET66; Vitsoe 606 shelving (Dieter Rams).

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

**Part kit (`ctx.kit`).** Panels `stepped` (corner 0.0, split (1, 1), 3 layer(s)), edge `chrome`, inset `flute`; fastener `none`, joint `pin`, vent `speedlines`, light `porthole`, pipe `chrome`, emblem `sunburst`, greeble density 0.1.
- Chrysler Building (1930): setbacks on many floors, a stainless crown ribbed in a sunburst, eagles and radiator-cap ornaments; flush windows, aluminium spandrels.
- Streamline Moderne: rounded corners, long horizontals, horizontal grooves (speed lines), porthole windows, raked grilles, chrome hardware, polished surfaces.
- Deco ornament concentrates at the crown, entrance and corners; streamline strips it.
- Studied: Chrysler Building; Julian Medical Building; Chrysler Airflow; Pioneer Zephyr.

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

**Part kit (`ctx.kit`).** Panels `box` (corner 0.0, split (1, 1), 1 layer(s)), edge `wire`, inset `none`; fastener `none`, joint `pin`, vent `slats`, light `dot`, pipe `plain`, emblem `none`, greeble density 0.2.
- Tron (1982): figures and vehicles as glowing outlines on black, built from 'a neon line'; factions told apart by colour.
- A real hologram is a volume with parallax, visible only when lit right.
- Shape reads through edges and silhouette, not surface detail.
- Studied: Tron (1982); Tron: Legacy.

**Pitfalls.** Designs that rely on colour differences; clustered tiny parts.

---

## Measured reference models

`references/style_references.md` holds measurements of 34 freely licensed reference models
(part counts, size tiers, flat vs smooth shading, materials, proportions) per style, and which
styles have no free reference. `hm.py ref <file.glb|.gltf|.vrm|.vox> --style <preset>` measures
another model the same way and compares it with the preset's targets.

## Sources

Research notes behind the presets (paraphrased; techniques only):

- Part kits (v0.8): Wikipedia articles on each style and on the works listed under "Studied" in
  every section (56 of 58 pages read; "Used future" and "Cassette futurism" were unavailable).
  Facts were reduced to construction rules - how plates are made, joined and finished - never to
  a copy of a named design.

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
