# 스킬 서랍

폴더 구조 그대로 카테고리 트리가 되는 Claude 스킬·플러그인 카탈로그입니다. DB 없이 정적 사이트로 동작합니다. GitHub 로그인은 `login-worker/`(Cloudflare Worker) 한 곳만 서버를 씁니다.

## 항목 추가하는 법
- `catalog/` 아래에 폴더를 만들면 카테고리, 그 안에 `SKILL.md`(스킬) 또는 `.claude-plugin/plugin.json`(플러그인)이 있는 폴더는 항목이 됩니다.
- 항목 폴더에 `meta.json`(선택)을 두면 카드에 표시됩니다: `{"author":"이름","tags":["태그"],"prompt":"예시 요청","title":"표시 이름"}`
- 카테고리 설명은 폴더에 `_category.json`: `{"description":"설명"}`
- `SKILL.md` 상단의 name, description은 한 줄로 써 주세요.

## 실행·배포
1. `catalog.config.json`의 `repo`(예: `내조직/저장소`), `marketplace`, `owner`를 실제 값으로 바꿉니다.
2. `npm run build` → `public/catalog.json`과 `.claude-plugin/marketplace.json`이 생성됩니다. **`.claude-plugin/marketplace.json`은 저장소에 커밋해야** Claude Code에서 `/plugin marketplace add`가 동작합니다.
3. 미리보기: `npm run dev` / 배포: 저장소를 Vercel에 연결(설정은 `vercel.json`에 있음).
