import assert from 'node:assert/strict';
import {STORY_BANDS,STORY_CHAPTERS,CLASSROOM_STEPS,bandForGrade,storyRoute,storyResult,storyFresh,currentChapter,storyPredict,storyReveal,storyNext} from '../learning-stories.mjs';
const expected={'first-change':'10','next-shopping':'3','two-shops':'5','shop-profit':'14',delivery:'3','public-budget':'12',interest:'compound',exchange:'more'};
assert.equal(STORY_BANDS.length,4);assert.equal(STORY_CHAPTERS.length,8);
assert.equal(CLASSROOM_STEPS.reduce((n,x)=>n+x.minutes,0),45);
for(const [grade,band] of Object.entries({p1:'lower',p2:'lower',p3:'middle',p4:'middle',p5:'upper',p6:'upper',j1:'advanced',j2:'advanced',j3:'advanced',high:'advanced'}))assert.equal(bandForGrade(grade),band);
assert.equal(bandForGrade('free'),null);
assert.deepEqual(storyRoute('?mode=teacher&band=upper'),{teacher:true,band:'upper'});
assert.deepEqual(storyRoute('?grade=p4'),{teacher:false,band:'middle'});
assert.equal(storyRoute('?band=bad&band=upper').band,null);
assert.equal(storyRoute('?mode=teacher&mode=learner').teacher,false);
for(const b of STORY_BANDS){
 let s=storyFresh(b.id);
 for(const id of b.chapters){
  const c=currentChapter(s),r=storyResult(id);
  assert.equal(c.id,id);assert.equal(r.answer,expected[id]);
  assert.equal(storyNext(s),null);assert.equal(storyReveal(s),null);assert.equal(storyPredict(s,'not-an-answer'),null);
  const wrong=c.choices.find(x=>x.id!==r.answer).id,old=JSON.stringify(s),picked=storyPredict(s,wrong);
  assert.equal(JSON.stringify(s),old);
  const shown=storyReveal(picked);assert(shown.revealed);assert.equal(storyReveal(shown),null);assert.equal(storyPredict(shown,r.answer),null);
  assert.deepEqual(shown.answers.at(-1),{id,prediction:wrong});
  s=storyNext(shown);
 }
 assert.equal(s.answers.length,2);assert.equal(currentChapter(s),undefined);assert.equal(storyNext(s),null);
}
assert.throws(()=>storyResult('bad'));
console.log('RC73–74: eight calculated answers, four bands, route validation, prediction/reveal and 45-minute plan verified');
