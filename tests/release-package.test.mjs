import test from 'node:test';import assert from 'node:assert/strict';
import {mkdtempSync,rmSync,writeFileSync,readFileSync,existsSync} from 'node:fs';
import {tmpdir} from 'node:os';import {join} from 'node:path';import {fileURLToPath} from 'node:url';
import {allowedRuntimePath,collectRelease,buildPackage,verifyPackage} from '../scripts/build-release.mjs';
import {VERSION} from '../core.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
test('release allowlist rejects private source, test, paid workbook, arbitrary path and external URL',()=>{
 for(const p of ['.git/config','.github/workflows/runtime-qa.yml','README.md','tests/core.test.mjs','scripts/build-release.mjs','docs/RELEASE-GATE.md','docs/samples/keizai-workbook.pdf','assets/originals/production.webp','../index.html','/index.html','https://other.test/index.html','assets/%2e%2e/a.webp','preview.html'])assert.equal(allowedRuntimePath(p),false,p);
 for(const p of ['.nojekyll','sw.js','index.html','assets/glossary/production.webp','assets/tutorial/first-shopping.mp4','docs/samples/keizai-free-sample.pdf'])assert.equal(allowedRuntimePath(p),true,p);
});
test('release inventory is deterministic, complete and version/cache aligned',()=>{
 const a=collectRelease(root),b=collectRelease(root);
 assert.deepEqual(a,b);assert.equal(a.version,VERSION);assert.equal(a.pages.length,8);
 assert.equal(a.files.filter(f=>f.delivery==='online-only').length,10);
 assert.equal(a.files.filter(f=>f.path.endsWith('.mp4')).length,3);
 assert.equal(a.files.filter(f=>f.path.startsWith('assets/glossary/')).length,36);
 assert.equal(a.files.filter(f=>f.delivery==='bootstrap').length,2);
 assert.equal(a.totalBytes,a.precacheBytes+a.onlineBytes+a.files.filter(f=>f.delivery==='bootstrap').reduce((n,f)=>n+f.bytes,0));
 assert.ok(a.files.every(f=>allowedRuntimePath(f.path)&&/^[0-9a-f]{64}$/.test(f.sha256)));
});
test('packaging produces an exact runtime-only site and external inventory; source remains unchanged',()=>{
 const dir=mkdtempSync(join(tmpdir(),'s09-release-'));try{const before=readFileSync(join(root,'sw.js'));const a=buildPackage(root,dir);assert.ok(verifyPackage(dir,a));assert.deepEqual(JSON.parse(readFileSync(join(dir,'release-inventory.json'))),a);assert.deepEqual(readFileSync(join(root,'sw.js')),before);for(const p of ['tests','scripts','.github','.git','README.md','docs/RELEASE-GATE.md','release-inventory.json'])assert.equal(existsSync(join(dir,'site',p)),false,p);assert.throws(()=>buildPackage(root,dir),/empty/);}finally{rmSync(dir,{recursive:true,force:true});}
});
test('package verification rejects an extra or modified runtime file',()=>{
 const dir=mkdtempSync(join(tmpdir(),'s09-release-'));try{const a=buildPackage(root,dir);writeFileSync(join(dir,'site','unintended.txt'),'unexpected');assert.throws(()=>verifyPackage(dir,a),/Unexpected/);rmSync(join(dir,'site','unintended.txt'));writeFileSync(join(dir,'site','core.mjs'),'tampered');assert.throws(()=>verifyPackage(dir,a),/hash mismatch/);}finally{rmSync(dir,{recursive:true,force:true});}
});
