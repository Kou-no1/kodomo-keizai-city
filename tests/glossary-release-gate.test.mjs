import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {ART_GROUPS,artCatalog} from '../glossary-extra-art.mjs';
import {candidateRevision,validateCandidateManifest,verifyRegistration,inspectCheckout} from '../scripts/verify-glossary-release.mjs';
const source=JSON.parse(readFileSync(new URL('../docs/GLOSSARY-ART-CANDIDATES.json',import.meta.url),'utf8'));
const bytes=new Map(source.files.map((f,i)=>[f.path,Buffer.concat([Buffer.from('RIFF0000WEBP'),Buffer.from(String(i))])]));
const files=source.files.map(f=>({...f,bytes:bytes.get(f.path).length,sha256:createHash('sha256').update(bytes.get(f.path)).digest('hex')}));
const manifest={...source,files,expectedRevision:candidateRevision(files)};
function make(groups){
 const paths=[...artCatalog(groups).paths].sort(),registered=new Map(paths.map(p=>[p,bytes.get(p)])),revision=candidateRevision(files.filter(f=>registered.has(f.path)));
 return {manifest,groups,revision,worker:'const EXTRA_ART_REVISION='+JSON.stringify(revision)+';\nconst EXTRA_ART_ASSETS='+JSON.stringify(paths.map(p=>'./'+p))+';',exists:p=>registered.has(p),read:p=>registered.get(p),registered};
}
test('the real reviewed manifest covers both six-image groups and exact expected revision',()=>{
 assert.equal(validateCandidateManifest(source).length,12);assert.equal(source.expectedRevision,'-art-e10a54050915');assert.equal(candidateRevision(source.files),source.expectedRevision);
 const r=inspectCheckout();assert.equal(r.expectedImages,12);assert.equal(r.termImages,20+r.registeredImages/6*5);assert.equal(r.categoryImages,4+r.registeredImages/6);
});
test('empty or one-group candidate checkout is explicit and not a complete art gate',()=>{
 for(const groups of [[],['supply'],['world']]){const f=make(groups),r=verifyRegistration(f);assert.equal(r.complete,false);assert.equal(r.registeredImages,6*groups.length);assert.throws(()=>verifyRegistration({...f,requireComplete:true}),/incomplete/);}
});
test('all groups pass only with all twelve matching assets and exact worker markers',()=>{
 const f=make(['supply','world']),r=verifyRegistration({...f,requireComplete:true});assert.equal(r.complete,true);assert.equal(r.termImages,30);assert.equal(r.categoryImages,6);assert.equal(r.revision,manifest.expectedRevision);
});
test('detect orphaned, missing, corrupt or replaced candidate files',()=>{
 const f=make([]),p=files[0].path;f.registered.set(p,bytes.get(p));assert.throws(()=>verifyRegistration(f),/Unregistered or missing/);
 const full=make(['supply','world']);full.registered.delete(p);assert.throws(()=>verifyRegistration(full),/Unregistered or missing/);full.registered.set(p,Buffer.from('bad'));assert.throws(()=>verifyRegistration(full),/Image bytes/);
});
test('reject altered manifest, group, path, worker list and revision',()=>{
 const f=make(['supply']);assert.throws(()=>verifyRegistration({...f,worker:f.worker.replace('EXTRA_ART_ASSETS','OTHER')}),/Worker/);
 assert.throws(()=>verifyRegistration({...f,revision:'-art-invalid'}),/revision/);
 assert.throws(()=>validateCandidateManifest({...source,files:source.files.slice(1)}),/12 paths/);
 assert.throws(()=>validateCandidateManifest({...source,files:source.files.map((x,i)=>i?x:{...x,group:'world'})}),/group/);
 assert.throws(()=>validateCandidateManifest({...source,expectedRevision:'wrong'}),/revision/);
});

test('RC22 checkout requires all 30 term illustrations and six category illustrations',()=>{const r=inspectCheckout(undefined,true);assert.equal(r.registeredImages,12);assert.equal(r.termImages,30);assert.equal(r.categoryImages,6);assert.equal(r.complete,true);});
