import test from 'node:test';
import assert from 'node:assert/strict';
import {getTerm} from '../glossary.mjs';
import {VISUAL_EXAMPLES,visualResult} from '../glossary-visual.mjs';
const amounts=(id,v)=>visualResult(id,v).metrics.map(m=>m.amount);
const bars=(id,v)=>visualResult(id,v).diagram.rows.map(r=>r.amount);
const ids=['production','logistics','supply','demand','prices'];
test('five supply terms have twenty valid conditions and fixed-scale exact diagrams',()=>{
 let count=0;for(const id of ids){assert.equal(getTerm(id).category,'supply');const e=VISUAL_EXAMPLES[id];assert.equal(e.values.length,4);
  for(const o of e.values){const r=visualResult(id,o.id),d=r.diagram;assert.equal(d.max,id==='prices'?12:24);assert.ok(d.caption&&d.unit&&d.rows.length>=4);assert.ok(d.rows.every(x=>x.label&&Number.isInteger(x.amount)&&x.amount>=0&&x.amount<=d.max));count++;}
  assert.equal(visualResult(id,999),null);
 }assert.equal(count,20);
});
test('production caps, raw shortages and five flow stages reconcile independently',()=>{
 for(const n of [8,16,20,24]){const received=Math.min(n,20),sold=Math.min(received,18);assert.deepEqual(amounts('production',n),[n,received,received,n-received]);assert.deepEqual(bars('production',n),[n,received,received,received,sold]);}
});
test('logistics isolates matched route comparisons and separates factory stock and price',()=>{
 const expected=[[16,16,0,8],[16,8,8,8],[16,12,4,9],[16,12,4,9]];
 for(let i=0;i<4;i++){assert.deepEqual(amounts('logistics',i),expected[i]);assert.deepEqual(bars('logistics',i),[16,16,16,expected[i][1],expected[i][1]]);}
});
test('harvest supply caps are distinct from orders and unmet supply',()=>{
 const expected=[[8,20,8,0],[16,20,16,0],[8,8,8,0],[16,8,8,8]];
 for(let i=0;i<4;i++){assert.deepEqual(amounts('supply',i),expected[i]);assert.deepEqual(bars('supply',i),expected[i]);}
});
test('fictional demand has purchase shortage and unsold stock, not an actual forecast',()=>{
 for(const m of [0,1,2,4]){const price=6+m,wanted=Math.max(0,18-2*(price-8)),sold=Math.min(16,wanted);assert.deepEqual(amounts('demand',m),[price,wanted,sold,wanted-sold,16-sold]);assert.deepEqual(bars('demand',m),[16,wanted,sold,wanted-sold,16-sold]);}
});
test('price breakdown and physical availability reconcile, never a price index',()=>{
 const expected=[[3,2,1,2,8],[5,2,1,2,10],[3,2,3,2,10],[3,2,1,2,8]];
 const delivered=[16,8,16,8],shortage=[2,6,0,10];
 for(let i=0;i<4;i++){const r=visualResult('prices',i);assert.deepEqual(amounts('prices',i),expected[i]);assert.deepEqual(bars('prices',i),expected[i]);assert.equal(expected[i].slice(0,4).reduce((a,b)=>a+b,0),expected[i][4]);assert.deepEqual(r.table.rows[1].slice(1),[String(expected[i][4]),String(delivered[i]),String(shortage[i])]);assert.ok(VISUAL_EXAMPLES.prices.fixed.includes('物価指数ではなく'));}
});
