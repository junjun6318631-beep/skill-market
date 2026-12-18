# Zone module API (hmlib)

A zone module is `zones/<zone_id>.py` with one function:

```python
from hmlib import detail as D

def build(ctx):
    ...
```

Coordinates: metres, **Z up**, the model **faces -Y**, **+X is the model's left** (`_L`).
Every primitive call creates exactly **one part** (one Blender object) and returns it.

## Contents
- ctx info
- Orientation
- Primitives
- Frames (placing things on faces)
- Style part kit (`ctx.kit`)
- detail helpers (part multipliers)
- Rigging: bones and binding (`ctx.bone`, `ctx.on_bone`, `ctx.bind`)
- Patterns and pitfalls

## ctx info

| attribute | meaning |
|---|---|
| `ctx.id` | zone id |
| `ctx.bbox_min`, `ctx.bbox_max`, `ctx.center`, `ctx.size` | the zone box you must stay inside |
| `ctx.budget`, `ctx.count`, `ctx.remaining` | part budget and how much is left |
| `ctx.anchor("name")` / `ctx.anchor("zone.name")` | contract point `(x, y, z)`; own, parent-group or any zone |
| `ctx.sides()` | `(1, -1)`; loop for left/right symmetry inside one zone (`x * s`) |
| `ctx.rng` | `random.Random` seeded by zone id (deterministic) |
| `ctx.style` | `spec["style"]` (palette, bevel, language) |

Materials: names from the palette. Defaults always exist:
`primary secondary dark metal accent rubber glass glow` (glow is emissive). Some presets add
roles (`yellow`, `glow2`, `chrome`); the contract lists them in `style.materials`. Choose roles
by job (shell, frame, trim, warning, light); the style preset decides the colours and physical
material (glass refracts, metal reflects, skin scatters). A spec may add its own roles
(`"bone"`, `"fur"`, `"lacquer"`); the contract lists them.

Shared code: the model folder is on `sys.path` during builds, so repeated structures can live
in `<model_dir>/shared.py` and be called from several zone modules
(`from shared import build_leg`; see `examples/spider_bot`).

Style shape rules are applied for you: `style.shape.max_verts` caps `verts` on round parts,
`flat` makes every part faceted, `voxel` turns every part into a grid-snapped axis-aligned box
(rotations are dropped). Bevel width/segments come from the style too.

Going past ~1.6x the budget raises `BudgetExceeded` (stops runaway loops).

## Orientation (keyword args on every primitive; pick one)

| kwarg | effect |
|---|---|
| `dir=(x,y,z)` | part's local +Z points along this vector (cylinders, pipes, lenses) |
| `orient=frame` | local X,Y,Z = `frame.u, frame.v, frame.n` (lay parts flat on a face) |
| `rot=(rx,ry,rz)` | Euler XYZ, degrees |
| `spin=deg` | extra turn about the part's own local Z (combine with any of the above) |
| `name="visor"` | readable part name (shows up in reports) |

`rot=(90,0,0)` turns local +Z to **-Y** (facing front). Prefer `orient=ctx.face(...)`
or `dir=` over Euler angles; they are much harder to get wrong.

## Primitives

```python
ctx.box(center, size, mat="primary", bevel="auto", taper=None, **orient)
    # size=(x,y,z) in local axes. taper=(sx,sy) scales the local +Z face -> armour plate / frustum
ctx.cyl(center, r, depth, mat="metal", verts=None, r2=None, bevel="auto", **orient)
    # along local Z. r2 -> cone/frustum. verts auto from radius (6 = hex bolt look)
ctx.tube(center, r_out, r_in, depth, mat="metal", verts=None, **orient)   # ring, collar, barrel
ctx.sphere(center, r, mat="metal", verts=None, hemi=False, **orient)      # hemi: dome on local +Z
ctx.torus(center, R, r, mat="metal", verts=None, minor=8, **orient)       # lies in local XY
ctx.prism(center, profile, depth, mat="primary", smooth=0, **orient)
    # extrude polygon [(x,y),...] (local XY) by depth along local Z: chamfered plates, fins, blades
    # smooth=4-6 rounds the outline (Catmull-Rom) and shades it smooth: pebbles, slices, petals
ctx.wedge(center, size, mat="primary", **orient)    # full height at local -Y, slopes to 0 at +Y
ctx.lathe(center, [(r,z),...], mat="metal", smooth=0, **orient)
    # revolve a profile around local Z: drill bits, nozzles, stepped barrels. r=0 closes an end
    # smooth=4-6 turns a few profile points into a soft curve: buns, bottles, pumpkins, domes
ctx.between(a, b, r, mat="metal", r2=None)          # cylinder from point a to point b
ctx.loft(path, profile, scales=1.0, mat="primary", up=(0,0,1), cap=True,
         twist=0.0, closed=False, samples=1, smooth_profile=0)
    # sweep a closed 2D profile [(x,y),...] along a 3D path (world points); scales = one
    # (sx,sy) or number per path point. Organic and streamlined forms boxes and lathes cannot
    # make: half an eggplant (half-ellipse profile, teardrop widths), fish, leaves, horns,
    # blades, bananas, tapered limbs, handles. Profile x = sideways, y = towards `up`.
    # profile may be a LIST of profiles, one per path point (same vertex count, same start
    #   angle and winding) -> the section morphs: square base to round tip, flat to oval
    # twist: degrees in total (or one per point) -> drill flutes, horns, twisted ropes
    # closed=True: the path is a loop (ring, tyre, torus knot), no caps
    # samples=4-6: Catmull-Rom resample of a coarse path -> smooth curves from 4-5 points
    # smooth_profile=3-4: round a polygonal profile. Writes a UV layer (u around, v along).
ctx.leaf(base, tip, width, mat="primary", up=(0,0,1), curl=0.25, droop=0.15, twist=0.0,
         serration=0, serr_depth=0.12, midrib=0.4, thickness=None, shape="ovate", segments=10)
    # a leaf / petal / fin / feather vane as one thin lofted part, cupped (curl), bent (droop),
    # toothed (serration), with a vein groove (midrib). shape: ovate | lanceolate | round | heart.
    # Mitsuba = 3 heart leaves radial; basil, lettuce, maple, rose petals, fish fins, scales.
ctx.muscle(origin, insertion, width, thick, shape="fusiform", via=(), onto=None, up=None,
           tendon=0.15, sink=0.35, mat="primary", name="muscle")
    # one muscle lying ON a surface (onto=parts, or up=): flat-bottomed lens section, belly to
    # tendon. shape: fusiform | strap | fan (width=(origin, insertion)) | bicipital | pennate | quad.
    # For a whole body or limb use hmlib.anatomy.MuscleField / LimbSegment (references/anatomy.md).
ctx.bare_spots(parts, spacing, is_cover=None, occluders=None, min_size=0.0)   # finish passes
    # [(point, normal, part)] on the outside of `parts` with no scale/plate/spike near: cover
    # the bare seams between zones (dragon_v2 finish/scale_fill.py).
ctx.liquid(onto, at, size, kind="blood", viscosity=None, amount=1.0, gravity=(0, 0, -1),
           mat=None, runs=None, spatter=None, name="liquid")
    # A liquid poured at `at` over the parts `onto`: pool, gravity runs that follow the surface,
    # beads/tongues at their fronts, drips off overhangs and edges (teardrop + falling drops when
    # runny, a long rope with a bulb when thick), spatter. kind: water | blood | blood_dried |
    # oil | syrup | honey | slime | tar, or viscosity= Pa.s. Shape follows viscosity
    # (references/liquids.md). Returns the parts.
S = ctx.surface(parts)          # reusable surface for lay_* / drape_points / liquid; S.free() after
ctx.lay_curve(onto, pts, width, height=None, profile="ridge", mat="primary", taper=(1.0, 1.0),
              fade=0.15, step=None, up=None, sink=None, cross=5, name="lay")
    # A band laid ON the surface of `onto` (parts or a ctx.surface) along pts: vein, seam, weld
    # bead, strap, trim line, cable, scar ridge, piping. The path is resampled every `step`
    # (default 1.5 x width) and every vertex across the width is dropped onto the real faces
    # along the local normal, so it follows curved or billowing skin exactly; a loft through a
    # few points cuts the chords instead and dips under the skin (a vein that vanishes into a
    # wing membrane) or floats off it. height above the surface (default 0.35 x width); profile
    # ridge | round | flat | peak or f(x), x -1..1; taper (start, end) factors; fade: fraction
    # of the length over which each end runs into the surface (0 = blunt, for a closed loop
    # such as a strap round a ball); sink: base below the surface (default 0.35 x height);
    # up: a direction choosing the side of a thin sheet (default: the outward side of the face
    # nearest pts[0]). Points may be rough (on, above or a little inside the surface).
ctx.lay_patch(onto, at, size, shape="circle", height=0.005, profile="flat", mat="primary",
              rot=0.0, dir=None, up=None, sink=None, scale=(1.0, 1.0), rings=6, name="patch")
    # A shape laid ON the surface at `at`, bent to the faces under it: plate, badge, decal,
    # hatch, emblem, scar, blister, wart, boss, stud, rivet head. size: radius (m); shape circle
    # | square | hex | oct | tri | diamond | star or a list of (u, v) outline points; scale
    # (u, v) stretches (ellipse, long plate); rot degrees about the normal; dir: in-surface +u.
    # profile flat | dome | cone | lens or f(r), r 0 centre .. 1 rim.
ctx.drape_points(onto, pts, step=0.05, up=None) -> [(point, normal)]
    # pts resampled and dropped onto the surface: place spikes, rivets, scales or studs along a
    # line on curved skin (lay_patch at each for studs).
# hmlib.anatomy.limb_fillet(limb, body, t_max=0.6, reach=0.25, angles=48, rows=8, out=0.0,
#                           root_out=None) -> (grid, rings)
    # The skin where a limb (LimbSegment) leaves the body: ctx.sheet(grid) and scales on
    # rings[i][j] = (point, normal, along). body(p) -> (surface point, outward normal), e.g.
    # anatomy.surface_fn(parts) or a parametric body (dragon_v2 fore_arm_L.py).
ctx.sheet(points, thickness=0.03, mat="primary", keep=None, name=None)
    # ONE continuous thin surface from a grid of world points points[i][j] (i along, j across):
    # wing membranes, cloth, banners, sails, tarps, skin flaps. keep[i][j] (per cell, ns x nt)
    # cuts holes and tears; jitter the threshold per cell for ragged rims. Use ~30-45 cells
    # along a 3 m panel. Never build a membrane from rows of strip lofts: they read as stacked
    # slats with a stepped edge (dragon_v2 wing, first try).
```
  With `onto=`, each cross-section is draped over the surface (rims stay flush across curved or
  faceted bodies), normals are the surface's interpolated outward normals, and an attachment that
  lies on or slightly inside the bone is fine. A `fan` starts as a thin aponeurosis at its origin.

## Style part kit (`ctx.kit`)

The style preset decides what plates, edges, fasteners, joints, vents, lights, pipes, emblems and
greebles LOOK like. Zone code calls the same functions in every style; `hm.py styles <id>` prints
the kit, `hm.py kit-sheet --out DIR --styles a,b` renders it. Use the kit for everything it covers
and hand-model only what is unique to the subject.

```python
ctx.kit.dress(f, mat=None, inset=None, edge=None, split=None, fasteners=True)
    # THE main call: a full panel on frame f in the style - plate(s) in the style's form, seam
    # split, edge trim (bolts | rivets | rolled | glow | chrome | wire | weld), inset (greeble |
    # vent | decal | flute | zimmerit | hatch | grime) and fasteners. Returns the parts.
ctx.kit.panel(f, mat=None, form=None, thick=None)   # one plate only: chamfer | round | pillow |
    # lump | slab | stepped | facet | sheet | box
ctx.kit.thick(f)                       # plate thickness the style uses on f (to stack on top)
ctx.kit.edge(f, kind) / ctx.kit.inset(f, kind)       # one of the above on its own
ctx.kit.fastener(p, normal, size=None, kind=None)    # hex | dome | flush | brass | stud | tab
ctx.kit.joint(center, axis=(1,0,0), r=0.03, length=None)
    # frame | ball | hinge | soft | pin | gear | bellows | peg | tab | cube
ctx.kit.vent(f)        # slats | honeycomb | dots | speedlines | bold | porthole | glow | printed
ctx.kit.light(p, normal=(0,-1,0), r=0.01)   # lens | flat | bulb | neon | dot | cube | porthole
ctx.kit.pipe([p0, p1, ...], r=0.008)        # plain | flanged | cable | chrome | bundle | bellows
ctx.kit.emblem(f)      # v_crest | stencil | sunburst | gear | badge | sign | logo | printed | star
ctx.kit.greeble(f, n=None)                  # density from the style; 0 in toy/minimal styles
ctx.kit.mat(role)      # the palette role the kit uses for "panel", "trim", "fastener", ...
ctx.kit.info()         # one-line summary of what this style builds
```

Example (same code, every style):

```python
f = ctx.face(hull, "-Y")                   # any Frame (here the front of a part)
ctx.kit.dress(f)                           # armour / boiler plate / vinyl shell ...
ctx.kit.joint(ctx.anchor("hip_L"), axis=(1, 0, 0), r=0.04)
ctx.kit.vent(f.sub(0.25, -0.3, 0.3, 0.2).offset(ctx.kit.thick(f)))
ctx.kit.pipe([a, (a + b) / 2 + Vector((0, 0.03, 0)), b], r=0.006)
```

A model may override single kit fields in `style.kit` (references/spec.md).

## Repeat: copy / array / radial (build once, reuse)

```python
with ctx.group() as leg:                 # collect the parts made inside the block
    build_leg(ctx, ...)
ctx.radial(leg, 8, axis=(0,0,1), center=(0,0,0))          # 8 round an axis (originals = copy 0)
ctx.radial([sepal], 5, axis=d, center=base, angle=150)    # spread over an arc, ends included
ctx.array([post], 6, move=(0.16, 0, 0))                   # a row: each copy one step further
ctx.array([step], 20, move=(0, 0, 0.18), rot=(0, 0, 18))  # spiral staircase
ctx.copy(parts, move=, rot=, axis=, angle=, about=, scale=, mirror="x")   # one transformed copy
```

Copies share mesh data (`linked=True`, the default): the .blend and .glb store the mesh once,
so 200 identical bolts cost one mesh (the source's auto-bevel is baked into it first).
Texture operations on one copy (`displace`, bump recipes) give that copy its own mesh first,
so the others stay as they were. Each copy is still a part in the budget. `mirror=` bakes a
real mirrored mesh (no negative scale). All return the new parts. Use these for anything that
repeats exactly - legs, spokes, petals, gill ridges, scoring cuts, windows, rivets, rungs;
vary what should vary (size, colour) by building a few variants and copying each.

`bevel="auto"` adds a small bevel modifier sized from the part (none on tiny parts);
pass `bevel=0` to disable or a number in metres. Bevels do not count as parts.

## Frames (placing things on faces)

```python
f = ctx.face(part, "-Y")    # face of a part's local bounding box: +X -X +Y -Y +Z -Z
f = ctx.bounds_face("+X")   # face of the zone bbox
f = ctx.frame(center, dir=(0,-1,0), w=0.2, h=0.1)   # free frame
```

A frame has `center, u, v, n` (n = outward normal) and size `w` (along u), `h` (along v).
On side faces `v` points as close to world up as possible; on +Z/-Z faces `u` = world X.

```python
f.at(fu, fv, off)       # point; fu, fv in [-0.5, 0.5] fractions of w, h; off = along n
f.at_abs(du, dv, off)   # same in metres
f.sub(fu0, fv0, fu1, fv1)   # sub-rectangle (a new frame)
f.offset(d)             # frame moved along n
```

Put something on a face: `ctx.box(f.at(0, 0, t/2), (w, h, t), orient=f)` - size is
(along u, along v, thickness along n). Half the thickness as `off` makes it sit on the surface.

## detail helpers (`from hmlib import detail as D`) - part multipliers

All return the list of parts made. Sizes default to fractions of the frame.

| helper | parts | use |
|---|---|---|
| `D.panelize(ctx, f, cols, rows, gap=None, height=None, mat, skip={(c,r)}, taper=0.92)` | cols*rows | raised plates with panel-line gaps; THE main way to break up big surfaces |
| `D.plate(ctx, f, fu0, fv0, fu1, fv1, height=None, mat)` | 1 | one raised plate on a sub-rectangle |
| `D.trim(ctx, f, width=None, height=None, mat="dark")` | 4 | raised frame around the edge |
| `D.bolts(ctx, f, nx, ny, margin=0.08, r=None)` | nx*ny | hex bolt grid |
| `D.bolt_border(ctx, f, n_u, n_v, margin=0.06)` | perimeter | bolts around the edge only |
| `D.bolt_ring(ctx, center, normal, radius, n)` | n | flange bolts |
| `D.rivet_line(ctx, a, b, n, r=0.006, normal)` | n | rivets along a line |
| `D.vent(ctx, f, slats=5, angle=30)` | slats+5 | back plate + frame + angled slats |
| `D.greebles(ctx, f, n=12, seed=0, mats=("dark","metal"))` | n | random boxes/cylinders, no overlaps |
| `D.light(ctx, f, fu, fv, w, h)` | 2 | housing + emissive strip |
| `D.lens(ctx, center, normal, r, mat="glass")` | 3 | eye / camera / headlight |
| `D.pipe(ctx, points, r, joints=True)` | ~2n | polyline pipe with bend spheres and end flanges |
| `D.cable_bundle(ctx, points, n=3, r=0.008)` | n*(segments) | parallel cables |
| `D.piston(ctx, a, b, r, eyes=True, bones=None)` | 5 | hydraulic cylinder between two points; `bones=("femur", "tibia")` makes it telescope when the joint bends |
| `D.hinge(ctx, center, axis, r, length, knuckles=3)` | knuckles+1 | barrel hinge |
| `D.ribs(ctx, a, b, n, size, mat)` | n | evenly spaced boxes (ribbing, rungs, fins) |
| `D.radial_array(ctx, n, center, axis, radius, make)` | n*k | `make(pos, frame, k)` around an axis; frame.n radial, frame.v = axis |
| `D.helix(ctx, n, center, axis, r0, r1, length, turns, make)` | n*k | along a helix (drill flutes, springs) |
| `D.treads(ctx, center, axis, radius, width, n=24)` | n | tyre / track blocks |

Technique helpers (why and when: `references/detailing.md`):

| helper | parts | use |
|---|---|---|
| `D.chamfer_plate(ctx, f, fu0, fv0, fu1, fv1, chamfer=0.2, corners=(1,1,1,1))` | 1 | armour plate with cut corners (bl, br, tr, tl) |
| `D.layered_plates(ctx, f, layers=3, shrink=0.78, mats=("primary",), shift_v=0)` | layers | stacked terraced armour (frame-then-armour look) |
| `D.hazard_stripes(ctx, f, n=6, mats=("accent","dark"), slant=0.35)` | n | diagonal warning stripes: colour block + scale cue |
| `D.hatch(ctx, f, fu, fv, w, h)` | 8 | access hatch: frame, door, handle, hinges |
| `D.honeycomb(ctx, f, cols=6, rows=4)` | ~cols*rows | hex grille / armour mesh / sensor array |
| `D.trench(ctx, f, along="u", width=0.3, greeble_n=8)` | 3+n | channel with walls and floor detail across a long face |
| `D.antenna(ctx, base, dir, length=0.2, segments=3)` | segments+2 | telescoping antenna |
| `D.truss(ctx, a, b, width=0.06, n=6)` | n+2 | lattice girder: exposed frame |
| `D.ladder(ctx, a, b, width=0.08, rungs=6, up=normal)` | rungs+2 | human-scale cue |
| `D.tank(ctx, center, dir, r, length, straps=2)` | 4+straps | capsule tank with straps and valve |
| `D.wheel(ctx, center, axis, r, width, spokes=5, tread_n=0)` | 3+spokes | tyre, rim, hub, lug bolts: vehicle parts on a robot |
| `D.indicator_row(ctx, f, n=4, fu0, fu1, fv)` | n | small status lights |
| `D.kitbash(ctx, f, n=6, seed=0)` | ~3n | compound "model-kit" assemblies that read as components (better than greebles) |

## Texture (surfaces that need many small things)

Do not build texture out of hundreds of loose parts; it reads as beads glued on. Use these
(details and the 33 recipes: `references/textures.md`, `hm.py textures`):

```python
ctx.texture(part, "rock")                              # recipe on one part
ctx.texture([core] + parts, "fried_batter", lump=0.003) # fuse recipes take a list
ctx.texture(mound, "rice_grains", n=2600, mat=lambda p, n, rng: "rice")   # scatter recipes
ctx.fuse(parts, voxel=0.001)          # overlapping parts -> one smooth continuous surface
ctx.displace(part, strength, scale, kind="noise")       # relief along the normals
ctx.scatter(target, n, shape="grain", size=(L, W), align="tangent", mat=..., where=...,
            points=[(p, n, (L, W), mat), ...])         # many items -> ONE part
```

ctx.coat(part_or_parts, thickness, mat=..., coverage=1.0, lump=None, where=None)
    # dip in a coating that follows the WHOLE surface: batter, breading, chocolate, moss, snow,
    # mud. coverage < 1 leaves noise-shaped bare windows; mat may be f(p, n, rng).
ctx.glaze(part_or_parts, mat="tare", thickness=0.0005, coverage=0.6, up=0.15, where=None, patch=None,
          feather=0.5, drips=0, drip_len=None, pool=False)
    # a thin glossy film poured over the TOP faces in patches: sauce, syrup, honey, glaze,
    # melted butter, varnish runs, rain film. Give it a transmissive coated material.
    # feather: 0 = hard cut edge, 0.5 = thins out towards the edge (default), 1 = very soft
    # drips=n: n runs that follow gravity down the surface from the lowest edges, bead at the
    #   end (drip_len, default 1/4 of the part size); pool=True: a flat puddle where each lands

Each result is one part (`ob["hm_items"]` = items merged); reports show parts and items.
Voxel remeshing rounds edges: fuse/displace organic things, use bump recipes on machined parts.

## Neighbours (zones with `rests_on`) and finish passes

```python
hit = ctx.surface_top(x, y)               # ((x, y, z), normal) of the topmost surface below, or None
hit = ctx.surface_below(p)                # first surface straight below point p
ctx.place_on(parts, at=(x, y), gap=0.0, sink=0.0)   # slide over (x, y), then drop until touching
c = ctx.contact(parts)                    # {"gap": m (>0 floating), "sink": m (>0 buried)}
# onto="rice" picks one of the rests_on zones (default: all of them)
```

Build a piece roughly in place, collect it with `ctx.group()`, then `place_on` it. `sink` presses
soft things in (tempura into rice: 3-4 mm; a cushion: 1 cm); `gap` leaves air. Only the zone's
`rests_on` zones are visible, as simplified surfaces (~20k triangles): use them for heights and
contact, not for fine detail.

Finish passes (model.json `finish`, module `finish/<id>.py`) also see the parts of their target
zones, read-only:

```python
crusts = ctx.find("veg.*batter*")         # name glob; names are <zone>.<kind>.<nnnn>
fused = ctx.find(zone="prawns", kind="fused")
rice = ctx.zone_parts("rice")
ctx.glaze(crusts + fused, mat="tare", coverage=0.5)    # new parts on top of theirs
ctx.coat(ctx.find("roof.*"), 0.02, mat="snow", where=lambda p, n: n[2] > 0.5)
```

## Proxy (the planned mass) and seams

If the contract has a `proxy`, build the primary forms to fill it: `HM build` prints
`proxy: X% of the planned mass filled, Y% of vertices outside it` (aim >= 80% filled, <= 15%
outside). Missing fill usually means a body part is too thin or stops short of an anchor;
outside means it grew past the plan (a neighbour may collide with it). Cover every anchor of the
zone with real surface: `HM assemble` measures the gap between the two zones' surfaces at each
connection and lists the joins that do not close.

## Rigging: bones and binding (`ctx.bone`, `ctx.on_bone`, `ctx.bind`)

Only when the contract has a `rig` entry (or the user wants the model animated). Bones only tag
parts; the armature is made by `HM rig` / `HM assemble --rig`. Rules for shapes that bend well and
the pose check are in `references/rigging.md`.

```python
b = ctx.bone(name, head, tail, parent=<previous bone>, joint=None,
             axis=None, limits=None, swing=None, twist=None)          # -> Bone (b.name, b.full, b.head, b.tail, b.at(t))
# joint: "fixed" | "hinge" (axis, limits=(min,max) deg) | "ball" (swing, twist deg)
#        | "slide" (axis, limits in m) | "spin" (axis) | None = model.json rig.joints / subject default
# parent: left out = the bone declared just before; None = hang from the parent zone at the
#         anchor the bone starts on; "zone:bone" = a bone of another zone.
with ctx.on_bone("femur"):            # parts made inside follow this bone (rigid)
    ...
with ctx.on_bone("femur", "skin"):    # ... or are skinned / flex with it
    ...
ctx.bind(parts, "rigid", bone="femur")
ctx.bind(skin, "skin")                          # weights from the nearest bones of this zone
ctx.bind(skin, "skin", bones=["neck", "head"])  # weights across these bones (and their parents)
ctx.bind(cable, "flex", bones=["femur", "tibia"])   # bends along its length across the joints
ctx.bind(body, "aim", bone="femur", to="tibia", pivot=a, at=b)   # D.piston(..., bones=) does this
LimbSegment(...).build(ctx, ..., bone="lower")  # limb skin weighted along its own A..B, blending only at the ends
```

- Name bones with letters, digits, `_`, `-` (no `.` or `:`); the full name is `zone:bone`.
- Put the head on the real pivot (hinge knuckle axis, ball centre); the first bone of a zone starts
  on the anchor where it meets its parent zone.
- Parts made outside any `on_bone` follow the nearest bone of this zone (rigid); skins should be
  bound explicitly. `ctx.copy`/`array`/`radial` copy the bone tags; a copied group that declared
  bones gets renamed copies (`name~1`, `name~2` ...). Mirror zones mirror the bones; declare `_L` only.
- The build report ends with `bones review: N ok, M warn` (missing joints, axes, unbound parts,
  contract); `HM rig <dir> --review` shows it again.

## Patterns and pitfalls

For how much detail goes where, follow the checklist in `references/detailing.md` section 2.

Work in three passes and check `ctx.remaining` as you go:

1. **Primary forms** (5-15 parts): the big masses that fill the bbox and reach every anchor.
2. **Secondary forms** (~30%): armour plates, frames, joints, pistons. Use `panelize`/`trim`.
3. **Tertiary detail** (~60%): bolts, vents, greebles, lights, cables until `remaining` is near 0.

```python
# armour plate on the front of a mass, split into panels, bolted
core = ctx.box((0, 0, 1.3), (0.4, 0.3, 0.5), mat="dark")
f = ctx.face(core, "-Y")
plate = ctx.box(f.at(0, 0.1, 0.02), (0.34, 0.3, 0.04), orient=f, taper=(0.9, 0.9))
pf = ctx.face(plate, "+Z")          # plate's local +Z is the outward face here
D.panelize(ctx, pf, 2, 2)
D.bolt_border(ctx, pf, 3, 3)

# drill: lathe body + helical flutes
ctx.lathe((0, -0.5, 1), [(0, 0.6), (0.05, 0.5), (0.12, 0.1), (0.12, 0)], dir=(0, -1, 0), mat="metal")
D.helix(ctx, 40, (0, -0.5, 1), (0, -1, 0), 0.13, 0.06, 0.5, 3,
        lambda p, fr, k: ctx.box(p, (0.03, 0.06, 0.02), orient=fr, mat="accent"))

# parts going round a joint
D.radial_array(ctx, 8, ctx.anchor("hip_L"), (1, 0, 0), 0.06,
               lambda p, fr, k: ctx.box(p, (0.02, 0.02, 0.015), orient=fr, mat="metal"))
```

Pitfalls:
- `ctx.face()` uses the part's **local** box: on a part placed with `orient=f`, the outward face is `"+Z"`.
- Box `size` is in the part's local axes, so with `orient=f` it is (along u, along v, thickness).
- Parts that cross the zone bbox by more than ~4% are flagged in the build report. Stay inside;
  the neighbour zone owns that space.
- Meet every anchor: a joint part should be centred on (or touch) its anchor point.
- Don't build the mirrored side (`mirrored_by` in the contract); it is generated.
- Don't import bpy or use bpy.ops; everything you need is on ctx and D.
- Shared helpers for this one model live in `<model>/shared.py` (`from shared import x`). The
  orchestrator writes it before dispatching builders; zone builders only read it. Any `.py` in the
  model folder (outside `zones/` and `out/`) is part of every zone's cache hash.
