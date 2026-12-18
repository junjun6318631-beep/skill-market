# Liquids: shape follows viscosity

`ctx.liquid(onto, at, size, kind="blood")` pours a liquid at `at` over the surfaces of the parts in
`onto`. Use it for blood, water, oil leaks, honey, slime, tar, sauce. Never use a flattened red
sphere ("wound" decal) for blood: it reads as a sticker. A liquid is a film that has flowed. The
eye judges what it is mostly by its **shape**: how far it ran, how wide the runs are, the beads at
their fronts, and whether it breaks into drops or stretches into a rope. Colour comes second.

## What changes with viscosity

Viscosity spans about 13 orders of magnitude between water and pitch (Wikipedia, *Viscosity*,
order-of-magnitude table). The plugin maps it to a look value `v` from 0 to 1 on a log scale:
`v = (log10(Pa·s) + 3) / 7`, so water 0.001 Pa·s gives 0 and 10⁴ Pa·s gives 1.

| | low v (water, fresh blood) | middle (oil, syrup) | high v (honey, slime, tar) |
|---|---|---|---|
| pool | thin, wide, ragged outline with many lobes | smoother | thick dome, few round lobes |
| runs down a slope | many, narrow, long, nearly straight, slight wobble | fewer, wider, shorter | 1-2 short broad tongues that sag |
| run front | a round **bead** fatter than the run | bead | blunt **tongue** |
| off an edge | short teardrop that **pinches off**, falling droplets below it | short drip | long **thread (rope)** that necks to a strand and ends in a bulb |
| spatter | satellite droplets around an impact | few | none |

Why:
- **Surface tension against viscosity.** A stream or hanging column of liquid breaks into drops
  because surface tension minimises surface area. This is the Plateau-Rayleigh instability
  (Wikipedia, *Plateau–Rayleigh instability*). Viscosity slows that break-up, so thick liquids
  stretch into long threads before they part, while water pinches off at once into a pendant drop
  (Wikipedia, *Drop (liquid)*: a drop hangs from an edge by surface tension).
- **Capillary length**, about 3 mm for water (Wikipedia, *Capillary length*). Films and beads
  thinner than this stay round (meniscus edge); larger puddles go flat on top. In the plugin,
  low v gives a flat film with a rounded rim, and high v gives a dome.
- **Run length.** Gravity drives the flow and viscosity resists it, so a runny liquid on a steep
  face keeps going until it reaches an edge, while honey moves a little and stops as a thick
  tongue.

## Reference values (Pa·s, about 20 °C)

| liquid | viscosity | source |
|---|---|---|
| water | 0.001 | Wikipedia *Viscosity* (1 cP = 1 mPa·s) |
| whole blood | 0.003-0.006 | Wikipedia *Viscosity* (Rosenson et al. 1996). Shear-thinning (Wikipedia *Hemorheology*) |
| olive oil | 0.056 | Wikipedia *Viscosity* (Fellows 2009) |
| honey | 2-10 | Wikipedia *Viscosity* (Yanniotis et al. 2006) |
| ketchup | 5-20 (non-Newtonian) | Wikipedia *Viscosity* |
| pitch | about 2.3·10⁸ | Wikipedia *Viscosity* (pitch drop experiment) |

## Presets (`kind=`)

| kind | Pa·s | look v | material | notes |
|---|---|---|---|---|
| water | 0.001 | 0.00 | water | clear |
| blood | 0.004 | 0.28 | blood | Looks thicker than its viscosity: it clots and its runs stop and bead sooner than water's. |
| blood_dried | about 5 | 0.70 | blood_dried | Clotted, near-black, matte. |
| oil | 0.25 | 0.45 | motor_oil | |
| syrup | 2 | 0.60 | honey | |
| honey | 10 | 0.75 | honey | |
| slime | 30 | 0.85 | slime | Shear-thinning, strings. |
| tar | 10⁴ | 1.00 | tar | |

`viscosity=` (Pa·s) overrides the preset's shape. `mat=` takes any palette role. Without one,
the preset's library material is added to the palette.

## Use

```python
body = ctx.find("chest.*") + ctx.find("scale_fill.*")          # in a finish pass: what it runs over
ctx.liquid(body, wound_point, 0.10, kind="blood")              # fresh: runs, beads, drops
ctx.liquid(body, old_wound, 0.08, kind="blood_dried")          # old: short, dark, matte
ctx.liquid([table], (0.2, -0.3, 0.76), 0.12, kind="honey", amount=1.5)   # spills, ropes off the edge
ctx.liquid([pipe], joint_point, 0.05, viscosity=0.3, mat="oil_black")    # anything in between
```

- **Pour where the liquid comes from**: a wound, a weapon's entry point, a leaking joint. The runs
  find their own way down the surface.
- **Blood across zones** (from a wound over the scales and onto the ground) belongs in a finish
  pass. There `ctx.find()` gives every part it can run over.
- `size` is the pool radius scale in metres. `amount` makes it wider, longer and gives more runs.
  `runs=` and `spatter=` override the counts.
- For a creature, 2-6 bleeding points look like a fresh wound. More than that turns into noise.
