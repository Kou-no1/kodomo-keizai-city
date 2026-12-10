import test from 'node:test';
import assert from 'node:assert/strict';
import {getTerm,TERMS} from '../glossary.mjs';
import {VISUAL_EXAMPLES,visualResult} from '../glossary-visual.mjs';
const rates=[100,120,150,180],ids=['import','export','exchange','weak-yen','trade-balance'];
const amounts=(id,v)=>visualResult(id,v).metrics.map(m=>m.amount);
const bars=(id,v)=>visualResult(id,v).diagram.rows.map(r=>r.amount);
test('all thirty glossary words now have model examples; twenty new fixed-scale conditions',()=>{
 assert.equal(Object.keys(VISUAL_EXAMPLES).length,30);
 assert.ok(TERMS.every(t=>Object.hasOwn(VISUAL_EXAMPLES,t.id)));
 let count=0;for(const id of ids){assert.equal(getTerm(id).category,'world');const e=VISUAL_EXAMPLES[id];assert.equal(e.values.length,4);
 for(const o of e.values){const r=visualResult(id,o.id),d=r.diagram;assert.equal(d.unit,'円');assert.ok(d.rows.every(x=>x.label&&Number.isSafeInteger(x.amount)&&x.amount>=0&&x.amount<=d.max));assert.ok(r.metrics.every(m=>Number.isSafeInteger(m.amount)));count++;}assert.equal(visualResult(id,999),null);}assert.equal(count,20);
});
test('imports preserve foreign goods, domestic freight and budget independently',()=>{
 for(const rate of rates){const goods=40*rate,total=goods+1000;assert.deepEqual(amounts('import',rate),[40,goods,1000,total,15000-total]);assert.deepEqual(bars('import',rate),[goods,1000,total]);}assert.equal(amounts('import',150)[3],7000);
});
test('export is revenue less costs; signed negative result is not hidden',()=>{
 for(const rate of rates){const revenue=60*rate;assert.deepEqual(amounts('export',rate),[60,revenue,5500,750,6250,revenue-6250]);assert.deepEqual(bars('export',rate),[revenue,5500,750,6250]);}assert.equal(amounts('export',100).at(-1),-250);
});
test('exchange converts exactly the same ten foreign units and holds fixed chart scale',()=>{
 for(const rate of rates){assert.deepEqual(amounts('exchange',rate),[10,rate,10*rate]);assert.deepEqual(bars('exchange',rate),[1200,10*rate]);assert.equal(visualResult('exchange',rate).diagram.max,2000);}
});
test('weak/strong yen is always relative to base 120 and both sides are compared at fixed quantity',()=>{
 for(const rate of rates){const r=visualResult('weak-yen',rate),a=40*rate+1000,b=60*rate;assert.deepEqual(amounts('weak-yen',rate),[120,rate,a,b]);assert.deepEqual(bars('weak-yen',rate),[5800,a,7200,b]);assert.ok(r.formula.endsWith((rate<120?'円高':rate>120?'円安':'変化なし')+'（Fに対して）'));assert.deepEqual(r.table.rows.map(row=>row.slice(1).map(x=>Number(x.replaceAll(',','')))),[[5800,a,a-5800],[7200,b,b-7200]]);}
});
test('trade balance covers positive, zero and negative using goods values only',()=>{
 for(const n of [3,6,8,10]){const i=n*8*150;assert.deepEqual(amounts('trade-balance',n),[7200,i,7200-i]);assert.deepEqual(bars('trade-balance',n),[7200,i]);}assert.deepEqual([3,6,8,10].map(n=>amounts('trade-balance',n).at(-1)),[3600,0,-2400,-4800]);
});
