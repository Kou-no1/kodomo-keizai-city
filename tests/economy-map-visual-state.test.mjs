import * as model from '../economy-map.mjs';
import * as api from '../economy-map-visual-state.mjs';
function runMapTests(model,api){
 const {mapGraph,createMapState,mapTransition,signedDelta}=api;let n=0;const check=(ok,m)=>{if(!ok)throw Error(m);n++;};const throws=(fn,m)=>{let failed=false;try{fn();}catch{failed=true;}check(failed,m);};
 for(const c of model.MAP_CASES){
  const initial=createMapState(c.id),snapshot=JSON.stringify(initial);
  check(initial.choice===c.initial&&initial.prediction===null&&initial.visibleLevels===0,'init '+c.id);
  for(const a of ['reveal','next','all'])check(mapTransition(initial,a)===initial,'locked '+a);
  check(mapTransition(initial,'predict','unknown')===initial,'invalid prediction');
  check(mapTransition(initial,'choice','unknown')===initial,'invalid choice');
  for(const opt of c.values){
   const raw=model.mapResult(c.id,opt.id),graph=mapGraph(raw),nodes=graph.groups.flat(),expected=raw.groups.flat();
   check(nodes.length===expected.length&&graph.total===expected.length,'all nodes');
   check(graph.target.id===raw.target.id&&graph.target.value===raw.target.value,'target');
   check(nodes.every((x,i)=>x.id===expected[i].id&&x.before===expected[i].before&&x.value===expected[i].value&&x.delta===expected[i].delta&&x.unit===expected[i].unit&&x.number===i+1),'exact canonical values');
   check(JSON.stringify(graph.links)===JSON.stringify(expected.flatMap(x=>x.from.map(id=>({from:id,to:x.id})))),'exact graph links');
   check(nodes.every(x=>x.parents.every(p=>nodes.find(q=>q.id===p.id).level<x.level&&nodes.find(q=>q.id===p.id).number===p.number)),'parents precede children');
   check(nodes.every(x=>signedDelta(x.delta,x.unit).direction===(x.delta>0?'up':x.delta<0?'down':'same')),'delta signs');
   let s=mapTransition(initial,'choice',opt.id);
   check(s.choice===opt.id&&s.visibleLevels===0,'choose');
   for(const pred of ['up','same','down']){
    s=mapTransition(s,'predict',pred);check(s.prediction===pred&&s.visibleLevels===0,'prediction');
    check(model.mapPrediction(c.id,opt.id,pred).correct===(raw.direction===pred),'prediction truth');
    s=mapTransition(s,'reveal');check(s.visibleLevels===1,'first step');
    const all=mapTransition(s,'all');check(all.visibleLevels===raw.groups.length,'show all');
    while(s.visibleLevels<raw.groups.length){const old=s.visibleLevels;s=mapTransition(s,'next');check(s.visibleLevels===old+1,'next exactly one');}
    check(mapTransition(s,'next')===s&&mapTransition(s,'all')===s,'final bounds');
   }
   check(mapTransition(s,'reset').prediction===null&&mapTransition(s,'reset').visibleLevels===0,'reset');
   check(mapTransition(s,'choice',opt.id).visibleLevels===0,'change clears reveal');
  }
  check(JSON.stringify(initial)===snapshot,'read-only');
 }
 check(signedDelta(-3,'%').unit==='ポイント'&&signedDelta(-3,'%').sign==='−','percentage points');
 check(signedDelta(0,'C').direction==='same'&&signedDelta(0,'C').amount===0,'zero');
 check(mapTransition(createMapState('fuel'),'topic','tax').id==='tax','switch topic');
 const valid=model.mapResult('fuel','fuel');
 throws(()=>mapGraph({...valid,groups:[valid.groups[0],[{...valid.groups[1][0],from:['missing']}]]}),'missing parent rejected');
 throws(()=>mapGraph({...valid,groups:[[{...valid.groups[0][0],delta:999}]]}),'wrong delta rejected');
 return n;
}
console.log('Map state and model checks: '+runMapTests(model,api)+' passed');
