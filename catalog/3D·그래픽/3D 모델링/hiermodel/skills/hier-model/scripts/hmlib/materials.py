"""Physically based material library and checks.

Pure Python (no bpy). A palette role may say {"material": "<name>"} and override any field:
    "glass": {"material": "polycarbonate", "color": "#202a30"}

Fields (all optional; missing = Blender/glTF default):
  color        base colour. Dielectrics: diffuse albedo (sRGB "#hex" or linear [r,g,b]).
               Metals: specular reflectance F0 (linear [r,g,b], measured values below).
  metal        0 = dielectric, 1 = conductor. Real surfaces are one or the other; in-between
               values only make sense for dirt/paint blends.
  rough        microsurface roughness 0 (mirror) .. 1 (chalk).
  ior          index of refraction (dielectrics). Sets reflectance at normal incidence:
               F0 = ((n - 1) / (n + 1))^2  -> water 1.33 = 2%, glass 1.5 = 4%, diamond 2.42 = 17%.
  specular     Blender "Specular IOR Level" 0..1 (0.5 = exactly what ior says; 0 kills reflection).
  transmission 0..1 share of light refracted through the surface instead of diffused (glass, water).
  absorb, absorb_dist   colour light fades to after travelling absorb_dist metres inside the
               material (Beer-Lambert: T = absorb^(d / absorb_dist)). Coloured glass, water, amber,
               jelly. Keep absorb light (luminance 0.2-0.9): a part n times thicker than absorb_dist
               transmits absorb^n, so dark values go black fast. Needs `thickness` for glTF.
  thickness    typical wall thickness in metres for the glTF volume extension (thin parts: 0.002-0.02).
  alpha        coverage 0..1 (cut-outs, decals, holograms). Not physical transparency: use transmission.
  coat, coat_rough      clear lacquer layer (car paint, glazed ceramic, varnish, carbon fibre, chitin).
  sheen, sheen_rough    soft grazing-angle glow of fibres (cloth, velvet, dust, peach fuzz).
  sss, sss_radius, sss_scale   subsurface scattering weight, per-channel mean free path (relative),
               scale in metres (skin, wax, clay, jade, marble, silicone).
  emit         emission strength (W/m2-ish, Blender units); the colour is `color`.
  bump         shader-only relief {"kind": noise|voronoi|wave|checker|bricks, "scale": feature size m,
               "strength": 0-1}: pores, grain, weave. Blender renders only (see textures.md).

Exported to glTF as KHR_materials_transmission / ior / volume / clearcoat / sheen / specular /
emissive_strength (Blender's exporter). Subsurface has no glTF extension: it shows in Blender
renders only; the HTML viewer approximates it.

Sources for the numbers: physicallybased.info (measured IOR, albedo, F0), Real-Time Rendering
4th ed. tables 9.2-9.3 (metal F0, dielectric F0), Marmoset Toolbag PBR guide and Unreal Engine
PBR docs (albedo ranges, metalness binary), refractiveindex.info (IOR).
"""

LIBRARY = {
    # ---------------------------------------------------------------- transparent dielectrics
    "glass":         {"ko": "유리(투명)", "color": [1.0, 1.0, 1.0], "rough": 0.0, "ior": 1.5, "transmission": 1.0,
                      "thickness": 0.004, "use": "windows, lamp covers, lenses"},
    "glass_tinted":  {"ko": "착색 유리", "color": [1.0, 1.0, 1.0], "rough": 0.02, "ior": 1.52, "transmission": 1.0,
                      "absorb": "#8cc4a4", "absorb_dist": 0.02, "thickness": 0.006,
                      "use": "bottles, tinted windows (colour comes from absorption, so thick parts get darker)"},
    "glass_frosted": {"ko": "젖빛 유리", "color": [1.0, 1.0, 1.0], "rough": 0.35, "ior": 1.5, "transmission": 1.0,
                      "thickness": 0.004, "use": "diffusers, shower screens"},
    "acrylic":       {"ko": "아크릴(PMMA)", "color": [1.0, 1.0, 1.0], "rough": 0.02, "ior": 1.49, "transmission": 1.0,
                      "thickness": 0.003, "use": "display cases, light guides"},
    "polycarbonate": {"ko": "폴리카보네이트 바이저", "color": [1.0, 1.0, 1.0], "rough": 0.03, "ior": 1.586,
                      "transmission": 1.0, "absorb": "#9aa8b4", "absorb_dist": 0.01, "thickness": 0.004,
                      "use": "visors, canopies, helmet shields"},
    "lens":          {"ko": "카메라 렌즈", "color": [1.0, 1.0, 1.0], "rough": 0.0, "ior": 1.62, "transmission": 1.0,
                      "absorb": "#5a7088", "absorb_dist": 0.01, "thickness": 0.01, "coat": 1.0, "coat_rough": 0.02,
                      "use": "camera/sensor eyes: dark deep glass with a coated front"},
    "sapphire":      {"ko": "사파이어", "color": [1.0, 1.0, 1.0], "rough": 0.0, "ior": 1.77, "transmission": 1.0,
                      "absorb": "#6080d8", "absorb_dist": 0.01, "thickness": 0.01, "use": "gems, watch crystals"},
    "diamond":       {"ko": "다이아몬드", "color": [1.0, 1.0, 1.0], "rough": 0.0, "ior": 2.42, "transmission": 1.0,
                      "thickness": 0.005, "use": "gems (high IOR = strong sparkle)"},
    "water":         {"ko": "물", "color": [1.0, 1.0, 1.0], "rough": 0.02, "ior": 1.333, "transmission": 1.0,
                      "absorb": "#9fd8e0", "absorb_dist": 1.0, "thickness": 0.05, "use": "water surfaces, tanks"},
    "ice":           {"ko": "얼음", "color": [1.0, 1.0, 1.0], "rough": 0.12, "ior": 1.31, "transmission": 0.95,
                      "absorb": "#d0ecf8", "absorb_dist": 0.3, "thickness": 0.05, "use": "ice, crystal"},
    "amber_resin":   {"ko": "호박·레진", "color": [1.0, 1.0, 1.0], "rough": 0.05, "ior": 1.54, "transmission": 1.0,
                      "absorb": "#e8a040", "absorb_dist": 0.01, "thickness": 0.01, "use": "amber, resin, warm indicator covers"},
    "red_lens":      {"ko": "붉은 렌즈", "color": [1.0, 1.0, 1.0], "rough": 0.02, "ior": 1.55, "transmission": 1.0,
                      "absorb": "#e8382a", "absorb_dist": 0.006, "thickness": 0.008, "use": "tail lights, red optic sensors"},
    # ---------------------------------------------------------------- liquids (ctx.liquid; hmlib/liquid.py)
    "blood":         {"ko": "피(신선)", "color": "#4a0306", "rough": 0.08, "ior": 1.35, "coat": 1.0, "coat_rough": 0.02,
                      "sss": 0.25, "sss_radius": [1.0, 0.2, 0.1], "sss_scale": 0.002,
                      "use": "fresh blood: deep red, wet gloss (haemoglobin absorbs all but red)"},
    "blood_dried":   {"ko": "피(굳은)", "color": "#1e0405", "rough": 0.55, "ior": 1.4, "coat": 0.2, "coat_rough": 0.3,
                      "use": "clotted / old blood: near-black brown, matte with a little sheen"},
    "honey":         {"ko": "꿀", "color": [1.0, 1.0, 1.0], "rough": 0.03, "ior": 1.5, "transmission": 1.0,
                      "absorb": "#e09a2a", "absorb_dist": 0.012, "thickness": 0.01, "use": "honey, syrup, resin drips"},
    "motor_oil":     {"ko": "기름", "color": "#0b0906", "rough": 0.05, "ior": 1.47, "coat": 0.8, "coat_rough": 0.03,
                      "use": "oil, grease leaks"},
    "slime":         {"ko": "점액", "color": [1.0, 1.0, 1.0], "rough": 0.1, "ior": 1.36, "transmission": 0.85,
                      "absorb": "#8cc850", "absorb_dist": 0.03, "thickness": 0.01, "sss": 0.3,
                      "use": "mucus, monster slime, saliva strands"},
    "tar":           {"ko": "타르", "color": "#050505", "rough": 0.18, "ior": 1.6, "coat": 0.6, "coat_rough": 0.08,
                      "use": "tar, pitch, bitumen"},
    # ---------------------------------------------------------------- metals (color = measured F0, linear)
    "iron":          {"ko": "철", "color": [0.560, 0.570, 0.580], "metal": 1.0, "rough": 0.45, "use": "raw iron, steel"},
    "steel":         {"ko": "강철", "color": [0.560, 0.570, 0.580], "metal": 1.0, "rough": 0.3, "use": "machined parts, pistons"},
    "steel_brushed": {"ko": "헤어라인 강철", "color": [0.560, 0.570, 0.580], "metal": 1.0, "rough": 0.38,
                      "use": "appliances, panels"},
    "stainless":     {"ko": "스테인리스", "color": [0.620, 0.620, 0.610], "metal": 1.0, "rough": 0.22, "use": "kitchen, medical"},
    "chrome":        {"ko": "크롬 도금", "color": [0.550, 0.556, 0.554], "metal": 1.0, "rough": 0.04, "use": "trim, bumpers, rods"},
    "aluminum":      {"ko": "알루미늄", "color": [0.913, 0.922, 0.924], "metal": 1.0, "rough": 0.3, "use": "frames, housings"},
    "titanium":      {"ko": "티타늄", "color": [0.542, 0.497, 0.449], "metal": 1.0, "rough": 0.32, "use": "aerospace, bones of machines"},
    "nickel":        {"ko": "니켈", "color": [0.660, 0.609, 0.526], "metal": 1.0, "rough": 0.25, "use": "plating"},
    "silver":        {"ko": "은", "color": [0.972, 0.960, 0.915], "metal": 1.0, "rough": 0.15, "use": "jewellery, mirrors"},
    "gold":          {"ko": "금", "color": [1.000, 0.766, 0.336], "metal": 1.0, "rough": 0.18, "use": "jewellery, contacts, trim"},
    "copper":        {"ko": "구리", "color": [0.955, 0.637, 0.538], "metal": 1.0, "rough": 0.3, "use": "wiring, pipes, cookware"},
    "brass":         {"ko": "황동", "color": [0.910, 0.778, 0.423], "metal": 1.0, "rough": 0.3, "use": "fittings, instruments"},
    "bronze":        {"ko": "청동", "color": [0.800, 0.580, 0.370], "metal": 1.0, "rough": 0.4, "use": "statues, bearings"},
    "gunmetal":      {"ko": "건메탈(흑착색 강)", "color": [0.180, 0.185, 0.195], "metal": 1.0, "rough": 0.35,
                      "use": "blackened steel; dark, so the check allows it as a treated finish"},
    # ---------------------------------------------------------------- opaque dielectrics
    "plastic_matte": {"ko": "무광 플라스틱", "color": "#8a8a8a", "rough": 0.6, "ior": 1.5, "use": "housings, toys"},
    "plastic_glossy": {"ko": "유광 플라스틱", "color": "#8a8a8a", "rough": 0.12, "ior": 1.5, "use": "consumer products"},
    "abs":           {"ko": "ABS 사출", "color": "#9a9a9a", "rough": 0.4, "ior": 1.54, "use": "moulded parts, kits"},
    "vinyl":         {"ko": "소프트 비닐", "color": "#9a9a9a", "rough": 0.45, "ior": 1.53, "sss": 0.08,
                      "sss_radius": [1.0, 0.6, 0.4], "sss_scale": 0.004, "use": "vinyl toys (a little light bleeds in)"},
    "silicone":      {"ko": "실리콘", "color": "#b0a090", "rough": 0.35, "ior": 1.41, "sss": 0.3,
                      "sss_radius": [1.0, 0.7, 0.5], "sss_scale": 0.006, "use": "soft grips, seals, soft robots"},
    "rubber":        {"ko": "고무", "color": "#1c1c1c", "rough": 0.85, "ior": 1.52, "use": "tyres, hoses, gaskets"},
    "car_paint":     {"ko": "자동차 도장", "color": "#7a0f12", "rough": 0.35, "ior": 1.5, "coat": 1.0, "coat_rough": 0.03,
                      "use": "glossy painted shells (colour base + clear coat)"},
    "painted_metal": {"ko": "도장 금속", "color": "#6f7478", "rough": 0.45, "ior": 1.5,
                      "use": "painted armour: paint is a dielectric, so metal = 0"},
    "powder_coat":   {"ko": "분체 도장", "color": "#2d2f33", "rough": 0.55, "ior": 1.5, "coat": 0.2, "coat_rough": 0.3,
                      "use": "industrial frames, brackets"},
    "carbon_fiber":  {"ko": "카본 파이버", "color": "#1a1b1e", "rough": 0.3, "ior": 1.5, "coat": 1.0, "coat_rough": 0.05,
                      "use": "lightweight shells, high-tech panels"},
    "ceramic_glazed": {"ko": "유약 도자기", "color": "#e8e4dc", "rough": 0.3, "ior": 1.5, "coat": 1.0, "coat_rough": 0.05,
                       "use": "tiles, insulators, cups"},
    "porcelain":     {"ko": "백자·자기", "color": "#f2efe8", "rough": 0.2, "ior": 1.5, "sss": 0.15,
                      "sss_radius": [1.0, 0.9, 0.8], "sss_scale": 0.003, "coat": 0.6, "coat_rough": 0.05,
                      "use": "porcelain, fine ceramics"},
    "concrete":      {"ko": "콘크리트", "color": "#8c8a85", "rough": 0.9, "ior": 1.5, "use": "buildings, bases"},
    "stone":         {"ko": "돌(화강암)", "color": "#77736d", "rough": 0.75, "ior": 1.55, "use": "rock, plinths"},
    "marble":        {"ko": "대리석", "color": "#e9e6e0", "rough": 0.15, "ior": 1.49, "sss": 0.25,
                      "sss_radius": [1.0, 0.95, 0.9], "sss_scale": 0.01, "use": "statues, floors"},
    "wood":          {"ko": "나무", "color": "#8a5a36", "rough": 0.7, "ior": 1.5, "use": "planks, handles"},
    "wood_varnished": {"ko": "니스 칠한 나무", "color": "#6b3f22", "rough": 0.55, "ior": 1.5, "coat": 1.0, "coat_rough": 0.08,
                       "use": "furniture, instrument bodies"},
    "leather":       {"ko": "가죽", "color": "#5a3622", "rough": 0.6, "ior": 1.5, "sheen": 0.15, "sheen_rough": 0.5,
                      "use": "straps, seats"},
    "fabric":        {"ko": "천(면)", "color": "#6b6f78", "rough": 0.9, "ior": 1.5, "sheen": 0.6, "sheen_rough": 0.5,
                      "use": "cloth, covers, flags"},
    "velvet":        {"ko": "벨벳", "color": "#5a1020", "rough": 0.95, "ior": 1.5, "sheen": 1.0, "sheen_rough": 0.3,
                      "use": "upholstery, costumes"},
    "skin":          {"ko": "피부", "color": "#c9967a", "rough": 0.45, "ior": 1.4, "sss": 0.35,
                      "sss_radius": [1.0, 0.35, 0.18], "sss_scale": 0.012, "use": "humans, creatures"},
    "wax_clay":      {"ko": "밀랍·점토", "color": "#c97b55", "rough": 0.7, "ior": 1.45, "sss": 0.3,
                      "sss_radius": [1.0, 0.55, 0.35], "sss_scale": 0.008, "sheen": 0.2, "sheen_rough": 0.6,
                      "use": "claymation, candles"},
    "chitin":        {"ko": "키틴(곤충 껍질)", "color": "#2a2019", "rough": 0.3, "ior": 1.56, "coat": 0.8, "coat_rough": 0.12,
                      "sss": 0.05, "sss_radius": [1.0, 0.4, 0.2], "sss_scale": 0.002,
                      "use": "insect/arachnid shells: dark pigment under a waxy glossy layer"},
    "oily_black":    {"ko": "기름 낀 검정 금속면", "color": "#1e1e21", "rough": 0.25, "ior": 1.5, "coat": 0.6, "coat_rough": 0.15,
                      "use": "greasy dark machinery (dielectric grime film over metal)"},
    "rust":          {"ko": "녹", "color": "#6a3a22", "rough": 0.9, "ior": 1.5, "use": "corroded iron (rust is an oxide: metal = 0)"},
    "snow":          {"ko": "눈", "color": "#ebeef2", "rough": 0.8, "ior": 1.31, "sss": 0.2,
                      "sss_radius": [0.8, 0.9, 1.0], "sss_scale": 0.02, "use": "snow cover (one of the brightest real albedos)"},
    # ---------------------------------------------------------------- light sources
    "led":           {"ko": "LED 발광", "color": "#ffffff", "rough": 0.3, "ior": 1.5, "emit": 4.0, "use": "indicator and strip lights"},
    "screen":        {"ko": "화면", "color": "#ffffff", "rough": 0.05, "ior": 1.5, "emit": 1.5, "coat": 1.0, "coat_rough": 0.02,
                      "use": "displays: emissive under a glass layer"},
}

FIELDS = ("color", "metal", "rough", "ior", "specular", "transmission", "absorb", "absorb_dist", "thickness",
          "alpha", "coat", "coat_rough", "sheen", "sheen_rough", "sss", "sss_radius", "sss_scale", "emit", "bump")


def get(name):
    return LIBRARY.get(name)


def luminance(lin):
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def check(role, d):
    """Physical plausibility warnings for one resolved material (colour already linear)."""
    w = []
    col = d.get("color", [0.5, 0.5, 0.5])
    lum = luminance(col)
    metal = float(d.get("metal", 0.0))
    emit = float(d.get("emit") or 0)
    tr = float(d.get("transmission") or 0)
    if 0.15 < metal < 0.85:
        w.append(f"palette.{role}: metal {metal:g} is neither dielectric nor conductor; real surfaces are 0 or 1 "
                 "(use 0 for paint/plastic, 1 for bare metal)")
    if metal >= 0.85 and lum < 0.15 and d.get("material") != "gunmetal":
        w.append(f"palette.{role}: a metal with reflectance {lum:.2f} is darker than any real metal (0.5-0.97); "
                 "for dark metal use material 'gunmetal', or paint it (metal 0, dark colour)")
    if metal < 0.15 and not emit and tr < 0.5:
        if lum < 0.01:
            w.append(f"palette.{role}: albedo {lum:.3f} is darker than charcoal (~0.02-0.04); raise it a little "
                     "or the part renders as a black hole")
        if lum > 0.9:
            w.append(f"palette.{role}: albedo {lum:.2f} is brighter than fresh snow (~0.8-0.9)")
    if tr > 0 and metal > 0.15:
        w.append(f"palette.{role}: transmission on a metal does nothing physical; set metal 0")
    ior = d.get("ior")
    if ior is not None and not (1.0 <= float(ior) <= 3.0):
        w.append(f"palette.{role}: ior {ior} is outside 1.0-3.0 (water 1.33, glass 1.5, diamond 2.42)")
    ab = d.get("absorb")
    if ab is not None and tr > 0 and luminance(ab) < 0.1:
        w.append(f"palette.{role}: absorb colour is very dark ({luminance(ab):.2f}); anything thicker than "
                 f"absorb_dist ({d.get('absorb_dist', 0.01)} m) will look black. Use a lighter tint")
    if d.get("absorb") is not None and not d.get("thickness"):
        w.append(f"palette.{role}: absorb needs thickness (metres) to export as glTF volume")
    return w


def f0_of_ior(n):
    return ((n - 1) / (n + 1)) ** 2
