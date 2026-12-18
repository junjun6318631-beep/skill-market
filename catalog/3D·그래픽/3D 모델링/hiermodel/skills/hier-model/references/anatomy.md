# Muscle structure for creatures (anatomy.md)

Read this before building any animal, monster, dragon or character body. Code:
`hmlib/anatomy.py` (`Muscle`, `MuscleField`, `LimbSegment`) and `ctx.muscle(...)`.

**Lesson (dragon_v2):** the builders made muscles as ellipsoids pushed into the body. Under
scales they read as balls glued on: smooth black bubbles on the neck, a dome on the shoulder,
another on the hip. Real muscles do not look like that. They are flat-bottomed sheets and
spindles lying on bone. Their belly is thickest in the middle, and they thin out into cord
tendons or flat aponeuroses that meet the surface flush. Their direction runs from a bony
origin to a bony insertion, and that direction is what the eye reads.

## 1. Muscle shapes (architecture)

Sources: Wikipedia, "Muscle architecture", "Pennate muscle", "Aponeurosis", "Tendon".

| shape (`Muscle(..., shape=)`) | what it is | how it reads on the surface | examples |
|---|---|---|---|
| `fusiform` | a spindle: thick belly, tapering to cord tendons at both ends | an oval swelling with a sharp tendon line at the joints | biceps, gastrocnemius, caudofemoralis, forearm muscles |
| `strap` | long, even width, thin, broad attachments; often crossed by tendinous intersections | a long low ridge, segmented if it has intersections | rectus abdominis, longissimus, crocodile epaxials |
| `fan` (convergent) | broad origin, fibres converging to one narrow tendon | a thin sheet at the origin that thickens and points at its insertion | pectoralis, latissimus dorsi, temporalis, trapezius (a trapezium) |
| `bicipital` | a strap that is thick and narrow at the centre, broader and thinner at both ends | a cord across a surface | sternocleidomastoid |
| `pennate` | fibres slant onto a central tendon (uni-, bi-, multipennate) | a belly with a shallow groove along its middle | deltoid, rectus femoris, gastrocnemius heads |
| `quad` | a thick fleshy quadrilateral | a broad rounded block | gluteus maximus, masseter |

Rules that make muscles read right:
- **Flat bottom, flush edges.** The section is a lens: it rises from the surface and its edges
  meet it at zero height (`across_profile`). Never use a sphere or an ellipsoid.
- **Belly and tendon.** Thickness peaks in the belly. It drops to about 12% at a cord tendon.
  Forearm and shin muscles are fleshy near the upper joint and become long tendons toward the
  wrist or ankle (`tendon=0.3-0.35`).
- **Direction.** Lay the path from origin to insertion. Fans converge on their insertion, and
  the strap of a bicipital muscle runs obliquely.
- **Overlap.** Superficial muscles lie over deep ones. Where two overlap, the top one wins and
  the deep one adds only a little (`MuscleField(overlap=0.35)`). The grooves between muscles are
  part of the look.
- **Segments.** Long back and belly muscles are crossed by tendinous intersections every
  0.3-0.4 m on a large animal (`segments=`). Crocodilians even attach their back scales to the
  vertebrae through these muscles. That makes the segmented epaxial ridge a good base for a
  scaled back.
- **Under a covering, the relief is in the skin.** Scales, plates and fur must ride over the
  muscles, not be buried by them. Put the muscles into the surface function (`MuscleField.lift`
  or `LimbSegment.point`), and place every scale with that same function.
- **Height.** On a large animal the muscle relief is 3-14 cm over the bare form (dragon_v2: 12 m
  body). The biggest are the pectoral, gluteal, caudofemoralis and triceps. Thin sheets (trapezius,
  obliques, latissimus) are only 2-4 cm.

## 2. Muscle map: quadruped / dragon (left side)

Body angles: 0 = side, 90 = back, 270 = belly. Limb angles: 0 = outside, 90 = front, 180 = inside,
270 = back. t = 0 at the upper joint, 1 at the lower joint.

### Neck and head
- **Sternocleidomastoid** (`bicipital`): from the sternum (lower front of the chest)
  obliquely across the side of the neck to just behind the skull (the mastoid). It is the main
  diagonal cord of the neck. Width about 0.25 H, thickness about 0.06 H (H = head length).
- **Epaxials, cervical part** (longissimus, splenius; `strap`, segmented): two ridges either
  side of the crest, from the back of the skull down the neck.
- **Trapezius / cucullaris** (`fan`): a thin trapezium from the dorsal midline (back of the
  neck and the withers) down to the spine of the scapula.
- **Temporalis** (`fan`): fills the temple behind the eye and converges on the jaw.
  **Masseter** (`quad`): a thick block on the cheek, from the cheekbone to the angle of the jaw.
  The jaw-closing muscles are much bigger than the opening ones, as in crocodilians.

### Shoulder, chest and wings
- **Pectoralis** (`fan`): from the keel of the sternum, converging on the upper arm. Flyers
  (birds, bats, pterosaurs) have a keeled breastbone for big flight muscles.
- **Wing muscles of a six-limbed dragon.** Bats put the downstroke muscles on the chest and the
  upstroke muscles on the back. Model a *pectoralis alaris* from the lower chest side, up over
  the shoulder, to the wing root, and a *wing levator* fan from the crest to the wing root.
- **Serratus** (`strap` slips): saw-teeth from the ribs up to the border of the scapula. Five
  to ten short slips, visible on the side of the chest.
- **Latissimus dorsi** (`fan`): broad from the back (deep to the trapezius), passing behind the
  shoulder to a narrow tendon on the upper arm.
- **Deltoid** (`fan` / multipennate): a triangle (Δ) over the shoulder, converging on the
  middle of the humerus.
- **Biceps** (`fusiform`): front of the upper arm. **Triceps** (`pennate`, the biggest): back
  of the upper arm, to the point of the elbow. **Brachialis**: under the biceps, inside-front.
- **Forearm.** Extensors on the top and outside, flexors underneath and inside. Fleshy
  near the elbow, long tendons toward the wrist.

### Trunk
- **Epaxials** (longissimus + iliocostalis; `strap`, segmented): continuous ridges either side
  of the spine from the skull to the tail tip, widest over the chest and loins.
- **External oblique** (`strap`, thin): a flat sheet in slanting slips over the ribs, mostly an
  aponeurosis toward the belly. Low relief.
- **Rectus abdominis**: a long flat strap along the belly with tendinous intersections. On a
  dragon it lies under the belly plates.

### Hip, hind leg and tail
- **Gluteal mass** (`quad`; iliotibialis in archosaurs): thick over the hip, from the
  top of the pelvis to the upper thigh.
- **Caudofemoralis** (`fusiform`): the big archosaur muscle. It runs from the first tail
  vertebrae to the femur (the fourth trochanter, about a third of the way down the thigh) and
  ends in a long thin tendon. It is why a dinosaur's or dragon's tail base is thick and blends
  into the thigh. Mammals have only a small one.
- **Thigh.** Front: quadriceps / iliotibialis (`pennate`), to the knee via the patellar
  tendon. Outside: femorotibialis and iliofibularis. Back: hamstrings / flexor tibialis
  (`fusiform`), with cord tendons behind the knee. Inside: adductors (`fan`).
- **Shin.** Gastrocnemius (two `fusiform` heads) high on the back, joining the Achilles
  tendon to the heel (hock). Tibialis cranialis on the front, fibularis on the outside, both
  becoming long tendons.
- **Tail.** Epaxials on top, hypaxials low on the sides (`strap`, segmented), tapering
  to the tip.

### Vessels on thin skin (wing membranes, ears, frills)

How bat-wing and ear vessels read through skin: a few large vessels leave the bones and run
towards the free edge, each splits two or three times and tapers to nothing; vessels of one
tree never cross each other or a neighbouring tree, and they are a shade darker than the skin,
not black. Build them as **low ridges sunk into the skin** (a flat-bottomed dome profile about
0.4 x width high, its base below the skin surface), coloured one step darker than the skin,
fading out at the tip. Never as round tubes laid on top in a dark colour: on screen those read as
wires or hairs. Lay the tree out in the panel's own (s, t) space and refuse a segment that crosses
one already drawn (`models/dragon_v2/zones/wing_membrane_L.py`, the veins block).

## 3. How to build it

```python
from hmlib.anatomy import Muscle, MuscleField, LimbSegment

# body tube in (s, angle): put the field into the surface function used for skin AND scales
F = MuscleField([Muscle("scm", [(3.05, 282), (1.6, 330), (0.12, 26)], (0.30, 0.20), 0.075, "bicipital"),
                 Muscle("epaxial", path9, widths9, thicks9, "strap", segments=0.38), ...],
                metric=lambda s, a: (s, math.radians(a) * mean_radius(s)), v_period=360,
                mirror=lambda a: (180 - a) % 360, is_right=lambda a: math.cos(math.radians(a)) < 0)
p = base_point(s, a) + base_normal(s, a) * F.lift(s, a)

# a limb bone with its muscles: skin part + points for scales
thigh = LimbSegment(HIP, KNEE, [0.56, 0.45, 0.30], e1=(1, 0, 0), e2=(0, -1, 0), muscles=[
    Muscle("iliotibialis", [(0.04, 80), (0.95, 90)], 0.42, 0.13, "pennate", tendon=0.12), ...])
thigh.build(ctx, name="thigh")
p, n = thigh.point(t, angle)          # scales follow the muscles

# a free muscle on any surface (head, odd shapes): lies on `onto`, flat base, tendon ends
ctx.muscle(origin, insertion, width=0.12, thick=0.04, shape="fan", onto=[skull_part])
```

A worked example is `models/dragon_v2/shared.py` (`muscle_field`, 16 body muscles) with the
`LimbSegment` muscles in `zones/fore_arm_L.py`, `zones/hindleg_L.py` and `zones/wing_arm_L.py`.
Check the relief without scales (render the bare skin) before covering it.
