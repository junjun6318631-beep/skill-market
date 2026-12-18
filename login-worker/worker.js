// 스킬 서랍 GitHub 로그인 도우미 (Cloudflare Worker)
// GitHub 로그인은 마지막 단계(코드를 토큰으로 바꾸기)에 비밀값(client secret)이 필요해서
// 정적 사이트(GitHub Pages)만으로는 할 수 없습니다. 그 한 단계만 여기서 처리합니다.
//
//   GET  /login?state=...  → GitHub 로그인 화면으로 보냅니다. (권한은 공개 프로필만, scope 없음)
//   POST /session {code}   → 코드를 토큰으로 바꿔 GitHub 아이디·이름·사진만 돌려주고, 토큰은 바로 폐기합니다.
//
// 설정 (wrangler.toml / 배포 워크플로에서 넣음)
//   SITE_URL              사이트 주소. GitHub OAuth App의 Authorization callback URL과 같아야 합니다.
//   GITHUB_CLIENT_ID      OAuth App의 Client ID (공개 값)
//   GITHUB_CLIENT_SECRET  OAuth App의 Client secret (Worker 비밀값)

const UA = "skill-market-login";
const json = (body, status, headers) =>
  new Response(JSON.stringify(body), { status, headers: { ...headers, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    const site = env.SITE_URL;
    const origin = new URL(site).origin;
    const cors = { "Access-Control-Allow-Origin": origin, "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "Content-Type", "Access-Control-Max-Age": "86400", Vary: "Origin" };
    if (!env.GITHUB_CLIENT_ID || !env.GITHUB_CLIENT_SECRET) return json({ error: "not_configured" }, 500, cors);

    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });

    if (url.pathname === "/login" && req.method === "GET") {
      const state = url.searchParams.get("state") || "";
      if (!/^[A-Za-z0-9_-]{16,128}$/.test(state)) return new Response("잘못된 요청입니다.", { status: 400 });
      const to = new URL("https://github.com/login/oauth/authorize");
      to.searchParams.set("client_id", env.GITHUB_CLIENT_ID);
      to.searchParams.set("redirect_uri", site);
      to.searchParams.set("state", state);
      return Response.redirect(to.toString(), 302);
    }

    if (url.pathname === "/session" && req.method === "POST") {
      if (req.headers.get("Origin") !== origin) return json({ error: "origin" }, 403, cors);
      let code = "";
      try { ({ code } = await req.json()); } catch {}
      if (typeof code !== "string" || !/^[A-Za-z0-9_-]{8,128}$/.test(code)) return json({ error: "code" }, 400, cors);

      const tok = await fetch("https://github.com/login/oauth/access_token", {
        method: "POST",
        headers: { Accept: "application/json", "Content-Type": "application/json", "User-Agent": UA },
        body: JSON.stringify({ client_id: env.GITHUB_CLIENT_ID, client_secret: env.GITHUB_CLIENT_SECRET, code, redirect_uri: site }),
      }).then(r => r.json()).catch(() => ({}));
      const token = tok.access_token;
      if (!token) return json({ error: "exchange", detail: tok.error || "" }, 400, cors);

      const res = await fetch("https://api.github.com/user", {
        headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json", "User-Agent": UA },
      }).catch(() => null);
      const user = res && res.ok ? await res.json().catch(() => null) : null;

      // 토큰은 더 쓰지 않으므로 바로 폐기합니다. (실패해도 로그인은 계속)
      const revoke = fetch(`https://api.github.com/applications/${encodeURIComponent(env.GITHUB_CLIENT_ID)}/token`, {
        method: "DELETE",
        headers: { Authorization: "Basic " + btoa(`${env.GITHUB_CLIENT_ID}:${env.GITHUB_CLIENT_SECRET}`), Accept: "application/vnd.github+json", "Content-Type": "application/json", "User-Agent": UA },
        body: JSON.stringify({ access_token: token }),
      }).catch(() => {});
      if (ctx && ctx.waitUntil) ctx.waitUntil(revoke); else await revoke;

      if (!user || !user.login) return json({ error: "user" }, 502, cors);
      return json({ login: user.login, name: user.name || "", avatar: user.avatar_url || "" }, 200, cors);
    }

    return new Response("skill-market login", { status: 404 });
  },
};
