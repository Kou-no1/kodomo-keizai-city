// RC30: local, allowlisted release package. Never deploys, edits source, or handles learner data.
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync,mkdirSync,readdirSync,lstatSync,existsSync,realpathSync} from 'node:fs';
import {resolve,dirname,join,relative,sep} from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {runInNewContext} from 'node:vm';
const ROOT=fileURLToPath(new URL('../',import.meta.url));
const SCOPE='https://example.test/kodomo-keizai-city/';
const PAGES=['index.html','glossary.html','review.html','research.html','economy-map.html','mission.html','teacher.html','guide.html'];
const sha=b=>createHash('sha256').update(b).digest('hex');
const fail=(ok,msg)=>{if(!ok)throw Error(msg);};
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
export function allowedRuntimePath(path){
 if(typeof path!=='string'||path.includes('..')||path.includes('\\')||path.includes('%')||path.startsWith('/'))return false;
 return path==='.nojekyll'||path==='docs/samples/keizai-free-sample.pdf'||/^(?!preview\.)[a-z0-9-]+\.(html|mjs|js|css|json|webmanifest|png)$/.test(path)||/^assets\/(?:(?:glossary|products)\/)?[a-z0-9-]+\.webp$/.test(path)||/^assets\/tutorial\/(?:first-shopping|glossary|teacher-demo)(?:\.mp4|\.vtt|-poster\.png)$/.test(path);
}
function sourceRead(root,path){
 fail(allowedRuntimePath(path),'Not an allowlisted runtime path: '+path);
 const file=join(root,path);fail(existsSync(file),'Missing runtime file: '+path);
 fail(lstatSync(file).isFile()&&realpathSync(file)===file,'Symlink or non-file: '+path);
 return readFileSync(file);
}
function cachedPaths(root){
 const code=sourceRead(root,'sw.js').toString('utf8');let data=null;
 runInNewContext(code+'\ncollect(ASSETS,CACHE);',{self:{registration:{scope:SCOPE},addEventListener(){}},collect:(assets,key)=>data={assets:Array.from(assets),key}},{timeout:1000});
 fail(data&&data.assets.every(p=>typeof p==='string'&&p.startsWith('./')),'Unexpected cache inventory');
 fail(new Set(data.assets).size===data.assets.length,'Duplicate precache entries');
 return {paths:[...new Set(data.assets.map(p=>p==='./'?'index.html':p.slice(2)))].sort(),key:data.key};
}
export function collectRelease(source=ROOT){
 const root=realpathSync(source),cache=cachedPaths(root);
 const version=sourceRead(root,'core.mjs').toString().match(/export const VERSION\s*=\s*'([^']+)'/)?.[1];
 const revision=sourceRead(root,'glossary-art-ready.mjs').toString().match(/export const ART_REVISION\s*=\s*'([^']+)'/)?.[1];
 fail(/^1\.0\.0(?:-rc\.\d+)?$/.test(version??'')&&/^-art-[a-f0-9]{12}$/.test(revision??''),'Invalid version or art revision');
 fail(cache.key==='manabitane-s09-keizai:'+SCOPE+':v'+version+revision,'Cache and code versions differ');
 const catalog=JSON.parse(sourceRead(root,'tutorial-catalog.json'));
 const media=JSON.parse(sourceRead(root,'tutorial-media.json'));
 const review=JSON.parse(readFileSync(join(root,'docs/TUTORIAL-REVIEWED.json')));
 fail(media.status==='reviewed'&&media.source_commit===review.source_commit&&media.videos.length===3&&catalog.length===3,'Expected all three reviewed videos');
 fail(equal(media.videos.map(v=>v.id).sort(),catalog.map(v=>v.id).sort()),'Video inventory mismatch');
 const online=['tutorial-media.json'];
 for(const v of media.videos){
  fail(['first-shopping','glossary','teacher-demo'].includes(v.id),'Unknown video ID');
  const base='assets/tutorial/'+v.id,r=review.videos.find(x=>x.id===v.id),c=catalog.find(x=>x.id===v.id);
  fail(r&&c&&v.seconds===r.seconds&&v.seconds===c.steps.reduce((n,s)=>n+s.seconds,0),'Video duration mismatch');
  fail(v.src===base+'.mp4'&&v.poster===base+'-poster.png'&&v.captions===base+'.vtt','Invalid video path');
  for(const p of [v.src,v.poster,v.captions]){
   const b=sourceRead(root,p),meta=r.files[p.split('/').at(-1)];
   fail(meta&&b.length===meta.bytes&&sha(b)===meta.sha256,'Unreviewed media bytes: '+p);
   online.push(p);
  }
  const m=r.files[v.id+'.mp4'];fail(v.bytes===m.bytes&&v.sha256===m.sha256,'Video manifest metadata mismatch');
 }
 fail(new Set(online).size===10,'Expected nine media files and one online manifest');
 fail(!online.some(p=>cache.paths.includes(p)),'Optional video in initial precache');
 const paths=[...new Set([...cache.paths,...online,'sw.js','.nojekyll'])].sort();
 const set=new Set(paths);
 fail(PAGES.every(p=>cache.paths.includes(p)),'A main page is missing from precache');
 function reference(owner,value){
  if(value.startsWith('#'))return;
  const u=new URL(value,new URL(owner,SCOPE));
  fail(u.href.startsWith(SCOPE),'Nonlocal static resource: '+owner+' -> '+value);
  const p=u.pathname.slice(new URL(SCOPE).pathname.length)||'index.html';
  fail(set.has(p),'Missing runtime dependency: '+owner+' -> '+value);
 }
 for(const path of paths){
  const b=sourceRead(root,path);
  if(path.endsWith('.html')){
   for(const m of b.toString().matchAll(/\b(?:src|href)=["']([^"']+)["']/g))reference(path,m[1]);
  }
  if(path.endsWith('.mjs')){
   for(const m of b.toString().matchAll(/(?:\bfrom\s*|\bimport\s*)['"](\.[^'"]+)['"]/g))reference(path,m[1]);
  }
  if(path.endsWith('.css')){
   for(const m of b.toString().matchAll(/url\(\s*['"]?([^'")\s]+)['"]?\s*\)/g))reference(path,m[1]);
  }
 }
 const pwa=JSON.parse(sourceRead(root,'manifest.webmanifest'));
 fail(pwa.id==='./'&&pwa.start_url==='./'&&pwa.scope==='./','Manifest must remain relative to deployment path');
 for(const icon of pwa.icons)reference('manifest.webmanifest',icon.src);
 const files=paths.map(path=>{const b=sourceRead(root,path);return {path,bytes:b.length,sha256:sha(b),delivery:cache.paths.includes(path)?'precache':online.includes(path)?'online-only':'bootstrap'};});
 return {version,artRevision:revision,files,totalBytes:files.reduce((n,f)=>n+f.bytes,0),precacheBytes:files.filter(f=>f.delivery==='precache').reduce((n,f)=>n+f.bytes,0),onlineBytes:files.filter(f=>f.delivery==='online-only').reduce((n,f)=>n+f.bytes,0),pages:PAGES.slice()};
}
function walk(root,path=''){
 return readdirSync(join(root,path),{withFileTypes:true}).flatMap(e=>{
  const p=path?path+'/'+e.name:e.name;
  if(e.isDirectory())return walk(root,p);
  fail(e.isFile(),'Unexpected packaged filesystem entry: '+p);return [p];
 });
}
export function verifyPackage(output,inventory){
 const site=realpathSync(join(output,'site')),actual=walk(site).sort();
 fail(equal(actual,inventory.files.map(f=>f.path).sort()),'Unexpected or missing packaged file');
 for(const f of inventory.files){
  const b=sourceRead(site,f.path);
  fail(b.length===f.bytes&&sha(b)===f.sha256,'Packaged file hash mismatch: '+f.path);
 }
 return true;
}
export function buildPackage(source,output){
 const root=realpathSync(source),out=resolve(output),inv=collectRelease(root);
 fail(out!==root&&!root.startsWith(out+sep),'Choose an independent output directory');
 fail(!existsSync(out)||readdirSync(out).length===0,'Output directory must be empty');
 mkdirSync(join(out,'site'),{recursive:true});
 for(const f of inv.files){const path=join(out,'site',f.path);mkdirSync(dirname(path),{recursive:true});writeFileSync(path,sourceRead(root,f.path));}
 verifyPackage(out,inv);
 writeFileSync(join(out,'release-inventory.json'),JSON.stringify(inv,null,2)+'\n');
 return inv;
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 try{
  const args=process.argv.slice(2),get=name=>{const i=args.indexOf(name);return i<0?null:args[i+1];};
  const output=get('--output');fail(output,'Specify --output <empty directory>');
  const inv=buildPackage(get('--source')||ROOT,output);
  console.log(JSON.stringify({version:inv.version,files:inv.files.length,pages:inv.pages.length,totalBytes:inv.totalBytes,precacheBytes:inv.precacheBytes,onlineBytes:inv.onlineBytes},null,2));
  console.log('Verified local package only. No deployment.');
 }catch(e){console.error(e.message);process.exitCode=1;}
}
