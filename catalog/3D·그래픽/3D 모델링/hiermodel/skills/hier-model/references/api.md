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
- detail helpers (part multipliers)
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
ctx.prism(center, profile, depth, mat="primary", **orient)
    # extrude polygon [(x,y),...] (local XY) by depth along local Z: chamfered plates, fins, blades
ctx.wedge(center, size, mat="primary", **orient)    # full height at local -Y, slopes to 0 at +Y
ctx.lathe(center, [(r,z),...], mat="metal", **orient)
    # revolve a profile around local Z: drill bits, nozzles, stepped barrels. r=0 closes an end
ctx.between(a, b, r, mat="metal", r2=None)          # cylinder from point a to point b
ctx.loft(path, profile, scales=1.0, mat="primary", up=(0,0,1), cap=True)
    # sweep a closed 2D profile [(x,y),...] along a 3D path (world points); scales = one
    # (sx,sy) or number per path point. Organic and streamlined forms boxes and lathes cannot
    # make: half an eggplant (half-ellipse profile, teardrop widths), fish, leaves, horns,
    # blades, bananas, tapered limbs, handles. Profile x = sideways, y = towards `up`.
```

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
| `D.piston(ctx, a, b, r, eyes=True)` | 5 | hydraulic cylinder between two points |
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
ctx.glaze(part_or_parts, mat="tare", thickness=0.0005, coverage=0.6, up=0.15, where=None, patch=None)
    # a thin glossy film poured over the TOP faces in patches: sauce, syrup, honey, glaze,
    # melted butter, varnish runs, rain film. Give it a transmissive coated material.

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
