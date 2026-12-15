"""Texture recipes: which method makes which surface, with sensible defaults.

    ctx.texture(part, "rock")                       # one part
    ctx.texture([core] + lumps, "fried_batter")     # fuse recipes take a list of parts
    ctx.texture(mound, "rice_grains", n=2500)       # scatter recipes take the surface to cover

Methods (see texture_ops.py):
  fuse      many overlapping parts -> one continuous surface (things that FLOWED or were PILED)
  displace  real geometry pushed in/out by noise (relief you can see in the silhouette)
  scatter   thousands of small items on a surface, merged into one part (things that are SEPARATE)
  bump      shading-only relief on a copy of the part's material (too fine for geometry;
            Blender renders only, not glb)

Rule of thumb for choosing (also in references/textures.md):
  * Does it change the silhouette? yes -> displace or fuse; no -> bump.
  * Is it made of separate countable things (grains, hairs, scales)? -> scatter.
  * Did it flow, melt, pile or get dipped (batter, icing, snow, mud)? -> fuse (+ displace).
  * Is it finer than ~1/200 of the object? -> bump.

Sizes default to fractions of the part's largest dimension `d`, so a recipe works on a 5 cm
mushroom and a 5 m boulder alike; override any keyword.
"""
import math

from mathutils import Vector


def _d(parts):
    ps = parts if isinstance(parts, (list, tuple)) else [parts]
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for ob in ps:
        for c in ob.bound_box:
            p = ob.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, p)); hi = Vector(map(max, hi, p))
    return max(hi - lo) if ps else 0.1


def _bump_variant(ctx, part, bump, tag):
    """Give `part` copies of its materials with a shader bump (other parts keep the plain ones)."""
    from . import shapes
    from .texture_ops import _own_mesh
    import bpy
    me = _own_mesh(part).data
    for i, m in enumerate(list(me.materials)):
        if m is None:
            continue
        nm = f"{m.name}~{tag}"
        v = bpy.data.materials.get(nm)
        if v is None:
            v = m.copy()
            v.name = nm
            shapes.add_bump(v, bump)
        me.materials[i] = v
    return part


def _first(p):
    return p[0] if isinstance(p, (list, tuple)) else p


# ---------------------------------------------------------------------------- recipe functions

def _fried_batter(ctx, parts, voxel=None, strength=None, bump=True, lump=None, **k):
    """lump: typical lump radius (sets the remesh voxel to lump/2.5 so lumps keep their shape)."""
    d = _d(parts)
    voxel = voxel or (lump / 2.5 if lump else d * 0.008)
    mf = k.get("max_faces", 60000)
    ob = ctx.fuse(parts, voxel=voxel, smooth=k.get("smooth", 0.3), iterations=k.get("iterations", 2),
                  name=k.get("name", "crust"), max_faces=mf)
    ctx.displace(ob, strength or (lump or d * 0.02) * 0.25, (lump or d * 0.02) * 1.2, kind="noise", detail=3,
                 res=voxel * 0.9, max_faces=mf)
    if bump:
        _bump_variant(ctx, ob, {"kind": "noise", "scale": d * 0.006, "strength": 0.5}, "crisp")
    return ob


def _fused_smooth(smooth, iterations, disp=0.0, disp_scale=0.1, kind="noise", name="fused"):
    def f(ctx, parts, voxel=None, **k):
        d = _d(parts)
        ob = ctx.fuse(parts, voxel=voxel or d * 0.01, smooth=k.get("smooth", smooth),
                      iterations=k.get("iterations", iterations), name=k.get("name", name))
        if disp:
            ctx.displace(ob, k.get("strength", d * disp), k.get("scale", d * disp_scale), kind=kind,
                         res=(voxel or d * 0.01) * 0.8)
        return ob
    return f


def _displace(kind, strength, scale, detail=2, keep_edges=False, bump=None, second=None):
    def f(ctx, part, **k):
        ob = _first(part)
        d = _d(ob)
        ctx.displace(ob, k.get("strength", d * strength), k.get("scale", d * scale), kind=k.get("kind", kind),
                     detail=detail, keep_edges=k.get("keep_edges", keep_edges), res=k.get("res"))
        if second:
            k2, s2, sc2 = second
            ctx.displace(ob, d * s2, d * sc2, kind=k2, detail=2, keep_edges=True)
        if bump and k.get("bump", True):
            bk, bs, bst = bump
            _bump_variant(ctx, ob, {"kind": bk, "scale": d * bs, "strength": bst}, f"{bk}{bs}")
        return ob
    return f


def _bump(kind, scale, strength, **extra):
    def f(ctx, part, **k):
        ob = _first(part)
        d = _d(ob)
        b = {"kind": kind, "scale": k.get("scale", d * scale if scale < 1 else scale),
             "strength": k.get("strength", strength)}
        b.update(extra)
        return _bump_variant(ctx, ob, b, f"{kind}{scale}")
    return f


def _scatter(shape, n_per_m2, size_frac, align, embed=0.3, tilt=0.3, size_abs=None, where_up=None):
    def f(ctx, part, n=None, size=None, mat=None, **k):
        ob = _first(part)
        d = _d(ob)
        if size is None:
            size = size_abs or (d * size_frac[0], d * size_frac[1])
        if n is None:
            # density from the target's area (approximate from its bounding box)
            dims = ob.dimensions
            area = 2 * (dims.x * dims.y + dims.y * dims.z + dims.x * dims.z) * 0.5
            n = int(min(6000, max(50, area * n_per_m2)))
        where = k.get("where")
        if where is None and where_up is not None:
            where = (lambda p, nrm: nrm[2] > where_up)
        return ctx.scatter(part, n, shape=shape, size=size, mat=mat or ob.data.materials[0].name.replace("hm_", "", 1).split("~")[0],
                           align=k.get("align", align), embed=k.get("embed", embed), tilt=k.get("tilt", tilt),
                           where=where, name=k.get("name", shape))
    return f


def _coat(thick_frac, lump_mult=1.3, coverage=1.0):
    def f(ctx, part, **k):
        d = _d(part)
        th = k.pop("thickness", d * thick_frac)
        return ctx.coat(part, th, mat=k.pop("mat", "primary"), coverage=k.pop("coverage", coverage),
                        lump=k.pop("lump", th * lump_mult), **k)
    return f


def _glaze(thick, coverage, up=0.15):
    def f(ctx, part, **k):
        return ctx.glaze(part, mat=k.pop("mat", "primary"), thickness=k.pop("thickness", thick),
                         coverage=k.pop("coverage", coverage), up=k.pop("up", up), **k)
    return f


RECIPES = {
    # ---- coat / glaze: layers that follow another surface
    "tempura_coat":  {"ko": "튀김옷 입히기", "method": "coat (whole surface, craggy)",
                      "use": "batter on vegetables, fish, anything dipped and fried; pass mat=",
                      "apply": _coat(0.03, 1.5)},
    "breading":      {"ko": "빵가루 옷", "method": "coat (thin) + scatter flakes",
                      "use": "tonkatsu, croquettes; follow with breadcrumbs recipe", "apply": _coat(0.02, 1.0)},
    "chocolate_dip": {"ko": "초콜릿·코팅", "method": "coat (smooth, partial)",
                      "use": "dipped strawberries, coated biscuits, wax seals", "apply": _coat(0.02, 0.9, 0.85)},
    "moss_cover":    {"ko": "이끼 덮기", "method": "coat (patchy) on upward faces",
                      "use": "moss on rocks and roofs; pass where= for top faces", "apply": _coat(0.02, 1.6, 0.6)},
    "sauce_glaze":   {"ko": "소스·시럽 끼얹기", "method": "glaze (thin glossy layer on top faces, patchy)",
                      "use": "soy tare, teriyaki, syrup, honey, glaze on food; pass mat=",
                      "apply": _glaze(0.0005, 0.55)},
    "wet_film":      {"ko": "젖은 막·니스", "method": "glaze (very thin, wide)",
                      "use": "rain-wet tops, varnish runs, melted butter", "apply": _glaze(0.0002, 0.8, -0.2)},
    # ---- fuse: things that flowed, were dipped or piled
    "fried_batter":  {"ko": "튀김옷", "method": "fuse + displace + bump",
                      "use": "tempura, fried chicken, battered fish: core + lumps -> one craggy crust",
                      "apply": _fried_batter},
    "icing_cream":   {"ko": "크림·아이싱", "method": "fuse (strong smoothing)",
                      "use": "whipped cream swirls, icing, mayonnaise, toothpaste",
                      "apply": _fused_smooth(0.8, 8, name="cream")},
    "melted":        {"ko": "녹은 치즈·소스·왁스", "method": "fuse (smooth) + light noise",
                      "use": "melted cheese, drips, candle wax, lava",
                      "apply": _fused_smooth(0.7, 6, disp=0.004, disp_scale=0.08, name="melt")},
    "dough_lumpy":   {"ko": "반죽·고기·덩어리", "method": "fuse + noise displace",
                      "use": "dough, meat, mud, organic lumps, clay sculpts",
                      "apply": _fused_smooth(0.5, 4, disp=0.012, disp_scale=0.15, name="lump")},
    "snow_pile":     {"ko": "눈 더미", "method": "fuse + noise displace",
                      "use": "snow drifts and caps on objects",
                      "apply": _fused_smooth(0.6, 5, disp=0.01, disp_scale=0.12, name="snow")},
    # ---- displace: relief that shows in the silhouette
    "rock":          {"ko": "바위", "method": "displace ridged + voronoi + bump",
                      "use": "boulders, cliffs, rubble (start from tilted boxes or prisms)",
                      "apply": _displace("musgrave", 0.07, 0.35, detail=4, bump=("noise", 0.01, 0.4),
                                         second=("voronoi", 0.012, 0.08))},
    "cliff_strata":  {"ko": "지층 절벽", "method": "displace wave bands + noise",
                      "use": "layered sandstone, canyon walls, sedimentary rock",
                      "apply": _displace("wave", 0.03, 0.06, detail=2, bump=("noise", 0.008, 0.3))},
    "tree_bark":     {"ko": "나무껍질", "method": "displace voronoi plates + noise bump",
                      "use": "trunks, branches, logs",
                      "apply": _displace("voronoi", 0.05, 0.12, detail=2, bump=("noise", 0.01, 0.5))},
    "mushroom_cap":  {"ko": "버섯 갓", "method": "displace soft noise + fine bump",
                      "use": "mushroom caps, leathery fruit, soft organic shells",
                      "apply": _displace("noise", 0.025, 0.25, detail=3, bump=("noise", 0.02, 0.35))},
    "skin_wrinkle":  {"ko": "주름진 피부", "method": "displace noise + fine bump",
                      "use": "elephant/rhino skin, old skin, wrinkled fruit, eggplant calyx",
                      "apply": _displace("distorted", 0.01, 0.08, detail=3, bump=("noise", 0.008, 0.5))},
    "hammered_metal": {"ko": "망치 자국 금속", "method": "displace voronoi (edges kept)",
                       "use": "hand-hammered copper, beaten armour, old pans",
                       "apply": _displace("voronoi", 0.004, 0.05, keep_edges=True)},
    "water_ripple":  {"ko": "물결", "method": "displace wave bands (soft)",
                      "use": "puddles, ponds, liquid in a cup",
                      "apply": _displace("wave", 0.006, 0.05, detail=1)},
    "crumpled":      {"ko": "구겨진 천·종이", "method": "displace ridged noise",
                      "use": "cloth folds, crumpled paper, foil",
                      "apply": _displace("musgrave", 0.03, 0.2, detail=2)},
    # ---- bump: finer than geometry is worth
    "fruit_peel":    {"ko": "과일 껍질 모공", "method": "bump voronoi (fine)",
                      "use": "orange/lemon peel, strawberry seeds area, golf ball dimples",
                      "apply": _bump("voronoi", 0.012, 0.6)},
    "skin_pores":    {"ko": "피부 모공", "method": "bump noise (very fine)",
                      "use": "human and animal skin close-ups", "apply": _bump("noise", 0.004, 0.25)},
    "leather_grain": {"ko": "가죽 결", "method": "bump voronoi", "use": "leather, eggplant/aubergine skin, plastic grip texture",
                      "apply": _bump("voronoi", 0.01, 0.35)},
    "cast_metal":    {"ko": "주물 표면", "method": "bump noise", "use": "cast iron, sand-cast parts, engine blocks",
                      "apply": _bump("noise", 0.006, 0.4)},
    "brushed_metal": {"ko": "헤어라인 금속", "method": "bump wave (fine lines)", "use": "appliances, laptop lids, panels",
                      "apply": _bump("wave", 0.002, 0.15)},
    "rust_pitting":  {"ko": "녹 부식", "method": "bump noise + voronoi", "use": "rusted steel, corroded pipes",
                      "apply": _bump("voronoi", 0.008, 0.7)},
    "concrete":      {"ko": "콘크리트", "method": "bump noise", "use": "concrete, plaster, stucco walls",
                      "apply": _bump("noise", 0.004, 0.35)},
    "wood_grain":    {"ko": "나뭇결", "method": "bump wave (distorted)", "use": "planks, furniture, handles",
                      "apply": _bump("wave", 0.02, 0.2, distortion=6.0)},
    "fabric_weave":  {"ko": "직물 짜임", "method": "bump checker (fine)", "use": "canvas, denim, upholstery",
                      "apply": _bump("checker", 0.002, 0.25)},
    "knurling":      {"ko": "널링(미끄럼 방지 홈)", "method": "bump checker", "use": "tool grips, knobs, bolt heads",
                      "apply": _bump("checker", 0.0015, 0.8)},
    "carbon_weave":  {"ko": "카본 직조", "method": "bump checker", "use": "carbon-fibre panels",
                      "apply": _bump("checker", 0.004, 0.15)},
    # ---- scatter: separate countable things
    "rice_grains":   {"ko": "밥알", "method": "scatter grain (lying)", "use": "rice, grains on a mound",
                      "apply": _scatter("grain", 300000, None, "tangent", embed=0.45, tilt=0.35, size_abs=(0.0026, 0.0013))},
    "seeds":         {"ko": "깨·씨앗", "method": "scatter grain (small, lying)", "use": "sesame on buns, poppy seeds, strawberry seeds",
                      "apply": _scatter("grain", 120000, None, "tangent", embed=0.3, size_abs=(0.0016, 0.0007))},
    "sugar_crystals": {"ko": "설탕·소금 결정", "method": "scatter box (tiny, random)", "use": "sugar coating, salt crust, frost",
                       "apply": _scatter("box", 400000, None, "random", embed=0.2, size_abs=(0.0005, 0.0005))},
    "breadcrumbs":   {"ko": "빵가루(돈가스)", "method": "scatter flake (random)", "use": "panko crust, gravel crumbs",
                      "apply": _scatter("flake", 200000, None, "random", embed=0.3, size_abs=(0.002, 0.0015))},
    "fur":           {"ko": "털", "method": "scatter hair (standing, tilted)", "use": "animal fur, fuzz, peach skin",
                      "apply": _scatter("hair", 200000, (0.06, 0.004), "normal", embed=0.1, tilt=0.6)},
    "grass":         {"ko": "풀·이끼", "method": "scatter blade (standing)", "use": "lawns, moss, tufts on rocks",
                      "apply": _scatter("blade", 20000, (0.08, 0.008), "normal", embed=0.05, tilt=0.4, where_up=0.4)},
    "spines":        {"ko": "가시·털끝", "method": "scatter spike", "use": "cacti, urchins, chestnut burrs, spider legs",
                      "apply": _scatter("spike", 4000, (0.06, 0.006), "normal", embed=0.1, tilt=0.3)},
    "scales":        {"ko": "비늘·깃털", "method": "scatter scale (lying, overlapping)", "use": "fish, reptiles, dragons, feathers",
                      "apply": _scatter("scale", 60000, (0.03, 0.03), "tangent", embed=0.1, tilt=0.15)},
    "pebbles":       {"ko": "자갈", "method": "scatter sphere (random)", "use": "gravel paths, riverbeds, aggregate",
                      "apply": _scatter("sphere", 20000, (0.02, 0.012), "tangent", embed=0.4, tilt=0.5)},
}


def table():
    return [(k, r["ko"], r["method"], r["use"]) for k, r in RECIPES.items()]
