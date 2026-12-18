# 스킬 서랍 (skill-market) 작업 안내

이 저장소는 Claude 스킬·플러그인 카탈로그 사이트입니다. GitHub 저장소가 원본이고, `main` 브랜치에 반영되면 GitHub Pages 배포 워크플로가 자동으로 다시 빌드해 사이트에 반영합니다. 사용자는 비개발자이므로 한국어로 쉽게 설명하세요.

## 기본 값
- 저장소: `junjun6318631-beep/skill-market` (브랜치 `main`)
- 마켓플레이스 이름: `skill-market` (설치 명령: `/plugin install 이름@skill-market`)
- 설정 파일: `catalog.config.json` (siteName, repo, branch, marketplace, owner)
- 사이트 주소: https://junjun6318631-beep.github.io/skill-market/ (GitHub Pages. `main`이 바뀌면 `.github/workflows/pages.yml`이 자동으로 다시 만듭니다. 예전 주소 https://skill-drawer.netlify.app 은 Netlify 무료 크레딧 소진으로 2026-12-18부터 배포가 멈춰 있습니다.)

## 폴더 구조와 규칙
- `catalog/` 아래 폴더 = 카테고리. 한글 폴더 이름과 공백을 써도 됩니다.
- 스킬 항목: 폴더 안에 `SKILL.md`가 있으면 항목입니다. 맨 위 `---` 사이의 `name`, `description`은 반드시 한 줄로 씁니다.
- 플러그인 항목: 폴더 안에 `.claude-plugin/plugin.json`이 있으면 항목입니다. 필드는 `name`, `description`, `version`, `author.name`을 씁니다. `name`은 항상 폴더/마켓플레이스 항목 이름과 같게 유지합니다.
- 항목 폴더의 `meta.json`(선택)은 카드에 표시됩니다: `{"title":"표시 이름","author":"이름","tags":["태그"],"prompt":"예시 요청"}`
- 카테고리 설명은 해당 폴더의 `_category.json`: `{"description":"설명"}`
- 사이트 화면은 `public/index.html` 한 파일입니다. 필요하면 직접 수정합니다.

## 변경하는 순서 (항목 추가, 수정, 삭제 모두 동일)
1. `catalog/` 또는 `catalog.config.json`을 수정합니다.
2. 반드시 `node build.mjs`를 실행합니다. 아래 두 파일이 새로 만들어집니다.
   - `public/catalog.json`
   - `.claude-plugin/marketplace.json`
3. 위 두 생성 파일은 직접 편집하지 말고, 빌드 결과를 그대로 커밋합니다. 특히 `.claude-plugin/marketplace.json`이 커밋되어야 `/plugin marketplace add`가 동작합니다.
4. 무엇이 바뀌었는지 사용자에게 한두 문장으로 요약해 보여주고 확인을 받은 뒤 commit & push 합니다. `main`에 바로 push할 수 있으면 `main`에 push하고, 그럴 수 없는 환경(클라우드 세션 등)이면 새 브랜치에 push한 뒤 Pull Request를 만들어 사용자에게 병합(Merge)을 안내합니다.
5. `main`에 반영되면 GitHub Pages로 자동 배포됩니다. 몇 분 뒤 사이트에서 확인하도록 안내합니다.

## 다른 사람이 올리는 방법 (올리기 양식)
- 사이트 오른쪽 위 **＋ 올리기** 버튼 → GitHub 이슈 양식(`.github/ISSUE_TEMPLATE/submit.yml`)이 열립니다.
- 제출되면 `.github/workflows/submit.yml`이 실행되어 Claude가 검토하고, 카테고리를 골라(없으면 새로 만들어) `catalog/`에 넣은 뒤 `main`에 올리고 이슈에 결과를 댓글로 남깁니다.
- 첨부한 zip 파일은 자동 처리 중에 저장소 밖 임시 폴더에 풀려서 Claude가 검토합니다. Claude는 검토·파일 정리·커밋만 하고, main에 올리기·댓글·글 닫기는 워크플로가 합니다. 제출 글에 댓글을 달거나 본문을 고치면 다시 처리됩니다.
- 제출 때 첨부한 원본 파일은 `originals/issue-<번호>/`에 그대로 보관되고, 그 항목의 `meta.json`에 `"originals"` 목록으로 적혀 카드에 "제출된 원본 파일" 링크로 나옵니다. 예전 제출의 원본을 나중에 보관하려면 Actions 탭의 "원본 파일 보관" 워크플로를 제출 글 번호로 실행합니다.
- 카드의 "파일 내려받기 (.zip)"는 빌드할 때 항목 폴더를 압축해 `public/downloads/`에 만듭니다(커밋하지 않음).
- 각 항목의 `meta.json`에는 올린 사람의 GitHub 아이디(`"owner"`), 올라온 날(`"added"`), 업데이트한 날(`"updated"`)이 워크플로에서 자동으로 적힙니다.
- 올릴 수 있는 사람은 `.github/submitters.txt`에 적힌 GitHub 아이디뿐입니다. 사람을 추가하려면 이 파일에 한 줄 추가합니다.
- 동작하려면 저장소 Settings → Secrets and variables → Actions에 `CLAUDE_CODE_OAUTH_TOKEN`이 있어야 합니다.

## 업데이트 (올린 사람만)
- 사이트 위쪽 **업데이트** 버튼 → GitHub 아이디를 적으면 그 계정으로 올린 항목이 나오고, 고르면 업데이트 양식(`.github/ISSUE_TEMPLATE/update.yml`, 라벨 `업데이트`)이 항목 경로가 채워진 채로 열립니다. 항목 상세 화면의 "이 항목 업데이트하기"도 같은 양식을 엽니다.
- 같은 워크플로(`submit.yml`)가 처리합니다. 제출(또는 댓글)한 GitHub 계정이 그 항목 `meta.json`의 `owner`이거나 저장소 주인일 때만 진행합니다. 사이트에서 아이디를 적는 건 목록을 보여 주는 용도이고, 실제 본인 확인은 GitHub 로그인으로 합니다.
- 업데이트는 고른 항목 폴더만 바꿉니다(카테고리·폴더 이름 유지, 다른 곳 변경은 되돌림). 플러그인 버전이 그대로면 마지막 자리를 1 올립니다. 원본 파일은 `originals/issue-<번호>/`에 추가로 보관됩니다.

## GitHub 로그인
- 사이트 오른쪽 위 **로그인** 버튼으로 GitHub 계정 로그인을 합니다. 로그인하면 위쪽에 `@아이디`가 보이고, 누르면 그 계정으로 올린 항목과 업데이트 버튼, 로그아웃이 나옵니다. 항목 상세의 업데이트 안내는 올린 사람(또는 저장소 주인)에게만 보입니다.
- 사이트의 **＋ 올리기**는 로그인한 사람만 쓸 수 있습니다. 로그인 안 한 채 누르면 GitHub 로그인으로 보냅니다. 단, `loginApi`가 비어 있으면(로그인 서버 설정 전) 예전처럼 바로 열립니다. GitHub 이슈 양식으로 직접 올리는 길은 막지 않습니다.
- 그 밖의 로그인은 화면 편의용입니다. 실제로 올리기·업데이트할 수 있는지는 지금처럼 GitHub 이슈를 낸 계정으로 워크플로가 확인합니다. 사이트는 GitHub 아이디·이름·사진만 받아 그 브라우저에 기억하고, 권한(scope)은 요청하지 않습니다.
- GitHub의 코드→토큰 교환에는 비밀값이 필요해서 `login-worker/`(Cloudflare Worker, 무료)가 그 단계만 맡습니다. 토큰은 사용자 정보를 읽은 뒤 바로 폐기합니다.
- 배포: `.github/workflows/login-worker.yml` ("로그인 서버 배포 (Cloudflare)"). 저장소 Secrets에 `GH_OAUTH_CLIENT_ID`, `GH_OAUTH_CLIENT_SECRET`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`가 있어야 하고, 배포가 끝나면 Worker 주소를 `catalog.config.json`의 `loginApi`에 적어 main에 올립니다. `loginApi`가 비어 있으면 로그인 버튼이 나오지 않습니다.
- GitHub OAuth App의 Authorization callback URL은 사이트 주소(`https://junjun6318631-beep.github.io/skill-market/`)와 같아야 합니다. 사이트 주소가 바뀌면 `login-worker/wrangler.toml`의 `SITE_URL`과 OAuth App 설정을 같이 바꿉니다.

## 주의
- 점(`.`)으로 시작하는 폴더(`.claude-plugin`)는 GitHub 웹의 드래그 업로드에서 빠지므로, 웹에서 올릴 일이 있다면 "Create new file"로 직접 만들게 안내합니다. git으로 push하면 문제없습니다.
- 비밀번호, 토큰, API 키 같은 민감한 내용은 저장소에 넣지 않습니다.
- 사이트와 저장소는 공개입니다. 비공개로 둬야 하는 내용은 올리지 않습니다.
