# Detailing guide: form and detail for any subject

How to turn a rough blockout into a model that reads as detailed and believable - a creature, a
building, a car, a chair, a rock formation or a robot. Section 1 holds for every subject;
section 2 adapts it to the common subject families; section 4 keeps the hard-surface rules
learned from 33 famous film and kit models, for machines.

Use these as **techniques**. Never copy a specific copyrighted design (its name, look or
characteristic silhouette) unless the user owns it.

A style preset changes the amounts: toy, product, clay, low-poly, voxel and PS1 styles want few
small parts; cel and comic styles want clearly separated parts. Read your preset's section in
`styles.md` first; the build report uses the preset's size-tier targets.

This plugin builds with primitives (boxes, cylinders, lathes, prisms, spheres). Hard and
constructed subjects map directly. Organic subjects (animals, people, plants) are approximated
by segments: tapered boxes, lathed profiles, chains of spheres and `between` rods. Plan them as
segmented forms (like an articulated figure or a carved wooden model), not as one smooth skin.

## Contents
1. Universal principles U1-U10 (any subject)
2. Subject notes: characters, animals and arthropods, vehicles, architecture, props and
   furniture, nature and terrain, machines and robots
3. Detail pass checklist (one zone, any subject)
4. Hard-surface rules R1-R12 (machines)
5. Case notes: 33 famous hard-surface models
6. Reading the build report's detail metrics

---

## 1. Universal principles

### U1. Silhouette first
A model is recognised by its outline before any detail is seen: a spider by eight bent legs
around a small body, a castle by towers and crenellations, a car by its wheel arches and
glasshouse. **Recipe:** pass 1 is 5-15 primitives per zone that already give the right outline
from the front and side renders. If the silhouette is not recognisable, no amount of detail fixes it.

### U2. Big, medium, small
Every convincing model has three size levels: a few big masses that set proportion, medium forms
that describe structure (plates, limb segments, windows, drawers, boulders on a slope), and many
small details that set scale and texture (bolts, scales, bricks, stitches, pebbles). The levels
should differ in size by roughly 3x or more; same-size detail everywhere reads as noise.
**Recipe:** the build report's size tiers (preset targets) measure exactly this.

### U3. Rest areas and focal points
Detail is valuable by contrast. Keep 20-30% of the visible surface calm and concentrate detail
where the eye should go: a face or head, hands or tools, joints, an entrance, a control panel, the
area where two materials or systems meet. **Recipe:** give the focal zones 1.5-2x the budget per
volume of the rest; leave large calm planes on backs and sides.

### U4. Construction logic: show how it was made or grown
Detail is believable when it follows how the object came to exist. Manufactured: plates, seams,
fasteners, castings, extrusions. Built: courses of bricks, beams resting on posts, roofs shedding
water. Grown: segments that taper away from the body, overlapping scales or plates that point
the same way, joints thicker than the shafts between them. Eroded: layers, cracks along planes,
debris at the bottom. **Recipe:** before detailing a zone, write down which of these it is and
pick helpers that follow that logic (`ribs` for beams or segments, `layered_plates` for
overlapping plates or strata, `radial_array` for petals or spokes).

### U5. Scale cues
The viewer judges size from details they know: a door, a step, a handle, a rivet, a window, a
brick, a fingernail. Small repeated known-size details make big things look big; oversized
details make things look small or toy-like (which is what toy styles want). **Recipe:** decide the
intended scale and put one familiar-size element in each zone (`ladder`, `hatch`, a door, a row
of windows, `indicator_row`, rivets, claws).

### U6. Real-world reference vocabulary
Inventions read as real when their parts are borrowed from real things: insect anatomy for a
walker, truck parts for a robot, Gothic buttresses for a tower, bicycle tubes for a frame. Pick one
or two sources per model and repeat them. **Recipe:** name the sources in `style.language`
("arachnid anatomy + industrial hydraulics") so every zone builder uses the same vocabulary.

### U7. One shape language
Round reads friendly and soft, square stable and heavy, triangular and pointed fast or dangerous.
A model reads as designed when one family dominates (about 70%) and the others are accents.
Horror leans on long thin points, asymmetry and too many repeated elements (legs, eyes, teeth);
heroic designs on broad tops and narrow bases; cute ones on big round heads and short limbs.

### U8. Layering and overlap
Real things are built in layers: skin over muscle over bone, cladding over frame, bark over
wood, roof over rafters. Show at least two layers at edges, openings and joints, and let upper
layers overlap lower ones in a consistent direction (scales and shingles point down and back,
armour plates overlap toward the extremities). **Recipe:** a `dark` inner layer showing in gaps,
`layered_plates`, `chamfer_plate` with small gaps.

### U9. Break surfaces where the material or structure changes
Seams, colour changes and steps belong at structural lines: panel joints, floor lines, segment
borders, the edge of a carapace, the change from wood to metal. A colour change in the middle of a
flat face looks painted on. **Recipe:** split big faces with `panelize`, `trim`, `ribs`; change
`mat` at part borders only.

### U10. Detail where the camera looks
Front and three-quarter views get most of the detail (about 50% front, 30% sides, 20% back);
undersides and backs get structure, not ornament, unless the subject is seen from all sides
(a hanging lamp, a creature that will be orbited in a viewer).

---

## 2. Subject notes

| subject | zones (typical) | primary forms | detail that sells it | helpers |
|---|---|---|---|---|
| Characters / humanoids | head, torso, pelvis, upper/lower limbs, hands, feet | tapered boxes and lathed limbs; head as a sphere or box with a jaw block | face features (2-3x budget), clothing layers, straps, seams, joints | `lathe`, `box(taper=)`, `between`, `layered_plates`, `trim` |
| Animals and arthropods (spiders, insects, crabs) | body segments (cephalothorax, abdomen), head/eye cluster, each leg or leg pair, mouthparts, tail | segment chains: tapered boxes or lathes per segment, joints as spheres or tubes | joints thicker than segments, segments taper toward the tips, repeated elements (legs, eyes, spines), hairs/spines as thin cones, plates overlapping toward the rear | `between`, `lathe`, `sphere`, `radial_array`, `cyl(r2=)` for spines |
| Vehicles | chassis, cabin, front, rear, wheels/tracks per side, details | boxes with taper for bodywork, cylinders for wheels | wheel arches, glass with frames, lights, grilles, mirrors, panel gaps, exhausts | `wheel`, `treads`, `light`, `vent`, `panelize`, `chamfer_plate` |
| Architecture | foundation, floors, facade per side, roof, towers | boxes per floor, prisms for roofs, cylinders for towers | rhythm of windows and columns, cornices and trims at floor lines, doors and stairs for scale, roof tiles | `ribs`, `trim`, `panelize`, `radial_array`, `ladder` (stairs) |
| Props and furniture | main body, legs or base, moving parts, fittings | boxes and lathes | edge profiles, handles, hinges, joinery, feet, wear-prone edges | `trim`, `hinge`, `lathe`, `bolts` (screws) |
| Nature and terrain (rocks, trees, cliffs) | base mass, major chunks, debris | tilted boxes, wedges and prisms clustered; trunks as lathes or `between` chains | strata in one direction, cracks along planes, debris at the bottom, branch taper (each child thinner than its parent) | `prism`, `wedge`, `between`, `ctx.rng` for variation |
| Machines and robots | per section or limb | see section 4 | frame vs armour, joints, function clusters, fasteners | section 4 |

Surface texture (crust, grain, fur, scales, bark, pores) is not built from loose parts: see
`textures.md` for which method (scatter, fuse, displace, bump) suits each surface.

### Creature proportions: plan in head units (H)

A creature reads right or wrong at the silhouette stage, before any detail (the first dragon's jaw
jutting under its neck and a head no wider than the neck were proportion errors, not detail
errors). Measure everything in head lengths H (snout tip to the back of the skull) and write the
H numbers into `shared.py`, so every zone builder derives sizes from one table.

Western dragon, standing (from 3 downloadable dragon models, a D&D bestiary drawing, Bertuch's
1806 engraving and the Wikipedia articles European dragon / Wyvern / Smaug; fantasy animals may
exaggerate real ones, but consistently):

| measure | in H | why |
|---|---|---|
| nose to tail tip | 9-11 | longer reads as a serpent, shorter as a lizard |
| head height / width | 0.45-0.55 | wedge head with a heavy brow; widest at the jaw hinge |
| neck length (head to chest) | 2.2-2.8 | an S-curve; longer than a horse's, shorter than a sea serpent's |
| neck thickness | 0.35-0.45 at the head -> 0.9-1.1 at the chest | the head must be wider than the neck where they meet |
| torso (chest to hips) | 2.5-3 | barrel chest 1.1-1.3 deep, hips 0.8: the chest carries the wings |
| tail | 4-5 (40-50% of length) | tapers smoothly to ~0.1 H; a tip fin or club is ~0.5 H |
| shoulder height | 2.2-2.6 | chest above hips; forelegs heavier than in a lizard |
| wing arm (shoulder to wrist) | 2.6-3.2 | the wing finger is the longest bone: 3.5-4.2 H |
| wingspan | 1-1.3 x nose-to-tail when raised while standing, 2.5-2.8 x body length spread in flight | bigger than feels safe: raised wings frame the whole body and top it by 1.5-2 x its height |
| eye | 0.06-0.08 across, 0.55-0.65 H behind the nose tip | small glowing eyes under a heavy brow read as menacing |
| horns | 1-1.3 long, swept back past the skull | plus a crown or frill of smaller spikes behind the jaw |
| dorsal spikes | 0.3-0.5 tall at the shoulders, shrinking to 0.08 at the tail tip | one continuous crest from the skull to the tail; the biggest single read on the silhouette |
| forelimb claws | 0.25-0.35 long | heavy forelimbs and big hands sell the weight |

What people pick as a "good dragon" (three illustrations a user chose: a dark lunging dragon over a
knight, a flying silhouette, a blue dragon with raised wings) is consistently MORE than the
anatomical average: bigger wings (they frame the whole body), a longer S-neck, a big continuous
crest of spikes, heavy forelimbs with big claws, swept-back horns, small glowing eyes, and a
contrasting membrane/belly colour (dark scales over crimson). Push those, keep the torso and legs
believable.

General creature rules: every joint is a bit thicker than the segments beside it; the jaw hinge
sits under and behind the eye, inside the neck's outline; limbs attach under the torso's widest
point, not on its side; a menacing pose lowers the head below the shoulders and pushes it
forward. Draw the blueprint and compare the H table before dispatching builders.

Organic accuracy tips with primitives: keep 3-4 segments per limb, make every joint a slightly
larger sphere or tube than the segments it connects, angle segments (no straight 180-degree
chains), and vary sizes of repeated elements by a few percent with `ctx.rng` so nothing looks
copy-pasted.

---

## 3. Detail pass checklist (one zone, any subject)

After the primary forms are right (U1):

1. **Layers** (U8): what is the inner layer (frame, bone, structure) and the outer (shell, skin,
   cladding)? Let the inner layer show at gaps, joints and openings.
2. **Break the big faces** (U9): split any face larger than about 1/4 of the zone along
   structural lines. Keep 20-30% calm (U3).
3. **Joints and connections**: where parts meet, add the connector (hinge, socket, collar, knuckle,
   flange, mortar line, branch collar).
4. **Function or anatomy clusters** (U4, U6): 2-4 per zone that read as a real component
   (a valve cluster, an eye cluster, a doorway with steps, a knot hole).
5. **Scale cue** (U5): at least one familiar-size element.
6. **Small detail pass**: the subject's small vocabulary (bolts, scales, bricks, hairs, stitches,
   pebbles). Most parts come from here in detailed styles; almost none in calm styles.
7. **Check the report**: size tiers near the preset's targets, no bare large parts in view (unless
   a deliberate rest area), budget 85-110%. Then render.

Rough share of a zone's budget in detailed styles: primary forms 5%, medium structure 25%, joints
and connections 15%, clusters 20%, scale cues 5%, small detail 30%.

---

## 4. Hard-surface rules R1-R12 (machines, robots, vehicles, sci-fi props)

The rules below are the hard-surface version of section 1, learned from famous VFX models,
studio miniatures and mecha kits. Use them for machines, robots, vehicles and sci-fi props; the
checklist under them is the mechanical version of section 3.


#### R1. Size hierarchy: few large, more medium, many small
Hard-surface work reads as "detailed" when there are three clear size tiers. The Driller in
*Transformers: Dark of the Moon* had over 70,000 parts versus about 10,000 for Optimus
Prime (≈). Most of that count is small pieces on top of a readable large silhouette.
**Recipe:** large forms are 3-12% of parts, medium 20-40%, small 50-75%. `hm.py build`
prints these tiers. Large = primitives; medium = `panelize`, `chamfer_plate`, `hatch`,
`vent`, `piston`; small = `bolts`, `indicator_row`, `kitbash`, `greebles`, `rivet_line`.

#### R2. Start simple, then add relief detail
Many Star Wars ship models "began as simple shapes" and got greebles from commercial
model kits (Greeble). Joe Johnston's Falcon was a simple base form, "detailed with various
kit parts" (Millennium Falcon). **Recipe:** pass 1 is 5-15 primitives only. Render. When the
silhouette is right, add detail. Never detail a form you might still move.

#### R3. Detail implies function
Greebles "imply mechanical function without necessarily having any real purpose" (Greeble).
Random noise reads as noise; clusters that look like valves, tanks, junction boxes and pipe
runs read as machinery. **Recipe:** prefer `kitbash` (2-4-part assemblies that look like
components) over `greebles`. Connect things: run a `pipe` or `cable_bundle` from a `tank` to a
joint, put a `hatch` where a person would service it, put `vent` near heat (engines, joints).

#### R4. Detail creates scale
Greebles "may also serve to create an illusion of scale" (Greeble). ILM put "additional hull
details" on the 91 cm Star Destroyer instead of building it bigger; the 2.6 m version had
internal lights "to provide a better sense of scale" (Star Destroyer). **Recipe:** small
repeated human-scale items make a big object feel big: `ladder`, `hatch`, `indicator_row`,
`hazard_stripes`, `rivet_line`, small `light`s. The smaller the detail relative to the form,
the larger the form looks. Keep at least one item of "human" size per zone.

#### R5. Layer: frame first, armour on top
Gunpla Perfect Grade kits use "body on frame": separate exterior panels on an articulated
internal frame, and some kits build in phases: bare frame, then metal detail, then armour
(Gunpla, ≈). Iron Man's Hulkbuster is described as a shell over the standard suit (≈).
Revenge of the Fallen's Sentinel Prime had "a more complex frame and a greater number of
plates" (≈). **Recipe:** build a `dark` core/frame, put `primary` plates over it with small
gaps so the frame shows at joints and edges. Use `layered_plates` for stacked armour and
`truss` / `ribs` where the frame is exposed.

#### R6. Break big surfaces into panels with seams
Gunpla finishing names "panel lining" and "panel line scribing". The original Enterprise
had a painted "Aztec" pattern to suggest interlocking panels (USS Enterprise, ≈).
**Recipe:** no plain face larger than about 1/4 of the zone. `panelize` (gaps = panel lines),
`chamfer_plate` with cut corners, `trim` along edges, or `hazard_stripes`/colour blocks.
The build report lists "bare large parts" so you can find the plain faces.

#### R7. Leave rest areas (contrast between busy and calm)
The Enterprise hull was kept smooth "with a sense that the ship's components were serviced
from inside", and the design "very simple, but immediately identifiable" (USS Enterprise).
The GM keeps the Gundam silhouette but "cuts away ornamental features" (Gundam).
**Recipe:** detail is not spread evenly. Concentrate it at joints, edges, the face/head, the
weapon and the chest; keep 20-30% of the visible area as clean panelled plates. Calm areas
make busy ones look busier.

#### R8. Use real-world parts as the vocabulary
*Transformers* (2007): Bay rejected "boxy" designs and asked for "more car parts" (≈); each
robot is built around a real vehicle (Peterbilt 379, Camaro, Mack Granite). Devastator was
assembled from construction vehicles (≈). Pacific Rim's Jaegers took shape language from Art
Deco towers, a T-series tank and a Land Rover (≈). Kits for Star Wars/2001/Star Trek ships used
"tank, speedboat and car kits" (Kitbashing). **Recipe:** decide the real-world source of the
design language in `style.language` ("truck parts: grilles, wheels, windscreen panels,
exhaust stacks") and use matching helpers: `wheel`, `tank`, `vent` (grille), `light`,
`pipe` (exhaust), `treads`.

#### R9. Joints need many small visible parts
"Turning a wrist required 17 visible parts" (Transformers 2007, ≈). Gunpla joints use ball and
socket pivots, poly-caps and "doubly-articulated" hinges, with trim panels sliding over the
bend (Gunpla). Evangelion's movement was imagined as bundles of wires contracting like
muscles (Evangelion). **Recipe:** every joint gets: a socket (`tube` or `sphere`), a `hinge`
or ring of bolts (`bolt_ring`), one or two `piston`s or a `cable_bundle` spanning the joint, and
an armour plate that overlaps it. Budget 10-25 parts per major joint.

#### R10. The face and focal points get the most pieces
In Revenge of the Fallen, "The heads had to be designed with more pieces in order to express
emotions" (≈). Bay preferred "Rubik's Cube"-like mechanical faces to a liquid-metal face (≈).
ED-209 has no eyes, deliberately, to be less sympathetic (ED-209). **Recipe:** in the spec,
give the head and hands 1.5-2x the budget per volume of the limbs. Faces are made of many
small plates (`layered_plates`, `chamfer_plate`) around one strong feature (visor, `lens`).

#### R11. Detail where the camera looks
The Return of the Jedi Death Star model only had its front side completed (Death Star). The
11-foot Enterprise was filmed only from one side and some details were only on that side.
Dark of the Moon's effects "had to be designed for 3D" (≈). AT-ST was made "more detailed"
for closer shots (Walker). **Recipe:** spend most of the budget on the front and 3/4 views:
roughly front 50%, sides 30%, back 20%. Distant or hidden faces get panels, not bolts.

#### R12. Shape language from one strong idea, then animal or engineering logic
ED-209's designer drew on killer whales and an A-7 Corsair (ED-209). AT-AT motion was studied
from elephants (Walker). Gipsy Danger came from Art Deco towers; Pacific Rim designers mixed
outlandish shapes with "real animal anatomy" (≈). Metal Gear's design premise: "for a tank to
be perfect, it needs legs" (Metal Gear). Samurai armour influenced Gundam (Gundam), Transformers
(≈) and Iron Man's Silver Centurion (Iron Man's armor). **Recipe:** write one sentence of
shape language plus one source of anatomy/engineering into `style.language`. Every zone
builder repeats the same motifs (for example a chamfered corner, a V-crest, a stripe colour).

---

### Hard-surface checklist (one zone)

After the primary forms are right (R2):

1. **Frame vs. armour** (R5): which parts are `dark` frame, which are `primary`/`secondary`
   plates? Leave gaps so the frame shows.
2. **Panel the big faces** (R6): `panelize` or `chamfer_plate`/`layered_plates` on every
   face larger than about 1/4 of the zone. Leave 20-30% calm (R7).
3. **Joints** (R9): socket + hinge/bolt ring + piston or cables + overlapping plate.
4. **Function clusters** (R3, R8): 2-4 clusters per zone, each a believable component:
   tank + pipe to a joint, vent block near heat, hatch with handle, sensor/lens cluster.
5. **Scale cues** (R4): at least one of `ladder`, `hatch`, `indicator_row`,
   `hazard_stripes`, small `light`s.
6. **Small fasteners** (R1): `bolt_border` on plates, `bolt_ring` on round parts, `rivet_line`
   along seams. This is where most parts come from.
7. **Check the report**: size tiers near 3-12 / 20-40 / 50-75, no bare large parts in view,
   budget 85-110%. Then render.

Rough share of a zone's budget: primary 5%, armour/panels 25%, joints 15%,
function clusters 20%, scale cues 5%, fasteners 30%.

---

## 5. Case notes: 33 famous hard-surface models

| # | Model (source article) | Fact | Lesson → recipe |
|---|---|---|---|
| 1 | Optimus Prime, Transformers 2007 | about 10,000 parts (≈, DOTM article); truck parts visible on the robot | R8: vehicle parts as armour → `wheel`, `vent` grille, `light`, `pipe` exhaust |
| 2 | Wrist of a 2007 Transformers robot | "Turning a wrist required 17 visible parts" (≈) | R9: joints are part-dense |
| 3 | Ironhide's guns, 2007 | about ten thousand parts each (≈) | R10: focal props get huge budgets |
| 4 | Bumblebee, 2007 | Camaro alt mode; design changed significantly from the cartoon | R8: one clear real-world source |
| 5 | Driller, Dark of the Moon | over 70,000 parts (≈), the user's reference | R1: count comes from small tiers |
| 6 | Sentinel Prime, Dark of the Moon | more complex frame and more plates for expressiveness (≈) | R5: frame + many plates |
| 7 | Devastator, Revenge of the Fallen | combined from construction vehicles, each a body section (≈) | zones = sub-machines; each zone has its own real-world source |
| 8 | Robot heads, Revenge of the Fallen | heads designed "with more pieces in order to express emotions" (≈) | R10 |
| 9 | Megatron (films) | jet, flying tank, then a Mack truck | R8 |
| 10 | 2007 design brief | Bay rejected boxy designs, wanted more car parts and "Rubik's Cube"-like faces (≈) | R6, R10: break boxes into many plates |
| 11 | Gipsy Danger, Pacific Rim | Art Deco tower shapes (≈) | R12: one architectural motif |
| 12 | Cherno Alpha, Pacific Rim | T-series tank shape and paint plus a silo (≈) | R8, R12 |
| 13 | Striker Eureka, Pacific Rim | likened to a Land Rover (≈) | R8 |
| 14 | Millennium Falcon (5 ft model) | simple base, "detailed with various kit parts"; the ESB model got different greebles | R2, R3 |
| 15 | Star Destroyer (91 cm) | ILM added hull details instead of enlarging it | R4 |
| 16 | Star Destroyer (259 cm) | internal lighting "to provide a better sense of scale" | R4: `light`, `indicator_row` |
| 17 | Executor | built with over 150,000 individual lights | R4: tiny repeated lights read as vast scale |
| 18 | Death Star | trench came from a model that did not fit together; only the front of the RotJ model was finished | `trench`; R11 |
| 19 | X-wing | built around a hollow core (surgical tubing) for lights and motors; markings identify pilots | R5 core first; markings = `hazard_stripes` |
| 20 | AT-AT / AT-ST | models 6-50 cm; movement studied from elephants; AT-ST more detailed for closer shots | R12, R11 |
| 21 | Discovery One (2001) | a 54 ft model so focus would not betray the scale | R4: detail size must be tiny relative to form |
| 22 | USS Enterprise (11 ft model) | smooth hull "serviced from inside"; detail only on the filmed side; "Aztec" paint suggests panels | R7, R11, R6 |
| 23 | Greebles (Star Wars, Babylon 5, 2001) | "greeblies", "nurnies", "wiggets": relief detail that implies function and scale | R3, R4: `kitbash` |
| 24 | Kitbashing (Thunderbirds, Star Trek, 2001, Star Wars) | details from tank, speedboat and car kits; parts cut and filed to fit | R8: `kitbash` assemblies |
| 25 | RX-78 Gundam | samurai-styled design; the GM drops ornaments but keeps the shape | R7, R12 |
| 26 | Gunpla kits | body on frame; ball joints, poly-caps, sliding trim panels; panel lining | R5, R6, R9 |
| 27 | Evangelion | built as "a giant barely under the control of humankind"; wire bundles contract like muscles | R9: `cable_bundle` across joints |
| 28 | ED-209 | killer whale + A-7 Corsair; backwards knees; no eyes; model scaled from cross-sections | R12; plan by cross-sections = zones by bbox |
| 29 | Iron Man armour | samurai motifs; modular shell over a base suit; repulsors double as cameras | R5, R3 (one part, two functions) |
| 30 | Metal Gear REX / RAY | "a tank ... needs legs"; realism was the contest criterion; open cockpit as a "character flaw" | R12: one deliberate asymmetric weakness |
| 31 | Batmobile (Tumbler) | "a cross between a Lamborghini and a tank" (≈); bat motif via tail fins | R12: two sources blended |
| 32 | Utah teapot | saddle points, a hole, self-shadowing; the team liked the 4:3 vertically stretched version | proportions can be pushed; test renders reveal shape |
| 33 | Stanford bunny (69,451 tris), dragon (871,414 tris), Suzanne (500 faces), Cornell box | scanned or measured test objects; normal maps bake a 78,642-tri model onto 768 tris | parts ≠ polygons: we spend budget on parts, the bevel modifier adds smoothness for free |

---

## 6. Reading the build report's detail metrics

`hm.py build` and `hm.py assemble` print:

```
size tiers: large 8%  medium 31%  small 61%  (aim ~3-12 / 20-40 / 50-75)
hint: 2 large parts are bare: panelize/layer them or add a cluster of detail
  bare: torso.box.0003 (1 parts on it)
```

- **Tier** = square root of a part's largest face area relative to the zone's largest
  dimension: large ≥ 25%, medium ≥ 7%, small below.
- **Bare large part** = a large part with few parts touching or inside its bounds. Fix it with
  `panelize`, `chamfer_plate`/`layered_plates`, `kitbash`, `hatch` or `vent` on its visible
  faces, or accept it as a deliberate rest area (R7) if it is on the back or hidden.
