import {test} from 'node:test';
import assert from 'node:assert/strict';
import {fresh,validateSave,defaults,GRADES} from '../core.mjs';
import {CURRICULUM_GRADES,learningRoute,learningStatus,recommendStep} from '../curriculum.mjs';
import {marketDraft} from '../shopping.mjs';
import {tradeDraft} from '../trade.mjs';
import {storyDraft} from '../story.mjs';
import {bankDraft} from '../bank.mjs';
import {curriculumView} from '../curriculum-ui.mjs';
const stub=(data)=>({id:'sample',time:'2026-12-09T00:00:00Z',data});
test('11 routes, including free choice; 44 valid direct targets without duplicate within each route',()=>{
 assert.deepEqual(new Set(CURRICULUM_GRADES),new Set(GRADES.map(g=>g.id)));
 for(const grade of CURRICULUM_GRADES){const r=learningRoute(grade);assert.equal(r.steps.length,4);assert.equal(new Set(r.steps.map(s=>s.kind+':'+s.id)).size,4);for(const [i,s] of r.steps.entries()){assert.equal(s.step,i+1);assert.ok(s.title&&s.goal&&s.start&&s.resume&&s.art);}}
 assert.deepEqual(learningRoute(null),learningRoute('free'));
});
test('start at the first step; prioritize a matching draft without falsely assigning it to others',()=>{const s=fresh(),r=learningRoute('p1');assert.equal(recommendStep(s,r.steps).id,'first');s.shopping.draft=marketDraft('picnic');assert.deepEqual(learningStatus(s,r.steps[2]),{draft:true,done:false});assert.equal(recommendStep(s,r.steps).id,'picnic');assert.equal(learningStatus(s,r.steps[0]).draft,false);});
test('completed records count only exact mode and id; record is not a proficiency score',()=>{const s=fresh(),r=learningRoute('j2');s.bank.history=[stub(bankDraft('interest'))];s.trade.history=[stub(tradeDraft('import'))];s.story.history=[stub(storyDraft('savings'))];assert.equal(learningStatus(s,r.steps[0]).done,false);assert.equal(learningStatus(s,r.steps[1]).done,true);assert.equal(learningStatus(s,r.steps[3]).done,true);assert.equal(recommendStep(s,r.steps).id,'account');});
test('legacy family history and draft checked via nested input; all recorded recommends review',()=>{const s=fresh(),r=learningRoute('p4');s.history=[{id:'a',input:defaults('normal','budget')}];s.draft={step:1,input:defaults('normal','city')};assert.deepEqual(learningStatus(s,r.steps[0]),{draft:false,done:true});const p=learningRoute('p1');s.shopping.history=p.steps.slice(0,3).map((a,i)=>({...stub(marketDraft(a.id)),id:String(i)}));s.story.history=[stub(storyDraft('afford'))];assert.equal(recommendStep(s,p.steps).id,'first');});
test('reading recommendations and switching grade never mutates the validated save',()=>{const s=fresh();s.shopping.draft=marketDraft('first');const before=JSON.stringify(s);for(const g of CURRICULUM_GRADES){curriculumView({...s,grade:g});}assert.equal(JSON.stringify(s),before);assert.deepEqual(validateSave(JSON.parse(before)),s);});
