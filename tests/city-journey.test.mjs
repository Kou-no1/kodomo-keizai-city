import assert from 'node:assert/strict';
import {JOURNEY_SCENARIOS,JOURNEY_STAGES,journeyFresh,journeyChoose,journeyNext,journeyBack,journeyReady,journeyPreview,journeyMetrics,journeyPrefix} from '../city-journey.mjs';
import {cycleReplay} from '../cycle.mjs';
const choices={produce:8,process:8,order:8,price:5,buy:6,tax:20,service:8,deposit:10};
for(const scenario of JOURNEY_SCENARIOS){
 let s=journeyFresh(scenario.id);
 const initial=JSON.stringify(s);
 assert.equal(journeyNext(s),null);
 assert.equal(journeyChoose(s,'price',5),null);
 assert.equal(journeyChoose(s,'produce',999),null);
 assert.equal(JSON.stringify(s),initial);
 for(const stage of JOURNEY_STAGES){
  assert(!journeyReady(s));
  for(const field of stage.fields){
   const before=JSON.stringify(s);
   const next=journeyChoose(s,field.id,choices[field.id]);
   assert(next);
   assert.equal(JSON.stringify(s),before);
   s=next;
  }
  const day=journeyPreview(s);
  assert.deepEqual(day,cycleReplay(s.scenario,[...journeyPrefix(),s.plan]).days.at(-1));
  assert(day.verified);
  assert.equal(day.total,300);
  assert(journeyMetrics(s,day).every(m=>Number.isSafeInteger(m.value)&&m.value>=0));
  assert(journeyReady(s));
  s=journeyNext(s);
 }
 assert.equal(s.step,JOURNEY_STAGES.length);
 assert.equal(journeyNext(s),null);
 assert.equal(journeyChoose(s,'deposit',0),null);
 const day=journeyPreview(s);
 assert.equal(day.remaining,day.created-day.consumed);
 if(scenario.id==='harvest'){assert.equal(day.produced,3);assert.equal(day.processed,3);assert.equal(day.bought,5);}
 if(scenario.id==='transport')assert(day.shipped<=3);
 const previous=journeyBack(s);
 assert.equal(previous.plan.deposit,10);
 const edited=journeyNext(journeyChoose(previous,'deposit',0));
 assert.equal(journeyPreview(edited).savings,0);
 assert.equal(journeyPreview(edited).total,300);
}
assert.deepEqual(journeyPreview(journeyFresh('normal')).before,journeyPreview(journeyFresh('harvest')).before);
assert.throws(()=>journeyFresh('bad'));
console.log('RC68: seven stages, canonical third-day replay, scenario caps, retained edits and money conservation');
