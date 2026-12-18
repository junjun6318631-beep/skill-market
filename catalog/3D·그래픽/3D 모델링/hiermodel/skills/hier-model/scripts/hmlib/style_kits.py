"""Style part kits: how each of the 20 style presets SHAPES and FINISHES parts, as data.

Pure Python. A style is not only a palette: a riveted boiler plate, a chamfered armour plate, a
stepped Art Deco plaque and a pillowy vinyl panel are different parts. Zone code calls the same
kit functions in every style (ctx.kit.panel, .fastener, .joint, .vent, .light, .pipe, .emblem,
.greeble, .dress) and the style chosen in model.json decides what they build. hmlib/kit.py
implements the forms named here.

Each kit:
  panel     form    chamfer | round | slab | stepped | pillow | facet | sheet | box | lump
            corner  corner cut / radius as a fraction of the short side
            split   (cols, rows) of the panel-seam grid (1, 1 = one piece)
            layers  stacked layers (stepped/slab armour)
            edge    none | bolts | rivets | rolled | glow | chrome | wire | weld
            inset   none | greeble | vent | decal | flute | zimmerit | hatch | grime
            thick   plate thickness as a fraction of the short side
  fastener  hex | dome | flush | brass | stud | tab | none
  joint     frame | ball | hinge | soft | pin | gear | bellows | peg | tab | cube
  vent      slats | honeycomb | dots | speedlines | bold | porthole | glow | printed | none
  light     lens | flat | bulb | neon | dot | cube | porthole | printed
  pipe      plain | flanged | cable | chrome | bundle | bellows | none
  emblem    v_crest | stencil | sunburst | gear | badge | sign | logo | printed | star | none
  greeble   density 0-1 (how much small functional clutter a free surface gets)
  mats      part role -> palette role
  notes     what the research says (works, facts); shown by `hm.py styles <id>`

Research: Wikipedia pages on the styles and representative works (see references/styles.md,
"Part kits"). Techniques only; never copy a named design.
"""

BASE = {
    "panel": {"form": "chamfer", "corner": 0.18, "split": (2, 1), "layers": 1, "edge": "none",
              "inset": "none", "thick": 0.06},
    "fastener": "hex", "joint": "frame", "vent": "slats", "light": "lens", "pipe": "plain",
    "emblem": "stencil", "greeble": 0.5,
    "mats": {"panel": "primary", "panel2": "secondary", "frame": "dark", "fastener": "metal",
             "joint": "metal", "vent": "dark", "light": "glow", "lens": "glass", "pipe": "metal",
             "emblem": "accent", "greeble": "dark", "trim": "dark"},
}


def _k(panel=None, mats=None, **kw):
    d = {k: (dict(v) if isinstance(v, dict) else v) for k, v in BASE.items()}
    if panel:
        d["panel"].update(panel)
    if mats:
        d["mats"].update(mats)
    d.update(kw)
    return d


KITS = {
    # ---------------------------------------------------------------- realistic / engineered
    "hard_surface_real": _k(
        panel={"form": "chamfer", "corner": 0.15, "split": (2, 2), "edge": "none", "inset": "greeble"},
        fastener="hex", joint="frame", vent="honeycomb", light="lens", pipe="plain", emblem="stencil",
        greeble=0.6,
        notes=["Film miniatures got their detail from commercial model-kit parts (a Revell V-8 engine on "
               "Star Wars ships); greebles imply function and create scale.",
               "Alien (1979): sets from retrofitted old technology and scrapped aircraft sections; "
               "standardized, colour-coded industrial signage.",
               "Kitbashed parts are cut and filed to fit, gaps filled: blocky composite forms."]),
    "real_robot": _k(
        panel={"form": "chamfer", "corner": 0.22, "split": (2, 2), "edge": "none", "inset": "vent",
               "thick": 0.07},
        fastener="flush", joint="frame", vent="slats", light="flat", pipe="cable", emblem="stencil",
        greeble=0.3, mats={"vent": "yellow", "joint": "dark"},
        notes=["Real robots are mass-produced industrial machines that need maintenance and malfunction.",
               "RX-78 (1979): cockpit in the torso, head as a camera; the intended grey-white became a "
               "white/red/blue/yellow scheme.",
               "Model kits expose a detailed inner frame and separate parts by colour; Macross fighters "
               "transform between jet and robot, so plates fold and slide."]),
    "super_robot": _k(
        panel={"form": "slab", "corner": 0.3, "split": (1, 1), "edge": "chrome", "inset": "none",
               "thick": 0.12},
        fastener="none", joint="ball", vent="bold", light="bulb", pipe="chrome", emblem="v_crest",
        greeble=0.05, mats={"joint": "metal", "trim": "metal"},
        notes=["Super robots are one-of-a-kind, superhero-like and implausibly huge; die-cast toys "
               "(Chogokin) followed them.",
               "Mazinger Z: a pilot craft docks into the head; Getter Robo: three jets combine into three "
               "forms.",
               "Special attacks are shouted, not operated: no service detail, bold graphic shapes."]),
    "dark_fantasy": _k(
        panel={"form": "chamfer", "corner": 0.1, "split": (1, 2), "layers": 2, "edge": "rivets", "inset": "flute",
               "thick": 0.06},
        fastener="dome", joint="hinge", vent="slats", light="bulb", pipe="plain", emblem="badge",
        greeble=0.25, mats={"joint": "metal", "trim": "metal", "fastener": "metal"},
        notes=["Dark fantasy is horror's 'aesthetic' cousin (Stableford); FromSoftware's Demon's Souls, Dark Souls, "
               "Bloodborne and Elden Ring are its best-known games; Berserk its best-known manga.",
               "Dark Souls: gloomy, decrepit environments; cycles of fire and its extinguishing. Elden Ring: former "
               "settlements as ruined, dungeon-like places. Bloodborne: a decrepit Gothic, Victorian city modelled "
               "on real Romanian and Czech architecture. Diablo IV: 'a medieval city', war-ravaged ruins.",
               "Gothic architecture: pointed arches, rib vaults, flying buttresses, large traceried windows.",
               "Plate armour: articulated lames for flexible joints; fluting both decorates and stiffens a plate "
               "(Maximilian armour)."]),
    "used_future": _k(
        panel={"form": "slab", "corner": 0.08, "split": (2, 1), "edge": "bolts", "inset": "grime",
               "thick": 0.05},
        fastener="hex", joint="bellows", vent="slats", light="cube", pipe="bundle", emblem="stencil",
        greeble=0.85, mats={"joint": "rubber"},
        notes=["Alien (1979): a working tug, lived-in and worn; old technology retrofitted, chunky "
               "switches, low-resolution screens; repainted from yellow to grey.",
               "Patlabor: the future as a continuation of mundane everyday life.",
               "Industrial signage and warning labels everywhere; nothing pristine."]),
    "military": _k(
        panel={"form": "slab", "corner": 0.12, "split": (1, 1), "layers": 2, "edge": "weld",
               "inset": "zimmerit", "thick": 0.1},
        fastener="hex", joint="hinge", vent="slats", light="porthole", pipe="plain", emblem="stencil",
        greeble=0.55,
        notes=["Main battle tanks: an angled frontal armour slab, composite armour on turret front and "
               "sides, a rear bustle; bolt-on reactive tile boxes along the hull sides.",
               "Smoke-grenade launcher clusters on the turret sides, machine guns at the hatches.",
               "WWII tanks carried Zimmerit: a ridged or waffle-patterned paste coat. Field vehicles get "
               "so dirty the camouflage disappears; finishes avoid shine."]),
    # ---------------------------------------------------------------- stylized / NPR
    "low_poly": _k(
        panel={"form": "facet", "corner": 0.25, "split": (1, 1), "edge": "none", "inset": "none",
               "thick": 0.1},
        fastener="none", joint="cube", vent="bold", light="cube", pipe="none", emblem="none",
        greeble=0.0,
        notes=["Blocky and simple while keeping the basic shape; a few connected points per form.",
               "Detail goes to the important objects (characters), backgrounds stay minimal.",
               "Polygons cannot represent curves: keep every surface a flat facet."]),
    "cel_anime": _k(
        panel={"form": "round", "corner": 0.25, "split": (1, 1), "edge": "none", "inset": "none",
               "thick": 0.08},
        fastener="none", joint="soft", vent="bold", light="bulb", pipe="chrome", emblem="star",
        greeble=0.1,
        notes=["Jet Set Radio drew thicker outlines on stand-out objects; Wind Waker used oversized "
               "eyes as gameplay hints.",
               "Guilty Gear Xrd: anime proportions, swappable parts instead of deforming one model, and "
               "shading that ignores environment light so facets never show.",
               "Shading is quantized into a few bands; details are few and legible."]),
    "ligne_claire": _k(
        panel={"form": "chamfer", "corner": 0.1, "split": (1, 1), "edge": "none", "inset": "none",
               "thick": 0.05},
        fastener="dome", joint="pin", vent="slats", light="flat", pipe="plain", emblem="badge",
        greeble=0.25,
        notes=["Tintin / Blake and Mortimer: cartoon characters against carefully researched, realistic "
               "machines and backgrounds.",
               "Clear lines of even weight, no hatching, flat colour secondary to line, lit shadows.",
               "Objects keep their real construction (rivets, hinges) but drawn cleanly and sparsely."]),
    "hand_painted": _k(
        panel={"form": "chamfer", "corner": 0.3, "split": (1, 1), "edge": "chrome", "inset": "none",
               "thick": 0.12},
        fastener="dome", joint="ball", vent="bold", light="bulb", pipe="chrome", emblem="badge",
        greeble=0.15, mats={"trim": "metal"},
        notes=["World of Warcraft: a blend of cartoon, fantasy art and realism; Arcane: 3D frames that "
               "read like hand-painted concept art.",
               "Chunky oversized trims and rivets, soft painted edges instead of ink lines, light "
               "painted into the texture.",
               "Exaggerated proportions: big shoulders, hands and weapons."]),
    "animated_film": _k(
        panel={"form": "round", "corner": 0.3, "split": (1, 1), "edge": "none", "inset": "none",
               "thick": 0.08},
        fastener="dome", joint="soft", vent="bold", light="bulb", pipe="chrome", emblem="badge",
        greeble=0.2,
        notes=["Toy Story: 400 models; characters sculpted in clay first; the spacesuit drew on Apollo "
               "suits and action figures; 212 of Woody's 723 controls were in the face.",
               "Believable wear is designed in: banged-up doors, scuffed floors.",
               "Appealing simplified shapes; avoid near-human realism (uncanny valley)."]),
    # ---------------------------------------------------------------- toys and materials
    "vinyl_toy": _k(
        panel={"form": "pillow", "corner": 0.45, "split": (1, 1), "edge": "none", "inset": "decal",
               "thick": 0.12},
        fastener="none", joint="peg", vent="none", light="dot", pipe="none", emblem="printed",
        greeble=0.0,
        notes=["Designer toys (Bearbrick, Munny, Dunny, Qee): one standard mould reused, with the theme "
               "in the paint (deco), not the sculpt.",
               "A Bearbrick has nine separable parts (head, torso, hips, arms, hands, legs) and eight "
               "joints: simple cylinder pegs between soft masses.",
               "Rotocast PVC or resin with automotive paint; stubby limbs, pot belly, big head."]),
    "clay": _k(
        panel={"form": "lump", "corner": 0.4, "split": (1, 1), "edge": "none", "inset": "none",
               "thick": 0.12},
        fastener="none", joint="soft", vent="bold", light="bulb", pipe="none", emblem="none",
        greeble=0.0,
        notes=["Wallace and Gromit: simple deformable silhouettes; Gromit has no mouth and acts with "
               "his brow; a dog was chosen because it was easier to make in Plasticine.",
               "Characters sit on wire / ball-and-socket armatures; features use silicone and resin "
               "parts.",
               "Plasticine never hardens: fingerprints and small imperfections are the look."]),
    "voxel": _k(
        panel={"form": "box", "corner": 0.0, "split": (1, 1), "edge": "none", "inset": "none",
               "thick": 0.1},
        fastener="none", joint="cube", vent="printed", light="cube", pipe="none", emblem="none",
        greeble=0.0,
        notes=["Minecraft: cubes on a 1x1 grid drawn as polygon cubes; each voxel holds one colour.",
               "Vehicle games built from voxels plus a few premade components (Robocraft).",
               "Never rotate voxels off the grid: it aliases badly."]),
    "ps1": _k(
        panel={"form": "box", "corner": 0.0, "split": (1, 1), "edge": "none", "inset": "decal",
               "thick": 0.08},
        fastener="none", joint="cube", vent="printed", light="flat", pipe="plain", emblem="printed",
        greeble=0.1,
        notes=["PlayStation era (1995-2000): about 90,000 textured Gouraud-shaded polygons per second, "
               "1 MB of video memory, affine textures that warp, no filtering, wobbling vertices.",
               "Detail lives in small textures and painted decals, not geometry; few, large polygons.",
               "Large polygons near the camera were subdivided to hide warping."]),
    "tin_toy": _k(
        panel={"form": "sheet", "corner": 0.2, "split": (1, 1), "edge": "rolled", "inset": "decal",
               "thick": 0.03},
        fastener="tab", joint="tab", vent="printed", light="dot", pipe="chrome", emblem="printed",
        greeble=0.1, mats={"fastener": "metal", "joint": "metal"},
        notes=["1950s tinplate robots and cars (Marx, Japanese makers): sheets lithographed while flat, "
               "then die-formed and joined with small bent tabs.",
               "All markings (dials, rivets, windows, panel lines) are printed, not modelled.",
               "Rolled edges, pressed bulges, wind-up keys and battery boxes."]),
    # ---------------------------------------------------------------- genre aesthetics
    "steampunk": _k(
        panel={"form": "round", "corner": 0.12, "split": (2, 1), "edge": "rivets", "inset": "none",
               "thick": 0.05},
        fastener="brass", joint="gear", vent="porthole", light="porthole", pipe="flanged", emblem="gear",
        greeble=0.7, mats={"fastener": "primary", "joint": "secondary", "pipe": "secondary", "trim": "primary"},
        notes=["Technology as the 19th century imagined it: Verne's Nautilus is a long cylinder with "
               "conical ends; screen versions add tumblehome hulls, rounded deckhouses, girderwork.",
               "Polished brass, iron, wood and leather; cogs, portholes, gauges; no chrome.",
               "Hulls stay simple; density goes into machinery and interiors."]),
    "cyberpunk": _k(
        panel={"form": "slab", "corner": 0.1, "split": (2, 2), "edge": "glow", "inset": "decal",
               "thick": 0.05},
        fastener="hex", joint="bellows", vent="glow", light="neon", pipe="bundle", emblem="sign",
        greeble=0.8, mats={"joint": "rubber", "pipe": "rubber"},
        notes=["Blade Runner: flying cars, a dominating corporate tower, animated billboards; a "
               "high-tech but decaying future.",
               "Ghost in the Shell: streets based on Hong Kong, countless signs; neck ports on bodies.",
               "Dense street clutter, cables and signage; avoid utopian gleam."]),
    "product_minimal": _k(
        panel={"form": "round", "corner": 0.08, "split": (1, 1), "edge": "none", "inset": "none",
               "thick": 0.05},
        fastener="none", joint="pin", vent="dots", light="dot", pipe="none", emblem="logo",
        greeble=0.0, mats={"vent": "dark"},
        notes=["Braun under Dieter Rams: the SK 4 radiogram (1956) stopped appliances looking like "
               "furniture; T3 radio, ET66 calculator, the cylinder lighter.",
               "Austere rectilinear bodies and cylinders; speaker holes as a regular dot grid; one "
               "accent colour on a control.",
               "'As little design as possible': no decoration, nothing fashionable."]),
    "art_deco": _k(
        panel={"form": "stepped", "corner": 0.0, "split": (1, 1), "layers": 3, "edge": "chrome",
               "inset": "flute", "thick": 0.05},
        fastener="none", joint="pin", vent="speedlines", light="porthole", pipe="chrome",
        emblem="sunburst", greeble=0.1, mats={"trim": "metal", "emblem": "metal"},
        notes=["Chrysler Building (1930): setbacks on many floors, a stainless crown ribbed in a "
               "sunburst, eagles and radiator-cap ornaments; flush windows, aluminium spandrels.",
               "Streamline Moderne: rounded corners, long horizontals, horizontal grooves (speed lines), "
               "porthole windows, raked grilles, chrome hardware, polished surfaces.",
               "Deco ornament concentrates at the crown, entrance and corners; streamline strips it."]),
    "hologram": _k(
        panel={"form": "box", "corner": 0.0, "split": (1, 1), "edge": "wire", "inset": "none",
               "thick": 0.04},
        fastener="none", joint="pin", vent="slats", light="dot", pipe="plain", emblem="none",
        greeble=0.2, mats={"trim": "glow"},
        notes=["Tron (1982): figures and vehicles as glowing outlines on black, built from 'a neon "
               "line'; factions told apart by colour.",
               "A real hologram is a volume with parallax, visible only when lit right.",
               "Shape reads through edges and silhouette, not surface detail."]),
}


def resolve(preset, override=None):
    """Kit for a preset (BASE if none) with the model's own `style.kit` overrides merged in."""
    k = KITS.get(preset) if preset else None
    out = {kk: (dict(v) if isinstance(v, dict) else v) for kk, v in (k or BASE).items() if kk != "notes"}
    for kk, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(kk), dict):
            out[kk].update(v)
        else:
            out[kk] = v
    return out
