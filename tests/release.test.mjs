import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync,existsSync} from 'node:fs';import {runInNewContext} from 'node:vm';import {VERSION,STORAGE_KEY,fresh,validateSave} from '../core.mjs';
import {ART_REVISION} from '../glossary-art-ready.mjs';
import {ADDITIONAL_ART} from '../glossary-extra-art.mjs';
import {TERM_ART,CATEGORY_ART} from '../glossary-visual.mjs';
const code=readFileSync(new URL('../sw.js',import.meta.url),'utf8');
function mock(scope='https://example.test/city/',stored=['unrelated-cache'],options={}){
 const handlers={},removed=[],added=[],requests=[],installRequests=[],cacheHits=new Map(),opened=[];
 const cache={
  put:async(key,response)=>{const url=typeof key==='string'?key:key.url;added.push(url);if(!url.endsWith(options.drop??'__never__'))cacheHits.set(url,response);},
  match:async key=>cacheHits.get(typeof key==='string'?key:key.url),
  keys:async()=>[...cacheHits.keys()].map(url=>({url}))
 };
 const self={registration:{scope},clients:{claim:async()=>{}},addEventListener:(name,fn)=>handlers[name]=fn};
 const caches={open:async key=>{opened.push(key);return cache},keys:async()=>stored,delete:async key=>removed.push(key),match:async(key,opts)=>{if(opts?.cacheName!==opened[0])return undefined;return cache.match(key);}};
 const network=async request=>{
  const u=new URL(request.url);
  if(u.searchParams.has('s09-release')){
   installRequests.push(request);
   if(u.pathname.endsWith(options.fail??'__never__'))return new Response('not found',{status:404});
   let content=u.pathname.endsWith('/core.mjs')?"export const VERSION = '"+(options.wrongVersion?'1.0.0-rc.1':VERSION)+"';":'static';
   const r=new Response(content,{status:200});r.fromCache=true;return r;
  }
  requests.push(request);return new Response('network');
 };
 runInNewContext(code,{self,caches,URL,Request,Response,fetch:network});
 return {handlers,removed,added,requests,installRequests,opened,cacheHits};
}
const wait=async(h)=>{let p;h({waitUntil:x=>p=x});await p;};const respond=async(h,url,mode='cors',method='GET')=>{let p;h({request:{url,mode,method},respondWith:x=>p=x});return await p;};
test('RC release keeps existing version-1 save key and round trips old schema',()=>{assert.equal(VERSION,'1.0.0-rc.34');assert.equal(STORAGE_KEY,'manabitane.s09.economy-city.v1');let v=fresh();v.grade='p4';assert.deepEqual(validateSave(JSON.parse(JSON.stringify(v))),v);});
test('every precache URL exists; no paid workbook or original art in cache',async()=>{const m=mock();await wait(m.handlers.install);assert.ok(m.added.length>40);assert.equal(new Set(m.added).size,m.added.length);for(const a of m.added){const path=new URL(a).pathname.replace('/city/','');assert.ok(existsSync(new URL('../'+path,import.meta.url)),path);assert.ok(!path.includes('keizai-workbook')&&!path.includes('originals/'));}assert.ok(m.added.includes('https://example.test/city/docs/samples/keizai-free-sample.pdf'));});
test('installed release uses cached module, stylesheet, PDF and navigation offline, even with query',async()=>{const m=mock();await wait(m.handlers.install);for(const p of ['worksheet-w01.mjs','worksheet-route.mjs','index.html?worksheet=S09-W01','review.html','review-model.mjs','review-ui.mjs','review.css','research.html','research.mjs','research-ui.mjs','research.css','glossary.html','glossary-visual.mjs','glossary-extra-art.mjs','glossary-art-ready.mjs',...ADDITIONAL_ART.paths,'glossary-compare.mjs','glossary-supply.mjs','glossary-world.mjs','mission.html?grade=p6','mission-model.mjs','mission-ui.mjs','mission.css','economy-map.html?case=fuel','economy-map.mjs','economy-map-ui.mjs','economy-map.css','glossary.html?term=trade-balance','glossary.html?term=logistics','assets/glossary/budget.webp','assets/glossary/profit.webp','assets/glossary/compound.webp','assets/glossary/repayment.webp','assets/glossary/tax.webp','assets/glossary/carry.webp','glossary.mjs','glossary-ui.mjs','glossary.css','guide.html?audience=teacher&plan=class-civic','tutorial-catalog.json','tutorial-media.mjs','guide-model.mjs','guide-ui.mjs','guide.css','teacher.html','teacher.mjs','teacher-model.mjs','teacher.css','app.mjs','storage-guard.mjs','home-hub.mjs','reading.mjs','core.mjs','style.css','docs/samples/keizai-free-sample.pdf','index.html?from=home','?grade=p1']){const r=await respond(m.handlers.fetch,'https://example.test/city/'+p,p.includes('?')?'navigate':'cors');assert.equal(r.fromCache,true,p);}assert.equal(m.requests.length,0);});
test('scope-specific cache name; activation only deletes earlier versions of its own scope',async()=>{const own='manabitane-s09-keizai:https://example.test/city/:';const other='manabitane-s09-keizai:https://example.test/other/:v0';const m=mock(undefined,[own+'v0',own+'v'+VERSION+ART_REVISION,other,'unrelated']);await wait(m.handlers.install);await wait(m.handlers.activate);assert.deepEqual(m.removed,[own+'v0']);assert.equal(m.opened[0],own+'v'+VERSION+ART_REVISION);const otherMock=mock('https://example.test/other/');await wait(otherMock.handlers.install);assert.notEqual(otherMock.opened[0],m.opened[0]);});
test('worker does not intercept unrelated URLs, unknown resources or non-GET',async()=>{const m=mock();for(const url of ['https://example.test/other/app.mjs','https://another.test/city/app.mjs','https://example.test/city/unknown'])assert.equal(await respond(m.handlers.fetch,url),undefined);assert.equal(await respond(m.handlers.fetch,'https://example.test/city/app.mjs','cors','POST'),undefined);});

test('all 36 dedicated term and overview images exist in exact current scoped cache',async()=>{const scope='https://example.test/city/',m=mock(scope);await wait(m.handlers.install);assert.equal(m.opened[0],'manabitane-s09-keizai:'+scope+':v'+VERSION+ART_REVISION);const paths=[...Object.values(TERM_ART).map(a=>'assets/'+a.path),...Object.values(CATEGORY_ART).map(p=>'assets/'+p)];assert.equal(Object.keys(TERM_ART).length,30);assert.equal(Object.keys(CATEGORY_ART).length,6);assert.equal(new Set(paths).size,36);for(const p of paths){assert.ok(existsSync(new URL('../'+p,import.meta.url)),p);assert.equal(m.added.filter(u=>u===scope+p).length,1,p);const r=await respond(m.handlers.fetch,scope+p);assert.equal(r.fromCache,true,p);}assert.equal(m.requests.length,0);});

test('optional online video files and changing media manifest are not precached',async()=>{const m=mock();await wait(m.handlers.install);assert.ok(!m.added.some(a=>a.includes('/assets/tutorial/')||a.endsWith('/tutorial-media.json')));});

test('worker reports its own immutable cache identity only on the explicit read-only request',()=>{const m=mock();const replies=[];const ports=[{postMessage:v=>replies.push(v)}];m.handlers.message({data:'S09_CACHE_ID',ports});assert.equal(replies.length,1);assert.equal(replies[0].cache,'manabitane-s09-keizai:https://example.test/city/:v'+VERSION+ART_REVISION);assert.equal(replies[0].scope,'https://example.test/city/');m.handlers.message({data:'skipWaiting',ports});m.handlers.message({data:'S09_CACHE_ID',ports:[]});assert.equal(replies.length,1);assert.deepEqual(m.removed,[]);assert.deepEqual(m.opened,[]);});

test('install uses versioned no-store network requests but stores canonical exact keys',async()=>{const m=mock();await wait(m.handlers.install);assert.equal(m.installRequests.length,m.added.length);for(const request of m.installRequests){assert.equal(request.cache,'no-store');assert.equal(new URL(request.url).searchParams.get('s09-release'),VERSION+ART_REVISION);}assert.ok(m.added.every(u=>!new URL(u).search));assert.equal(m.cacheHits.size,m.added.length);});
test('missing HTTP resource or wrong core version or incomplete cache rejects install and removes only the new cache',async()=>{for(const opts of [{fail:'app.mjs'},{wrongVersion:true},{drop:'app.mjs'}]){const m=mock(undefined,['unrelated-cache','manabitane-s09-keizai:https://example.test/city/:v1.0.0-rc.29'+ART_REVISION],opts);await assert.rejects(wait(m.handlers.install),/Precache HTTP failure|Core version mismatch|Incomplete precache/);assert.deepEqual(m.removed,[m.opened[0]]);assert.ok(m.removed[0].includes(VERSION));}});
test('a missing active cache resource fails closed instead of serving a different release over the network',async()=>{const m=mock();await wait(m.handlers.install);const url='https://example.test/city/app.mjs';m.cacheHits.delete(url);const r=await respond(m.handlers.fetch,url);assert.equal(r.status,503);assert.equal(m.requests.length,0);});
