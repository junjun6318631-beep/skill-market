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
   ├─ references/styles.md          작풍 가이드 21개: 대상 불문 형태 규칙·채색·물리 재질·디테일 밀도
   ├─ references/rigging.md         리깅과 포즈 검사: rig 블록, 뼈 선언, 관절 형태 규칙, 검사 기준
   ├─ assets/viewer.html, three/    오프라인 HTML 뷰어 템플릿 + three.js r170 묶음 (MIT)
   ├─ scripts/hm.py                 CLI (일반 파이썬, Blender를 띄움)
   ├─ scripts/hm_runner.py          Blender 내부 실행기
   ├─ scripts/hmlib/                ctx / detail / shapes / render / spec / styles(작풍 21개) / materials(물리 재질)
   ├─ scripts/hmlib/rigging/        뼈대 계획, 가중치, 아마추어, 뼈 검토, 포즈 검사
   ├─ examples/spider_bot/          완성 예제 (1200파츠 거미 로봇, 강체 리깅 60뼈)
   └─ examples/quadruped/           리깅 예제 (49파츠 도마뱀형 네발 생물, 스킨 리깅 20뼈)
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

## 작풍 파츠 키트와 형상 확장 (v0.8)

**작풍을 먼저 고르고, 파츠는 그 작풍대로 만듭니다.** 작풍이 색만 바꾸는 게 아니라 판, 모서리, 체결구,
관절, 통풍구, 조명, 파이프, 엠블럼의 *모양*과 *재질*을 정해요. 구역 코드는 어느 작풍이든 같은 함수를 부르고,
model.json의 작풍이 무엇을 만들지 결정합니다.

```python
ctx.kit.dress(frame)        # 판 + 이음선 + 모서리 마감 + 안쪽 디테일 + 체결구, 작풍 모양으로
ctx.kit.joint(p, axis=(1,0,0), r=0.04)
ctx.kit.vent(f); ctx.kit.light(p, n); ctx.kit.pipe([a, b, c]); ctx.kit.emblem(f)
```

| 작풍 | 판 | 모서리 | 관절 | 통풍구 | 엠블럼 |
|---|---|---|---|---|---|
| 스팀펑크 | 둥근 보일러판 | 리벳 | 톱니 | 둥근 창 | 톱니 배지 |
| 리얼 로봇 | 모따기 장갑, 2×2 분할 | 없음(패널라인) | 프레임 | 슬랫 | 스텐실 |
| 아르데코 | 계단형 | 크롬 띠 | 핀 | 가로 홈 | 선버스트 |
| 비닐 토이 | 매끈한 쿠션형 | 없음 | 끼움 핀 | 없음 | 인쇄 |
| 밀리터리 | 두꺼운 슬래브 | 용접선 | 경첩 | 슬랫 | 스텐실 |

20개 작풍 전부 키트가 있어요. 위키백과에서 작풍별 대표작(건담, 패트레이버, 노스트로모, 크라이슬러 빌딩,
브라운 SK4, 베어브릭, 월레스와 그로밋, 마인크래프트 등) 58개 문서를 조사해서 *만드는 방식*만 규칙으로 옮겼어요
(56개 읽음, 2개는 문서 없음). 특정 디자인은 베끼지 않습니다. 각 작풍의 근거와 대표작은 `references/styles.md`의
"Part kit" 문단에 있어요.

- `hm.py kit-sheet --out DIR --styles steampunk,real_robot,art_deco`: 같은 시연 판을 작풍별로 렌더한
  비교 이미지(`kit_sheet.jpg`). 모델을 만들기 전에 사용자에게 보여주고 고르게 해요.
- `hm.py styles <id>`: 그 작풍의 색, 모양, 파츠 키트, 조사 근거를 출력해요.
- model.json `style.kit`으로 키트 일부만 바꿀 수 있어요: `{"panel": {"edge": "rivets"}, "joint": "ball"}`.
- 구역 빌더 서브에이전트는 판, 관절, 통풍구, 체결구를 `ctx.kit`으로 만들도록 지침이 바뀌었어요.

**대상(subject).** model.json에 `"subject": "food"`처럼 적어요(machine, creature, character, food,
building, nature, prop). 빌드 리포트의 힌트, 크기 비율 목표, 볼트 검사가 대상에 맞춰져서 밥에 "해치를
추가하세요" 같은 힌트가 더 안 나와요. 흩뿌린 밥알 같은 질감 파츠는 덩어리가 아니라 낱알 크기로 셉니다.

**형상 확장**
- `ctx.loft`: 단면 목록(위치마다 다른 단면, 사각→원 변형), `twist=`(비틀기), `closed=True`(고리),
  `samples=`(거친 경로를 부드러운 곡선으로), UV 자동 생성.
- `ctx.leaf(base, tip, width, curl=, droop=, serration=, shape="heart")`: 잎, 꽃잎, 지느러미.
- `prism`/`lathe`의 `smooth=4`: 각진 윤곽을 부드러운 곡선으로(호박, 빵, 조약돌).
- `ctx.glaze(..., feather=0.5, drips=3, pool=True)`: 소스 가장자리가 점점 얇아지고, 아래로 흘러내린
  자국과 고인 웅덩이를 만들어요.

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
python3 $H init lizard --example quadruped   # 리깅 예제 (네발 생물)
python3 $H rig lizard --tree             # 뼈 트리와 관절 한계 (Blender 없이)
python3 $H rig lizard --rig-poses        # 뼈대 + 묶기 + 포즈 검사 -> out/quadruped_rig.glb
python3 $H posecheck lizard              # 표준 포즈 검사, 실패하면 종료 코드 1
```

## 비용 감각

- 실측: 구역 빌드 1회 1~3초, 600파츠 조립+렌더+내보내기 약 6초 (Blender 쪽 시간은 거의 무시 가능).
- 토큰은 에이전트 반복 횟수에서 나옵니다. 큰 모델 전에 구역 하나로 파일럿을 돌려
  `/cost`로 사용량을 보고 구역 수를 곱해 예상하세요.
- 서브에이전트는 sonnet, 렌더 검수는 구역당 3회 이하, 렌더는 한 장짜리 컨택트 시트입니다.

## 설계도 (0.9)

구역을 서브에이전트에게 맡기기 전에 설계도부터 그려 비율과 이음새를 확인해요.

- 구역마다 `proxy`(차지해야 할 큰 덩어리: 타원체, 상자, 캡슐, 튜브, 판)를 적어요.
- `hm.py blueprint <폴더>`가 정면·측면·위 3면 설계도(`out/blueprint.png`)를 그리고 점검해요.
  - 이음새에 턱이 생기는지(예: 아래턱이 목 아래로 튀어나옴), 연결점까지 덩어리가 닿는지
  - 연결 없이 겹치는 구역, 바닥에 닿는지, 전체 비율(실제 모델 측정값과 비교)
- 연결에는 `"kind"`를 붙여요: `flow`(기본, 크기가 이어져야 함), `branch`(다리·뿔처럼 튀어나옴), `hinge`(턱 관절).
- 빌드 리포트가 설계 덩어리를 얼마나 채웠는지, 조립 리포트가 연결마다 실제 틈이 있는지 알려줘요.
- `hm.py blueprint <폴더> --built`는 만든 결과(회색)를 설계도 위에 겹쳐 보여줘요.
- `hm.py ref <파일.glb|.vox> --style <작풍>`은 다른 모델을 같은 기준으로 재서 작풍 목표와 비교해요.
  작풍별 실제 참고 모델 측정 결과는 `references/style_references.md`에 있어요.

## 리깅과 포즈 검사 (0.15)

만든 모델에 뼈대를 넣고 묶어서 애니메이션용 glb(glTF 2.0)로 내보내요. 게임 엔진은 Godot 4를 먼저 생각했어요.

- **묶는 방식 두 가지**: 기계(`subject: machine`)는 강체예요. 파츠마다 뼈 하나를 그대로 따라가요.
  케이블은 관절을 따라 휘고(flex), 피스톤은 두 뼈 사이에서 늘었다 줄어요(aim).
  생물·캐릭터는 스킨이에요. 피부는 걸친 뼈들의 가중치로 휘고(정점당 뼈 4개 이하, 합 1),
  판·발톱·눈은 뼈 하나에 강체로 붙어요.
- **뼈 선언**: 구역 코드에서 `ctx.bone`, `with ctx.on_bone(...)`, `ctx.bind(...)`로 적어요.
  `D.piston(..., bones=)`, `LimbSegment.build(..., bone=)`도 뼈를 받아요. 뼈 이름은 `구역:뼈`예요.
  뼈를 선언하지 않은 구역은 구역 전체가 뼈 하나예요. 미러 구역은 뼈도 미러해요.
- **model.json `rig` 블록**: 루트 구역, 관절 한계(`rig.joints`, anchor·뼈·구역 이름으로), 구역별로 선언할
  뼈 목록(계약), 검사 기준. 관절 한계는 구역 해시에 들어가지 않아서 바꿔도 다시 빌드하지 않아요.
- **뼈 검토**: 구역을 빌드할 때마다 자동으로 돌아요. 빠진 관절, 엉뚱한 위치, 뼈와 나란한 hinge 축,
  묶이지 않은 파츠, 계약과 다른 뼈를 경고만 하고 모델은 고치지 않아요.
- **포즈 검사** (`hm.py posecheck`): 관절마다 한계까지 하나씩, 모두 한꺼번에(90%), 무작위 8개 자세로
  굽혀 보고 실패를 알려줘요. 기준은 새로 생긴 관통(한 쌍 5%, 관절 근처 25%, 모델 전체 0.5%),
  떨어지는 파츠 0개, 피부 늘어남 0.7~1.4(가장자리 98%), 쉬는 자세 어긋남 0.01 mm, 가중치 합과 개수예요.
  실패해도 `rig`와 `assemble --rig`는 경고만 하고 내보내요. 종료 코드 1은 `posecheck`만 내요.
- **내보내기**: glb에 뼈대 하나와 스킨 하나. 강체 파츠는 뼈 노드의 자식이라 공유 메시가 그대로예요.
  관절 종류와 한계는 노드 extras `hm_joint`(Y-up 축, 라디안), 피스톤은 `hm_aim`에 적어요.
  `--rig-poses`면 검사 자세를 한 프레임씩 담은 클립 `hm_pose_test`를 넣어요.
  (`examples/quadruped/poses_preview.jpg`: 내보낸 glb를 Blender로 다시 읽어 이 클립의 네 프레임을 렌더한 것)
  Godot은 뼈 이름의 `:`를 `_`로 바꿔 보여줘요(`leg1_L:femur` → `leg1_L_femur`).
- `hm.py blueprint <폴더> --rig`는 빌드 전에 설계도 위에 뼈, 관절 점, hinge 축을 그려요.
  `hm.py tasks`의 구역 계약에는 그 구역에 닿는 관절과 선언할 뼈가 들어가요.

## 변경 기록

- **0.15.0** (리깅 1단계):
  - 새 명령 `hm.py rig`(`--tree`, `--review`, `--mode`, `--export`, `--rig-poses`)와 `hm.py posecheck`
    (`--only`, `--joint`, `--poses single,global,random:N`), `assemble --rig`, `blueprint --rig`.
  - 구역 코드 API `ctx.bone`, `ctx.on_bone`, `ctx.bind`(rigid, skin, flex, aim), `D.piston(bones=)`,
    `LimbSegment.build(bone=)`. 뼈는 구역 캐시 옆 `out/zones/<구역>.bones.json`에 저장돼요.
  - model.json `rig` 블록과 `validate` 검사, 대상(subject)별 기본 관절, 구역 계약의 `rig` 항목.
  - 구역 빌드 뒤 뼈 검토(`out/rig_review.json`), 포즈 검사 리포트(`out/posecheck.json`).
  - 새 예제 `quadruped`: 몸통·목·꼬리·다리 4개, 스킨 리깅 20뼈, 70자세 검사 통과.
  - spider_bot: 다리마다 뼈 7개 선언, 케이블은 flex, 피스톤은 aim. 엉덩이 칼라를 볼트 고리 안쪽으로 줄이고
    넓적다리 가시를 관절에서 조금 물려서, 관절이 한계까지 움직여도 부딪히지 않게 했어요.
    두 번째 엉덩이는 볼트 고리 두 개 사이에 끼어 있어 4°만 움직여요(`rig.joints`).
  - 자체 테스트에 리깅 항목 19개(강체·스킨, Blender 자세와 검사 계산 일치, glb 뼈대와 클립,
    관절 한계만 바꾸면 캐시 유지, 일부러 넓힌 한계는 실패).
- **0.14.0** (드래곤 날개 혈관이 막에 묻혀 끊기던 문제에서 배운 점):
  - 면 위에 도형 깔기를 추가했어요. 곡면이나 출렁이는 막 위에서도 실제 면을 따라 붙어요.
    - `ctx.lay_curve`: 혈관, 솔기, 띠, 케이블, 흉터 같은 선
    - `ctx.lay_patch`: 판, 배지, 데칼, 흉터, 혹, 징 같은 도형 (원, 사각, 육각, 별, 직접 그린 외곽선)
    - `ctx.surface`, `ctx.drape_points`: 표면을 한 번 만들어 재사용하고, 선을 따라 표면 위 점과 법선을 얻어요.
  - 원리: 경로를 촘촘히 다시 나누고, 폭 방향 꼭짓점까지 하나하나 실제 면 위로 떨어뜨려요. 점 몇 개를 잇는 로프트는 곡면의 현을 가로질러서 면 아래로 묻히거나 위로 떠요.
  - 자체 테스트에 컵 옆면에 띠와 배지를 깔고 높이를 검사하는 항목을 넣었어요.
  - 드래곤 날개 혈관과 날개 흉터를 이 기능으로 바꿨어요. 혈관 가운데선의 99.7%가 막 위로 드러나요(끝이 막 속으로 사라지는 부분 제외).
- **0.13.0** (드래곤 어깨와 피를 고치며 배운 점):
  - 액체 시스템 `ctx.liquid`와 `references/liquids.md`를 추가했어요. 점성에 따라 모양이 달라져요.
    - 물·피: 얇게 넓게 퍼지고, 가늘고 긴 줄기 끝에 방울이 맺히고, 가장자리에서 떨어지는 물방울이 생겨요.
    - 기름·시럽: 그 중간이에요.
    - 꿀·점액·타르: 두껍게 짧게 처지고, 가장자리에서 긴 실처럼 늘어나 끝에 방울이 달려요.
    - 종류는 물, 피, 굳은 피, 기름, 시럽, 꿀, 점액, 타르 8가지이고, 점성 값(Pa·s)으로 그 사이 어디든 지정할 수 있어요.
    - 재질 라이브러리에 피, 굳은 피, 꿀, 기름, 점액, 타르를 추가했어요.
  - `anatomy.limb_fillet`: 팔다리가 몸통에 파이프처럼 꽂히지 않고, 피부가 몸통에서 팔다리로 이어지게 해요(어깨, 엉덩이, 날개 뿌리).
  - `assemble --exclude ... --tag ...`: 일부(피, 무기, 소품)를 뺀 버전을 따로 내보내요.
  - 표면 법선을 계산할 때 35° 이내 이웃 면만 평균하도록 바꿨어요. 상자 같은 각진 면이 기울어 보이지 않아요.
- **0.12.0** (드래곤 근육과 비늘 틈을 고치며 배운 점):
  - 근육 시스템 `hmlib/anatomy.py`와 `references/anatomy.md`를 추가했어요. 위키백과 근육 문서를 조사해서 정리했고, 근육은 타원체가 아니라 실제 근육 모양(방추형, 띠, 부채, 두갈래, 깃털형, 사각)으로 만들어요.
    - `MuscleField`: 몸통 피부에 근육 부조를 더해요. 비늘이 그 위를 그대로 따라 덮어요.
    - `LimbSegment`: 근육 부조가 있는 다리·팔 마디예요.
    - `ctx.muscle`: 근육 하나를 표면에 붙여 만들어요.
    - 네발짐승과 드래곤의 근육 지도를 넣었어요.
  - `ctx.bare_spots`가 비늘로 덮이지 않은 맨살 지점을 찾아요. 마무리 단계에서 비늘을 채울 때 써요.
  - 버그 수정:
    - 마무리 단계 `targets`에 묶음 구역(`legs_L`)을 적으면 그 하위 구역 파츠가 빠지던 문제
    - 설계 덩어리 채움 검사가 면 방향을 믿어서, 안쪽을 향한 로프트 피부 속을 비어 있다고 보던 문제. 이제 14방향으로 광선을 쏴서 둘러싸였는지 판단해요.
    - `ctx.muscle(onto=)` 문제 3가지:
      - 단면 가장자리가 곡면에서 들뜨던 문제. 단면을 표면에 휘어 붙여서 해결했어요.
      - 붙는 점이 뼈 속에 있으면 근육이 몸 안으로 파묻히던 문제
      - 부채꼴 근육의 시작점이 벽처럼 끊기던 문제. 이제 얇은 막으로 시작해요.
- **0.11.0** (8000파츠 다크 판타지 드래곤을 만들며 배운 점):
  - `ctx.sheet`: 날개막·천·깃발·돛을 이어진 한 장으로 만들어요. `keep=`로 찢어진 구멍을 냅니다.
    띠 여러 개로 만들면 계단처럼 보이던 문제를 해결했어요.
  - 생물 비율표: `references/detailing.md`에 머리 길이(H) 단위로 정리한 드래곤 비율을 넣었어요.
  - 구역 `role`(mass/props/scatter): 소품·흩뿌림 구역에는 크기 비율 경고를 띄우지 않아요.
  - 비늘·기와·깃털 파츠는 크기 비율 계산에서 따로 세요. 이제 "작은 파츠가 너무 많다"는 경고가 줄어요.
  - 설계 덩어리 점검: 상자 덩어리는 표면 전체를 검사하고, 판 덩어리(막)는 처짐과 가장자리 굴곡을 허용해요.
  - `--max-faces`: 파츠가 많은 모델이면 작은 파츠의 베벨부터 빼고, 작은 메시도 줄일 수 있게 했어요.
  - 뷰어: 작풍의 Cycles 조명 분위기(달빛, 어두운 조명)를 뷰어에도 똑같이 적용해요.
  - `assemble --only`: 빠진 구역과의 이음새는 점검하지 않아요.
  - 구역 렌더가 동시에 돌 때 이미지가 섞이던 문제를 고쳤어요.
  - 지침: 빌더는 한 번에 1~2개만 띄우고, 중단되면 이어서 진행해요. 생물에는 기계 키트를 쓰지 않고,
    개수를 채우려고 의미 없는 파츠를 넣지 않아요. 비늘로 덮인 구역은 면적에 맞춰 예산을 잡아요.
- **0.10.0**: 작풍 갤러리(`gallery/`: 다크 판타지 예배당, 정찰 로버, 대장간, 섬 캠프, 버스 정류장, 각 1050~1330파츠),
  새 작풍 `dark_fantasy`(21개), `init --example gallery/<작풍>`, 작풍별 Cycles 조명 분위기.
- **0.9.0**: 설계도(`hm.py blueprint`, proxy, 이음새 턱·틈 점검, 빌드의 proxy 채움률, 조립의 이음새 실측),
  참고 모델 34개 측정(`references/style_references.md`, `hm.py ref`), 복셀 작풍의 격자를 대상에 맞춤.
- **0.8.0**: 작풍 파츠 키트(`ctx.kit`, 20개 작풍, 위키백과 대표작 조사), 작풍 먼저 고르는 작업 순서,
  `hm.py kit-sheet`, `styles <id>`에 키트 표시, 구역 계약에 키트 줄. `subject`(대상별 힌트·비율).
  형상: loft 단면 변형·비틀기·고리·곡선 재표본·UV, `ctx.leaf`, prism/lathe `smooth`, glaze 가장자리 페더·흘러내림·웅덩이.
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
