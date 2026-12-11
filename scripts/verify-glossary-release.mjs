// RC21: release candidate art inventory and exact byte/cache consistency. Read-only.
import {createHash} from 'node:crypto';
import {readFileSync,existsSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {ART_GROUPS,artCatalog} from '../glossary-extra-art.mjs';
import {READY_ART_GROUPS,ART_REVISION} from '../glossary-art-ready.mjs';
const sha=b=>createHash('sha256').update(b).digest('hex');
const sorted=a=>[...a].sort();
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const fail=(condition,message)=>{if(!condition)throw Error(message);};
export function candidateRevision(files){
 if(!files.length)return '';
 const hash=createHash('sha256');
 for(const f of [...files].sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0))hash.update(f.path+'\0'+f.sha256+'\n');
 return '-art-'+hash.digest('hex').slice(0,12);
}
export function validateCandidateManifest(manifest){
 const groups=Object.keys(ART_GROUPS), expected=artCatalog(groups).paths;
 fail(Array.isArray(manifest?.files),'Missing candidate files');
 fail(manifest.files.length===expected.length&&equal(sorted(manifest.files.map(f=>f.path)),sorted(expected)),'Candidate list is not the exact 12 paths');
 for(const f of manifest.files){
  fail(Object.hasOwn(ART_GROUPS,f.group)&&ART_GROUPS[f.group].includes(f.id)&&f.path==='assets/glossary/'+f.id+'.webp','Invalid candidate group or id: '+f.path);
  fail(Number.isSafeInteger(f.bytes)&&f.bytes>0&&Number.isSafeInteger(f.width)&&f.width===f.height&&f.width>=480&&f.width<=2048&&/^[a-f0-9]{64}$/.test(f.sha256),'Invalid candidate metadata: '+f.path);
 }
 fail(manifest.expectedRevision===candidateRevision(manifest.files),'Candidate manifest revision mismatch');
 return manifest.files;
}
export function verifyRegistration({manifest,groups,revision,worker,exists,read,requireComplete=false}){
 const files=validateCandidateManifest(manifest), registered=artCatalog(groups).paths;
 const selected=files.filter(f=>registered.includes(f.path));
 fail(revision===candidateRevision(selected),'Registered revision differs from reviewed candidates');
 const marker='const EXTRA_ART_REVISION='+JSON.stringify(revision)+';';
 const assets='const EXTRA_ART_ASSETS='+JSON.stringify(sorted(registered).map(p=>'./'+p))+';';
 fail(worker.split(marker).length===2&&worker.split(assets).length===2,'Worker and registered catalog disagree');
 for(const f of files){
  const present=exists(f.path), enabled=registered.includes(f.path);
  fail(present===enabled,'Unregistered or missing image: '+f.path);
  if(!enabled)continue;
  const b=read(f.path);
  fail(b.length===f.bytes&&sha(b)===f.sha256,'Image bytes differ from candidate: '+f.path);
  fail(b.subarray(0,4).toString()==='RIFF'&&b.subarray(8,12).toString()==='WEBP','Not a WebP image: '+f.path);
 }
 const complete=selected.length===files.length;
 if(requireComplete)fail(complete,'Dedicated art incomplete: '+selected.length+'/'+files.length+' images registered');
 return {complete,registeredImages:selected.length,expectedImages:files.length,termImages:20+Object.keys(artCatalog(groups).terms).length,categoryImages:4+groups.length,groups:[...groups],revision};
}
export function inspectCheckout(root=new URL('../',import.meta.url),requireComplete=false){
 const url=p=>new URL(p,root);
 const manifest=JSON.parse(readFileSync(url('docs/GLOSSARY-ART-CANDIDATES.json'),'utf8'));
 return verifyRegistration({manifest,groups:READY_ART_GROUPS,revision:ART_REVISION,worker:readFileSync(url('sw.js'),'utf8'),exists:p=>existsSync(url(p)),read:p=>readFileSync(url(p)),requireComplete});
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 try {
  const r=inspectCheckout(undefined,process.argv.includes('--require-complete'));
  console.log(JSON.stringify(r,null,2));
  console.log(r.complete?'ART COMPLETE (technical inventory only; not publication approval)':'ART PENDING: add the reviewed candidate images before final release');
 } catch(e){console.error(e.message);process.exitCode=1;}
}
