"""Style presets: 21 well-known 3D looks as data.

Pure Python (no bpy). Used by spec.load() (palette / bevel / shape / tiers), by the
runner (build report targets, preview look), by hm.py (`styles`, `viewer`) and by the
HTML viewer (live style preview).

Colours are written as sRGB hex for readability and converted to linear RGB (what
Blender and glTF store) by spec.py. Each preset has:

  name_en / name_ko    display names
  palette              role -> {"color": "#hex", "metal": 0-1, "rough": 0-1, "emit": strength}
                       (the 8 default roles, plus extra roles some styles need, e.g. "yellow")
  bevel, bevel_ratio,  auto-bevel: width cap in metres, cap as a fraction of the part's
  bevel_segments       thinnest side, and segments (1 = chamfer, 3+ = rounded)
  detail_density       cylinder resolution multiplier
  shape                {"flat": faceted shading, "max_verts": cap on round parts,
                        "voxel": grid as a fraction of model height (0 = off)}
  tiers                target % of parts that are large / medium / small: {"L": [lo, hi], ...}
  fastener_max_pct     warn when bolts+rivets exceed this share of the zone (None = no limit)
  bare_check           warn about bare large parts (off for styles built on calm surfaces)
  language             default style.language sentence (English; every builder reads it)
  render               Workbench preview look: world colour, light, outline, cavity, specular
  viewer               HTML viewer look: material mode, outline, background, lights, parts to hide
  ko                   short Korean card: summary, shape, colour, avoid (viewer + `hm.py styles`)

The full guide for each style is references/styles.md (section id = preset id).
"""

DEFAULT_TIERS = {"L": [3, 12], "M": [20, 40], "S": [50, 75]}

FASTENER_KINDS = ("bolt", "rivet")
GREEBLE_KINDS = ("greeble", "nurnie")


def _p(color, metal=0.0, rough=0.5, emit=None, **phys):
    """Palette entry. `phys` takes any materials.py field (material, coat, sss, transmission ...)."""
    d = {"color": color, "metal": metal, "rough": rough}
    if emit:
        d["emit"] = emit
    d.update(phys)
    return d


def _glass(tint, base="polycarbonate", dist=0.01, rough=None):
    """Transparent part whose colour comes from absorption inside it (physically, tinted glass).
    The style tint is lightened halfway to white so 1-3 cm lenses keep their hue instead of going black."""
    h = tint.lstrip("#")
    tint = "#" + "".join(f"{(int(h[i:i + 2], 16) + 255) // 2:02x}" for i in (0, 2, 4))
    d = {"material": base, "absorb": tint, "absorb_dist": dist}
    if rough is not None:
        d["rough"] = rough
    return d


def _lights(key="#ffffff", key_i=1.6, rim="#9fc0ff", rim_i=0.9, sky="#dfe8ff", ground="#2a2420", hemi_i=0.9):
    return {"key": key, "key_i": key_i, "rim": rim, "rim_i": rim_i, "sky": sky, "ground": ground, "hemi_i": hemi_i}


STYLES = {
    # ------------------------------------------------------------------ realistic / engineered
    "hard_surface_real": {
        "name_en": "Realistic hard-surface (film VFX)",
        "name_ko": "하드서피스 사실주의",
        "palette": {
            "primary": _p("#8a9099", 0.0, 0.45, coat=0.4), "secondary": _p("#c9c6bd", 0.1, 0.55),
            "dark": _p("#23262b", 0.0, 0.55, coat=0.4), "metal": _p("#a7abb2", 1.0, 0.3),
            "accent": _p("#d9822b", 0.0, 0.45, coat=0.4), "rubber": _p("#1c1c1c", 0.0, 0.9),
            "glass": _glass("#2a3a44"), "glow": _p("#ffb347", 0.0, 0.3, 3.0),
        },
        "bevel": 0.006, "bevel_ratio": 0.12, "bevel_segments": 2, "detail_density": 1.2,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [3, 12], "M": [20, 40], "S": [50, 75]}, "fastener_max_pct": None, "bare_check": True,
        "language": ("Believable engineered hardware: tight chamfers and small bevels, panels split along "
                     "manufacturing seams, frame under armour, every greeble reads as a component (vents near "
                     "heat, cables across joints, hatches where it is serviced); restrained grey and off-white "
                     "with one orange safety accent."),
        "render": {"world": "#4d525a", "light": "STUDIO", "outline": True, "cavity": True, "specular": True},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#16181c", "lights": _lights(), "hide": []},
        "ko": {"summary": "영화 VFX 메카처럼 실제로 제작·정비할 수 있어 보이는 기계",
               "shape": ["작은 베벨과 모따기, 제조 이음선을 따라 패널 분할", "내부 골격·프레임 위에 외피, 연결부에 기능 부품",
                         "디테일은 이유가 있게: 열원 옆 벤트, 정비할 자리에 해치"],
               "color": ["회색·오프화이트 위주에 주황 안전색 하나", "금속은 거칠기 0.3~0.5로 무광에 가깝게"],
               "avoid": ["무작위 그리블로 면 채우기", "고채도 원색 여러 개"]},
    },
    "real_robot": {
        "name_en": "Real-robot mecha (Gunpla-style)",
        "name_ko": "리얼 로봇 메카",
        "palette": {
            "primary": _p("#e8e8ea", 0.0, 0.45), "secondary": _p("#2b4c9b", 0.0, 0.45),
            "dark": _p("#4a4e57", 0.0, 0.55, coat=0.4), "metal": _p("#8d9199", 0.9, 0.35),
            "accent": _p("#d93b30", 0.0, 0.45), "rubber": _p("#202226", 0.0, 0.85),
            "glass": _glass("#3fe0c5"), "glow": _p("#40ffd0", 0.0, 0.3, 3.0),
            "yellow": _p("#f2c230", 0.0, 0.45),
        },
        "bevel": 0.003, "bevel_ratio": 0.08, "bevel_segments": 1, "detail_density": 1.0,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [3, 12], "M": [25, 45], "S": [45, 70]}, "fastener_max_pct": 15, "bare_check": True,
        "language": ("Real-robot mecha / model-kit look: angular faceted plates with chamfered corners over a grey "
                     "inner frame that shows at every articulation, panel lines splitting every large plate, "
                     "nozzles and vents as functional accents; white main surfaces with blue and red colour blocks "
                     "and small yellow details; few visible bolts, many panel seams."),
        "render": {"world": "#5a6170", "light": "STUDIO", "outline": True, "cavity": True, "specular": True},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#1b2230", "lights": _lights(), "hide": ["rivet"]},
        "ko": {"summary": "건프라처럼 모따기 장갑 + 패널라인 + 삼색 배색",
               "shape": ["회색 내부 프레임 위에 모서리를 깎은 각진 외판", "큰 판은 모두 패널라인으로 분할, 볼트는 거의 없음",
                         "추진기·노즐·벤트 같은 기능 포인트"],
               "color": ["흰색 주장갑 + 파랑·빨강 색 블록 + 작은 노랑 벤트", "프레임은 검정이 아닌 짙은 회색"],
               "avoid": ["볼트·리벳 범벅", "둥글고 부드러운 형태"]},
    },
    "super_robot": {
        "name_en": "Super robot (heroic 70s anime)",
        "name_ko": "슈퍼 로봇",
        "palette": {
            "primary": _p("#d22c2c", 0.0, 0.35, coat=1.0), "secondary": _p("#1f4fbf", 0.0, 0.35, coat=1.0),
            "dark": _p("#1b1d24", 0.0, 0.5, coat=0.4), "metal": _p("#c5c9d0", 1.0, 0.15),
            "accent": _p("#ffd21f", 0.0, 0.3, coat=1.0), "rubber": _p("#202020", 0.0, 0.8),
            "glass": _glass("#7fe3ff"), "glow": _p("#3fd6ff", 0.0, 0.3, 4.0),
        },
        "bevel": 0.01, "bevel_ratio": 0.15, "bevel_segments": 3, "detail_density": 1.0,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [8, 18], "M": [25, 45], "S": [35, 60]}, "fastener_max_pct": 8, "bare_check": False,
        "language": ("Super-robot heroics: chunky masses, a big emblem or V-crest on the main face, extremities "
                     "pushed 1.3-1.6x (hands, feet, wheels, cannons), broad tops on narrow supports, horns and "
                     "fins as graphic shapes; crisp primary colour blocks (red, blue, yellow) with chrome joints; "
                     "detail is bold and graphic, not fussy."),
        "render": {"world": "#3f4a66", "light": "FLAT", "outline": True, "cavity": False, "specular": True},
        "viewer": {"mode": "toon", "outline": 1.0, "bg": "#202a44",
                   "lights": _lights(key_i=1.9, rim="#ffffff", rim_i=0.6), "hide": ["rivet", "nurnie"]},
        "ko": {"summary": "70년대 히어로 애니풍: 굵은 덩어리와 원색 블록",
               "shape": ["정면에 큰 엠블럼·V자 크레스트, 끝부분(손·발·바퀴·포신) 1.3~1.6배 과장", "작은 디테일보다 굵고 그래픽한 형태",
                         "넓은 윗부분 + 좁은 받침, 뿔·핀 같은 그래픽 형태"],
               "color": ["빨강·파랑·노랑 원색 블록 + 크롬 관절", "광택 있는 도장(거칠기 0.3)"],
               "avoid": ["잔볼트·그리블", "칙칙한 군용색"]},
    },
    "used_future": {
        "name_en": "Used future / cassette futurism",
        "name_ko": "유즈드 퓨처 · 카세트 퓨처리즘",
        "palette": {
            "primary": _p("#b9ad94", 0.0, 0.7), "secondary": _p("#8b9086", 0.0, 0.7),
            "dark": _p("#2e2c29", 0.0, 0.7, coat=0.4), "metal": _p("#7d7b76", 0.0, 0.55, coat=0.4),
            "accent": _p("#d4642a", 0.0, 0.6), "rubber": _p("#1c1b19", 0.0, 0.9),
            "glass": _glass("#3a2a10"), "glow": _p("#ffb000", 0.0, 0.4, 2.5),
        },
        "bevel": 0.008, "bevel_ratio": 0.12, "bevel_segments": 2, "detail_density": 1.0,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [3, 12], "M": [20, 40], "S": [55, 80]}, "fastener_max_pct": None, "bare_check": True,
        "language": ("Used-future / cassette-futurism hardware: chunky boxy housings, rounded-rectangle CRT "
                     "screens with amber readouts, toggle switches, ribbed hoses, cable runs, warning labels; "
                     "worn beige and grey-green paint with orange accents; everything looks serviced, patched "
                     "and functional, nothing touch-screen."),
        "render": {"world": "#55524b", "light": "STUDIO", "outline": True, "cavity": True, "specular": False},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#1d1b18",
                   "lights": _lights(key="#fff1d6", rim="#c9d6c0", sky="#f2e6cc", ground="#2a241c"), "hide": []},
        "ko": {"summary": "70~80년대 SF 소품처럼 투박하고 많이 쓴 기계",
               "shape": ["두툼한 상자형 하우징, 둥근 모서리 CRT 화면", "토글 스위치·주름 호스·케이블·경고 라벨",
                         "키트배시 부품이 빽빽한 기능 덩어리"],
               "color": ["베이지·회녹색 도장 + 주황 포인트", "호박색(amber) 발광 표시"],
               "avoid": ["매끈한 터치스크린 미래", "깨끗한 고광택"]},
    },
    "military": {
        "name_en": "Military vehicle",
        "name_ko": "군용 장비",
        "palette": {
            "primary": _p("#4b5320", 0.0, 0.8), "secondary": _p("#8a7f5a", 0.0, 0.8),
            "dark": _p("#2b2a24", 0.0, 0.75, coat=0.4), "metal": _p("#5e5e58", 0.0, 0.6, coat=0.4),
            "accent": _p("#d8d2b8", 0.0, 0.7), "rubber": _p("#1a1a18", 0.0, 0.95),
            "glass": _glass("#2b3a2f"), "glow": _p("#ff4b2b", 0.0, 0.4, 1.5),
        },
        "bevel": 0.004, "bevel_ratio": 0.08, "bevel_segments": 1, "detail_density": 1.0,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [3, 12], "M": [20, 40], "S": [50, 75]}, "fastener_max_pct": None, "bare_check": True,
        "language": ("Military vehicle engineering: welded slab armour with weld seams, cast rounded masses, "
                     "tool racks, tie-down rings, track-like links, periscope blocks, jerry cans and stowage; "
                     "matte olive drab with lighter top surfaces and darker sides, off-white stencil numbers, "
                     "almost no glow."),
        "render": {"world": "#5b5d52", "light": "STUDIO", "outline": True, "cavity": True, "specular": False},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#1c1d18",
                   "lights": _lights(key="#f4f0e0", key_i=1.4, rim="#b8c4c8", sky="#e8ecef", ground="#2d2a20"),
                   "hide": []},
        "ko": {"summary": "군용 장비처럼 용접 판재와 무광 올리브",
               "shape": ["용접 이음선이 보이는 평판 장갑, 주조된 둥근 덩어리", "공구 거치대·견인 고리·잠망경·적재함",
                         "궤도 링크 같은 반복 부품"],
               "color": ["무광 올리브드랍: 윗면 밝게, 옆면 어둡게(컬러 모듈레이션)", "흰색 계열 스텐실 숫자, 발광 거의 없음"],
               "avoid": ["광택 도장", "네온 발광"]},
    },
    # ------------------------------------------------------------------ stylized / NPR
    "low_poly": {
        "name_en": "Low-poly (flat shaded)",
        "name_ko": "로우폴리",
        "palette": {
            "primary": _p("#e76f51", 0.0, 0.9), "secondary": _p("#f4e9d8", 0.0, 0.9),
            "dark": _p("#2a3d45", 0.0, 0.9), "metal": _p("#8fa3ad", 0.0, 0.9),
            "accent": _p("#f4a261", 0.0, 0.9), "rubber": _p("#264653", 0.0, 0.9),
            "glass": _glass("#9ad1d4"), "glow": _p("#ffd166", 0.0, 0.9, 1.0),
        },
        "bevel": 0.0, "bevel_ratio": 0.0, "bevel_segments": 1, "detail_density": 0.5,
        "shape": {"flat": True, "max_verts": 8, "voxel": 0},
        "tiers": {"L": [15, 35], "M": [35, 55], "S": [10, 40]}, "fastener_max_pct": 3, "bare_check": False,
        "language": ("Low-poly: faceted flat-shaded forms made of few, large, clearly readable polygons; "
                     "silhouettes built from wedges, prisms, tapered boxes and 6-8 sided cylinders; no bolts or "
                     "fine greebles; a strict palette of 5-7 flat colours, and the facets do the shading."),
        "render": {"world": "#9fb4bd", "light": "STUDIO", "outline": False, "cavity": False, "specular": False},
        "viewer": {"mode": "flat", "outline": 0, "bg": "#cfe0e3",
                   "lights": _lights(key="#fff4e0", key_i=1.8, rim="#c9e4ff", rim_i=0.5, sky="#ffffff",
                                     ground="#556b73", hemi_i=0.8),
                   "hide": ["bolt", "rivet", "nurnie", "greeble"]},
        "ko": {"summary": "면이 그대로 보이는 각진 다각형과 단색 팔레트",
               "shape": ["쐐기·프리즘·테이퍼 상자·6~8각 원기둥으로 실루엣", "면 수는 적게, 면 하나하나가 읽히게",
                         "볼트·잔그리블 없음 (파츠 수보다 실루엣)"],
               "color": ["5~7색 고정 팔레트, 그라데이션 없음", "명암은 면 방향이 만든다"],
               "avoid": ["매끈한 스무스 셰이딩", "작은 파츠 남발"]},
    },
    "cel_anime": {
        "name_en": "Anime cel-shaded",
        "name_ko": "셀 셰이딩 애니메",
        "palette": {
            "primary": _p("#f2f2f0", 0.0, 0.6), "secondary": _p("#3d6fd6", 0.0, 0.6),
            "dark": _p("#3a3d4a", 0.0, 0.6), "metal": _p("#b8bfcc", 0.0, 0.6),
            "accent": _p("#ff5a3c", 0.0, 0.6), "rubber": _p("#2a2a33", 0.0, 0.8),
            "glass": _glass("#8fe8ff"), "glow": _p("#6ff0ff", 0.0, 0.3, 2.0),
        },
        "bevel": 0.003, "bevel_ratio": 0.08, "bevel_segments": 1, "detail_density": 1.0,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [6, 15], "M": [30, 50], "S": [35, 60]}, "fastener_max_pct": 8, "bare_check": True,
        "language": ("Anime cel look: clean simplified forms with crisp edges and big readable shapes; 2-3 tone "
                     "shading with dark outlines, flat saturated colours, shadows tinted blue rather than black; "
                     "panel lines and a few strong details instead of dense greebles."),
        "render": {"world": "#d9dde6", "light": "FLAT", "outline": True, "cavity": False, "specular": False},
        "viewer": {"mode": "toon", "outline": 1.0, "bg": "#dfe6f2",
                   "lights": _lights(key_i=2.0, rim="#ffffff", rim_i=0.3, sky="#ffffff", ground="#7a86a8",
                                     hemi_i=0.7),
                   "hide": ["rivet", "nurnie"]},
        "ko": {"summary": "애니메이션 셀처럼 2~3단 명암 + 검은 외곽선",
               "shape": ["단순화한 큰 형태, 모서리는 날카롭게", "잔디테일 대신 패널라인과 몇 개의 강한 디테일",
                         "외곽선이 형태를 설명하도록 파츠를 분명히 분리"],
               "color": ["평평한 고채도 색, 그림자는 검정 대신 푸른 톤", "흰색 주색 + 파랑·빨강 포인트"],
               "avoid": ["그리블 밀도", "사실적 금속 반사"]},
    },
    "ligne_claire": {
        "name_en": "Ligne claire / Moebius comic",
        "name_ko": "리뉴 클레르 (뫼비우스 코믹)",
        "palette": {
            "primary": _p("#e9d9b5", 0.0, 0.8), "secondary": _p("#7fc8c2", 0.0, 0.8),
            "dark": _p("#34405a", 0.0, 0.8), "metal": _p("#c7b28a", 0.0, 0.8),
            "accent": _p("#e8735a", 0.0, 0.8), "rubber": _p("#2c2c34", 0.0, 0.9),
            "glass": _glass("#9cd3e0"), "glow": _p("#fff1a8", 0.0, 0.5, 1.5),
        },
        "bevel": 0.002, "bevel_ratio": 0.05, "bevel_segments": 1, "detail_density": 1.0,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [5, 15], "M": [30, 50], "S": [35, 60]}, "fastener_max_pct": 10, "bare_check": True,
        "language": ("Ligne-claire / Moebius comic: uniform black outlines on every part, flat colours without "
                     "gradients in a surreal pastel palette (cream, mint, coral, ochre, deep blue), elegant "
                     "elongated organic-mechanical shapes; detail is drawn by line, so separate parts clearly."),
        "render": {"world": "#efe6d2", "light": "FLAT", "outline": True, "cavity": False, "specular": False},
        "viewer": {"mode": "flatink", "outline": 1.4, "bg": "#f3ead6",
                   "lights": _lights(key_i=1.4, rim="#ffffff", rim_i=0.2, sky="#ffffff", ground="#b9a88a",
                                     hemi_i=1.0),
                   "hide": ["nurnie"]},
        "ko": {"summary": "균일한 검은 선 + 그라데이션 없는 파스텔 단색",
               "shape": ["모든 파츠에 같은 굵기의 외곽선", "길쭉하고 우아한 유기적·기계 형태",
                         "디테일은 선으로 그려지니 파츠를 또렷하게 분리"],
               "color": ["크림·민트·코랄·황토·짙은 파랑", "단색 면, 명암 거의 없음"],
               "avoid": ["그라데이션·광택", "작은 파츠 덩어리(선이 뭉침)"]},
    },
    "hand_painted": {
        "name_en": "Stylized hand-painted",
        "name_ko": "핸드페인티드 스타일라이즈드",
        "palette": {
            "primary": _p("#c4473a", 0.0, 0.7), "secondary": _p("#e8d6a8", 0.0, 0.7),
            "dark": _p("#3b2f2a", 0.0, 0.8), "metal": _p("#c9a45c", 0.0, 0.6, coat=0.4),
            "accent": _p("#5aa0c8", 0.0, 0.7), "rubber": _p("#2d2620", 0.0, 0.9),
            "glass": _glass("#7fe0ff"), "glow": _p("#ffd36b", 0.0, 0.4, 2.0),
        },
        "bevel": 0.02, "bevel_ratio": 0.25, "bevel_segments": 3, "detail_density": 0.8,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [8, 20], "M": [30, 50], "S": [30, 55]}, "fastener_max_pct": 12, "bare_check": True,
        "language": ("Stylized hand-painted (MMO/MOBA look): chunky exaggerated proportions, thick bevelled edges "
                     "that catch a painted highlight, oversized rivets, straps and trims instead of many tiny "
                     "bolts; warm saturated colours with a top-down light-to-dark gradient, no pure black."),
        "render": {"world": "#6e6052", "light": "STUDIO", "outline": True, "cavity": True, "specular": False},
        "viewer": {"mode": "painted", "outline": 0, "bg": "#2a2420",
                   "lights": _lights(key="#fff0d8", key_i=1.5, rim="#ffd9a0", rim_i=0.5, sky="#fff4dc",
                                     ground="#3a2c26", hemi_i=1.2),
                   "hide": ["nurnie"]},
        "ko": {"summary": "WoW·MOBA풍: 두툼한 베벨에 손으로 칠한 하이라이트",
               "shape": ["과장된 비율, 두꺼운 베벨로 모서리 하이라이트", "작은 볼트 여러 개 대신 큰 리벳·스트랩·테두리",
                         "판은 두껍고 덩어리감 있게"],
               "color": ["따뜻한 고채도, 위는 밝고 아래로 어두워지는 그라데이션", "순수 검정 금지(짙은 갈색)"],
               "avoid": ["얇고 날카로운 판", "사실적 반사·노이즈"]},
    },
    "dark_fantasy": {
        "name_en": "Dark fantasy (realistic, grim)",
        "name_ko": "다크 판타지 (어두운 사실풍)",
        "palette": {
            "primary": _p("#4a4844", 0.0, 0.85, bump={"kind": "voronoi", "scale": 0.06, "strength": 0.35}),
            "secondary": _p("#6b5d4b", 0.0, 0.8, bump={"kind": "noise", "scale": 0.03, "strength": 0.3}),
            "dark": _p("#1c1a18", 0.0, 0.85), "metal": _p("#55565a", 1.0, 0.45, material="gunmetal",
                                                           bump={"kind": "noise", "scale": 0.01, "strength": 0.25}),
            "accent": _p("#7a1f1a", 0.0, 0.6), "rubber": _p("#2a2320", 0.0, 0.9),
            "glass": _glass("#3a2a18"), "glow": _p("#ff9a3c", 0.0, 0.4, 12.0),
            "bone": _p("#b9ab8e", 0.0, 0.7), "gold": _p("#8a6d36", 1.0, 0.4),
        },
        "bevel": 0.005, "bevel_ratio": 0.08, "bevel_segments": 2, "detail_density": 1.2,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [4, 14], "M": [25, 45], "S": [45, 70]}, "fastener_max_pct": 10, "bare_check": True,
        "language": ("Grim realistic dark fantasy (soulslike): weathered stone and blackened iron at real-world "
                     "scale, Gothic vocabulary (pointed arches, ribbed vaults, buttresses, tracery, pinnacles, "
                     "statues), layered plate armour with articulated lames, fluting and rivets, cloth and chains "
                     "hanging under gravity; everything worn, chipped, broken and repaired; desaturated stone, "
                     "rust and bone with one warm light source (candles, embers) and a little deep red; tall "
                     "vertical silhouettes, no cute proportions."),
        "render": {"world": "#5c5954", "light": "STUDIO", "outline": False, "cavity": True, "specular": True,
                   "cycles": {"world": "#262a36", "strength": 0.2, "light_scale": 0.55, "key": "#b4c2de"}},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#121110",
                   "lights": _lights(key="#ffd6a8", key_i=1.3, rim="#8fa3c0", rim_i=0.7, sky="#8a8f99",
                                     ground="#141210", hemi_i=0.55),
                   "hide": ["nurnie"]},
        "ko": {"summary": "소울라이크·디아블로풍: 풍화된 돌과 검게 그을린 쇠, 고딕 건축",
               "shape": ["실제 크기 비율, 높고 수직적인 실루엣(뾰족 아치·버트레스·첨탑)",
                         "판금 갑옷은 겹친 판(lame)·홈(fluting)·리벳, 천과 사슬은 중력대로 늘어짐",
                         "모든 것이 닳고 깨지고 덧댄 흔적"],
               "color": ["채도 낮은 돌·녹·뼈색 + 짙은 핏빛 포인트", "광원은 촛불·불씨 같은 따뜻한 빛 하나"],
               "avoid": ["귀여운 비율·두꺼운 베벨", "깨끗하고 새것 같은 표면", "밝은 원색"]},
    },
    "animated_film": {
        "name_en": "Animated feature film",
        "name_ko": "애니메이션 영화풍",
        "palette": {
            "primary": _p("#ff7a59", 0.0, 0.45), "secondary": _p("#f6efe6", 0.0, 0.5),
            "dark": _p("#3c4250", 0.0, 0.55, coat=0.4), "metal": _p("#b9c2cc", 0.0, 0.35, coat=1.0),
            "accent": _p("#46b3e6", 0.0, 0.45), "rubber": _p("#2b2b2b", 0.0, 0.8),
            "glass": _glass("#a8e1ff"), "glow": _p("#ffe08a", 0.0, 0.3, 2.5),
        },
        "bevel": 0.025, "bevel_ratio": 0.3, "bevel_segments": 4, "detail_density": 1.3,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [10, 25], "M": [30, 50], "S": [25, 50]}, "fastener_max_pct": 8, "bare_check": False,
        "language": ("Animated-feature stylization: appealing simplified shapes with push-and-pull proportions "
                     "(big head and hands, slim joints), soft generous bevels, round shapes for friendly parts and "
                     "square for sturdy ones; sparse purposeful detail, believable but simplified materials."),
        "render": {"world": "#8a94a6", "light": "STUDIO", "outline": False, "cavity": True, "specular": True},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#2a3140",
                   "lights": _lights(key="#fff3e6", key_i=1.5, rim="#a9d6ff", rim_i=1.0, sky="#e8f0ff",
                                     ground="#4a3c34", hemi_i=1.1),
                   "hide": ["rivet", "nurnie", "greeble"]},
        "ko": {"summary": "픽사·드림웍스풍: 매력적인 단순 형태와 부드러운 베벨",
               "shape": ["과장된 비율(캐릭터는 큰 머리·손, 사물은 큰 손잡이·바퀴, 가는 연결부)", "넉넉한 둥근 베벨, 친근=둥근 형태 / 튼튼=사각 형태",
                         "디테일은 적고 의도적으로"],
               "color": ["따뜻한 주색 + 보색 포인트", "재질은 믿을 만하지만 단순하게"],
               "avoid": ["날카로운 모서리", "빽빽한 하드서피스 디테일"]},
    },
    # ------------------------------------------------------------------ toys / materials
    "vinyl_toy": {
        "name_en": "Designer vinyl toy",
        "name_ko": "디자이너 비닐 토이",
        "palette": {
            "primary": _p("#7ec8e3", 0.0, 0.5), "secondary": _p("#f1e6d6", 0.0, 0.5),
            "dark": _p("#4a4e69", 0.0, 0.5), "metal": _p("#d8d8e0", 0.0, 0.4, coat=0.4),
            "accent": _p("#ff7aa2", 0.0, 0.5), "rubber": _p("#3a3a4a", 0.0, 0.7),
            "glass": _glass("#c7f0ff"), "glow": _p("#fff07a", 0.0, 0.4, 0.8),
        },
        "bevel": 0.04, "bevel_ratio": 0.35, "bevel_segments": 5, "detail_density": 1.4,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [20, 45], "M": [30, 55], "S": [5, 30]}, "fastener_max_pct": 2, "bare_check": False,
        "language": ("Designer vinyl toy: chunky compact proportions, few large rounded masses with generous "
                     "fillets, minimal seams placed where the toy would split, simple graphic eyes or visor; "
                     "smooth matte-to-satin plastic in blocked pastel or pop colours; no bolts or greebles."),
        "render": {"world": "#e9dfe6", "light": "STUDIO", "outline": False, "cavity": False, "specular": True},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#f1e7ee",
                   "lights": _lights(key="#ffffff", key_i=1.3, rim="#ffe0ef", rim_i=0.7, sky="#ffffff",
                                     ground="#c9b8c4", hemi_i=1.4),
                   "hide": ["bolt", "rivet", "nurnie", "greeble"]},
        "ko": {"summary": "아트토이: 큰 둥근 덩어리와 파스텔 무광 플라스틱",
               "shape": ["작고 통통한 비율, 큰 덩어리 몇 개 (생물·탈것·건물 모두)", "아주 넉넉한 라운드, 이음선은 장난감이 분리될 자리만",
                         "단순한 그래픽 눈/바이저"],
               "color": ["파스텔·팝 컬러 블록, 무광~반광", "색 3~4개로 끝"],
               "avoid": ["볼트·그리블 일체", "날카로운 모서리"]},
    },
    "clay": {
        "name_en": "Claymation / plasticine",
        "name_ko": "클레이 · 스톱모션",
        "palette": {
            "primary": _p("#e0794f", 0.0, 0.85), "secondary": _p("#f0e0c0", 0.0, 0.85),
            "dark": _p("#5a4636", 0.0, 0.9), "metal": _p("#9aa0a6", 0.0, 0.85),
            "accent": _p("#6bb36b", 0.0, 0.85), "rubber": _p("#3b3030", 0.0, 0.9),
            "glass": _glass("#8fd0e8"), "glow": _p("#ffd27a", 0.0, 0.6, 0.6),
        },
        "bevel": 0.03, "bevel_ratio": 0.35, "bevel_segments": 4, "detail_density": 0.9,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [15, 35], "M": [35, 55], "S": [10, 35]}, "fastener_max_pct": 5, "bare_check": False,
        "language": ("Claymation: soft hand-made forms, everything rounded and slightly uneven, mechanics "
                     "simplified (a bolt is a fat dot, a pipe is a rolled snake), matte waxy surfaces, warm "
                     "saturated plasticine colours, no metal shine."),
        "render": {"world": "#c9b8a0", "light": "STUDIO", "outline": False, "cavity": True, "specular": False},
        "viewer": {"mode": "clay", "outline": 0, "bg": "#d8c9b2",
                   "lights": _lights(key="#ffe9cf", key_i=1.6, rim="#ffd1a8", rim_i=0.4, sky="#fff6e6",
                                     ground="#6b5440", hemi_i=1.0),
                   "hide": ["rivet", "nurnie", "greeble"]},
        "ko": {"summary": "찰흙 인형: 둥글고 살짝 울퉁불퉁한 무광",
               "shape": ["모든 형태를 둥글게, 약간 비대칭이어도 좋음", "기계 디테일은 단순화(볼트=굵은 점, 파이프=말아 놓은 줄)",
                         "파츠 수 적게, 덩어리 크게"],
               "color": ["따뜻한 고채도 찰흙색", "완전 무광, 금속 반사 없음"],
               "avoid": ["얇은 판·날카로운 모서리", "금속 광택"]},
    },
    "voxel": {
        "name_en": "Voxel",
        "name_ko": "복셀",
        "palette": {
            "primary": _p("#d9534f", 0.0, 0.9), "secondary": _p("#f0f0f0", 0.0, 0.9),
            "dark": _p("#3b3b4f", 0.0, 0.9), "metal": _p("#9aa5b1", 0.0, 0.9),
            "accent": _p("#f0ad4e", 0.0, 0.9), "rubber": _p("#2b2b2b", 0.0, 0.9),
            "glass": _glass("#5bc0de"), "glow": _p("#66e0ff", 0.0, 0.5, 2.0),
        },
        "bevel": 0.0, "bevel_ratio": 0.0, "bevel_segments": 1, "detail_density": 0.5,
        "shape": {"flat": True, "max_verts": 0, "voxel": 1 / 80},
        "tiers": {"L": [10, 30], "M": [30, 50], "S": [20, 50]}, "fastener_max_pct": 5, "bare_check": False,
        "language": ("Voxel: everything is axis-aligned cubes on one grid (the build snaps parts to it); curves "
                     "become stair-steps; detail is a one-voxel inset, step or colour change, not a new shape; "
                     "limited palette of flat colours."),
        "render": {"world": "#7f8fa6", "light": "STUDIO", "outline": False, "cavity": True, "specular": False},
        "viewer": {"mode": "flat", "outline": 0, "bg": "#202838",
                   "lights": _lights(key_i=1.7, rim_i=0.6, sky="#ffffff", ground="#3a3f55", hemi_i=0.9),
                   "hide": []},
        "ko": {"summary": "모든 것을 같은 격자의 정육면체로 (빌드 시 자동 스냅)",
               "shape": ["축에 정렬된 상자만, 회전은 90° 단위", "곡면은 계단, 디테일은 1칸 들어가기/튀어나오기",
                         "격자 = 모델 높이의 1/80"],
               "color": ["제한된 단색 팔레트(MagicaVoxel처럼)", "명암 대신 색 칸 바꾸기"],
               "avoid": ["비스듬한 판·원형 부품에 기대기", "1칸보다 작은 디테일"]},
    },
    "ps1": {
        "name_en": "PS1 retro (late-90s console)",
        "name_ko": "PS1 레트로",
        "palette": {
            "primary": _p("#8c3a3a", 0.1, 0.6), "secondary": _p("#b8b2a0", 0.0, 0.7),
            "dark": _p("#2a2a30", 0.1, 0.7), "metal": _p("#8a8f99", 0.9, 0.3),
            "accent": _p("#c9a227", 0.0, 0.5, coat=0.4), "rubber": _p("#1d1d1d", 0.0, 0.9),
            "glass": _glass("#3d6f8f"), "glow": _p("#ff4040", 0.0, 0.4, 2.0),
        },
        "bevel": 0.0, "bevel_ratio": 0.0, "bevel_segments": 1, "detail_density": 0.4,
        "shape": {"flat": False, "max_verts": 8, "voxel": 0},
        "tiers": {"L": [15, 35], "M": [35, 55], "S": [10, 35]}, "fastener_max_pct": 5, "bare_check": False,
        "language": ("PS1 era: very low polycount (6-8 sided cylinders, boxes), chunky simple blocks with detail "
                     "suggested by colour bands rather than modelled, smooth Gouraud shading, slightly muddy "
                     "desaturated colours, shiny chrome metal; it is shown low-res, wobbly and fogged."),
        "render": {"world": "#2b2d33", "light": "STUDIO", "outline": False, "cavity": False, "specular": True},
        "viewer": {"mode": "ps1", "outline": 0, "bg": "#101014",
                   "lights": _lights(key="#fff4e0", key_i=1.6, rim="#8fa0ff", rim_i=0.6, sky="#c8c8d8",
                                     ground="#202024", hemi_i=0.8),
                   "hide": ["bolt", "rivet", "nurnie"]},
        "ko": {"summary": "90년대 후반 콘솔: 저폴리 + 저해상도 + 흔들리는 정점",
               "shape": ["6~8각 원기둥과 상자 위주, 폴리곤 적게", "디테일은 모델링보다 색 띠로 암시",
                         "덩어리 단순, 실루엣 우선"],
               "color": ["약간 탁하고 채도 낮은 색", "금속은 번쩍이는 크롬"],
               "avoid": ["고해상도 베벨·작은 파츠", "세련된 PBR"]},
    },
    "tin_toy": {
        "name_en": "1950s tin toy",
        "name_ko": "1950년대 양철 장난감",
        "palette": {
            "primary": _p("#c8322b", 0.0, 0.3, coat=1.0), "secondary": _p("#e8d8a8", 0.0, 0.35, coat=1.0),
            "dark": _p("#2a2a2a", 0.0, 0.45, coat=0.4), "metal": _p("#c0c4c8", 1.0, 0.25),
            "accent": _p("#2f6db5", 0.0, 0.3, coat=1.0), "rubber": _p("#1e1e1e", 0.0, 0.8),
            "glass": _glass("#9fd8ff"), "glow": _p("#ffb12a", 0.0, 0.3, 2.0),
            "yellow": _p("#f2c02b", 0.0, 0.3, coat=1.0),
        },
        "bevel": 0.012, "bevel_ratio": 0.2, "bevel_segments": 3, "detail_density": 1.0,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [10, 25], "M": [30, 50], "S": [25, 50]}, "fastener_max_pct": 12, "bare_check": False,
        "language": ("1950s tin toy: boxy pressed-tin bodies with rolled rounded edges, domes, porthole windows, "
                     "dials and controls suggested by printed colour bands and indicator rows, visible tab "
                     "joints and a few rivets, a wind-up key; glossy lithograph red and blue with cream and "
                     "silver tin."),
        "render": {"world": "#5d4a3c", "light": "STUDIO", "outline": True, "cavity": True, "specular": True},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#2b211b",
                   "lights": _lights(key="#fff0d6", key_i=1.7, rim="#ffd7a8", rim_i=0.8, sky="#fff6e8",
                                     ground="#3a2a20", hemi_i=1.0),
                   "hide": ["greeble", "nurnie"]},
        "ko": {"summary": "레트로 양철 장난감: 둥글린 판금 상자와 석판 인쇄 무늬",
               "shape": ["모서리를 말아 둥글린 판금 상자 몸체, 돔 형태", "현창(둥근 창)·안테나·태엽 키",
                         "계기판은 형태보다 색 띠·표시등 줄로"],
               "color": ["광택 빨강·파랑 + 크림 + 은색 양철", "노랑 포인트"],
               "avoid": ["그리블·무광 군용 느낌", "복잡한 기계 노출"]},
    },
    "steampunk": {
        "name_en": "Steampunk",
        "name_ko": "스팀펑크",
        "palette": {
            "primary": _p("#b08d57", 1.0, 0.35), "secondary": _p("#b87333", 1.0, 0.4),
            "dark": _p("#3a2f28", 0.0, 0.7), "metal": _p([0.560, 0.570, 0.580], 1.0, 0.55, material="iron"),
            "accent": _p("#5e8c7a", 0.0, 0.6, coat=0.4), "rubber": _p("#3d2b1f", 0.0, 0.75),
            "glass": _glass("#d7c3a1"), "glow": _p("#ffb347", 0.0, 0.3, 3.0),
        },
        "bevel": 0.006, "bevel_ratio": 0.12, "bevel_segments": 2, "detail_density": 1.4,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [3, 12], "M": [20, 40], "S": [55, 80]}, "fastener_max_pct": None, "bare_check": True,
        "language": ("Steampunk: Victorian engineering - riveted boiler plate, brass and copper pipes with flanges, "
                     "pressure gauges with glass faces, gears and flywheels, leather straps, dark wood panels; "
                     "ornament that still has a function; warm brass/copper/brown palette with verdigris, no "
                     "saturated colours."),
        "render": {"world": "#4a3d33", "light": "STUDIO", "outline": True, "cavity": True, "specular": True},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#1f1813",
                   "lights": _lights(key="#ffe6c4", key_i=1.6, rim="#ffc58a", rim_i=0.9, sky="#fff0dc",
                                     ground="#2a1e16", hemi_i=0.9),
                   "hide": []},
        "ko": {"summary": "빅토리아 시대 기계: 황동·구리 배관과 리벳 보일러판",
               "shape": ["리벳 줄 보일러판, 플랜지 달린 배관", "유리 덮인 압력계·기어·플라이휠·가죽 스트랩",
                         "장식도 기능처럼 보이게"],
               "color": ["황동·구리·짙은 나무색 + 녹청(verdigris)", "고채도 색 금지"],
               "avoid": ["매끈한 미래형 판", "원색"]},
    },
    "cyberpunk": {
        "name_en": "Cyberpunk neon",
        "name_ko": "사이버펑크 네온",
        "palette": {
            "primary": _p("#1d1f2b", 0.0, 0.35, coat=1.0), "secondary": _p("#3a3f55", 0.0, 0.4, coat=0.4),
            "dark": _p("#1c1d25", 0.0, 0.5, coat=0.4), "metal": _p("#7b8496", 1.0, 0.25),
            "accent": _p("#ff2bd6", 0.0, 0.35), "rubber": _p("#1a1a1f", 0.0, 0.8),
            "glass": _glass("#00e5ff"), "glow": _p("#00f0ff", 0.0, 0.3, 6.0),
            "glow2": _p("#ff2bd6", 0.0, 0.3, 6.0),
        },
        "bevel": 0.004, "bevel_ratio": 0.08, "bevel_segments": 1, "detail_density": 1.0,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [3, 12], "M": [20, 40], "S": [50, 75]}, "fastener_max_pct": None, "bare_check": True,
        "language": ("Cyberpunk: sleek near-black shells over exposed cybernetic frame, sharp angular plates, "
                     "cable bundles, LED strips and light lines tracing edges and seams; dark base with neon cyan "
                     "(glow) and magenta (glow2/accent) as the only colour, wet glossy highlights."),
        "render": {"world": "#14121f", "light": "STUDIO", "outline": True, "cavity": True, "specular": True},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#07060d",
                   "lights": _lights(key="#ff4fd8", key_i=1.4, rim="#00e5ff", rim_i=1.8, sky="#2a3a66",
                                     ground="#120818", hemi_i=0.6),
                   "hide": []},
        "ko": {"summary": "검은 셸 + 시안·마젠타 네온 라인",
               "shape": ["매끈하고 날카로운 검은 외피 아래 드러난 기계 구조", "케이블 다발, 모서리·이음선을 따라가는 LED 라인",
                         "발광 파츠는 얇은 띠로"],
               "color": ["거의 검정 바탕 + 시안(glow)·마젠타(glow2) 두 색만", "젖은 듯한 광택"],
               "avoid": ["따뜻한 색", "발광을 넓은 면에"]},
    },
    "product_minimal": {
        "name_en": "Minimal industrial product",
        "name_ko": "미니멀 제품 디자인",
        "palette": {
            "primary": _p("#f2f2f0", 0.0, 0.35), "secondary": _p("#c9cbcf", 0.0, 0.4),
            "dark": _p("#2b2b2d", 0.0, 0.4), "metal": _p("#b5b7ba", 1.0, 0.35),
            "accent": _p("#e8642c", 0.0, 0.35), "rubber": _p("#1a1a1a", 0.0, 0.8),
            "glass": _glass("#1c1c1e"), "glow": _p("#56d364", 0.0, 0.3, 1.5),
        },
        "bevel": 0.01, "bevel_ratio": 0.25, "bevel_segments": 4, "detail_density": 1.5,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [15, 40], "M": [30, 55], "S": [10, 35]}, "fastener_max_pct": 1, "bare_check": False,
        "language": ("Minimal industrial product (Braun / Dieter Rams lineage): as little design as possible - few "
                     "precise volumes with one consistent corner radius, flush split lines, hidden fasteners, "
                     "grids of holes or vent slots as the only texture; white, light grey, black and aluminium "
                     "with a single small accent colour on the key control."),
        "render": {"world": "#e6e6e3", "light": "STUDIO", "outline": False, "cavity": False, "specular": True},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#ecebe7",
                   "lights": _lights(key_i=1.4, rim="#ffffff", rim_i=0.8, sky="#ffffff", ground="#b8b6b0",
                                     hemi_i=1.4),
                   "hide": ["bolt", "rivet", "nurnie", "greeble"]},
        "ko": {"summary": "브라운·디터 람스 계열: 최소한의 정확한 덩어리",
               "shape": ["몇 개의 정확한 덩어리, 모서리 반경은 하나로 통일", "이음선은 면과 같은 높이, 체결부는 숨김",
                         "유일한 질감은 구멍 격자·슬롯 벤트"],
               "color": ["흰색·밝은 회색·검정·알루미늄", "핵심 조작부에만 작은 포인트 색 하나"],
               "avoid": ["볼트·그리블·장식", "여러 포인트 색"]},
    },
    "art_deco": {
        "name_en": "Art Deco / Streamline Moderne",
        "name_ko": "아르데코 · 스트림라인",
        "palette": {
            "primary": _p("#1f3b4d", 0.0, 0.3, coat=1.0), "secondary": _p("#e8dcc0", 0.1, 0.35),
            "dark": _p("#1a1a1a", 0.0, 0.4, coat=0.4), "metal": _p("#c9a54a", 1.0, 0.25),
            "accent": _p("#b23a2e", 0.0, 0.3, coat=1.0), "rubber": _p("#222222", 0.0, 0.8),
            "glass": _glass("#9fd3c7"), "glow": _p("#ffe2a0", 0.0, 0.3, 3.0),
            "chrome": _p("#dfe3e8", 1.0, 0.08),
        },
        "bevel": 0.005, "bevel_ratio": 0.12, "bevel_segments": 2, "detail_density": 1.3,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [6, 15], "M": [30, 50], "S": [35, 60]}, "fastener_max_pct": 6, "bare_check": True,
        "language": ("Art Deco / Streamline Moderne: stepped ziggurat masses, vertical fins and sunburst fans, "
                     "strict symmetry, rounded teardrop forms with horizontal speed lines, porthole lights; "
                     "polished gold and chrome trim bands on deep navy/teal and ivory."),
        "render": {"world": "#2c3440", "light": "STUDIO", "outline": True, "cavity": True, "specular": True},
        "viewer": {"mode": "standard", "outline": 0, "bg": "#12161c",
                   "lights": _lights(key="#fff2d8", key_i=1.6, rim="#cfe6ff", rim_i=1.0), "hide": ["nurnie", "greeble"]},
        "ko": {"summary": "1930년대: 계단식 덩어리·햇살 부채·속도선",
               "shape": ["지구라트처럼 층진 덩어리, 세로 핀, 햇살 부채", "엄격한 좌우 대칭, 물방울형 곡면에 가로 속도선",
                         "현창 조명"],
               "color": ["짙은 남색/청록 + 아이보리 + 금·크롬 띠", "포인트는 진한 빨강"],
               "avoid": ["무작위 그리블", "비대칭"]},
    },
    "hologram": {
        "name_en": "Hologram / blueprint display",
        "name_ko": "홀로그램 · 블루프린트",
        "palette": {
            "primary": _p("#1fb8ff", 0.0, 0.5, 0.6), "secondary": _p("#7fe8ff", 0.0, 0.5, 0.5),
            "dark": _p("#0a3a5a", 0.0, 0.5, 0.2), "metal": _p("#5ad0ff", 0.0, 0.5, 0.4),
            "accent": _p("#ffffff", 0.0, 0.5, 1.0), "rubber": _p("#08304a", 0.0, 0.5, 0.1),
            "glass": _p("#a0f0ff", 0.0, 0.2, 0.6), "glow": _p("#ffffff", 0.0, 0.3, 3.0),
        },
        "bevel": 0.0, "bevel_ratio": 0.0, "bevel_segments": 1, "detail_density": 0.8,
        "shape": {"flat": False, "max_verts": 0, "voxel": 0},
        "tiers": {"L": [3, 12], "M": [20, 40], "S": [50, 75]}, "fastener_max_pct": None, "bare_check": True,
        "language": ("Hologram / blueprint display: the hard-surface model shown as glowing cyan light - edges and "
                     "silhouettes carry everything, so keep clear panel splits, gaps between parts and strong "
                     "outlines; tints of one hue only, brighter for focal parts."),
        "render": {"world": "#06131c", "light": "FLAT", "outline": True, "cavity": False, "specular": False},
        "viewer": {"mode": "hologram", "outline": 0, "bg": "#02090f",
                   "lights": _lights(), "hide": []},
        "ko": {"summary": "푸른 빛으로 된 설계 표시: 외곽선과 가장자리가 전부",
               "shape": ["패널 분할과 파츠 사이 틈을 분명히(빛 테두리가 형태를 그림)", "실루엣이 읽히는 큰 구성",
                         "초점 파츠만 더 밝게"],
               "color": ["한 색상(시안)의 밝기 차이만", "재질 구분 없음"],
               "avoid": ["색으로 구분하는 디자인", "뭉친 작은 파츠"]},
    },
}

# physical base materials per style (colour/metal/rough in the palette entry still win)
for _pid, _roles, _mat in (
    ("vinyl_toy", ("primary", "secondary", "accent", "dark"), "vinyl"),
    ("clay", ("primary", "secondary", "accent", "dark", "metal", "rubber"), "wax_clay"),
    ("steampunk", ("rubber",), "leather"),
    ("steampunk", ("dark",), "wood_varnished"),
    ("product_minimal", ("primary", "secondary"), "plastic_glossy"),
    ("cyberpunk", ("primary", "secondary"), "carbon_fiber"),
    ("animated_film", ("primary", "secondary", "accent"), "plastic_glossy"),
    ("military", ("primary", "secondary"), "painted_metal"),
):
    for _r in _roles:
        STYLES[_pid]["palette"][_r]["material"] = _mat

ORDER = list(STYLES)


def get(pid):
    return STYLES.get(pid)


def summary_rows():
    return [(pid, s["name_ko"], s["name_en"], s["ko"]["summary"]) for pid, s in STYLES.items()]
