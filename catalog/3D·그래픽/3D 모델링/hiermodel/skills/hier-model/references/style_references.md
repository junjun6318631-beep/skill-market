# Measured reference models

Real 3D files, downloaded and measured with `hm.py ref` (v0.9). The research notes in
`styles.md` come from articles; this file comes from the geometry itself: how many parts, how big,
flat or smooth, how many materials, whether detail lives in textures.

Sources (all freely licensed sample assets; only measurements are kept here, no files):
- Khronos glTF Sample Assets (github.com/KhronosGroup/glTF-Sample-Assets): CC-BY 4.0 / CC0 /
  Khronos trademark terms per model.
- three.js example models (github.com/mrdoob/three.js, examples/models/gltf).
- three-vrm sample avatar (github.com/pixiv/three-vrm).
- MagicaVoxel sample models (github.com/ephtracy/voxel-model).

Measure your own: `hm.py ref a.glb b.vox --style <preset> --out refs/` prints the same table and a
contact sheet. Size tiers use the build report's rule (L >= 25 % of the model's diagonal, M >= 7 %).

## Contents
- What the measurements say (applies to every style)
- Per style
- Raw table

## What the measurements say

1. **Professional models have few parts.** 31 of 34 models have 1-15 mesh objects. A sci-fi
   helmet is ONE mesh of 15-23k triangles with every panel line, bolt and vent in 2048 px normal
   and colour maps. Only assemblies built from real parts have many: a concept car 97 parts, a
   chess set 49, a watch 13. hiermodel has no texture painting, so its parts stand in for what
   those maps carry; that is why our budgets are much higher than real part counts. It also means
   **the silhouette must be right before any detail**: in a one-mesh model nobody can hide a bad
   proportion between parts. Plan it in the blueprint (`hm.py blueprint`) first.
2. **Seams are designed, not found.** Where real models are split (car body / wheels / glass,
   watch case / bezel / strap), the split follows a real join: a gap, a change of material or a
   collar. Never split a continuous surface (a jaw from a throat, a neck from a head) without
   either a deliberate overlap or a collar part covering the join (see blueprint `overlap`).
3. **Material changes are detail.** The concept car uses 29 materials on 97 parts; the watch 29
   on 13. Splitting one part into two materials (rubber grip on a handle, glass in a frame, a
   coloured band) reads as detail for no extra parts. Give zones 6-12 material roles, not 3.
4. **Low-poly means really low.** Whole low-poly animals (fox, horse, parrot, stork, flamingo) are
   540-1000 triangles, 100 % flat shaded, one material with vertex colours. The low-poly robot is
   15 parts, 3 materials, no textures, 81 % flat, tiers 33/53/13. Keep `low_poly` models to tens of
   parts, cylinders of 5-8 sides, no bevels.
5. **Voxel grids depend on the subject.** MagicaVoxel characters are 20 x 21 x 20 grids with
   330-400 voxels and 12-21 colours (a cell is 1/20 of the height); buildings and scans use
   125-cell grids with 8-12 colours. `voxel` now picks 1/24 of the height for characters,
   creatures, props and food and keeps 1/80 for buildings and nature.
6. **Toys are a few smooth shells.** The rubber duck is one mesh (4k triangles, smooth); the toy
   car 3 objects. Matches `vinyl_toy`'s large-part tiers.
7. **Proportions to check against** (bounding box, model standing on the ground):
   quadruped mammals length/height 1.8-1.9, width/height 0.35-0.55 (fox, horse); fish 2.2,
   width 0.5; a cartoon robot 0.6 tall-ish (big head). A creature's spec bounds should land near
   these unless the design says otherwise; the blueprint prints them.

## Per style

| style | references measured | what to take |
|---|---|---|
| hard_surface_real | DamagedHelmet, SciFiHelmet, CarConcept | one hull + texture detail; when splitting, real joins (CarConcept 97 parts, median 721 tris) |
| real_robot | (none free found) | - |
| super_robot | (none) | - |
| used_future | BoomBox, CommercialRefrigerator, Lantern | worn, single-mesh props; wear in the colour; 1-6 parts each |
| military | FlightHelmet | 6 parts in 6 materials (leather, rubber, metal, glass, wood): material variety is the detail |
| low_poly | Fox, Horse, Parrot, Stork, Flamingo, RobotExpressive | 540-1000 tris, 100 % flat, vertex colours; robot 15 parts / 3 materials |
| cel_anime | three-vrm avatar | 4 meshes, 13 materials, smooth, all detail in toon textures |
| ligne_claire | (none) | - |
| hand_painted | LittlestTokyo (Draco-compressed, could not be imported here) | - |
| animated_film | CesiumMilkTruck, RobotExpressive | few rounded parts, 2-3 materials; 28 % flat on the truck |
| vinyl_toy | Duck, ToyCar | 1-3 smooth shells |
| clay | (none) | - |
| voxel | chr_knight, chr_old, chr_rain, chr_sword, monu1, monu7, teapot | 20-cell characters, 125-cell buildings, 8-21 colours |
| ps1 | (none genuine; Fox is close: 656 tris, one 1024 px texture) | - |
| tin_toy | (none; ToyCar is plastic) | - |
| steampunk | AntiqueCamera, Lantern, AnisotropyBarnLamp | 2-3 parts, brass/wood in textures; the lamp is 3 turned parts |
| cyberpunk | (none) | - |
| product_minimal | ChronographWatch, SheenChair, WaterBottle, SunglassesKhronos, GlamVelvetSofa | 1-13 parts, many material zones, smooth, no fasteners |
| art_deco | (none; StainedGlassLamp is closer to Art Nouveau) | - |
| hologram | (none) | - |
| (creature) | BarramundiFish, DragonAttenuation, Fox, Horse | one continuous skin; proportions above |
| (food) | Avocado, IridescentDishWithOlives, PotOfCoals | 1-4 meshes; olives use vertex colours |

No freely licensed glTF/vox file was found for 9 styles (real_robot, super_robot, ligne_claire,
clay, ps1, tin_toy, cyberpunk, art_deco, hologram) in the sources this environment can reach;
their guidance stays article-based (`styles.md`). Two downloads could not be measured:
LittlestTokyo and the three.js Ferrari use Draco compression, which this Blender build cannot read.

## Raw table

| model | parts | tris | tris/part (median) | L/M/S % | flat % | materials | textured | dims (m, as authored) |
|---|---|---|---|---|---|---|---|---|
| ABeautifulGame | 49 | 1 498 828 | 34 368 | 2/65/33 | 4 | 15 | 13 | 0.71 x 0.71 x 0.17 |
| AnisotropyBarnLamp | 3 | 10 203 | 1 504 | 67/33/0 | 4 | 3 | 1 | 0.19 x 0.23 x 0.26 |
| AntiqueCamera | 2 | 20 066 | 13 946 | 100/0/0 | 12 | 2 | 2 | 2.6 x 3.4 x 7.2 |
| Avocado | 1 | 682 | 682 | 100/0/0 | 0 | 1 | 1 | 0.04 x 0.03 x 0.06 |
| BarramundiFish | 1 | 3 864 | 3 864 | 100/0/0 | 0 | 1 | 1 | 0.14 x 0.64 x 0.29 |
| BoomBox | 1 | 6 036 | 6 036 | 100/0/0 | 1 | 1 | 1 | 0.02 cube |
| CarConcept | 97 | 213 347 | 721 | 44/36/20 | 4 | 29 | 3 | 2.7 x 4.4 x 1.3 |
| CesiumMilkTruck | 3 | 3 624 | 768 | 100/0/0 | 28 | 4 | 2 | 2.8 x 4.9 x 2.7 |
| ChronographWatch | 13 | 100 002 | 2 816 | 69/23/8 | 5 | 29 | 3 | (cm units) |
| CommercialRefrigerator | 6 | 208 679 | 496 | 100/0/0 | 0 | 6 | 3 | 0.88 x 0.99 x 2.18 |
| DamagedHelmet | 1 | 15 452 | 15 452 | 100/0/0 | 1 | 1 | 1 | ~2 |
| DragonAttenuation | 2 | 134 995 | 91 216 | 100/0/0 | 11 | 3 | 1 | scan on a cloth |
| Duck | 1 | 4 212 | 4 212 | 100/0/0 | 0 | 1 | 1 | 1.7 x 1.2 x 1.5 |
| FlightHelmet | 6 | 94 722 | 20 096 | 100/0/0 | 0 | 6 | 6 | 0.37 x 0.37 x 0.72 |
| Fox | 2 | 656 | 576 | 50/0/50 | 100 | 1 | 1 | L/H 1.87, W/H 0.54 |
| GlamVelvetSofa | 3 | 4 196 | 648 | 100/0/0 | 0 | 7 | 0 | 2.2 x 1.0 x 0.8 |
| IridescentDishWithOlives | 4 | 24 448 | 3 584 | 100/0/0 | 0 | 4 | 3 | 0.53 x 0.53 x 0.36 |
| Lantern | 3 | 5 394 | 1 248 | 33/33/33 | 5 | 1 | 1 | 15 x 4.6 x 26 |
| PotOfCoals | 2 | 18 223 | 12 911 | 100/0/0 | 2 | 2 | 2 | 0.08 x 0.08 x 0.05 |
| SciFiHelmet | 1 | 23 358 | 23 358 | 100/0/0 | 0 | 1 | 1 | ~2.5 |
| SheenChair | 4 | 39 936 | 9 792 | 100/0/0 | 0 | 6 | 5 | 0.83 x 0.57 x 0.69 |
| StainedGlassLamp | 8 | 35 132 | 4 918 | 100/0/0 | 32 | 13 | 8 | 0.44 x 0.44 x 0.69 |
| SunglassesKhronos | 8 | 13 396 | 1 024 | 62/38/0 | 3 | 5 | 1 | 0.15 x 0.16 x 0.06 |
| ToyCar | 3 | 108 936 | 17 605 | 67/33/0 | 0 | 3 | 2 | 0.07 x 0.07 x 0.03 |
| WaterBottle | 1 | 4 510 | 4 510 | 100/0/0 | 0 | 1 | 1 | 0.11 x 0.11 x 0.26 |
| Flamingo / Horse / Parrot / Stork | 1 | 542-984 | - | 100/0/0 | 100 | 1 | 0 (vertex colours) | horse L/H 1.76 |
| RobotExpressive | 15 | 3 314 | 122 | 33/53/13 | 81 | 3 | 0 | L/H 0.63 |
| Soldier | 3 | 11 456 | 190 | 67/0/33 | 1 | 2 | 2 | human |
| Xbot | 3 | 49 192 | 20 840 | 100/0/0 | 0 | 2 | 0 | human |
| three-vrm avatar | 4 | 36 550 | 12 814 | 50/50/0 | 0 | 13 | 13 (toon) | human |
| MagicaVoxel characters (4) | 1 | grid 20 x 21 x 20 | 334-398 voxels | - | 100 | 12-21 colours | - | - |
| MagicaVoxel monuments (2) | 1 | grid ~125^3 | 157-226k voxels | - | 100 | 8-12 colours | - | - |
