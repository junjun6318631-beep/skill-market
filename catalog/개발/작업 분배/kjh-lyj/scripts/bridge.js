#!/usr/bin/env node
'use strict';
/**
 * KJH-LYJ bridge — 서로 직접 닿지 않는 두 Claude Code 세션(예: 클라우드 세션 ↔ PC 의 로컬 세션)이
 * GitHub 저장소의 '우편함 브랜치'로 할 일(task)과 결과(result)를 주고받는다. 스킬: skills/bridge/SKILL.md
 *
 * 우편함 = 원격의 브랜치 하나(기본: 같은 저장소의 delegate-bridge). main · 코드 · 지금 브랜치 · 작업 폴더는 건드리지 않는다
 * (git 저수준 명령으로 임시 색인에서 커밋을 만들어 그 브랜치에만 push — 덮어쓰기(force) 없음, 밀리면 다시 받아 다시 얹는다).
 *   tasks/<id>.md    머리말(id · title · status · target · role · why · base · from · created · updated · by · job) + 본문(지시서)
 *   results/<id>.md  머리말(id · status · job · branch · stat · checks · merged) + 본문(요약)
 * status: pending → claimed → sent(위임 매니저로) → done | failed | merged | cancelled
 *
 * 사용(저장소 폴더 안에서, 또는 --repo 경로):
 *   node bridge.js init                                   우편함 브랜치가 없으면 만든다(README 한 장)
 *   node bridge.js send --title T --file spec.md [--target auto|code|relay|chat] [--role w-implement] [--why ..] [--base main] [--from 이름] [--via delegate|self|any]
 *                                                         via: delegate = 위임 매니저(부계정)로만 · self = 받는 세션이 직접 · any = 받는 쪽이 정함(기본 — 위임 매니저가 있으면 넘긴다)
 *   node bridge.js detect                                 이 PC 에 위임 매니저가 있나(받은 지시서 · 결과함 폴더)
 *   node bridge.js list [--status pending]                할 일 목록(JSON)
 *   node bridge.js show <id>                              할 일 + 결과
 *   node bridge.js claim <id> [--by 이름]                  받는 쪽이 맡음
 *   node bridge.js inbox <id> --cwd <저장소 절대 경로> [--inbox 폴더]   위임 매니저 받은 지시서로 넣기(→ sent)
 *   node bridge.js collect [--outbox 폴더]                 위임 매니저 결과함에서 이 우편함 작업의 결과를 거둬 results/ 에
 *   node bridge.js result <id> --status done|failed|merged [--file 요약.md] [--work-branch b] [--job j]   손으로 결과 쓰기
 *                                                         (--branch 는 늘 우편함 브랜치다 — 일한 브랜치는 --work-branch)
 *   node bridge.js cancel <id>
 * 공통: --remote <이름 또는 주소>(기본 origin — 다른 저장소 주소를 주면 그 저장소를 우편함으로) · --branch <이름>(기본 delegate-bridge)
 *       환경 변수 KJH_BRIDGE_REMOTE · KJH_BRIDGE_BRANCH 로도. 저장소의 .claude/bridge.json {"remote","branch"} 도 읽는다.
 * 출력: JSON 한 덩어리(stdout). 종료 코드 0 성공 · 1 오류 · 2 잘못 부름.
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { spawnSync } = require('child_process');

const STATUSES = ['pending', 'claimed', 'sent', 'done', 'failed', 'merged', 'cancelled'];
const TARGETS = ['auto', 'code', 'relay', 'chat'];
const MARK = (id) => `[bridge:${id}]`;

// 위임 매니저에 넘길 본문 — 일하는 모델(부계정 claude.ai 채팅일 수도)이 그대로 읽는다. 받는 세션만 쓰는 칸
// (# 시작점 · # 결과 — 위임 매니저가 작업 폴더 · 병합을 스스로 한다)은 뺀다. 코드 울타리 속 '#' 줄은 제목으로 안 본다.
const RECEIVER_ONLY = /^#\s*(시작점|결과)\s*$/;
function forWorker(body) {
  const out = [];
  let fence = false;
  let skip = false;
  for (const line of String(body || '').split('\n')) {
    if (/^\s*(```|~~~)/.test(line)) fence = !fence;
    else if (!fence && /^#\s/.test(line)) skip = RECEIVER_ONLY.test(line.trim());
    if (!skip) out.push(line);
  }
  return out.join('\n').replace(/\n{3,}/g, '\n\n').trim();
}

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const k = a.slice(2);
      const v = argv[i + 1] !== undefined && !argv[i + 1].startsWith('--') ? argv[++i] : true; // eslint-disable-line no-plusplus
      out[k] = v;
    } else out._.push(a);
  }
  return out;
}

class Fail extends Error { constructor(msg, code = 1) { super(msg); this.exitCode = code; } }

function gitRun(repo, args, { input, env } = {}) {
  const r = spawnSync('git', ['-c', 'core.quotepath=false', ...args], {
    cwd: repo, input, encoding: input && Buffer.isBuffer(input) ? undefined : 'utf8', maxBuffer: 64 * 1024 * 1024,
    env: { ...process.env, GIT_TERMINAL_PROMPT: '0', ...(env || {}) },
  });
  return { code: r.status === null ? -1 : r.status, stdout: String(r.stdout || ''), stderr: String(r.stderr || '') };
}
function git(repo, args, opts) {
  const r = gitRun(repo, args, opts);
  if (r.code !== 0) throw new Fail(`git ${args[0]} 실패: ${(r.stderr || r.stdout).trim().split('\n').slice(0, 2).join(' ')}`);
  return r.stdout.replace(/\n$/, '');
}

// ---------- 머리말 ----------
function parseDoc(text) {
  const m = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/.exec(String(text || ''));
  const meta = {};
  if (!m) return { meta, body: String(text || '') };
  for (const line of m[1].split(/\r?\n/)) {
    const kv = /^([A-Za-z][\w-]*):\s?(.*)$/.exec(line);
    if (kv) meta[kv[1]] = kv[2];
  }
  return { meta, body: m[2] };
}
const oneLine = (v) => String(v === undefined || v === null ? '' : v).replace(/[\r\n]+/g, ' ').trim();
function makeDoc(meta, body) {
  const head = Object.entries(meta).filter(([, v]) => v !== undefined).map(([k, v]) => `${k}: ${oneLine(v)}`);
  return `---\n${head.join('\n')}\n---\n${String(body || '').replace(/^\n+/, '')}${String(body || '').endsWith('\n') ? '' : '\n'}`;
}

// ---------- 우편함 ----------
class Mailbox {
  constructor({ repo, remote, branch }) {
    this.repo = repo;
    this.remote = remote;
    this.branch = branch;
    if (!/^[\w./-]{1,100}$/.test(branch) || branch.includes('..')) throw new Fail(`우편함 브랜치 이름이 알맞지 않아요: ${branch}`, 2);
    this.ref = `refs/kjh-bridge/${crypto.createHash('sha1').update(`${remote}\n${branch}`).digest('hex').slice(0, 12)}`;
    this.gitDir = path.resolve(repo, git(repo, ['rev-parse', '--git-dir']));
    this.tip = '';
  }

  fetch() {
    const r = gitRun(this.repo, ['fetch', '--quiet', '--no-tags', this.remote, `+refs/heads/${this.branch}:${this.ref}`]);
    if (r.code === 0) { this.tip = git(this.repo, ['rev-parse', this.ref]); return this.tip; }
    if (/couldn't find remote ref|not found in upstream|no such ref/i.test(r.stderr)) { this.tip = ''; gitRun(this.repo, ['update-ref', '-d', this.ref]); return ''; }
    throw new Fail(`우편함(${this.remote} ${this.branch})을 받지 못했어요: ${r.stderr.trim().split('\n')[0]}`);
  }

  files(prefix) {
    if (!this.tip) return [];
    const out = gitRun(this.repo, ['ls-tree', '-r', '--name-only', this.tip, '--', prefix]).stdout;
    return out.split('\n').filter(Boolean);
  }

  read(p) {
    if (!this.tip) return null;
    const r = gitRun(this.repo, ['show', `${this.tip}:${p}`]);
    return r.code === 0 ? r.stdout : null;
  }

  identity() {
    const n = gitRun(this.repo, ['config', 'user.name']).stdout.trim();
    const e = gitRun(this.repo, ['config', 'user.email']).stdout.trim();
    return n && e ? {} : { GIT_AUTHOR_NAME: 'kjh-lyj bridge', GIT_AUTHOR_EMAIL: 'bridge@localhost', GIT_COMMITTER_NAME: 'kjh-lyj bridge', GIT_COMMITTER_EMAIL: 'bridge@localhost' };
  }

  /** changes: { 경로: 내용 | null(지움) } — 원격의 최신 위에 얹어 push. 밀리면(다른 쪽이 먼저 올림) 다시 받아 최대 5번 */
  write(changes, message, mutate) {
    for (let attempt = 0; attempt < 5; attempt += 1) {
      this.fetch();
      const ch = typeof mutate === 'function' ? mutate(this) : changes;
      if (!ch || !Object.keys(ch).length) return this.tip;
      const idx = path.join(this.gitDir, `kjh-bridge-index-${process.pid}`);
      const env = { GIT_INDEX_FILE: idx };
      try {
        if (this.tip) git(this.repo, ['read-tree', this.tip], { env }); else git(this.repo, ['read-tree', '--empty'], { env });
        for (const [p, content] of Object.entries(ch)) {
          if (content === null) { gitRun(this.repo, ['update-index', '--force-remove', '--', p], { env }); continue; }
          const sha = git(this.repo, ['hash-object', '-w', '--stdin'], { input: Buffer.from(String(content), 'utf8') }).trim();
          git(this.repo, ['update-index', '--add', '--cacheinfo', `100644,${sha},${p}`], { env });
        }
        const tree = git(this.repo, ['write-tree'], { env });
        const commit = git(this.repo, ['commit-tree', tree, ...(this.tip ? ['-p', this.tip] : []), '-m', message], { env: this.identity() });
        const p = gitRun(this.repo, ['push', '--quiet', this.remote, `${commit}:refs/heads/${this.branch}`]);
        if (p.code === 0) { git(this.repo, ['update-ref', this.ref, commit]); this.tip = commit; return commit; }
        if (!/rejected|non-fast-forward|fetch first|stale info|cannot lock ref/i.test(p.stderr)) throw new Fail(`우편함에 올리지 못했어요: ${p.stderr.trim().split('\n')[0]}`);
      } finally {
        try { fs.rmSync(idx, { force: true }); } catch (_) { /* 없음 */ }
      }
    }
    throw new Fail('우편함이 계속 바뀌어 올리지 못했어요(다른 쪽이 동시에 쓰는 중). 잠시 뒤 다시 하세요.');
  }

  task(id) {
    const t = this.read(`tasks/${id}.md`);
    if (t === null) return null;
    const d = parseDoc(t);
    const r = this.read(`results/${id}.md`);
    return { ...d.meta, id, body: d.body, result: r === null ? null : { ...parseDoc(r).meta, body: parseDoc(r).body } };
  }

  tasks() {
    return this.files('tasks').filter((f) => /\.md$/.test(f)).map((f) => path.posix.basename(f, '.md')).map((id) => this.task(id)).filter(Boolean)
      .sort((a, b) => String(a.created).localeCompare(String(b.created)));
  }

  /** 할 일의 머리말 몇 칸을 바꿔 올린다(다른 쪽이 먼저 바꿨으면 그 위에 다시) */
  update(id, patch, message, extra = {}) {
    let found = true;
    this.write(null, message, (mb) => {
      const t = mb.read(`tasks/${id}.md`);
      if (t === null) { found = false; return null; }
      const d = parseDoc(t);
      const meta = { ...d.meta, ...patch, updated: new Date().toISOString() };
      return { [`tasks/${id}.md`]: makeDoc(meta, d.body), ...extra };
    });
    if (!found) throw new Fail(`할 일 ${id} 가 우편함에 없어요.`);
    return this.task(id);
  }
}

// ---------- 설정 ----------
function config(args) {
  const repo = path.resolve(String(args.repo || process.cwd()));
  const top = gitRun(repo, ['rev-parse', '--show-toplevel']);
  if (top.code !== 0) throw new Fail(`git 저장소가 아니에요: ${repo}`, 2);
  const root = top.stdout.trim();
  let file = {};
  try { file = JSON.parse(fs.readFileSync(path.join(root, '.claude', 'bridge.json'), 'utf8')); } catch (_) { /* 없음 */ }
  return {
    repo: root,
    remote: String(args.remote || process.env.KJH_BRIDGE_REMOTE || file.remote || 'origin'),
    branch: String(args.branch || process.env.KJH_BRIDGE_BRANCH || file.branch || 'delegate-bridge'),
  };
}

function newId() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}-${p(d.getUTCHours())}${p(d.getUTCMinutes())}${p(d.getUTCSeconds())}-${crypto.randomBytes(2).toString('hex')}`;
}
const ID_RE = /^[0-9]{8}-[0-9]{6}-[0-9a-f]{4}$/;
function needId(args) {
  const id = args._[1];
  if (!id || !ID_RE.test(id)) throw new Fail('할 일 ID 를 주세요(예: 20261202-101500-ab12).', 2);
  return id;
}

/** 위임 매니저 결과함 기본 위치(앱 데이터 폴더/outbox) */
function defaultOutbox() {
  if (process.platform === 'win32') return path.join(process.env.APPDATA || path.join(os.homedir(), 'AppData', 'Roaming'), 'delegate-manager', 'outbox');
  if (process.platform === 'darwin') return path.join(os.homedir(), 'Library', 'Application Support', 'delegate-manager', 'outbox');
  return path.join(process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config'), 'delegate-manager', 'outbox');
}
const defaultInbox = () => path.join(os.homedir(), '.delegate-manager', 'inbox');

const README = (branch) => `# 우편함 (KJH-LYJ bridge)

이 브랜치(\`${branch}\`)는 코드가 아니라 **세션끼리 주고받는 쪽지**만 둡니다. main 과 합치지 마세요.
- \`tasks/<id>.md\` — 맡길 일(머리말 + 지시서). status: pending → claimed → sent → done | failed | merged | cancelled
- \`results/<id>.md\` — 결과 요약
쓰는 법: KJH-LYJ 플러그인의 \`/kjh-lyj:bridge\` (scripts/bridge.js).
`;

// ---------- 명령 ----------
function run(argv) {
  const args = parseArgs(argv);
  const cmd = args._[0];
  if (!cmd || cmd === 'help' || args.help) return { help: '사용법은 파일 머리말을 보세요: node bridge.js init | send | list | show | claim | inbox | collect | result | cancel' };
  const cfg = config(args);
  const mb = new Mailbox(cfg);
  const who = String(args.from || args.by || gitRun(cfg.repo, ['config', 'user.name']).stdout.trim() || os.hostname()).slice(0, 80);

  if (cmd === 'detect') { // 위임 매니저가 이 PC 에 있나 — 받은 지시서 폴더나 결과함이 있으면 있다고 본다
    const ib = defaultInbox(); const ob = defaultOutbox();
    const has = (d) => { try { return fs.statSync(d).isDirectory(); } catch (_) { return false; } };
    return { ok: true, delegateManager: has(ib) || has(ob), inbox: ib, inboxExists: has(ib), outbox: ob, outboxExists: has(ob) };
  }

  if (cmd === 'init') {
    mb.fetch();
    if (mb.tip) return { ok: true, created: false, remote: cfg.remote, branch: cfg.branch };
    mb.write({ 'README.md': README(cfg.branch) }, 'bridge: 우편함 만들기');
    return { ok: true, created: true, remote: cfg.remote, branch: cfg.branch };
  }

  if (cmd === 'send') {
    const title = oneLine(args.title).slice(0, 120);
    if (!title) throw new Fail('--title 이 필요해요.', 2);
    let body = '';
    if (args.file && args.file !== true) body = fs.readFileSync(String(args.file), 'utf8');
    else if (!process.stdin.isTTY) body = fs.readFileSync(0, 'utf8');
    if (!body.trim()) throw new Fail('지시서 본문이 비었어요(--file 또는 표준 입력).', 2);
    if (body.length > 20000) throw new Fail('지시서가 너무 길어요(20,000자까지).', 2);
    if (/\b(gh[pousr]_[A-Za-z0-9]{20,}|sk-ant-[A-Za-z0-9-]{20,}|AKIA[0-9A-Z]{16})/.test(body)) throw new Fail('지시서에 비밀값(토큰 · 키)처럼 보이는 글이 있어요. 빼고 다시 보내세요.', 2);
    const target = TARGETS.includes(String(args.target || 'auto')) ? String(args.target || 'auto') : 'auto';
    const role = /^[\w:.-]{1,80}$/.test(String(args.role || '')) ? String(args.role) : '';
    const id = newId();
    const now = new Date().toISOString();
    const via = ['delegate', 'self', 'any'].includes(String(args.via || 'any')) ? String(args.via || 'any') : 'any';
    const meta = { id, title, status: 'pending', target, via, role, why: oneLine(args.why || '').slice(0, 200), base: oneLine(args.base || ''), from: who, created: now, updated: now };
    mb.write({ [`tasks/${id}.md`]: makeDoc(meta, body) }, `bridge: 할 일 ${id} — ${title}`, (m) => (m.tip ? { [`tasks/${id}.md`]: makeDoc(meta, body) } : { 'README.md': README(cfg.branch), [`tasks/${id}.md`]: makeDoc(meta, body) }));
    return { ok: true, id, title, status: 'pending', remote: cfg.remote, branch: cfg.branch };
  }

  if (cmd === 'list') {
    mb.fetch();
    const want = args.status && args.status !== true ? String(args.status).split(',') : null;
    const items = mb.tasks().filter((t) => !want || want.includes(t.status))
      .map((t) => ({ id: t.id, title: t.title, status: t.status, target: t.target, via: t.via || 'any', role: t.role, from: t.from, created: t.created, updated: t.updated, by: t.by || '', job: t.job || '', result: t.result ? t.result.status : '' }));
    return { ok: true, remote: cfg.remote, branch: cfg.branch, exists: !!mb.tip, tasks: items };
  }

  if (cmd === 'show') {
    const id = needId(args);
    mb.fetch();
    const t = mb.task(id);
    if (!t) throw new Fail(`할 일 ${id} 가 우편함에 없어요.`);
    return { ok: true, task: t };
  }

  if (cmd === 'claim') {
    const id = needId(args);
    let prev = null; let prevBy = '';
    // 읽고 바꾸기를 한 커밋에서 — 두 곳이 동시에 맡으려 하면 늦은 쪽은 다시 받아 'pending 아님'으로 멈춘다
    mb.write(null, `bridge: ${id} 맡음`, (m) => {
      const t = m.read(`tasks/${id}.md`);
      if (t === null) { prev = 'missing'; return null; }
      const d = parseDoc(t);
      prev = d.meta.status; prevBy = d.meta.by || '';
      if (prev !== 'pending') return null;
      return { [`tasks/${id}.md`]: makeDoc({ ...d.meta, status: 'claimed', by: who, updated: new Date().toISOString() }, d.body) };
    });
    if (prev === 'missing') throw new Fail(`할 일 ${id} 가 우편함에 없어요.`);
    if (prev !== 'pending') throw new Fail(`할 일 ${id} 는 이미 ${prev} 예요(맡은 사람: ${prevBy || '?'}).`);
    return { ok: true, task: mb.task(id) };
  }

  if (cmd === 'cancel') {
    const id = needId(args);
    return { ok: true, task: mb.update(id, { status: 'cancelled' }, `bridge: ${id} 취소`) };
  }

  if (cmd === 'inbox') {
    const id = needId(args);
    const cwd = String(args.cwd || '');
    if (!cwd || !path.isAbsolute(cwd)) throw new Fail('--cwd 에 그 일을 할 저장소의 절대 경로를 주세요.', 2);
    mb.fetch();
    const t = mb.task(id);
    if (!t) throw new Fail(`할 일 ${id} 가 우편함에 없어요.`);
    if (!['pending', 'claimed'].includes(t.status)) throw new Fail(`할 일 ${id} 는 ${t.status} 라 다시 넣지 않아요.`);
    const dir = String(args.inbox && args.inbox !== true ? args.inbox : defaultInbox());
    fs.mkdirSync(dir, { recursive: true });
    const file = path.join(dir, `${id}-bridge.md`);
    const head = { cwd, target: t.target || 'auto', role: t.role || '', why: t.why || '', title: `${t.title}` };
    // 위임 매니저 결과함에서 이 우편함 일을 찾을 표시를 본문 첫 줄에(결과 기록은 지시 앞 600자를 남긴다) —
    // 우편함 · 보낸 쪽 이야기는 일하는 모델에게 쓸모가 없어 표시와 제목만 둔다
    fs.writeFileSync(file, makeDoc(head, `${MARK(id)} ${t.title || ''}`.trim() + `\n\n${forWorker(t.body)}`), 'utf8');
    const after = mb.update(id, { status: 'sent', by: t.by || who }, `bridge: ${id} 위임 매니저로 보냄`);
    return { ok: true, file, task: { id, status: after.status } };
  }

  if (cmd === 'result') {
    const id = needId(args);
    const status = String(args.status || '');
    if (!['done', 'failed', 'merged', 'cancelled'].includes(status)) throw new Fail('--status 는 done · failed · merged · cancelled 중 하나예요.', 2);
    const body = args.file && args.file !== true ? fs.readFileSync(String(args.file), 'utf8') : (!process.stdin.isTTY ? fs.readFileSync(0, 'utf8') : '');
    const meta = { id, status, job: oneLine(args.job || ''), branch: oneLine(args['work-branch'] || ''), by: who, at: new Date().toISOString() };
    return { ok: true, task: mb.update(id, { status, job: meta.job || undefined }, `bridge: ${id} 결과 — ${status}`, { [`results/${id}.md`]: makeDoc(meta, body || '(요약 없음)') }) };
  }

  if (cmd === 'collect') {
    const dir = String(args.outbox && args.outbox !== true ? args.outbox : defaultOutbox());
    let names = [];
    try { names = fs.readdirSync(dir).filter((n) => /\.json$/.test(n)); } catch (_) { return { ok: true, outbox: dir, collected: [], note: '결과함 폴더가 없어요(위임 매니저가 아직 결과를 안 냈거나 위치가 다름 — --outbox).' }; }
    const recs = [];
    for (const n of names) {
      try { recs.push(JSON.parse(fs.readFileSync(path.join(dir, n), 'utf8'))); } catch (_) { /* 쓰는 중 */ }
    }
    mb.fetch();
    const open = mb.tasks().filter((t) => ['sent', 'claimed'].includes(t.status));
    const collected = [];
    for (const t of open) {
      const mine = recs.filter((r) => String(r.instruction || '').includes(MARK(t.id))).sort((a, b) => String(b.updatedAt).localeCompare(String(a.updatedAt)));
      const r = mine.find((x) => ['merged', 'done', 'failed', 'limit', 'cancelled'].includes(x.status));
      if (!r) continue;
      const status = r.status === 'merged' ? 'merged' : r.status === 'done' ? 'done' : r.status === 'cancelled' ? 'cancelled' : 'failed';
      const stat = r.stat && r.stat.files ? `+${r.stat.added} -${r.stat.removed} (${r.stat.files}개 파일)` : '';
      const checks = (r.checks || []).map((c) => `${c.ok ? '통과' : '실패'} ${c.cmd}`).join(' · ');
      const after = r.syncAfter && r.syncAfter.ahead ? `아직 원격에 안 올림(올릴 커밋 ${r.syncAfter.ahead}개)` : '';
      const body = [r.summary || '', r.error ? `오류: ${r.error}` : '', r.mergeNote || ''].filter(Boolean).join('\n\n');
      const meta = { id: t.id, status, job: r.id, branch: r.branch || '', stat, checks, pushed: after || (status === 'merged' ? '확인 필요' : ''), by: who, at: new Date().toISOString() };
      if (t.result && t.result.job === r.id && t.result.status === status) continue;
      mb.update(t.id, { status, job: r.id }, `bridge: ${t.id} 결과 — ${status}`, { [`results/${t.id}.md`]: makeDoc(meta, body || '(요약 없음)') });
      collected.push({ id: t.id, title: t.title, status, job: r.id, stat, checks, pushed: meta.pushed });
    }
    return { ok: true, outbox: dir, collected, waiting: open.filter((t) => !collected.some((c) => c.id === t.id)).map((t) => ({ id: t.id, title: t.title, status: t.status })) };
  }

  throw new Fail(`모르는 명령: ${cmd}`, 2);
}

if (require.main === module) {
  try {
    process.stdout.write(`${JSON.stringify(run(process.argv.slice(2)), null, 2)}\n`);
  } catch (e) {
    process.stdout.write(`${JSON.stringify({ ok: false, error: e.message }, null, 2)}\n`);
    process.exit(e.exitCode || 1);
  }
}

module.exports = { run, parseDoc, makeDoc, Mailbox, MARK, STATUSES, forWorker };
