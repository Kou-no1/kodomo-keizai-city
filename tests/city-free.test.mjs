import assert from 'node:assert/strict';
import {FREE_FIELDS,FREE_SCENARIOS,FREE_DAYS,freeFresh,freeChoose,freePreview,freeConfirm,freeNext,freeUndo,freeReplay,freeScenarios,flowRows,stockRows} from '../city-free.mjs';
import {cycleDefault,cycleReplay,CYCLE_FIELDS} from '../cycle.mjs';
assert.equal(FREE_FIELDS.length,8);
let checks=0;
for(const s of FREE_SCENARIOS){
 let state=freeFresh(s.id);
 assert.equal(freeNext(state),null);
 assert.equal(freeUndo(state),null);
 assert.equal(freeChoose(state,'__proto__',1),null);
 assert.equal(freeChoose(state,'tax',1),null);
 assert.equal(freeChoose(state,'produce',9),null);
 assert.equal(freeScenarios(state).length,0);
 for(let i=0;i<FREE_DAYS;i++){
  for(const field of FREE_FIELDS){
   const [lo,hi,step]=CYCLE_FIELDS[field.id];
   for(let n=lo;n<=hi;n+=step){
    const before=JSON.stringify(state),changed=freeChoose(state,field.id,n),d=freePreview(changed);
    assert.equal(JSON.stringify(state),before);
    assert.equal(d.total,300);
    assert(d.verified);
    assert(flowRows(s.id,d).every(x=>x.actual<=x.planned&&x.limited===(x.reason.length>0)));
    assert(stockRows(d).every(x=>x.before+x.added-x.used===x.after));
    checks++;
   }
  }
  state=freeChoose(state,'produce',8);
  state=freeChoose(state,'deposit',i===0?10:i===1?-5:0);
  const d=freePreview(state),snapshot=JSON.stringify(state);
  assert.deepEqual(d,cycleReplay(s.id,[...state.plans,state.plan]).days.at(-1));
  if(s.id==='harvest'&&i===2)assert.equal(d.produced,3);
  if(s.id==='transport'&&i===2)assert(d.shipped<=3);
  const committed=freeConfirm(state);
  assert.equal(JSON.stringify(state),snapshot);
  assert.equal(committed.plans.length,i+1);
  assert.deepEqual(freeReplay(committed).days.at(-1),d);
  assert.equal(freeConfirm(committed),null);
  assert.equal(freeChoose(committed,'price',5),null);
  assert.deepEqual(freeUndo(committed),state);
  const next=freeNext(committed);
  if(i<FREE_DAYS-1){
   const n=freePreview(next);
   assert.deepEqual(n.before,d.cash);
   assert.deepEqual(n.stockBefore,d.stock);
   assert.equal(n.depositBefore,d.savings);
  }
  state=next;
 }
 assert.equal(state.phase,'final');
 assert.equal(freeConfirm(state),null);
 assert.equal(freeNext(state),null);
 const r=freeReplay(state);
 assert.equal(r.created-r.consumed,Object.values(r.stock).reduce((a,b)=>a+b,0));
 assert.equal(freeScenarios(state).length,3);
 assert(freeScenarios(state).every(x=>x.total===300));
 const same=freeScenarios(state).find(x=>x.id===s.id);
 assert.equal(same.bought,r.consumed);
 assert.equal(same.missing,r.missing);
}
assert.throws(()=>freeFresh('bad'));
console.log('RC71–72: '+checks+' exact flow / stock previews, five-day carry-over, undo and scenario replay checks');
