"""What is being modelled (model.json "subject"), so the build report's advice fits it.

Pure Python. The style says how detailed and how shaped things are; the subject says what kind
of detail exists at all. A bowl of rice has no bolts, a dragon has no hatches. Each subject has:

  tiers         size-tier targets {"L": [lo, hi], ...}; averaged with the style's tiers
  fasteners     whether the bolt/rivet share check applies
  bare_check    whether "bare large part" warnings apply
  small/medium  what to add when there are too few small / medium parts
  large         what to do with too many large parts
  bare          what to put on a bare large part
  rig           rigging defaults (hm.py rig): mode (rigid | skinned | off = only with a model.json
                rig block) and the joint used for each connection kind (flow, branch, hinge)
"""

SUBJECTS = {
    "machine": {
        "rig": {"mode": "rigid", "flow": {"type": "fixed"}, "branch": {"type": "ball", "swing": 45, "twist": 0},
                "hinge": {"type": "hinge", "min": -60, "max": 60}},
        "ko": "기계·메카·탈것",
        "tiers": {"L": [3, 12], "M": [20, 40], "S": [50, 75]}, "fasteners": True, "bare_check": True,
        "small": "add bolts, indicators, kitbash parts, greebles (tertiary pass)",
        "medium": "add plates, hatches, vents, pistons (secondary pass)",
        "large": "split big masses into armour plates over a frame",
        "bare": "panelize or layer them, or add a cluster of functional detail",
    },
    "creature": {
        "rig": {"mode": "skinned", "flow": {"type": "ball", "swing": 20, "twist": 15},
                "branch": {"type": "ball", "swing": 60, "twist": 30}, "hinge": {"type": "hinge", "min": 0, "max": 35}},
        "ko": "생물·캐릭터·괴수",
        "tiers": {"L": [8, 20], "M": [30, 50], "S": [30, 55]}, "fasteners": False, "bare_check": True,
        "small": "add claws, teeth, spines, scales, eyelids, warts, hair tufts, toe pads",
        "medium": "add muscle masses, joint pads, horns, ears, plates of armour or shell segments",
        "large": "break the body into overlapping masses (chest, belly, haunch) instead of one blob",
        "bare": "add scale rows, wrinkles at joints, a crest, or an asymmetric scar or ornament",
    },
    "character": {
        "rig": {"mode": "skinned", "flow": {"type": "ball", "swing": 20, "twist": 15},
                "branch": {"type": "ball", "swing": 60, "twist": 30}, "hinge": {"type": "hinge", "min": 0, "max": 35}},
        "ko": "사람형 캐릭터",
        "tiers": {"L": [8, 20], "M": [30, 50], "S": [30, 55]}, "fasteners": False, "bare_check": True,
        "small": "add buttons, buckles, stitches, rings, eyes and brows, fingernails, hair strands",
        "medium": "add clothing layers, belts, pouches, cuffs, collars, hair clumps, gloves",
        "large": "split the body into clothing layers and limb segments",
        "bare": "add seams, folds, a pocket, a strap across it, or a print area",
    },
    "food": {
        "rig": {"mode": "off", "flow": {"type": "fixed"}, "branch": {"type": "fixed"},
                "hinge": {"type": "hinge", "min": 0, "max": 90}},
        "ko": "음식",
        "tiers": {"L": [5, 20], "M": [25, 50], "S": [30, 65]}, "fasteners": False, "bare_check": False,
        "small": "add garnish (herbs, seeds, crumbs, sesame, pepper flakes), drips, bubbles in the crust",
        "medium": "vary piece sizes, add a second ingredient layer, a sauce pool, cut pieces showing inside",
        "large": "cut or tear big pieces, stack and overlap them instead of one block per ingredient",
        "bare": "add a glaze, sear marks, crumb coat or scattered garnish",
    },
    "building": {
        "rig": {"mode": "off", "flow": {"type": "fixed"}, "branch": {"type": "fixed"},
                "hinge": {"type": "hinge", "min": 0, "max": 90}},
        "ko": "건물·구조물",
        "tiers": {"L": [3, 12], "M": [20, 40], "S": [50, 75]}, "fasteners": False, "bare_check": True,
        "small": "add window frames, sills, lamps, signs, pipes, tiles, railings, vents",
        "medium": "add balconies, cornices, awnings, doors with steps, chimneys, columns",
        "large": "split facades by floor and bay; step or set back upper masses",
        "bare": "give the wall a rhythm of windows, pilasters or panel joints",
    },
    "nature": {
        "rig": {"mode": "off", "flow": {"type": "fixed"}, "branch": {"type": "fixed"},
                "hinge": {"type": "hinge", "min": 0, "max": 90}},
        "ko": "자연·지형·식물",
        "tiers": {"L": [5, 15], "M": [20, 45], "S": [40, 75]}, "fasteners": False, "bare_check": False,
        "small": "add pebbles, leaves, twigs, moss tufts, flowers, debris at the bottom",
        "medium": "add secondary rocks or branches, roots, strata ledges, clumps of foliage",
        "large": "cluster several tilted masses instead of one; follow one strata direction",
        "bare": "crack it along planes, add moss on top faces, debris at the base",
    },
    "prop": {
        "rig": {"mode": "off", "flow": {"type": "fixed"}, "branch": {"type": "fixed"},
                "hinge": {"type": "hinge", "min": 0, "max": 90}},
        "ko": "소품·가구·도구",
        "tiers": {"L": [5, 15], "M": [25, 45], "S": [40, 70]}, "fasteners": True, "bare_check": True,
        "small": "add screws, hinges, labels, knobs, stitching, wear marks, feet pads",
        "medium": "add handles, drawers, trims, edge profiles, joinery, a lid or cap",
        "large": "split it into body, lid, base and trim pieces",
        "bare": "add an edge profile, a label plate, a handle or joinery lines",
    },
}

DEFAULT = "machine"


def get(name):
    return SUBJECTS.get(name or DEFAULT, SUBJECTS[DEFAULT])


def blend_tiers(style_tiers, subject):
    """Average the style's and the subject's tier targets: the style decides how calm or busy,
    the subject what a believable share of big and small pieces is."""
    if not subject or subject not in SUBJECTS:
        return style_tiers
    st = style_tiers or SUBJECTS[DEFAULT]["tiers"]
    su = SUBJECTS[subject]["tiers"]
    return {k: [round((st[k][0] + su[k][0]) / 2), round((st[k][1] + su[k][1]) / 2)] for k in "LMS"}
