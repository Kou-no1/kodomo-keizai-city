import test from 'node:test';
import assert from 'node:assert/strict';
import {fresh} from '../core.mjs';
import {marketDraft} from '../shopping.mjs';
import {storyDraft} from '../story.mjs';
import {WORKSHEETS,getWorksheet,worksheetSelection,worksheetStatus,worksheetView} from '../worksheet-route.mjs';
test('all ten paper IDs resolve to existing unique model targets',()=>{
 assert.deepEqual(WORKSHEETS.map(r=>r.worksheetId),Array.from({length:10},(_,i)=>'S09-W'+String(i+1).padStart(2,'0')));
 assert.deepEqual(WORKSHEETS.map(r=>[r.mode,r.contentId]),[['shopping','first'],['family','budget'],['store','stationery'],['bank','interest'],['mayor','everyday'],['logistics','route'],['cycle','normal'],['story','bread-price'],['trade','import'],['story','empty-shelf']]);
 assert.ok(WORKSHEETS.every(r=>r.appId==='S09'&&r.title&&r.activity&&r.art));
});
test('worksheet query accepts only a single registered ID or all',()=>{
 assert.equal(worksheetSelection('?grade=p1'),null);
 assert.deepEqual(worksheetSelection('?worksheet=all'),{id:null,invalid:false});
 for(const r of WORKSHEETS)assert.deepEqual(worksheetSelection('?worksheet='+r.worksheetId),{id:r.worksheetId,invalid:false});
 for(const value of ['','UNKNOWN','%3Cscript%3E','S09-W11','S09-W01&worksheet=S09-W02'])assert.deepEqual(worksheetSelection('?worksheet='+value),{id:null,invalid:true});
});
test('same draft resumes; other draft keeps existing confirmation path',()=>{
 const s=fresh(),w1=getWorksheet('S09-W01'),w8=getWorksheet('S09-W08'),w10=getWorksheet('S09-W10');
 assert.deepEqual(worksheetStatus(s,w1),{action:'market-start',same:false,conflict:false});
 s.shopping.draft=marketDraft('first');
 s.story.draft=storyDraft('bread-price');
 s.draft={input:{lesson:'budget'}};
 assert.equal(worksheetStatus(s,w1).action,'market-resume');
 assert.equal(worksheetStatus(s,w8).action,'story-resume');
 assert.deepEqual(worksheetStatus(s,w10),{action:'story-start',same:false,conflict:true});
 assert.equal(worksheetStatus(s,getWorksheet('S09-W02')).action,'resume');
});
test('rendering routes is read-only, filters direct selection, and never echoes unknown input',()=>{
 const s=fresh(),before=JSON.stringify(s),html=worksheetView(s,worksheetSelection('?worksheet=S09-W01'));
 assert.equal((html.match(/data-worksheet-id=/g)||[]).length,1);
 assert.ok(html.includes('data-id="first"'));
 const invalid=worksheetView(s,worksheetSelection('?worksheet=%3Cscript%3E'));
 assert.equal((invalid.match(/data-worksheet-id=/g)||[]).length,10);
 assert.ok(!invalid.includes('<script>'));
 assert.ok(invalid.includes('ワーク番号が見つかりません'));
 assert.equal(JSON.stringify(s),before);
});
