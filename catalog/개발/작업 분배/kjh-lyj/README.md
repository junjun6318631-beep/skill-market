# KJH-LYJ (`kjh-lyj`)

Claude Code 플러그인. 고노력 메인 세션이 인터뷰·작업 분할·검수·보고를 맡고, 실제 작업은 모델과 노력이 고정된 워커 에이전트에게 나눠 준다. 모델·노력 배정은 Claude 구독 한도 데이터(능력 점수 대비 주간 한도 사용률)에 맞췄다. 새 작업마다 모드 6개 중 하나를 묻는다.

작업 지식은 **레포 안**(`docs/notes/`)에 쌓아서 팀원끼리 git으로 같이 본다. 개인 습관·취향은 Claude Code의 auto memory에 맡긴다.

## 설치

1. zip을 풀고, **`.claude-plugin` 폴더가 바로 안에 보이는 폴더**(`kjh-lyj-marketplace`)의 전체 경로를 확인한다.
   - 윈도우 "압축 풀기"는 zip 이름으로 폴더를 하나 더 만든다. 예: `C:\Users\<이름>\Downloads\KJH-LYJ\kjh-lyj-marketplace`. 바깥 `KJH-LYJ`나 안쪽 `plugins\kjh-lyj`를 넣으면 실패한다.
   - 푼 폴더는 **지우거나 옮기지 않는다.** 로컬 폴더로 등록한 마켓플레이스는 그 폴더를 계속 읽는다.
2. Claude Code **안에서** 입력한다(터미널 아님). 경로는 `~` 대신 전체 경로로 쓴다.
   ```
   /plugin marketplace add C:\Users\<이름>\Downloads\KJH-LYJ\kjh-lyj-marketplace
   /plugin install kjh-lyj@kjh-lyj-marketplace
   ```
   GitHub에 올렸으면 `/plugin marketplace add <GitHub 아이디>/kjh-lyj-marketplace`.
3. Claude Code를 다시 켜거나 `/reload-plugins`. 비슷한 `orchestrate`·`jh-kit`·`kjh` 플러그인이 깔려 있으면 지운다(훅이 두 번 돈다).
4. Node가 있어야 한다(훅과 한도 추정기). `node -v`로 확인. 없으면 nodejs.org에서 LTS를 깔고 Claude Code를 다시 켠다.
   relay(아래)를 쓰려면 **Python 3.11 이상**도 있어야 한다(`python --version`). 없으면 relay 없이 예전처럼 Agent 워커만 쓴다.
5. 작업 폴더가 git 레포이고 **커밋이 하나 이상** 있어야 한다(worktree 격리와 `/check`의 diff 기준점).
6. 프로젝트 CLAUDE.md에 `요금제: Pro`(또는 Max, Ultra) 한 줄을 넣어 두면 묻지 않는다. 안 넣으면 작업마다 계획과 함께 한 번 묻고, 답이 없으면 Pro로 가정한다.
7. 메인 세션은 `/model`을 Opus로, `/effort`를 xhigh로(최소 high) 맞춘다.
8. 아무 작업이나 하나 시켜서 모드 질문이 뜨면 설치된 것이다.

처음이면 이렇게 쓴다: `/kjh-lyj:start`(또는 "작업 시작") → 인터뷰 답하기 → 계획 승인 → 모드 고르기 → 결과 보고 → 중간중간 `/kjh-lyj:reflect`(또는 "반영해"). 자세한 건 `kjh-lyj-guide.pdf`.

## 지식은 어디에 쌓이나

| 무엇 | 어디 | 누가 보나 |
|---|---|---|
| 결정과 이유 | `docs/notes/decisions.md` | 레포를 받은 팀원 모두 |
| 버그 원인 | `docs/notes/bugs.md` | 〃 |
| 실패한 접근, 라이브러리 함정, 재사용 지식 | `docs/notes/lessons.md` | 〃 |
| 작업 중 던진 메모 | `docs/notes/inbox.md` (`/memo`) | 〃. `/reflect`가 위 셋으로 정리한다 |
| 개인 습관·취향 | Claude Code auto memory (`~/.claude/projects/<project>/memory/`) | 그 컴퓨터의 나만. 다른 컴퓨터·클라우드 세션에서는 안 보인다 |

- 폴더를 바꾸려면 CLAUDE.md에 `notes: <경로>` 한 줄을 넣는다.
- `/reflect`와 `/memo`는 노트 파일만 커밋하고 push하지 않는다. 노트는 지금 브랜치와 같이 PR로 올라가서 리뷰된다.
- 비밀값(토큰·비밀번호·키)은 노트에 쓰지 않는다. 레포는 팀원이 다 본다.

## 구성

| 구성 요소 | 부르는 법 | 하는 일 |
|---|---|---|
| start 스킬 | `/start`, "작업 시작" | 레포·레포 노트 읽기 → 인터뷰 → 플랜 모드 계획 → 승인 → **모드 질문**. 계획이 그 모드의 인터뷰 결과가 된다 |
| reflect 스킬 | `/reflect`, "반영해" | 세션의 결정·버그 원인·실패를 레포 노트에 반영하고 그 파일만 커밋. 개인 것은 auto memory로 |
| memo 스킬 | `/memo 내용`, "메모해" | 메모 원문을 `inbox.md`에 붙이고 커밋 |
| mode 스킬 | 훅이 새 작업마다 부르게 함, `/kjh-lyj:mode` | 모드 6개 중 하나를 묻고 해당 스킬로 넘긴다 |
| lite 스킬 (절약) | 모드 선택, `/kjh-lyj:lite` | 기본 절차를 가장 싼 설정으로. Haiku 구현(어려운 단위 Sonnet), test + 가벼운 review |
| orchestrate 스킬 (기본) | 모드 선택, `/kjh-lyj:orchestrate` | 인터뷰(레포 노트 포함) → 분할 → 한도 추정 → 워커 배정(Sonnet 구현) → 검수(test + Opus review) → 보고("노트에 남길 것"). 하위 세션 절차가 여기 있다 |
| plus 스킬 (강화) | 모드 선택, `/kjh-lyj:plus` | Opus medium 구현(worktree), 단위·통합 테스트, 리뷰 2관점, `상` 지적 반박 검증 |
| super 스킬 (최대) | 모드 선택, `/kjh-lyj:super` | 동적 워크플로로 설계 후보 3개, Opus xhigh 구현, 리뷰 3관점, 반박 검증 15. 증명·물리 유도 트랙 |
| fable 스킬 (극한) | 모드 선택, `/kjh-lyj:fable` | 최대 구조에 설계·구현을 Fable high로. 한도보다 품질. 기본으로 꺼져 있다(아래 "설정") |
| check 스킬 | `/check test`, `/check review`, `/check debug 증상` | 대화 맥락 없이 목표·기준·diff만 받은 독립 검증 |
| 워커 에이전트 | 스킬이 부름 | `w-*`(절약·기본·강화), `su-*`(강화·최대·극한), `checker`·`checker-test`·`checker-lite`(검수), `*-fable`(극한). 모델·노력·최대 턴 수가 파일에 고정 |
| 한도 추정기 | `node scripts/budget.js` | 모드 비교(`--compare`), 모드별 프리셋 → 요금제별 주간 한도 % 범위. 실측으로 보정 |
| 모드 선택 훅 | 자동 (UserPromptSubmit) | 메시지마다 "새 작업이면 먼저 모드를 물어라"를 맥락에 넣는다. 모드 명령, `/check`, `/start`, `/memo`, `/reflect`는 건너뛴다 |
| code-mode 스킬 | `/kjh-lyj:code-mode`, "코드 모드 켜" · "꺼" · "점검" | Claude Code 코드 모드(여러 도구 호출을 JS 한 번으로 — 빠르고 토큰 덜 씀)를 settings.json 의 env 로 켜고 끈다(백업). 켜기 전에 `check` 로 이 PC 에서 정말 켜지는지 · 켜져도 계층 강제 훅이 호출마다 걸리는지 점검(Haiku · 1~2센트). 훅을 건너뛰면 켜기를 거부 |
| relay 워커 실행기 | 스킬이 부름: `node scripts/relay-worker.js --worker <워커> --test "<명령>" --spec <지시서>` | 같은 워커의 모델 · 노력에게 필요한 파일만 담아 도구 없는 채팅으로 보내고, 답을 적용 · 테스트 · 커밋(같은 대화로 고쳐 가며). 판단기(`scripts/route.js`)가 Claude Code 가 낫다고 하면 아무것도 안 하고 종료 코드 3 → Agent 로. 못 끝내면 1 → Agent 로 이어서(테스트를 못 넘긴 변경은 stash). `relay/` 에 relay 엔진(파이썬) |
| 계층 강제 훅 | 자동 (PreToolUse) | `kjh-lyj:` 에이전트를 부르면서 `model`·`effort`를 덮어쓰면 거부(`inherit` 대체만 허용). Fable 에이전트는 `ORCHESTRATE_FABLE=1`일 때만. 다른 플러그인·사용자 에이전트는 건드리지 않는다 |

## relay — 같은 워커를 도구 없는 채팅으로

워커(Agent)는 Claude Code 로 저장소를 직접 읽고 · 고치고 · 테스트를 돌린다. relay 는 같은 모델 · 노력에게 **필요한 파일만** 담아 도구 없는 채팅으로 보내고, 답(RELAY 블록: 파일 · 편집 · 함수 단위 교체)을 스크립트가 적용하고 테스트를 돌려 통과하면 커밋한다. 테스트가 실패하면 실패 로그를 같은 대화에 보내 고치게 하고, 모델이 파일을 더 달라고 하면 그 파일을 보낸다.

- **얼마나 아끼나:** 위임 매니저 벤치 24과제(Sonnet): 성공률 같음 · 비용 41% 적게. 쉬운 과제 메시지 1개 · $0.015, 15만 자 저장소의 버그 메시지 3개 · $0.13(숨은 채점 10/10).
- **언제 쓰나:** 테스트 명령이 있고 범위가 정해진 구현 단위(`w-implement` · `-lite` · `-opus`, 코드를 만드는 `w-data`, `w-chore`, 증명). 설계 · 검토 · 실험 · 실행해서 확인 · 측정 · 설치 · 빌드 · 들쭉날쭉한 버그 · 넓은 리팩터는 Agent. 판단기가 이 기준으로 고른다(위임 매니저 `src/core/route.js` 와 같은 파일).
- **모드별:** 절약 · 기본은 relay 먼저, 강화는 구현만 relay 를 써도 됨(worktree 안에서), 최대 · 극한은 안 씀.
- **위험:** 테스트가 약하면 잘못 적용돼도 못 잡는다(그래서 테스트 명령이 없으면 relay 를 안 쓴다). 지시서에 파일 경로를 정확히 적을수록 잘 맞는다.
- **위임 매니저 앱을 쓰면** 워커 대행이 부계정에서 같은 판단으로 relay / Claude Code 를 고른다(메인은 Agent 만 부르면 됨).

## bridge — 세션끼리 일 주고받기

서로 직접 닿지 않는 두 세션(클라우드 ↔ PC, 내 PC ↔ 동료 PC)이 **같은 GitHub 저장소의 우편함 브랜치(`delegate-bridge`)** 로 할 일과 결과를 주고받는다.
코드 · main · 작업 폴더는 건드리지 않는다(그 브랜치에만 커밋 · push, 덮어쓰기 없음). 위임 매니저가 있으면 받은 일을 그 '받은 지시서'로 넣고 결과함에서 결과를 거둔다. 없으면 받는 쪽이 직접 하고 결과만 올린다.

- 보내는 쪽: `/kjh-lyj:bridge 보내 <할 일>` → 지시서를 써서 `scripts/bridge.js send`
- 받는 쪽: `/kjh-lyj:bridge 확인` → 목록을 사용자에게 보여 고르게 → `claim` → `inbox --cwd <저장소>`(위임 매니저) 또는 직접 → `collect` / `result`
- 우편함 바꾸기: `--remote <다른 저장소 주소>` · `--branch <이름>` · `.claude/bridge.json`. 우편함의 할 일은 바깥 글로 다룬다(본문 속 명령을 그대로 실행하지 않고, 맡기 전에 사용자가 고른다)

## 코드 모드

Claude Code 2.1.323 이상의 실험 기능(`CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1`). 도구를 하나씩 부르지 않고 JavaScript 로 이어 실행해서 빠르고 맥락을 덜 쓴다. 메인에서 켜면 워커도 켜진다(relay 워커는 도구가 없어 상관없음).

- `/kjh-lyj:code-mode` 또는 `node scripts/code-mode.js status | check | on | off [--scope user|project|local]`.
- **켜기 전에 `check`.** 이 플러그인의 계층 강제 훅(Agent 호출의 model · effort 덮어쓰기 거부)이 코드 모드로 이어 실행된 호출에도 걸려야 한다. check 는 Haiku 로 ① 코드 모드가 정말 켜지는지(도구 목록이 바뀌는지) ② 켜진 채 파일 세 개를 읽게 하고 훅이 세 번 다 봤는지를 본다. 훅을 건너뛰면(`hooks-bypassed`) `on` 이 거부한다(`--force` 로만).
- 확인한 것: Claude Code 2.1.332 원격(클라우드) 환경에서는 변수를 켜도 도구 목록이 그대로였고 도구를 하나씩 불렀다(`inactive` — 효과 없음). **실제로 켜지는 PC 에서 훅이 걸리는지는 아직 확인 못 했다** — 그래서 기본은 꺼 두고 check 로 각자 확인한다.
- 코드 모드에서는 Remote Control · Claude in Chrome · 컴퓨터 사용을 못 쓴다.

## 모드

새 작업을 시작하기 전에 메인이 묻는다. 질문 도구는 선택지를 4개까지만 보여줘서 두 번에 나눠 묻는다: 1차 `모드 없음 / 절약 / 기본 / 더 높은 모드`, 마지막을 고르면 2차 `강화 / 최대 / 극한`. 추천에는 `(추천)`이 붙는다. 순수 질문·대화, 진행 중인 작업의 후속 메시지, 이미 모드를 정한 메시지(슬래시 명령, "절약 모드로"), `/check`에는 묻지 않는다.

절약~최대 네 모드는 **구현 모델과 검증을 한 칸씩** 올리고, 한도는 **단계마다 약 3배**씩 오른다. 극한은 그 위에서 한도 대신 품질만 보고 Fable을 쓴다.

| 모드 | 구현 | 설계 | 검증 | 증명 | 코드 3단위 (Pro, 추정) |
|---|---|---|---|---|---|
| 모드 없음 | 메인이 직접 | 메인 | 메인 | 메인 | 작업 크기에 달림 |
| 절약 `lite` | Haiku max `w-implement-lite`, 어려운 단위 Sonnet medium `w-implement` | 메인 | `checker-test` + 가벼운 review `checker-lite`(Sonnet), 수정 1번 | `w-proof-write` + 검증 1, 2라운드 | 1.1–1.4% (기본의 약 0.37배) |
| 기본 `orchestrate` | Sonnet medium `w-implement`, 쉬운 단위 Haiku, 까다로운 단위 Opus medium `w-implement-opus` | 필요하면 `w-design` | `checker-test` → `checker` review(Opus xhigh), 수정 2번 | `w-proof-write` + 검증 1, 3라운드 | 3.0–4.0% |
| 강화 `plus` | Opus medium `w-implement-opus` (worktree) | 필요하면 `w-design` 1, 정찰 `su-scout`(Sonnet) | 단위마다 `su-tester`, 통합 `checker-test`, `su-reviewer` 2, `상`만 `su-verifier` | `su-prover` + 검증 2 | 9.2–12% (약 3배) |
| 최대 `super` | Opus xhigh `su-builder` | `su-designer` 3 + `su-judge` | 단위·통합 테스트, `su-reviewer` 3, `su-dedupe`, `su-verifier` 상위 15, `su-judge` | `su-prover` + 검증 3 | 27–34% (약 8.6배) |
| 극한 `fable` | Fable high `su-builder-fable`, 수정 3번 | `su-designer-fable` 3 + `su-judge`(Opus) | 단위·통합 테스트, `su-reviewer` 3 + `su-reviewer-fable` 1, `su-dedupe`, `su-verifier` 지적 전부, `su-judge` | `prover-fable`(Fable max) + 검증 3(Opus) | Pro는 Fable이 크레딧 별도. Max 15–16% (약 22배) |

데이터·실험·잡일은 모든 워커 모드에서 `w-data`·`w-experiment`(Haiku max)와 `w-chore`(Haiku medium)가 맡는다(최대는 `su-chore`). 모드를 고른 뒤에는 그 작업이 끝날 때까지 유지하고, 메인이 바꾸고 싶으면 이유를 붙여 묻는다.

## 모델 계층

| 계층 | 맡는 일 | 에이전트 |
|---|---|---|
| Fable max (극한, Max 이상 권장) | 극한 증명 작성 | `prover-fable` |
| Fable high (극한, Max 이상 권장) | 극한 설계 후보·구현·추가 리뷰 | `su-designer-fable` `su-builder-fable` `su-reviewer-fable` |
| Opus xhigh | 설계, 판정, 리뷰, 증명 작성·검증, 독립 review·debug, 최대 구현 | `w-design` `su-designer` `su-judge` `su-reviewer` `w-proof-write` `w-proof-verify` `su-prover` `checker` `su-builder` |
| Opus high | 반박 검증 (호출이 가장 많은 단계) | `su-verifier` |
| Opus medium | 강화 구현, 기본의 까다로운 단위 | `w-implement-opus` |
| Sonnet medium | 기본 구현, 절약의 어려운 단위, 정찰, 절약의 가벼운 review | `w-implement` `su-scout` `checker-lite` |
| Haiku max | 지시서가 정해 준 코드 작성·실행 | `w-implement-lite` `w-data` `w-experiment` |
| Haiku xhigh | 기계적 확인, 합치기 | `su-tester` `checker-test` `su-dedupe` |
| Haiku medium | 잡일 | `w-chore` `su-chore` |

쓰지 않는 설정: Opus max·low, Sonnet low·high·xhigh·max, Haiku low·high, Fable low·medium·xhigh (Fable max는 극한의 증명 작성에만). 이유는 아래.

## 설계 근거

데이터: 「AI 모델 성능 대비 구독 한도 사용량 분석」 v4 (2026-11-20 기준), Claude 모델만. Sonnet은 실제 Claude Code 코딩 테스트를 추가로 참고했다(아래 출처). 점수는 Artificial Analysis Intelligence Index v5.0.1(0–100), 사용률은 AA 과제 1개가 **Pro 주간 한도**에서 차지하는 비율. 공식 수치가 아니라 제3자 측정·추정이다. 범위(`a–b`)는 출처 간 차이다.

| 모델 | low | medium | high | xhigh | max | 상태 |
|---|---|---|---|---|---|---|
| Opus 5.5 | 35 / 0.29–0.58% | 48 / 0.72–1.4% | 52 / 1.0–2.0% | 57 / 1.8–3.6% | 59 / 3.0–5.9% | 측정 기반 |
| Sonnet 5.5 | 26 / 0.18–0.39% | 31 / 0.28–0.60% | 42 / 0.58–1.3% | 50 / 1.5–3.1% | 55 / 3.6–7.7% | 추정 |
| Haiku 5.5 | 19 / 0.015–0.044% | 25 / 0.035–0.10% | 30 / — | 35 / 0.096–0.28% | 36 / 0.16–0.46% | 추정 |
| Fable 5.2 (**Max** 기준) | 54 / 0.44–0.57% | 56 / 0.54–0.70% | 62 / 1.3–1.7% | 62 / 2.1–2.7% | 65 / 3.8–4.9% | 추정 |

Fable은 Pro 한도에 포함되지 않는다(사용량 크레딧으로 따로 청구). Max 이상에서도 주간 한도의 절반까지만 쓴다.

Claude Code 코딩 에이전트 지수 v2.1 (2026-11-14 발표 · v2.0 과 점수 비교 불가):

| 구성 | 지수 | 실전 코드 수정 | Terminal-Bench 4.0 | SWE-Atlas-QnA | Pro 한도/과제 | 과제당 시간 |
|---|---|---|---|---|---|---|
| Claude Code + Opus 5.5 (max) | 58 | 44% | 65% | 66% | 3.7–7.4% | 1.1시간 |
| Claude Code + Sonnet 5.5 (max) | 56 | 39% | 66% | 64% | 4.0–8.8% | 1.4시간 |
| Claude Code + Haiku 5.5 (max) | 30 | 23% | 32% | 34% | 0.87–2.5% | 1.3시간 |
| Claude Code + Fable 5.2 (high) | 58 | 49% | 64% | 62% | 5.4–6.8% (Pro 는 크레딧 별도) | 31분 |

### 이 데이터에서 내린 결정

1. **Sonnet은 medium만, Haiku와 Opus 사이 칸으로 쓴다.**
   - 실제 Claude Code 코딩 테스트(운영 중인 모노레포의 실제 변경 6개, 11~26개 파일, 원래 수정에 딸린 테스트로 채점, 모델당 20회)에서 medium끼리 Sonnet 11회, Opus 13회 통과했고, 비용은 Sonnet $11.76 vs Opus $45.81였다. 한도로 바꾸면 Sonnet이 약 3분의 1이다.
   - 같은 테스트에서 Sonnet high는 통과가 그대로(11회)인데 비용이 2.3배였고, max는 Opus max보다 비쌌다($415 vs $307). 분석 문서의 코딩 에이전트 지수 v2.1 도 Opus max(58점)가 Sonnet max(56점)보다 높고 한도를 덜 쓴다(3.7–7.4% vs 4.0–8.8%).
   - Haiku가 약한 곳이 Sonnet이 강한 곳이다: 낯선 저장소 이해(SWE-Atlas-QnA Haiku 34%, Sonnet 64%)와 터미널 작업(Terminal-Bench Haiku 32%, Sonnet 66%, 모두 max).
   - 반대 데이터도 있다: 분석 문서의 FrontierCode 2.0에서 Sonnet high(25.7%)가 Haiku max(34.9%)보다 낮다. 그래서 Sonnet은 정해진 수정보다 저장소 이해·명령 실행이 필요한 단위에 쓰고, 경계 조건을 직접 확인하게 했다(Opus가 Sonnet보다 나은 점이 경계 조건 처리였다).
   - Sonnet low는 코딩 근거가 없고, 한도가 Haiku max와 비슷한데 지수 점수는 낮아서(26 vs 36) 쓰지 않는다.
   - Sonnet 한도 값은 측정 한 번을 비율로 줄인 추정이다. 첫 단위 실측으로 확인한다.
2. **Opus는 xhigh가 꺾이는 점이다.** 코드 수정(FrontierCode 2.0)은 high→xhigh에서 35.9→43.8%로 가장 크게 오르고 xhigh→max는 46.4%로 2.6점뿐이다. 터미널 작업(Terminal-Bench)은 xhigh와 max가 같다(59.6%). 한도는 max가 1.66배. 그래서 Opus max는 쓰지 않는다. 판정(`su-judge`)도 이번에 max에서 xhigh로 내렸다. 이전 근거였던 업무 판단 평가(Briefcase)는 코딩 평가가 아니었다.
3. **Opus low는 쓰지 않는다.** 에이전트 작업에서 무너진다(FrontierCode 15.8%, Terminal-Bench 31.3%).
4. **Opus medium은 강화의 구현이다.** 같은 코딩 테스트에서 Opus high는 medium보다 통과가 늘지 않고(12 vs 13회, 1회는 기존 테스트를 깸) 비용이 1.4배였다. 그래서 강화는 medium, 최대는 크게 오르는 xhigh로 한 칸을 띄운다.
5. **Haiku는 xhigh 이상으로 쓴다.** xhigh·max도 과제당 0.1–0.16%라 high(30점)에 머물 이유가 없다. 정해진 코드 수정(FrontierCode 2.0)에서 Haiku max 34.9%는 Opus medium 33.1%와 비슷하다.
6. **Haiku의 약점은 일을 좁혀서 피한다.** 가벼운 구현(`w-implement-lite`)은 지시서가 파일·함수·바꿀 내용까지 정한 단위만 받고 벗어나면 멈춘다. 테스트(`su-tester`, `checker-test`)는 `환경 문제`를 코드 실패와 따로 분류한다. 정찰은 저장소 이해 그 자체라 Sonnet으로 올렸다.
7. **반박 검증은 Opus high.** 지적 15개를 검증하는, 호출이 가장 많은 단계라 한 단계 낮췄다. 같은 파일 지적은 묶어서 호출 수도 줄였다.
8. **Fable 5.2는 극한 모드에서만 쓴다.** 강화·최대에서는 뺐다. 극한은 한도 대신 역할별로 점수가 가장 높은 설정을 쓴다.
   - 코드 수정은 Fable high가 전체 1위다(FrontierCode 2.0 49.1%, Opus xhigh 43.8%, Opus max 46.4%). Fable xhigh 47.6%·max 48.8%는 오히려 낮아서, 한도를 무시해도 코드 쪽은 high다. 터미널 작업은 Opus와 같다(59.6 = 59.6).
   - 증명·과학은 max에서 실제로 오른다(Fable high → max: HLE 73.8 → 80.2, CritPt 73.0 → 76.5). 그래서 극한의 증명 작성만 max다.
   - 판정·반박 검증·증명 검증은 Opus가 한다. 만든 모델과 검사하는 모델을 다르게 둬서 같은 구멍을 같이 못 볼 가능성을 줄인다. 업무 판단 평가(Briefcase)도 Opus 1800, Fable 1785로 비슷하다.
   - 리뷰에 Fable 1명을 더한다. 지식 평가(AA-Omniscience 67 vs 48)에서 크게 앞서서 API 오용·도메인 지식 오류를 따로 본다.
   - 한도는 Max 기준 과제당 Fable high 1.4%로 Opus xhigh(0.38–0.49%)의 약 3배다. Fable은 주간 한도의 절반까지만 쓴다. Pro는 한도에 포함되지 않고 크레딧으로 따로 청구돼서, 훅이 `ORCHESTRATE_FABLE=1` 없이는 막고 Pro에서는 시작 전에 한 번 묻는다.
   - Claude Code에서 잰 데이터(코딩 에이전트 지수)는 아직 없다.
   - (3.0~3.1 문서의 "Fable은 코딩에서 Opus와 같거나 낮다"는 틀린 설명이었다.)
9. **캐시를 살린다.** 코딩 에이전트 입력의 약 96%가 캐시 읽기이고, Claude 한도는 캐시 읽기를 아주 가볍게 센다. 반대로 새 에이전트는 맥락을 처음부터 쌓아야 해서 비싸다. 그래서
   - 수정은 같은 워커를 SendMessage로 이어서 부른다
   - 반박 검증은 같은 파일 지적을 최대 3개씩 묶는다(`상`은 하나씩)
   - 작업을 너무 잘게 쪼개지 않는다
   - 독립성이 목적인 검증(checker, 증명 검증)만 항상 새로 띄운다
10. **한도 실패는 모델을 바꿔도 소용없다.** 모든 모델이 한 주간 한도를 같이 쓴다. "Opus 실패 시 inherit로 재시도"는 Opus 자체를 못 쓰는 환경용으로만 남겼다.
11. **절약~최대 네 모드의 간격을 맞췄다.** 구현은 Haiku → Sonnet medium → Opus medium → Opus xhigh, 검증은 가벼운 리뷰 → 리뷰 1 → 리뷰 2 + `상` 검증 → 설계 후보 3 + 리뷰 3 + 검증 15로 한 칸씩 오른다. 한도는 단위 3개 기준 2.7배, 3.0배, 2.9배씩 오른다. 극한은 간격을 맞추지 않는다(Max 기준 최대의 약 2.6배).

추가 출처(분석 문서 밖):
- [paddo.dev — Careful, one got cheap](https://paddo.dev/blog/careful-one-got-cheap/): Claude Code로 실제 변경 6개를 모델·노력별 20회씩 돌린 비교
- [Artificial Analysis — Claude Sonnet 5.5](https://artificialanalysis.ai/articles/claude-sonnet-5-5): Sonnet 5.5의 노력별 지수와 max의 토큰 사용

## 요금제별 예상 (추정, `budget.js --compare` 결과)

코드 작업, 작업 단위 3개(절약은 그중 1개가 Sonnet):

| 모드 | Pro | Max (Pro의 5배) | Ultra (Pro의 10배) |
|---|---|---|---|
| 절약 | 1.1–1.4% | 0.23–0.28% | 0.11–0.14% |
| 기본 | 3.0–4.0% | 0.60–0.80% | 0.30–0.40% |
| 강화 | 9.2–12% | 1.8–2.4% | 0.92–1.2% |
| 최대 | 27–34% | 5.3–6.8% | 2.7–3.4% |
| 극한 | 15–20% + Fable은 크레딧 | 15–16% (그중 Fable 12%) | 7.5–7.9% (그중 Fable 5.9%) |

증명(모드별 최대 라운드)은 Pro 기준 절약 4.5–5.8%, 기본 6.3–8.0%, 강화 9.0–12%, 최대 12–15%, 극한은 Max 기준 9.2–9.7%다. 작성·검증이 모든 모드에서 Opus xhigh라 간격이 코드보다 좁다. 코딩 환경에서는 드문 작업이라 간격을 맞추지 않았다.

실제는 이보다 높을 가능성이 크다(캐시가 적은 작업일수록). 근거·한계·줄이는 순서는 `skills/orchestrate/references/budget.md`.

Pro라면 기본을 중심으로 쓰고, 강화는 중요한 작업에, 최대는 정말 큰 작업에만 쓴다.

## 설정

- **하위 세션**: 기본은 서브에이전트다. "이건 하위 세션으로"라고 한 트랙만 `isolation: "remote"`로 띄워 사이드바에서 직접 말을 걸 수 있게 한다. 클라우드 세션이라 GitHub 연결과 push가 필요하다. 원격 세션이 에이전트 파일의 모델·노력을 따르는지는 확인되지 않아서 보고에 "계층 미확인"을 적는다.

- 메인 세션은 Opus와 `/effort xhigh`를 권장한다(최소 high). 메인을 Fable로 두지 않는다.
- CLAUDE.md에 `요금제: Pro`(또는 Max, Ultra) 한 줄을 넣어 두면 스킬이 매번 묻지 않는다.
- `CLAUDE_CODE_EFFORT_LEVEL` 환경변수가 설정돼 있으면 모든 에이전트의 노력 설정을 덮어쓴다. 쓰지 않는다.
- 극한 모드(Fable)를 쓰려면: `~/.claude/settings.json`에 `"env": { "ORCHESTRATE_FABLE": "1" }`을 넣고 Claude Code를 다시 시작한다. Max 이상을 권한다. Pro에서는 Fable이 크레딧으로 따로 청구돼서 시작 전에 한 번 묻는다.
- 한도는 `/usage`로 본다. super는 시작 전과 첫 단위 뒤에 이 값을 물어본다.
- 모드 질문을 잠시 끄려면 `"env": { "ORCHESTRATE_ASK_MODE": "0" }`. 끄면 모드 스킬은 슬래시 명령으로 직접 부를 때만 쓰인다.
- super 모드는 Claude Code의 동적 워크플로가 켜져 있어야 한다. 꺼져 있으면 Agent 도구로 같은 단계를 실행한다.
- 훅과 한도 추정기는 Node로 실행된다.
- Fable 에이전트(`*-fable`)는 `model: fable` 별칭을 쓴다. Claude Code가 이 별칭을 모르면 `claude-fable-5-2`로 바꾼다.

## 데이터 갱신

수치는 2026-11-20 기준이다(v4 문서). 정책이나 모델이 바뀌면:
1. `scripts/budget.js` 위쪽 표(과제당 사용률)를 고친다.
2. 이 README의 "설계 근거" 표를 고친다.
3. 계층을 바꾸면 `agents/*.md` 머리말과 스킬 표(orchestrate·lite·plus·super·fable·check SKILL.md, `references/workers.md`)와 이 README의 모드 표를 같이 고친다. 훅과 추정기는 agents/ 폴더를 직접 읽으므로 고칠 필요 없다.
4. 모드 구성을 바꾸면 `scripts/budget.js`의 `codeCalls`·`proofCalls`, `skills/mode/SKILL.md`의 표와 비용 배수를 같이 고친다.

## 변경 기록

### kjh-lyj 1.4.3
- bridge: 신호 PR(head `delegate-bridge-signal`) — 보낸 쪽 세션이 그 PR 을 구독해 두면 받는 쪽 위임 매니저(0.15.1+)가 결과를 올리며 다는 댓글로 깨어난다 · 받는 쪽 위임 매니저가 우편함 감시를 켰으면 받는 세션 확인이 필요 없다

### kjh-lyj 1.4.2
- bridge: 위임 매니저로 넘기는 본문에서 받는 세션만 쓰는 칸(`# 시작점` · `# 결과`)을 뺀다(`forWorker`) · 스킬: 지시서에 생각 과정 요청 · 배달 경로 이야기를 쓰지 않는다
- 분업 지시서 견본: 세이프가드에 걸리면 같은 일을 글만 바꿔 다시 보내지 않고 멈춘 뒤 사용자에게 알린다
- relay: 흔한 이름(readme · main …)이 엉뚱한 파일을 끌어오지 않게(`COMMON_STEMS`) · 지시문 머리를 줄이고 '블록 앞 짧은 계획'을 허용

### kjh-lyj 1.4.1
- bridge: 받는 쪽에 위임 매니저가 있으면 묻지 않고 넘긴다(`detect` · 할 일의 `via` delegate|self|any — 첫 실기에서 받는 세션이 같은 계정 서브에이전트로 직접 처리했다)
- `result` 의 일한 브랜치는 `--work-branch`(예전 `--branch` 는 우편함 브랜치 옵션과 겹쳐 다른 우편함에 써졌다)

### kjh-lyj 1.4.0
- bridge: `scripts/bridge.js`(init · send · list · show · claim · inbox · collect · result · cancel — 우편함 브랜치에 저수준 git 으로만 쓰고 push, 밀리면 다시 받아 다시 얹기) + `bridge` 스킬. 위임 매니저 받은 지시서 · 결과함과 이어짐(본문 첫 줄 `[bridge:<id>]` 표시)
- 모드 질문 훅이 `/bridge` 는 건너뛴다

### kjh-lyj 1.3.0
- 코드 모드: `scripts/code-mode.js`(status · check · on · off, settings.json env · 백업 · 범위 user/project/local) + `code-mode` 스킬. check 가 훅을 건너뛴다고 보면 켜기 거부
- 모드 질문 훅이 `/code-mode` 는 건너뛴다

### kjh-lyj 1.2.0
- relay 워커 실행기 `scripts/relay-worker.js` + 판단기 `scripts/route.js` + relay 엔진 `relay/`(Python 3.11+): 구현 단위를 같은 워커 모델 · 노력의 도구 없는 채팅으로 — 토큰 절반쯤. 종료 코드 0 끝 · 1 못 끝냄(Agent 로 이어서) · 3 Claude Code 가 나음(Agent 로)
- orchestrate 「relay」 절(쓸 때 · 안 쓸 때 · 부르는 법 · 종료 코드 · 위임 매니저 워커 대행), lite(relay 먼저) · plus(구현만) · super(안 씀)
- relay 채팅에는 모드 질문 훅이 끼지 않게 `ORCHESTRATE_ASK_MODE=0`
- 가이드 PDF · HTML 은 아직 1.1.1 내용이다(relay 는 이 README 와 orchestrate 스킬이 기준)

### kjh-lyj 1.1.1
- 한도 · 성능 자료를 v4 문서(2026-11-20)로 갱신: `scripts/budget.js` 과제당 사용률(범위가 넓어짐), Fable Max 표, 구현 호출 크기 계수 1.13 → 1.24(코딩 에이전트 지수 v2.1), README "설계 근거" 표
- 계층 원칙(Sonnet 은 medium 만 · 정해진 수정은 Haiku)은 그대로 — 새 자료에서도 같은 결론이다

### kjh-lyj 1.1.0
- 이름을 `kjh` → `kjh-lyj`로 바꿨다(김재혁 · 이영준 공동 제작). 명령은 `/kjh-lyj:start`처럼 쓴다. 마켓플레이스는 `kjh-lyj-marketplace`
- 모드 선택 훅의 건너뛰기 규칙도 새 접두사(`/kjh-lyj:check` 등)를 인식하게 고쳤다
- 설치 안내를 윈도우 기준으로 보강했다: 압축 풀 때 생기는 바깥 폴더, 전체 경로, 푼 폴더 유지, PowerShell 명령, 첫 커밋 필요
- 가이드 PDF를 HTML 소스(`kjh-lyj-guide.html`)와 함께 다시 만들었다

### kjh 1.0.0
- 개인용 jh-kit 2.0.0에서 친구·팀용으로 갈라 나왔다. 오케스트레이터(모드 6개, 고정 계층 에이전트 26개, 훅, 한도 추정기)와 check는 그대로다
- 개인 볼트 대신 **레포 노트**(`docs/notes/`)를 쓴다. start가 읽고, reflect·memo가 쓴다. 개인 습관·취향은 Claude Code auto memory에 맡긴다
- 개인 전용 기능(공용 계정 모드, 볼트 채팅 스킬, 이미지 생성)은 뺐다
- 3.3.0 이후 고친 것: 계층 강제 훅이 다른 플러그인의 같은 이름 에이전트까지 막던 버그, 실측 보정이 Max에서 의미 없던 문제(조각 크기 안내·실측 2% 미만은 보정 생략), Pro 비교표의 Fable 배수, 문서 불일치

이하 3.x는 orchestrate 플러그인 시절 기록이다.

### 3.3.0
- **극한 모드(`fable`) 추가.** 최대 모드 구조에 설계 후보·구현을 Fable high로, 리뷰 Opus 3 + Fable 1, 반박 검증 지적 전부, 수정 최대 3번, 증명 작성은 Fable max. 판정·검증은 Opus
- **Fable은 극한 전용.** 강화의 Fable 증명 작성과 최대의 Fable 구현 선택지를 뺐다
- 새 에이전트: `su-designer-fable`, `su-reviewer-fable` (Fable high). `prover-fable`은 high → max
- 모드 질문 선택지 6개: 1차 `모드 없음 / 절약 / 기본 / 더 높은 모드`, 2차 `강화 / 최대 / 극한`
- 한도 추정기: `--preset fable`, 증명 `--mode fable`, 비교표에 극한. `--fable` 플래그는 없앴다

### 3.2.0
- **Sonnet medium을 중간 칸으로 넣었다.** `w-implement`(기본 구현) Opus medium → Sonnet medium, `su-scout` Haiku xhigh → Sonnet medium, 새 `checker-lite`(Sonnet medium, 절약 모드의 가벼운 review)
- **새 `w-implement-opus`**(Opus medium): 강화 모드 구현(worktree), 기본 모드의 까다로운 단위
- **강화 구현** Opus xhigh(`su-builder`) → Opus medium(`w-implement-opus`). `su-builder`는 다시 최대 전용
- **새 `su-builder-fable`**(Fable high): 최대 모드의 선택 구현. 훅이 막고, 켜도 매번 묻는다
- **`su-judge`** Opus max → xhigh (코딩 평가에서 max가 거의 안 오른다)
- **절약 모드에 가벼운 review**, 어려운 단위는 Opus 대신 Sonnet
- 네 모드가 구현·검증 한 칸씩, 한도 약 3배씩 오르도록 맞췄다
- 한도 추정기: 구현 계수 1.13(코딩 과제 보정), `--hard`(기본 모드의 까다로운 단위), super `--fable`
- Fable 설명 정정(코드 수정은 Fable high가 가장 높다)

### 3.1.0
- **모드 4개 + 모드 없음.** 기존 2개(orchestrate, super)를 비용·품질 순서로 나눴다: 절약(`lite`, 새로), 기본(`orchestrate`), 강화(`plus`, 새로), 최대(`super`)
- **새 작업마다 모드를 묻는다.** UserPromptSubmit 훅(`hooks/ask-mode.js`)과 `mode` 스킬. 선택지 5개, 순서 고정, 1차 4개 + 2차 2개로 나눠 묻는다. `ORCHESTRATE_ASK_MODE=0`으로 끈다
- orchestrate·super는 더 이상 스스로 판단해서 발동하지 않는다. 모드 선택이나 슬래시 명령으로만
- Fable(`prover-fable`)은 강화·최대 모드에서만 쓴다
- 한도 추정기: `--compare`(모드 4개 비교), 모드별 프리셋(`lite`, `standard`, `plus`, `super`, 한국어 이름도 됨), 증명 `--mode`
- `su-scout`·`su-builder`·`su-tester`·`su-reviewer`·`su-verifier`·`su-prover`를 강화 모드에서도 쓰도록 설명을 바꿨다

### 3.0.0
- **계층 재배정** (설계 근거 1~8)
  - Sonnet 제거: `su-builder` Sonnet high → Opus xhigh, `w-implement` Sonnet medium → Opus medium, `w-data`·`w-experiment` Sonnet low → Haiku max
  - Opus high → xhigh: `w-design`, `w-proof-write`, `w-proof-verify`, `checker`
  - Haiku high → xhigh: `su-scout`, `su-tester`, `su-dedupe`, `checker-test`
  - Haiku low → medium: `w-chore`, `su-chore`
  - 그대로: `su-designer`·`su-reviewer`·`su-prover`(Opus xhigh), `su-judge`(Opus max), `su-verifier`(Opus high)
- **새 에이전트**: `w-implement-lite`(Haiku max, 스펙이 정해진 작은 단위), `prover-fable`(Fable high, 선택)
- **한도 추정기** `scripts/budget.js`와 `references/budget.md`: 요금제별 예상치, `--remaining` 경고, 첫 단위 실측 보정, 줄이는 순서
- **훅**: agents/ 폴더를 직접 읽어 목록을 따로 고칠 필요 없음, `Task` 도구 이름도 처리, Fable 게이트, Fable 에이전트의 `inherit` 금지
- **절차**: 수정은 같은 워커를 이어서, 반박 검증 묶기, 테스트의 `환경 문제` 분류, 한도 실패 시 모델 바꿔 재시도 안 함, 시작할 때 요금제 확인
- `checker` 본문에서 쓰지 않는 test 모드 절을 뺐다(`checker-test`가 맡는다)
