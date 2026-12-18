import {readdirSync,readFileSync,writeFileSync,existsSync,mkdirSync,rmSync,statSync} from "node:fs";
import {deflateRawSync} from "node:zlib";
import {join,relative} from "node:path";
import {createHash} from "node:crypto";
import {execFileSync} from "node:child_process";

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

// 항목 폴더를 zip으로 묶어 public/downloads/ 에 둡니다. (사이트의 "파일 내려받기" 버튼)
const CRC=Array.from({length:256},(_,n)=>{let c=n;for(let k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;return c>>>0});
const crc32=b=>{let c=0xFFFFFFFF;for(const x of b)c=CRC[(c^x)&255]^(c>>>8);return(c^0xFFFFFFFF)>>>0};
const SKIP=new Set([".git",".DS_Store","__MACOSX","node_modules","__pycache__","meta.json"]);
function filesIn(dir,base=""){
  return readdirSync(dir,{withFileTypes:true}).filter(e=>!SKIP.has(e.name)).flatMap(e=>{
    const rel=base?`${base}/${e.name}`:e.name;
    return e.isDirectory()?filesIn(join(dir,e.name),rel):e.isFile()?[rel]:[];
  }).sort();
}
function makeZip(dir,root){
  const locals=[],centrals=[];let off=0;
  for(const rel of filesIn(dir)){
    const data=readFileSync(join(dir,rel)),comp=deflateRawSync(data,{level:9}),useDeflate=comp.length<data.length;
    const body=useDeflate?comp:data,name=Buffer.from(`${root}/${rel}`,"utf8"),crc=crc32(data);
    const h=Buffer.alloc(30);h.writeUInt32LE(0x04034b50,0);h.writeUInt16LE(20,4);h.writeUInt16LE(0x0800,6);h.writeUInt16LE(useDeflate?8:0,8);
    h.writeUInt16LE(0,10);h.writeUInt16LE(0x21,12);h.writeUInt32LE(crc,14);h.writeUInt32LE(body.length,18);h.writeUInt32LE(data.length,22);h.writeUInt16LE(name.length,26);
    const c=Buffer.alloc(46);c.writeUInt32LE(0x02014b50,0);c.writeUInt16LE(20,4);c.writeUInt16LE(20,6);c.writeUInt16LE(0x0800,8);c.writeUInt16LE(useDeflate?8:0,10);
    c.writeUInt16LE(0,12);c.writeUInt16LE(0x21,14);c.writeUInt32LE(crc,16);c.writeUInt32LE(body.length,20);c.writeUInt32LE(data.length,24);c.writeUInt16LE(name.length,28);
    c.writeUInt32LE((statSync(join(dir,rel)).mode&0xFFFF)<<16>>>0,38);c.writeUInt32LE(off,42);
    locals.push(h,name,body);centrals.push(c,name);off+=30+name.length+body.length;
  }
  const cd=Buffer.concat(centrals),e=Buffer.alloc(22);
  e.writeUInt32LE(0x06054b50,0);e.writeUInt16LE(centrals.length/2,8);e.writeUInt16LE(centrals.length/2,10);e.writeUInt32LE(cd.length,12);e.writeUInt32LE(off,16);
  return Buffer.concat([...locals,cd,e]);
}
rmSync("public/downloads",{recursive:true,force:true});mkdirSync("public/downloads",{recursive:true});
const usedZip=new Set();
const isPlugin=p=>existsSync(join(p,".claude-plugin","plugin.json"));
const isItem=p=>isPlugin(p)||existsSync(join(p,"SKILL.md"));

function item(p,folder){
  const rel=relative(".",p).split("\\").join("/");
  const pj=json(join(p,".claude-plugin","plugin.json")),sk=front(read(join(p,"SKILL.md"))),m=json(join(p,"meta.json"));
  const plugin=isPlugin(p),id=pj.name||sk.name||folder;
  const link=`https://github.com/${cfg.repo}/tree/${cfg.branch||"main"}/${encodeURI(rel)}`;
  const d=m.description||pj.description||sk.description||"";
  if(plugin)plugins.push({name:id,source:"./"+rel,description:d});
  let zipName=id;if(usedZip.has(zipName))zipName=`${id}-${hid(rel).slice(1,6)}`;usedZip.add(zipName);
  writeFileSync(`public/downloads/${zipName}.zip`,makeZip(p,id));
  const dl=`downloads/${encodeURIComponent(zipName)}.zip`;
  // 제출 때 첨부한 원본 파일 (originals/ 에 그대로 보관, meta.json 의 originals 목록)
  // 이 항목이 처음 올라온 날짜 (git 기록에서, 없으면 빈 값)
  let date=m.added||"";if(!date)try{date=execFileSync("git",["log","--diff-filter=A","--format=%cs","--",rel],{encoding:"utf8"}).trim().split("\n").pop()||""}catch{}
  const orig=(m.originals||[]).filter(o=>existsSync(o)).map(o=>({name:o.split("/").pop(),url:`https://github.com/${cfg.repo}/raw/${cfg.branch||"main"}/${o.split("/").map(encodeURIComponent).join("/")}`}));
  return{id:hid(rel),key:rel,gh:m.owner||"",up:m.updated||"",date,n:m.title||id,t:plugin?"플러그인":"스킬",a:m.author||pj.author?.name||pj.author||"-",v:pj.version||m.version||"-",d,tags:m.tags||[],p:m.prompt||"",link,dl,orig,
    how:plugin?"Claude Code에 아래 두 줄을 차례로 붙여 넣으세요.":"아래 버튼으로 zip을 내려받아 압축을 풀고, 나온 폴더를 ~/.claude/skills/ 아래에 넣으면 Claude Code에서 쓸 수 있어요. Claude 앱(claude.ai)에서는 설정의 스킬 메뉴에서 zip을 그대로 올리면 돼요.",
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
// loginApi: GitHub 로그인 도우미(login-worker) 주소. 비어 있으면 사이트에 로그인 버튼이 나오지 않습니다.
writeFileSync("public/catalog.json",JSON.stringify({site:cfg.siteName,repo:cfg.repo,login:cfg.loginApi||"",tree}));
writeFileSync(".claude-plugin/marketplace.json",JSON.stringify({name:cfg.marketplace,owner:{name:cfg.owner},plugins},null,2));
const cnt=n=>n.i.length+n.c.reduce((s,c)=>s+cnt(c),0);
console.log(`항목 ${cnt(tree)}개 (플러그인 ${plugins.length}개) → public/catalog.json, .claude-plugin/marketplace.json`);
