import {readdirSync,readFileSync,writeFileSync,existsSync,mkdirSync} from "node:fs";
import {join,relative} from "node:path";
import {createHash} from "node:crypto";

const cfg=JSON.parse(readFileSync("catalog.config.json","utf8"));
const read=p=>existsSync(p)?readFileSync(p,"utf8"):"";
const json=p=>{const t=read(p);return t?JSON.parse(t):{}};
const hid=p=>"c"+createHash("sha1").update(p).digest("hex").slice(0,8);
const byName=(a,b)=>(a.name||a.n).localeCompare(b.name||b.n,"ko");

// SKILL.md 상단(frontmatter)의 한 줄짜리 key: value만 읽습니다.
function front(t){
  const m=t.match(/^---\r?\n([\s\S]*?)\r?\n---/),o={};
  if(m)for(const l of m[1].split(/\r?\n/)){const k=l.match(/^([\w-]+):\s*(.*)$/);if(k)o[k[1]]=k[2].replace(/^["']|["']$/g,"")}
  return o;
}
const plugins=[];
const isPlugin=p=>existsSync(join(p,".claude-plugin","plugin.json"));
const isItem=p=>isPlugin(p)||existsSync(join(p,"SKILL.md"));

function item(p,folder){
  const rel=relative(".",p).split("\\").join("/");
  const pj=json(join(p,".claude-plugin","plugin.json")),sk=front(read(join(p,"SKILL.md"))),m=json(join(p,"meta.json"));
  const plugin=isPlugin(p),id=pj.name||sk.name||folder;
  const link=`https://github.com/${cfg.repo}/tree/${cfg.branch||"main"}/${encodeURI(rel)}`;
  const d=m.description||pj.description||sk.description||"";
  if(plugin)plugins.push({name:id,source:"./"+rel,description:d});
  return{n:m.title||id,t:plugin?"플러그인":"스킬",a:m.author||pj.author?.name||pj.author||"-",v:pj.version||m.version||"-",d,tags:m.tags||[],p:m.prompt||"",link,
    how:plugin?"Claude Code에 아래 두 줄을 차례로 붙여 넣으세요.":"이 폴더를 내려받아 ~/.claude/skills/ 아래에 넣으면 Claude Code에서 쓸 수 있어요.",
    cmd:plugin?`/plugin marketplace add ${cfg.repo}\n/plugin install ${id}@${cfg.marketplace}`:link};
}
// 폴더 = 카테고리. SKILL.md 또는 plugin.json이 있는 폴더 = 항목.
function scan(dir,name){
  const node={id:hid(dir),name,c:[],i:[]},meta=json(join(dir,"_category.json"));
  if(meta.description)node.d=meta.description;
  for(const e of readdirSync(dir,{withFileTypes:true})){
    if(!e.isDirectory()||e.name.startsWith("."))continue;
    const p=join(dir,e.name);
    isItem(p)?node.i.push(item(p,e.name)):node.c.push(scan(p,e.name));
  }
  node.c.sort(byName);node.i.sort(byName);
  return node;
}
const tree=scan("catalog","전체");tree.id="root";
mkdirSync("public",{recursive:true});mkdirSync(".claude-plugin",{recursive:true});
writeFileSync("public/catalog.json",JSON.stringify({site:cfg.siteName,repo:cfg.repo,tree}));
writeFileSync(".claude-plugin/marketplace.json",JSON.stringify({name:cfg.marketplace,owner:{name:cfg.owner},plugins},null,2));
const cnt=n=>n.i.length+n.c.reduce((s,c)=>s+cnt(c),0);
console.log(`항목 ${cnt(tree)}개 (플러그인 ${plugins.length}개) → public/catalog.json, .claude-plugin/marketplace.json`);
