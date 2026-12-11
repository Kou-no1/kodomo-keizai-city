import test from 'node:test';
import assert from 'node:assert/strict';
import {MAP_CASES,getMapCase,mapResult,mapPrediction,mapCasesForTerm} from '../economy-map.mjs';
import {getTerm} from '../glossary.mjs';
import {getWorksheet} from '../worksheet-route.mjs';
import {getResearch} from '../research.mjs';
const values=(id,v)=>Object.fromEntries(mapResult(id,v).groups.flat().map(n=>[n.id,n.value]));
test('four maps, eleven conditions, unique nodes, valid terms/links and only previous-level parent references',()=>{
 assert.equal(MAP_CASES.length,4);let count=0;
 for(const s of MAP_CASES){assert.ok(getWorksheet(s.worksheet)&&getResearch(s.research));assert.ok(s.values.some(o=>o.id===s.baseline)&&s.values.some(o=>o.id===s.initial));for(const o of s.values){const r=mapResult(s.id,o.id),seen=new Set();for(const level of r.groups){for(const n of level){assert.ok(!seen.has(n.id));assert.ok(getTerm(n.term));assert.ok(n.from.every(id=>seen.has(id)));assert.equal(n.delta,n.value-n.before);assert.ok(Number.isSafeInteger(n.value));}for(const n of level)seen.add(n.id);}assert.ok(seen.has(s.target));count++;}}assert.equal(count,11);
});
test('fuel compares household purchase, demand, sold units and gross margin independently',()=>{
 assert.deepEqual(values('fuel','normal'),{freight:1,price:8,spend:16,demand:18,wallet:24,sold:16,gross:32});
 assert.deepEqual(values('fuel','fuel'),{freight:3,price:10,spend:20,demand:14,wallet:20,sold:14,gross:28});
 assert.equal(mapResult('fuel','fuel').direction,'down');
});
test('delivery compares unchanged price and demand with a changed transport cap and shortage',()=>{
 assert.deepEqual(values('delivery','normal'),{cap:20,arrived:16,factory:0,sold:16,unmet:2});
 assert.deepEqual(values('delivery','route'),{cap:8,arrived:8,factory:8,sold:8,unmet:10});
});
test('exchange preserves separate currency units and two branches with signed export difference',()=>{
 for(const v of [100,120,150,180])assert.deepEqual(values('exchange',String(v)),{rate:v,'import-total':40*v+1000,'export-revenue':60*v,'import-remaining':14000-40*v,'export-difference':60*v-6250});
 assert.equal(values('exchange','100')['export-difference'],-250);
});
test('tax reconciles the two perspectives and fixed base services',()=>{
 for(const v of [5,10,15])assert.deepEqual(values('tax',String(v)),{rate:v,tax:2*v,remaining:200-2*v,revenue:2*v+20,available:2*v+16});
});
test('prediction checks actual change, supports same, rejects unregistered and prototype IDs',()=>{
 assert.equal(mapPrediction('fuel','fuel','down').correct,true);assert.equal(mapPrediction('fuel','fuel','up').correct,false);assert.equal(mapPrediction('fuel','normal','same').correct,true);
 assert.equal(mapPrediction('tax','5','down').correct,true);assert.equal(mapPrediction('exchange','100','up').correct,true);
 for(const id of ['bad','constructor','__proto__'])assert.equal(mapResult(id,'fuel'),null);
 assert.equal(mapResult('fuel','bad'),null);assert.equal(mapPrediction('fuel','fuel','bad'),null);
 assert.ok(mapCasesForTerm('budget').some(c=>c.id==='fuel'));assert.deepEqual(mapCasesForTerm('bad'),[]);assert.equal(getMapCase('bad'),undefined);
});
