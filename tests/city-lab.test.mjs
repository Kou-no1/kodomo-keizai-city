import assert from 'node:assert/strict';
import {LAB_JOBS,LAB_EVENTS,jobFresh,jobField,jobChoose,jobExperiment,jobTownRows,eventFresh,eventPredict,eventReveal,eventRespond,eventExperiment} from '../city-lab.mjs';
import {cycleDefault,cycleReplay} from '../cycle.mjs';
import {journeyPrefix} from '../city-journey.mjs';
const replay=(id,plan)=>cycleReplay(id,[...journeyPrefix(),plan]).days.at(-1);
assert.equal(LAB_JOBS.length,7);
let checks=0;
for(const job of LAB_JOBS){
 let initial=jobFresh(job.id);
 assert.equal(jobExperiment(initial),null);
 assert.equal(jobChoose(initial,999),null);
 assert.equal(jobField(initial,'bad'),null);
 for(const spec of job.fields){
  const state=jobField(initial,spec.id),snapshot=JSON.stringify(state);
  for(const value of spec.values){
   const next=jobChoose(state,value),r=jobExperiment(next);
   assert.equal(JSON.stringify(state),snapshot);
   assert.deepEqual(r.plan,{...cycleDefault(),[spec.id]:value});
   assert.deepEqual(r.a,replay('normal',cycleDefault()));
   assert.deepEqual(r.b,replay('normal',r.plan));
   assert.equal(r.b.total,300);
   assert(r.b.verified);
   assert.equal(r.b.remaining,r.b.created-r.b.consumed);
   assert([...r.rows,...jobTownRows(r)].every(x=>x.delta===x.after-x.before));
   checks++;
  }
 }
}
const shop=jobExperiment(jobChoose(jobFresh('shop'),5));
assert.equal(shop.a.sales,32);assert.equal(shop.b.sales,20);
assert.equal(shop.a.bought,4);assert.equal(shop.b.bought,4);
for(const event of LAB_EVENTS){
 const initial=eventFresh(event.id);
 assert.equal(eventExperiment(initial),null);
 assert.equal(eventReveal(initial),null);
 assert.equal(eventRespond(initial,event.responses[0].id),null);
 assert.equal(eventPredict(initial,'invalid'),null);
 const guessed=eventPredict(initial,'same'),revealed=eventReveal(guessed),r=eventExperiment(revealed);
 assert.equal(eventPredict(revealed,'more'),null);
 assert.equal(r.answer,'less');
 assert.equal(r.correct,false);
 assert.deepEqual(r.normal,replay('normal',cycleDefault()));
 assert.deepEqual(r.shock,replay(event.id,cycleDefault()));
 assert.deepEqual(r.normal.before,r.shock.before);
 assert.equal(r.normal.shipped,6);assert.equal(r.shock.shipped,3);
 assert.equal(r.after,null);
 for(const response of event.responses){
  const next=eventRespond(revealed,response.id),x=eventExperiment(next);
  assert.deepEqual(x.plan,{...cycleDefault(),[response.field]:response.value});
  assert.deepEqual(x.after,replay(event.id,x.plan));
  assert.equal(x.after.total,300);
  assert(x.after.verified);
  assert(x.responseRows.every(y=>y.delta===y.after-y.before));
  if(response.id==='produce-more'||response.id==='order-more')assert.equal(x.after.shipped,x.shock.shipped,'cap prevents planned increase');
  checks++;
 }
 assert.equal(eventRespond(revealed,'bad'),null);
 assert.deepEqual(initial,eventFresh(event.id));
}
console.log('RC69–70: '+checks+' single-variable job/event comparisons checked against canonical replay');
