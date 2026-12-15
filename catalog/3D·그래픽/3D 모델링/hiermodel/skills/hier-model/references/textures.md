# Texture guide: which method makes which surface

Parts are design units (a plate, a leg segment, a prawn). Texture is surface treatment (the
crust on the prawn, the grain of the rice, the bark on a trunk). Building texture out of many
loose parts always reads as beads glued on, so texture has its own methods. Each result is an
ordinary part (exports to glb/fbx/stl and the viewer) that counts as ONE part; reports show
the merged item count separately: `parts 128 (3561 items incl. fused/scattered)`.

`hm.py textures` lists the recipes. Zone code: `ctx.texture(part, "<recipe>", **overrides)`.

## Contents
- Choosing a method
- The four methods (API)
- Recipe table (39 surfaces)
- Patterns: food, nature, creatures, hard surface
- Performance and limits

## Choosing a method

Ask, in order:

1. **Is it made of separate, countable things** (grains, seeds, hairs, blades, scales, spines,
   pebbles, crumbs)? -> **scatter**. Thousands of items merged into one part.
2. **Did it flow, melt, pile up or get dipped** (batter, icing, cream, cheese, wax, snow, mud,
   dough)? -> **fuse**: build the blobs (scatter or parts), then merge them into one surface,
   usually with a light displace on top.
3. **Does the relief change the silhouette** (rock, bark, a mushroom cap, wrinkles, ripples,
   hammered dents, crumpled cloth)? -> **displace**.
4. **Is it finer than about 1/200 of the object** (pores, leather grain, brushed lines, weave,
   knurling, concrete pits)? -> **bump** (shading only).

Combine them coarse to fine: fuse (form) -> displace (relief) -> bump (micro detail).
`fried_batter` does exactly that.

Two layer methods build on those, for things that lie ON another surface:

5. **Was the object dipped or covered all over** (batter on a vegetable, breadcrumbs, chocolate,
   moss, snow, mud)? -> **coat**: it samples the whole surface, fuses one continuous shell
   `thickness` thick and displaces it. Hand-placed lumps only cover what you thought of;
   coat covers every face, so a vegetable cannot come out half naked.
6. **Was a liquid poured on top** (sauce, tare, syrup, honey, glaze, butter, a rain film)?
   -> **glaze**: copies the upward-facing faces in noise patches and gives them a thin glossy
   shell. Colouring the batter darker is not sauce; the eye reads sauce from the glossy,
   slightly raised, translucent film with an edge.

Build the real object first, then dip it, then pour on it:
`core parts -> ctx.coat(...) -> ctx.glaze(coat, mat="tare")` (examples/tendon `shared.fry`).

## The four methods

```python
ctx.fuse(parts, voxel=None, smooth=0.5, iterations=4, keep_mats=True, mat=None, max_faces=30000)
    # overlapping parts -> ONE continuous surface (voxel remesh + smoothing).
    # voxel: resolution in metres; features under ~2 voxels melt, gaps under a voxel close.
    # keep_mats: faces keep the material of the nearest original face (glazed vs plain batter).

ctx.displace(part, strength, scale, kind="noise", detail=2, res=None, keep_edges=False, max_faces=30000)
    # push the surface along its normals. strength = depth (m), scale = feature size (m).
    # kind: noise | voronoi (cells, pits, dents) | musgrave (ridged rock) | wood (noisy bands)
    #       | wave (regular bands) | marble | distorted | stucci
    # keep_edges: subdivide instead of remeshing (hard edges survive: hammered metal).

ctx.scatter(target, n, shape="sphere", size=(L, W), mat="...", align="normal", embed=0.3,
            tilt=0.3, jitter=0.25, where=None, points=None)
    # n items on the surface of target (part or list), merged into ONE part.
    # shape: grain | sphere | cone | hair | spike | blade | box | flake | scale
    # align: normal (stand up) | tangent (lie down) | random
    # mat: a name, or f(point, normal, rng) -> name (per-item colour: stained rice, mixed seeds)
    # where: f(point, normal) -> bool filter (only upward faces, only above a height)
    # points: your own items [(p, n), (p, n, (L, W)), (p, n, (L, W), mat)] instead of sampling

palette role: {"bump": {"kind": "noise|voronoi|wave|checker|bricks", "scale": m, "strength": 0-1}}
    # shader-only relief for every part of that role; recipes apply it to one part only
    # (they give that part a copy of its material). Blender renders only - glTF has no
    # procedural textures, so glb/viewer show the surface without it.

ctx.coat(parts, thickness, mat=..., coverage=1.0, lump=None, where=None, noise_scale=None,
         max_faces=60000)
    # whole-surface coating (scatter lumps everywhere -> fuse -> displace). lump: size of its
    # crags (default 1.3 x thickness). coverage < 1: bare windows in noise patches of
    # noise_scale. mat: name or f(p, n, rng); vary it with smooth noise over p, not random per
    # lump - random per-lump colours average to a dull speckle at viewing distance.

ctx.glaze(parts, mat=..., thickness=0.0005, coverage=0.6, up=0.15, where=None, patch=None)
    # thin film on faces whose normal z > up, in patches of `patch` metres covering ~coverage.
    # Material: low roughness, coat 1, some transmission + absorb (amber sauce, honey).

ctx.texture(part_or_parts, recipe, **overrides)     # apply a recipe below
```

Sizes in recipes default to fractions of the part's largest dimension, so the same recipe
works on a 5 cm mushroom and a 5 m boulder; pass `strength=`, `scale=`, `n=`, `size=`,
`voxel=`, `lump=` to override.

## Recipe table

| recipe | Korean | method | for |
|---|---|---|---|
| tempura_coat | 튀김옷 입히기 | coat, craggy | batter over a whole vegetable/fish core; `mat=` may be f(p, n, rng) |
| breading | 빵가루 옷 | coat, thin | tonkatsu, croquettes (then scatter `breadcrumbs`) |
| chocolate_dip | 초콜릿·코팅 | coat, smooth, 85 % | dipped strawberries, coated biscuits, wax seals |
| moss_cover | 이끼 덮기 | coat, patchy | moss on rocks/roofs; pass `where=` for top faces |
| sauce_glaze | 소스·시럽 끼얹기 | glaze, patchy | tare, teriyaki, syrup, honey; pass `mat=` (glossy, transmissive) |
| wet_film | 젖은 막·니스 | glaze, very thin, wide | rain-wet tops, varnish runs, melted butter |
| fried_batter | 튀김옷 | fuse + displace + bump | tempura, fried chicken, battered fish (core + lumps -> crust); pass `lump=` (typical lump radius) |
| icing_cream | 크림·아이싱 | fuse, strong smoothing | whipped cream, icing, mayonnaise |
| melted | 녹은 치즈·소스·왁스 | fuse smooth + light noise | melted cheese, drips, wax, lava |
| dough_lumpy | 반죽·고기·덩어리 | fuse + noise displace | dough, meat, mud, clay sculpts |
| snow_pile | 눈 더미 | fuse + noise displace | snow caps and drifts |
| rock | 바위 | displace ridged + voronoi + bump | boulders, cliffs, rubble |
| cliff_strata | 지층 절벽 | displace bands + bump | layered sandstone, canyon walls |
| tree_bark | 나무껍질 | displace voronoi plates + bump | trunks, branches, logs |
| mushroom_cap | 버섯 갓 | displace soft noise + bump | mushroom caps, soft organic shells |
| skin_wrinkle | 주름진 피부 | displace distorted noise + bump | elephant skin, old skin, calyxes |
| hammered_metal | 망치 자국 금속 | displace voronoi, edges kept | beaten copper, armour, pans |
| water_ripple | 물결 | displace bands | ponds, liquid in a cup |
| crumpled | 구겨진 천·종이 | displace ridged noise | cloth, paper, foil |
| fruit_peel | 과일 껍질 모공 | bump voronoi | orange peel, golf-ball dimples |
| skin_pores | 피부 모공 | bump noise (very fine) | skin close-ups |
| leather_grain | 가죽 결 | bump voronoi | leather, aubergine skin, grips |
| cast_metal | 주물 표면 | bump noise | cast iron, engine blocks |
| brushed_metal | 헤어라인 금속 | bump wave | appliances, laptop lids |
| rust_pitting | 녹 부식 | bump voronoi | rusted steel |
| concrete | 콘크리트 | bump noise | concrete, plaster |
| wood_grain | 나뭇결 | bump distorted wave | planks, furniture |
| fabric_weave | 직물 짜임 | bump checker | canvas, denim |
| knurling | 널링 | bump checker | tool grips, knobs |
| carbon_weave | 카본 직조 | bump checker | carbon-fibre panels |
| rice_grains | 밥알 | scatter grain, lying | rice on a mound (≈300k/m²) |
| seeds | 깨·씨앗 | scatter small grain | sesame, poppy, strawberry seeds |
| sugar_crystals | 설탕·소금 결정 | scatter tiny boxes | sugar coating, salt, frost |
| breadcrumbs | 빵가루 | scatter flakes | panko crust, crumbs |
| fur | 털 | scatter hair, tilted | fur, fuzz, peach skin |
| grass | 풀·이끼 | scatter blades on upward faces | lawns, moss |
| spines | 가시 | scatter spikes | cacti, urchins, burrs, insect legs |
| scales | 비늘·깃털 | scatter overlapping scales | fish, reptiles, feathers |
| pebbles | 자갈 | scatter spheres | gravel, riverbeds |

## Patterns

**Food.** Fried things: build a smooth core, generate lump items on it (position, normal,
size, material: glazed on top), `scatter(points=items)` them as one part, then
`texture([core, lumps], "fried_batter", lump=r)`. Grains and seeds: scatter on the surface
with a material function for staining. Sauces that pool: `melted` on a few flattened blobs.
See `examples/tendon`.

**Nature.** Rocks: start from tilted boxes or prisms (not spheres), `rock`, then scatter
`pebbles` at the base and `grass` on top faces. Trees: trunk as a `lathe`/`between` chain with
`tree_bark`; foliage as fused sphere clusters (`dough_lumpy` with a leaf colour) or scattered
`blade`s.

**Creatures.** Segmented bodies from primitives, `skin_wrinkle` or `scales` on the shell,
`fur` or `spines` on limbs, `skin_pores` for close-ups. Keep eyes, teeth and claws as parts.

**Hard surface.** Bump only (`cast_metal`, `brushed_metal`, `knurling`, `carbon_weave`,
`rust_pitting`) plus `hammered_metal` with kept edges. Never remesh a crisp machined part:
voxel remeshing rounds every edge.

## Performance and limits

- Each fuse/displace result is capped at `max_faces` (default 30k; `fried_batter` 60k):
  resolution grows with object size until the cap. Scatter costs ~10-24 faces per item.
  The tendon example (3,561 items) is ~140k faces in total.
- Voxel remeshing melts anything thinner than ~2 voxels and rounds edges: fuse organic
  things, not machined ones.
- Displacement is real geometry (exports everywhere); bump is shader-only (Blender renders).
- Materials survive fuse and displace (nearest original face), so plan colour per blob before
  fusing (e.g. sauce-soaked lumps on top).
