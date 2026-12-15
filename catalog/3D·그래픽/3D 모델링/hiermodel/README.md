# hiermodel: 계층 분할 멀티에이전트 3D 모델링 (Claude Code 플러그인)

모델을 구역(zone)으로 나누고, 복잡한 구역은 하위 구역으로 다시 나눈 뒤, 말단 구역마다
**별도 서브에이전트(hm-zone-builder)** 가 Blender 파이썬 코드로 만들게 하는 플러그인입니다.
오케스트레이터(메인 Claude)는 설계 명세, 구역 간 계약, 조립과 검수를 맡습니다.
기본 목표는 **1000~2000 파츠**, 말단 구역 하나에 40~200 파츠입니다.

로봇만이 아니라 생물·탈것·건물·소품·가구·바위와 나무 같은 대상에도 쓰도록 형태 가이드를 일반화했습니다.

![example](skills/hier-model/examples/spider_bot/render_cycles.jpg)

(동봉 예제 `spider_bot`: 1200파츠 현실적 공포 거미 로봇. 몸통 3구역 + 다리 4개(공유 빌더) + 좌우 미러.
위 이미지는 Cycles 물리 기반 렌더, `preview.jpg`는 4방향 Workbench 미리보기.)

## 구성

```
hiermodel-plugin/
├─ .claude-plugin/plugin.json
├─ agents/hm-zone-builder.md        구역 하나를 만드는 서브에이전트 (기본 sonnet)
└─ skills/hier-model/
   ├─ SKILL.md                      오케스트레이터 작업 순서 (/hier-model)
   ├─ references/api.md             구역 코드 API (ctx, detail 헬퍼)
   ├─ references/spec.md            model.json 형식과 분할 요령
   ├─ references/detailing.md       형태·디테일 가이드: 대상 불문 원칙 10개 + 대상별 노트 + 하드서피스 12규칙
   ├─ references/textures.md        질감 가이드: 방식 4종 + 레시피 33종
   ├─ references/styles.md          작풍 가이드 20개: 대상 불문 형태 규칙·채색·물리 재질·디테일 밀도
   ├─ assets/viewer.html, three/    오프라인 HTML 뷰어 템플릿 + three.js r170 묶음 (MIT)
   ├─ scripts/hm.py                 CLI (일반 파이썬, Blender를 띄움)
   ├─ scripts/hm_runner.py          Blender 내부 실행기
   ├─ scripts/hmlib/                ctx / detail / shapes / render / spec / styles(작풍 20개) / materials(물리 재질)
   └─ examples/spider_bot/          완성 예제 (1200파츠 거미 로봇)
```

## 동작 방식

1. **명세(model.json)**: 전체 경계, 파츠 목표, 팔레트와 디자인 언어, 구역 트리를 적습니다.
   각 구역에는 경계 상자(bbox), 파츠 예산, 설명(brief), 연결점(anchor)이 있습니다.
   - `parent`로 하위 구역을 만듭니다 (팔 → 상완 / 전완). 서브에이전트는 다시 서브에이전트를
     띄울 수 없어서, "더 나누기"는 명세 단계에서 합니다. 빌더가 너무 크다고 판단하면
     SPLIT REQUEST로 분할안을 돌려보내고, 오케스트레이터가 명세를 고쳐 다시 배분합니다.
   - `mirror_of`로 좌우 대칭 구역은 자동 생성합니다 (에이전트 수 절반, 대칭 보장).
2. **배분**: `hm.py tasks --json`이 구역별 계약을 뽑고, 구역마다 서브에이전트를 병렬로 띄웁니다.
3. **구역 빌드**: 각 에이전트는 `zones/<구역>.py`의 `build(ctx)`만 작성합니다.
   `hm.py build --render`가 파츠 수, bbox 이탈 파츠, 3면 렌더(정면/측면/사선, 자홍색 = bbox와
   연결점)를 돌려주고, 렌더 확인은 최대 3번입니다.
4. **조립/검수/내보내기**: `hm.py assemble --render --export glb,blend`.

파츠 수는 손으로 하나씩 찍지 않고 `panelize`(패널 분할), `bolts`, `vent`, `greebles`, `pipe`,
`piston`, `radial_array`, `helix` 같은 디테일 헬퍼로 늘립니다. 코드 몇 줄로 수십 파츠가 나옵니다.

## 디테일 가이드 (references/detailing.md)

영화 VFX 로봇(트랜스포머, 퍼시픽 림), 스튜디오 미니어처(밀레니엄 팔콘, 스타 디스트로이어,
데스 스타, 엔터프라이즈 등), 메카 디자인(건담·건프라, 에반게리온, ED-209, 메탈기어 등),
CG 테스트 모델(유타 티포트, 스탠퍼드 버니 등) 33개의 위키백과 자료에서 뽑은 12개 규칙입니다.
특정 디자인을 베끼는 게 아니라 기법만 가져옵니다.

1. 크기 위계: 큰 파츠 3~12%, 중간 20~40%, 작은 파츠 50~75%
2. 단순한 형태부터, 디테일은 나중에
3. 디테일은 기능이 있어 보이게 (무작위 잡디테일보다 부품처럼 보이는 묶음)
4. 작은 반복 디테일이 크기감을 만든다 (사다리, 해치, 표시등, 경고 줄무늬)
5. 프레임 위에 장갑 (건프라 body on frame)
6. 큰 면은 패널로 나눈다
7. 쉬는 면을 남긴다 (바쁜 곳과 조용한 곳의 대비)
8. 실제 사물 부품을 어휘로 (트럭·건설장비·탱크 부품)
9. 관절에는 작은 파츠가 많이 ("손목 하나에 보이는 파츠 17개")
10. 얼굴과 초점 부위에 파츠를 몰아준다
11. 카메라가 보는 쪽에 디테일 (앞 50%, 옆 30%, 뒤 20%)
12. 하나의 강한 형태 모티프 + 동물·공학 논리

이를 위한 헬퍼 13개(`chamfer_plate`, `layered_plates`, `hazard_stripes`, `hatch`, `honeycomb`,
`trench`, `antenna`, `truss`, `ladder`, `tank`, `wheel`, `indicator_row`, `kitbash`)가 추가됐고,
빌드 리포트가 크기 등급 비율과 "맨살로 남은 큰 파츠"를 알려줘서 어디에 디테일이 부족한지 바로 보입니다.

## 작풍 프리셋 20개 (v0.2)

`model.json`에 `"style": {"preset": "real_robot"}` 한 줄이면 팔레트, 베벨, 형태 규칙,
디테일 목표치, 디자인 언어 문장이 한꺼번에 정해집니다. 직접 적은 값이 항상 우선합니다.
색은 `"#rrggbb"`로도 쓸 수 있습니다.

![20 styles](skills/hier-model/examples/spider_bot/styles_preview.jpg)

(같은 거미 로봇을 `--preset`만 바꿔 20번 조립한 Workbench 미리보기)

| 계열 | 프리셋 |
|---|---|
| 사실·공학 | `hard_surface_real` 하드서피스 사실주의 · `real_robot` 리얼 로봇 · `super_robot` 슈퍼 로봇 · `used_future` 유즈드 퓨처 · `military` 군용 장비 |
| 스타일라이즈드 | `low_poly` 로우폴리 · `cel_anime` 셀 셰이딩 · `ligne_claire` 리뉴 클레르(뫼비우스) · `hand_painted` 핸드페인티드 · `animated_film` 애니메이션 영화풍 |
| 장난감·재질 | `vinyl_toy` 비닐 토이 · `clay` 클레이 · `voxel` 복셀 · `ps1` PS1 레트로 · `tin_toy` 1950년대 양철 로봇 |
| 장르 | `steampunk` 스팀펑크 · `cyberpunk` 사이버펑크 · `product_minimal` 미니멀 제품 · `art_deco` 아르데코 · `hologram` 홀로그램 |

프리셋이 바꾸는 것:
- **팔레트**: 역할(primary/secondary/dark/metal/accent/rubber/glass/glow + 일부 작풍의 yellow·glow2·chrome)별 색·금속성·거칠기·발광.
  빌더는 "어떤 역할인지"만 고르고 색은 프리셋이 정하므로, 같은 구역 코드가 모든 작풍에서 그대로 동작합니다.
- **형태 규칙 (빌드가 직접 적용)**: 베벨 폭·세그먼트(모따기 ↔ 둥글게), 로우폴리·PS1의 원기둥 각 수 상한과 평면 셰이딩,
  복셀의 격자 스냅(모든 파츠를 격자 위 축 정렬 상자로).
- **디테일 목표**: 크기 등급 목표치, 볼트·리벳 비율 상한, "맨살 큰 파츠" 경고 여부. 비닐 토이·미니멀 제품·로우폴리처럼
  큰 덩어리가 핵심인 작풍에서 엉뚱한 "작은 파츠를 더 넣으라"는 경고가 사라지고, 반대로 볼트가 많으면 경고합니다.
- **미리보기 렌더**: 배경색, 평면/스튜디오 조명, 외곽선.

`references/styles.md`에는 작풍마다 파츠 모양(쓸 헬퍼·피할 헬퍼), 채색(역할별 색, 60/30/10 비율),
디테일 예산, 흔한 실수와 조사 출처를 정리했습니다. 빌더 에이전트는 자기 작풍 섹션을 읽고 만듭니다.

```bash
H=hiermodel-plugin/skills/hier-model/scripts/hm.py
python3 $H styles                        # 목록
python3 $H styles vinyl_toy              # 한 작풍 상세
python3 $H init mymodel --style cel_anime
python3 $H assemble mymodel --render --preset steampunk   # model.json은 그대로 두고 다른 작풍으로 시험
python3 $H viewer mymodel                # out/<이름>_viewer.html
```

## 물리 기반 재질 (v0.3)

재질마다 빛을 **흡수·투과·반사**하는 방식을 정의합니다. 팔레트 역할에 이름만 적으면 됩니다:
`"glass": {"material": "glass"}`, `"primary": {"material": "car_paint", "color": "#123456"}`.

| 성질 | 필드 | 예 |
|---|---|---|
| 흡수(표면) | `color` (알베도, 숯 ~0.03 ~ 눈 ~0.9 범위 검사) | 도장, 플라스틱, 돌 |
| 반사 | `metal` (0 또는 1), `rough`, `ior` → F0 = ((n-1)/(n+1))², `specular` | 물 1.33 = 2%, 유리 1.5 = 4%, 다이아몬드 2.42 = 17% |
| 금속 반사색 | 금속은 `color`가 실측 반사율(F0) | 금 (1.0, 0.77, 0.34), 구리, 알루미늄, 철 … |
| 투과·굴절 | `transmission`, `ior` | 유리, 물, 아크릴, 폴리카보네이트 바이저 |
| 내부 흡수 | `absorb`, `absorb_dist`, `thickness` (Beer-Lambert: 두꺼울수록 진해짐) | 착색 유리, 붉은 렌즈, 호박, 물 |
| 투명 광택층 | `coat`, `coat_rough` | 자동차 도장, 니스, 카본, 키틴 |
| 천의 결 | `sheen`, `sheen_rough` | 벨벳, 천, 가죽 |
| 표면 아래 산란 | `sss`, `sss_radius`, `sss_scale` | 피부, 밀랍·클레이, 대리석, 비닐 |
| 커버리지 | `alpha` | 데칼, 컷아웃 |
| 발광 | `emit` | LED, 화면 |

- 라이브러리 50여 종(`hm.py materials`): 유리·물·얼음·사파이어·다이아몬드, 실측 반사율의 금속 13종,
  플라스틱·고무·실리콘·도장·분체도장·카본·도자기·대리석·나무·가죽·천·벨벳·피부·밀랍·키틴·녹 등.
  값은 physicallybased.info, Real-Time Rendering 표, Marmoset·Unreal PBR 가이드, refractiveindex.info 기준입니다.
- `validate`가 비물리적인 값을 경고합니다: 금속성 0.3 같은 중간값, 실제 금속보다 어두운 금속, 숯보다 어둡거나 눈보다 밝은 알베도, 너무 어두운 흡수색.
- 20개 작풍 팔레트도 이 기준으로 다시 맞췄습니다(도장은 유전체 + 클리어코트, 유리는 투과 + 흡수색, 클레이는 산란 + 시트 등).
- glb로 내보낼 때 glTF 확장(투과·IOR·볼륨·클리어코트·시트·반사율·발광 세기)으로 그대로 나가고, 뷰어도 이 값을 씁니다.
  표면 아래 산란은 glTF 확장이 없어서 Blender 렌더에만 나옵니다.
- `--engine cycles`로 물리 기반 확인 렌더를 뽑습니다(1200파츠 900px 약 1분, CPU 2코어 기준).

## 질감 시스템 (v0.4)

파츠는 디자인 단위(판, 다리 마디, 새우 한 마리), 질감은 표면 처리(튀김옷, 밥알, 나무껍질)로 나눴습니다.
질감을 작은 파츠 수백 개로 만들면 구슬을 붙인 것처럼 보이기 때문에, 질감마다 맞는 방식을 씁니다.

| 방식 | 언제 | 예 |
|---|---|---|
| **scatter** (흩뿌리기) | 따로 셀 수 있는 것들 | 밥알, 깨, 털, 풀, 가시, 비늘, 자갈, 빵가루 |
| **fuse** (녹여 합치기) | 흐르거나 쌓이거나 묻힌 것 | 튀김옷, 크림, 녹은 치즈, 눈, 반죽 |
| **displace** (표면 밀기) | 실루엣이 바뀌는 요철 | 바위, 나무껍질, 버섯 갓, 주름, 물결, 망치 자국 |
| **bump** (셰이딩 요철) | 물체 크기의 1/200보다 미세한 것 | 모공, 가죽 결, 헤어라인, 직물, 널링, 콘크리트 |

- 레시피 33종(`hm.py textures`): `ctx.texture(part, "rock")`, `ctx.texture([몸통] + 덩어리, "fried_batter")`,
  `ctx.texture(밥더미, "rice_grains", n=2600)`. 크기는 물체 크기에 비례해서 5 cm 버섯과 5 m 바위에 같은 레시피를 씁니다.
- 결과는 모두 **파츠 1개**로 세고, 리포트에 합쳐진 개수를 따로 보여줍니다: `parts 128 (3561 items)`.
- fuse·displace 뒤에도 재질이 원래 위치대로 남습니다(소스가 스민 튀김옷 부분 등). 면 수는 파츠당 상한(기본 3만)이 있습니다.
- bump는 Blender 렌더 전용입니다(glTF는 절차적 텍스처를 못 담음). displace·fuse·scatter는 glb와 뷰어에도 그대로 나옵니다.
- 가이드: `references/textures.md` (방식 고르는 순서, 레시피 표, 음식·자연·생물·하드서피스 패턴).

![tendon before/after](skills/hier-model/examples/tendon/before_after.jpg)

(예제 `tendon`: 왼쪽은 파츠 1200개로 만든 v0.3, 오른쪽은 질감 시스템을 쓴 v0.4. 파츠 128개 + 합쳐진 항목 3561개)

## 코팅·소스·복제·로프트 (v0.5)

| 기능 | 하는 일 | 예 |
|---|---|---|
| `ctx.coat(파츠, 두께, coverage=)` | 표면 **전체**에 이어진 껍질을 입힘 (덩어리를 표면 전체에 뿌림 → 녹여 합침 → 요철). coverage < 1이면 노이즈 모양으로 빈틈이 남음 | 야채 튀김옷, 빵가루, 초콜릿, 이끼, 눈, 진흙 |
| `ctx.glaze(파츠, mat=, coverage=)` | **위쪽 면**만 복사해 얇고 반질반질한 막을 얹음 (반투명 재질) | 간장·타레, 시럽, 꿀, 녹은 버터, 니스, 빗물 |
| `ctx.loft(경로, 단면, 폭)` | 단면을 경로를 따라 쓸면서 폭을 바꿈 | 가지 반쪽, 물고기, 잎, 뿔, 칼날, 바나나 |
| `ctx.group()` + `ctx.radial / array / copy` | 한 번 만든 구조를 회전·줄·대칭으로 복제. 메시는 공유되어 파일이 커지지 않음 | 다리 8개, 바퀴살, 꽃잎, 기둥, 창문, 계단 |

```python
with ctx.group() as leg:
    build_leg(ctx, ...)
ctx.radial(leg, 4, axis=(0, 0, 1), angle=120)   # 4개를 120° 안에 펼침
ctx.copy(오른쪽, mirror="x")                      # 반대편
ctx.array([기둥], 6, move=(0.16, 0, 0))           # 한 줄로 6개
```

- 레시피 6종 추가(39종): `tempura_coat`, `breading`, `chocolate_dip`, `moss_cover`, `sauce_glaze`, `wet_film`.
- 텐동 예제: 야채마다 실제 모양을 먼저 만들고 → `coat`로 튀김옷을 입힙니다 (`shared.fry`). 소스는 넣지 않았습니다
  (붓고 싶으면 `fry(..., tare=0.5)` 또는 `ctx.glaze(part, mat="tare")`, 재질은 textures.md의 glaze 설명 참고).
  가지는 `loft`로 만든 세로 반쪽(꼭지 쪽이 가늘고 끝이 둥근 물방울형), 칼집, 꽃받침 5장(`radial`).
  호박은 초록 껍질 테두리가 보이게, 연근은 구멍을 피해서, 표고는 주름 쪽에만 튀김옷을 입혔습니다.

![tendon v0.5](skills/hier-model/examples/tendon/render_cycles.jpg)

## 빌드 캐시·이웃 구역·마무리 단계·자가 점검 (v0.6)

**구역 결과 저장과 캐시**
- 빌드한 구역은 `out/zones/<id>.parts.blend`에 저장됩니다. 구역 코드, `shared.py`, 스펙, 작풍, 플러그인 코드가 바뀌지 않았으면 `assemble`이 다시 실행하지 않고 불러옵니다.
  텐동 조립: 16초 → **약 1초**.
- `hm.py build <폴더> -j 2`: 아직 안 만들었거나 바뀐 구역만, 의존 순서(wave)대로 두 개씩 동시에 빌드합니다.
- `hm.py tree`가 바뀐 구역을 `STALE`로 표시합니다. 어떤 구역을 고치면 그 위에 놓인 구역도 함께 STALE이 됩니다.

**이웃 구역 인식 (`rests_on`)**
```json
{"id": "veg", "rests_on": ["rice"], ...}
```
```python
with ctx.group() as g:
    eggplant(ctx, ...)              # 대략 그 자리에 만들고
ctx.place_on(g, sink=0.003)          # 밥 표면에 닿을 때까지 내림 (3 mm 눌러 앉힘)
hit = ctx.surface_top(x, y)          # 그 지점의 밥 높이와 법선
```
- 받치는 구역이 먼저 빌드되고, 그 표면(약 2만 삼각형)이 저장됩니다. 높이를 짐작할 필요가 없습니다.
- 빌드 리포트: `rests on rice: lowest gap 0.0 mm, deepest sink 3.3 mm`. 떠 있으면 힌트를 줍니다.
- `hm.py tasks`가 구역을 wave로 묶어 보여줘서, 서브에이전트를 wave 단위로 병렬 투입합니다.

**마무리 단계 (`finish`)**: 조립 뒤에 여러 구역에 걸쳐 하는 작업(소스, 눈, 먼지, 녹, 진흙, 전선)
```json
"finish": [{"id": "snow", "budget": 10, "targets": ["roof", "street"], "brief": "..."}]
```
```python
# finish/snow.py
def build(ctx):
    roofs = ctx.find("roof.*")                    # 다른 구역의 파츠를 읽기 전용으로
    ctx.coat(roofs, 0.02, mat="snow", where=lambda p, n: n[2] > 0.5)
```

**버그 수정·안전장치**
- 복제본(메시 공유) 하나에 displace·bump를 하면 다른 복제본까지 바뀌던 문제를 고쳤습니다. 수정 직전에 그 파츠만 메시를 따로 갖게 됩니다.
- 복제본의 베벨을 원본에 먼저 적용해 둬서, glb에서도 메시가 한 번만 저장됩니다.
- 오류 메시지가 원인 위치를 가리킵니다: `zones/cups.py:7 in build(): ... KeyError: unknown material 'no_such_role'`.
  모르는 구역이면 실제 구역 목록을, 묶음 구역이면 `--children`을 알려줍니다. Blender가 죽어도 리포트가 남습니다.

**자가 점검 `hm.py selftest`** (전체 약 1분, `--quick` 약 5초)
- 합성 모델로 검사: rests_on, place_on, radial 복제와 displace 독립성, finish, 캐시 재사용과 STALE 전파, 오류 메시지
- 예제 두 개: 빌드 → 캐시 조립 → glb와 html 내보내기 → 뷰어에서 작풍 3개 전환(오류 없는지) → 기준 렌더와 비교
- 기준 렌더 비교는 512px를 16×16 칸으로 나눠 한 칸이라도 크게 다르면 실패합니다(다리 하나 빠진 것도 잡음).
- 뷰어 검사는 Node용 Playwright가 있으면 그걸 쓰고, 휴대폰 폭에서 작풍 패널이 눌리지 않는지도 봅니다.
  `--strict`이면 건너뛴 검사도 실패로 칩니다.
- 결과를 일부러 바꿨으면 `--update-refs`로 기준 렌더를 갱신합니다.

**작업 관리**
- `hm.py tasks <폴더> --estimate`: 구역별 예상 토큰과 합계(기본 30k + 파츠당 150, 시범 구역을 재서 `--tokens-per-part`로 보정).
- `--max-wave 3`: 한 번에 띄우는 빌더 수를 3개로 묶어서, 사용 한도에 걸려도 조금만 멈추게 합니다.
- `tree`가 "written, not built yet"으로 중단된 구역을 보여줍니다. 그 빌더는 새로 띄우지 말고 이어서 진행합니다.
- `shared.py`는 오케스트레이터만 씁니다. 모델 폴더의 모든 `.py`(zones/, out/ 제외)가 캐시 해시에 들어갑니다.

## HTML 뷰어

`hm.py viewer <폴더>` 또는 `assemble --export html`이 **파일 하나짜리 오프라인 뷰어**를 만듭니다.
three.js를 안에 넣어서 CDN이 막혀도 열리고, 회전축(Z-up) 문제도 고쳐 두었습니다.
- 회전·확대·이동, 시점 버튼, 자동 회전, 와이어프레임, 구역 분해 슬라이더, 구역 켜고 끄기
- **작풍 패널**: 20개 작풍을 누르면 로봇에 바로 적용 (팔레트, 툰·플랫·핸드페인티드·PS1·홀로그램 재질,
  외곽선, 조명, 그 작풍에서 빼는 작은 파츠 숨기기) + 작풍 카드(파츠 모양·채색·피할 것)
- 형태 규칙(베벨·면 수·복셀)은 뷰어가 아니라 빌드에서 적용되므로, 마음에 드는 작풍을 고른 뒤 `style.preset`으로 다시 빌드합니다.
- 구역 버튼과 마우스오버에 model.json 구역의 `"label"`(예: `"앞다리 1"`)이 나옵니다.
- glb는 gzip으로 압축해 넣고 브라우저가 풉니다(텐동 html 16 MB → 9.8 MB, `--max-faces`와 함께 3.5 MB).
- Cycles 렌더와 같은 AgX 톤 매핑을 씁니다(three.js r170). 색 맞춤 상태는 `hm.py swatch`로 잽니다.

**내보내기 품질 (0.7)**
```bash
python3 $H assemble mymodel --export glb,html --max-faces 150000 --bake
python3 $H swatch mymodel        # 재질별 Cycles vs 뷰어 색 차이(ΔE)
```
- `--max-faces N`: 내보낼 파일의 삼각형 예산. 파츠마다 보이는 넓이에 비례해 나누고, 예산을 넘는 메시만 줄입니다(collapse).
  공유 메시는 공유를 유지합니다. 화면 렌더와 `.blend`에는 영향 없음.
- `--bake`: 셰이더 전용 bump(가지 껍질 결, 표고 갓 무늬, 튀김옷 바삭함)와 노이즈 색을 파츠별 노멀맵·색 텍스처로 구워
  glb에 넣습니다. 큰 파츠부터, 10 cm당 512px(최대 1024), 전체 8 MB(`--tex-budget`) 이하. 흩뿌린 밥알 같은 건 제외.
- `swatch`: 팔레트 역할마다 구를 놓고 Cycles 렌더와 뷰어 화면을 찍어 가운데 색을 Lab ΔE로 비교, 10 넘으면 표시.
  텐동 30개 재질: 이전 뷰어 평균 15.3(10 초과 19개) → 지금 6.9(5개). 남은 차이는 채도 높은 빨강·주황, 코팅 재질.

## 설치

### 1. Blender

다음 중 하나:
- Blender 4.2 이상(5.3까지 확인) 설치 후 `blender`가 PATH에 있거나 `HM_BLENDER=/경로/blender` 설정
  (Windows 예: `HM_BLENDER="C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"`)
- `pip install bpy` (bpy 5.x는 Python 3.13 전용) 후 `HM_PYTHON=/그/파이썬` 설정
- 헤드리스 리눅스 렌더에는 `apt-get install -y libegl1 libgl1`이 필요합니다.

확인:

```bash
python3 hiermodel-plugin/skills/hier-model/scripts/hm.py doctor
```

### 2. 플러그인

Claude Code에서:

```
/plugin marketplace add junjun6318631-beep/-
/plugin install hiermodel@junjun-plugins
```

플러그인 없이 스킬만 쓰려면 `skills/hier-model`을 `~/.claude/skills/`에,
`agents/hm-zone-builder.md`를 `~/.claude/agents/`에 복사하면 됩니다.

## 사용

Claude Code에 그냥 요청하면 됩니다:

> 드릴 팔이 달린 2m짜리 빨간 채굴용 메카를 1500파츠로 만들어줘

> 건프라 느낌으로 정찰용 메카 만들어줘 / 비닐 토이 스타일 로봇 하나 만들어줘

또는 `/hier-model`로 직접 호출합니다. CLI를 손으로 써볼 수도 있어요:

```bash
H=hiermodel-plugin/skills/hier-model/scripts/hm.py
python3 $H styles
python3 $H init mymodel --example        # 1200파츠 거미 로봇 예제 복사
python3 $H validate mymodel
python3 $H tree mymodel
python3 $H new-zone mymodel torso        # zones/torso.py 뼈대 + 계약 주석
python3 $H build mymodel torso --render
python3 $H assemble mymodel --render --export glb,blend,html
python3 $H assemble mymodel --render --views iso --engine cycles   # 물리 재질 확인 렌더
python3 $H materials                     # 재질 라이브러리
python3 $H textures                      # 질감 레시피
python3 $H init food --example tendon    # 텐동 예제 (질감 시스템 사용)
```

## 비용 감각

- 실측: 구역 빌드 1회 1~3초, 600파츠 조립+렌더+내보내기 약 6초 (Blender 쪽 시간은 거의 무시 가능).
- 토큰은 에이전트 반복 횟수에서 나옵니다. 큰 모델 전에 구역 하나로 파일럿을 돌려
  `/cost`로 사용량을 보고 구역 수를 곱해 예상하세요.
- 서브에이전트는 sonnet, 렌더 검수는 구역당 3회 이하, 렌더는 한 장짜리 컨택트 시트입니다.

## 변경 기록

- **0.7.0**: 내보내기 품질 — `assemble --bake`(bump를 노멀맵으로), `--max-faces`(삼각형 예산), 뷰어 glb gzip 압축,
  three.js r170 + AgX 톤 매핑으로 렌더와 색 맞춤, `hm.py swatch`(재질별 ΔE).
  버그 수정: 기준 렌더 비교가 다리 하나 빠진 것을 못 잡던 문제(칸별 비교, 512px), 뷰어 검사가 조용히 건너뛰던 문제(Node Playwright, `--strict`),
  휴대폰에서 작풍 패널이 눌리던 문제, `shared/` 폴더 코드가 캐시 해시에 안 들어가던 문제와 문서 불일치, metalness 경고.
  작업 관리: `tasks --estimate`/`--max-wave`, 중단된 구역 표시와 이어 가기 절차, 구역 `label`, 뷰어 첫 시점을 더 가깝게.

- **0.6.0**: 구역 빌드 캐시(`out/zones/*.parts.blend`, 해시 기반), `build -j`·wave 순서 빌드, `rests_on` + `ctx.place_on`/`surface_top`/`surface_below`/`contact`,
  마무리 단계 `finish` + `ctx.find`/`zone_parts`, `hm.py selftest`, 위치를 알려주는 오류 메시지, 복제본 수정 시 메시 분리, 복제 전 베벨 적용.
  텐동 예제: 야채·새우는 밥 위에(`rests_on`), 미쓰바는 새우 위에 놓임.
- **0.5.0**: `ctx.coat`(전체 코팅), `ctx.glaze`(소스·시럽 막), `ctx.loft`(유기적 형태), `ctx.group`/`copy`/`array`/`radial`(복제, 메시 공유), 레시피 6종 추가.
  뷰어 버그 수정: 질감 레시피가 만든 재질 이름(`hm_batter~crisp`)과 모델 고유 역할(밥·튀김옷 등)이 작풍 적용 시 회색으로 바뀌던 문제,
  sheen 색이 흰색으로 내보내져 어두운 재질이 희게 보이던 문제, Cycles 렌더용 바닥판이 glb에 같이 내보내지던 문제.
  `hm.py init`(예제 없이) 오류 수정. 텐동 예제의 야채·가지를 다시 만들고 소스는 뺌.
- **0.4.0**: 질감 시스템(`ctx.fuse`, `ctx.displace`, `ctx.scatter`, `ctx.texture`, 재질 `bump`), 레시피 33종(`hm.py textures`),
  `references/textures.md`, 리포트에 parts와 items 구분, 텐동 예제(`init --example tendon`).
- **0.3.0**: 물리 기반 재질(투과·굴절률·내부 흡수·클리어코트·시트·표면 아래 산란·알파, 재질 라이브러리, 물리 타당성 검사,
  glTF 확장 내보내기, 뷰어 반영과 환경 반사), Cycles 확인 렌더(`--engine cycles`), 형태 가이드 일반화(대상 불문 원칙 10개 +
  대상별 노트, 작풍별 형태 규칙을 생물·탈것·건물·소품에 적용하는 예), 예제를 1200파츠 공포 거미 로봇으로 교체(`init --example`이
  스펙·`shared.py`·구역 코드까지 복사), `--preset`이 모델 고유 재질 역할을 잃던 버그와 미러 구역 지표가 틀리던 버그 수정.
- **0.2.0**: 작풍 프리셋 20개(`style.preset`, `hm.py styles`, `init --style`, `--preset`로 시험),
  `references/styles.md`, 작풍별 형태 규칙(베벨 세그먼트·비율, 원기둥 각 수 상한, 평면 셰이딩, 복셀 스냅),
  작풍별 빌드 리포트 목표치와 볼트 비율 경고, `"#rrggbb"` 색, 오프라인 HTML 뷰어(`hm.py viewer`, `--export html`)와
  작풍 실시간 미리보기, Workbench 미리보기에서 금속이 검게 나오던 문제 수정.
- **0.1.0**: 첫 버전.
