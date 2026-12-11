import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {tutorialMedia} from '../tutorial-media.mjs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url));
const json=p=>JSON.parse(read(p));
const catalog=json('tutorial-catalog.json'), reviewed=json('docs/TUTORIAL-REVIEWED.json'), manifest=json('tutorial-media.json');
const sha=b=>createHash('sha256').update(b).digest('hex');
test('all three registered videos match the reviewed source, sizes and hashes, with exactly nine media files',()=>{
 assert.equal(manifest.status,'reviewed');assert.equal(manifest.source_commit,reviewed.source_commit);
 const media=tutorialMedia(catalog,manifest);assert.ok(media);assert.equal(media.size,3);
 const expected=[];
 for(const row of reviewed.videos){
  const v=media.get(row.id);assert.ok(v);assert.equal(v.seconds,row.seconds);
  for(const [name,meta] of Object.entries(row.files)){
   const b=read('assets/tutorial/'+name);assert.equal(b.length,meta.bytes,name);assert.equal(sha(b),meta.sha256,name);expected.push(name);
  }
  assert.equal(v.sha256,row.files[row.id+'.mp4'].sha256);assert.equal(v.bytes,row.files[row.id+'.mp4'].bytes);
 }
 assert.deepEqual(readdirSync(new URL('../assets/tutorial/',import.meta.url)).sort(),expected.sort());assert.equal(expected.length,9);
});
test('all registered Japanese subtitle timelines match the same transcript steps and duration',()=>{
 const clock=n=>String(Math.floor(n/3600)).padStart(2,'0')+':'+String(Math.floor(n/60)%60).padStart(2,'0')+':'+String(n%60).padStart(2,'0')+'.000';
 for(const row of catalog){let sec=0;const lines=['WEBVTT',''];for(const step of row.steps){const end=sec+step.seconds;lines.push(clock(sec)+' --> '+clock(end),step.caption,'');sec=end;}assert.equal(read('assets/tutorial/'+row.id+'.vtt').toString('utf8'),lines.join('\n')+'\n');}
});
