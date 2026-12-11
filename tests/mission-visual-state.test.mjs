import * as model from '../mission-model.mjs';
import * as api from '../mission-visual-state.mjs';
function testMission(model,api){
 const {startMission,missionTransition,missionPresentation}=api;let n=0,combos=0;const check=(v,m)=>{if(!v)throw Error(m);n++;};
 for(const c of model.MISSION_CASES){
  const initial=startMission(c.id),snapshot=JSON.stringify(initial);check(initial.step===0&&!initial.shown,'initial');
  check(missionTransition(initial,'compare')===initial,'cannot skip');check(missionTransition(initial,'plan-a',c.initialA)===initial,'step guard');
  check(missionTransition(initial,'env','bad')===initial,'bad env');check(missionTransition(initial,'step','9')===initial,'bad step');
  for(const env of c.environments)for(const a of c.plans)for(const b of c.plans){
   combos++;
   let s=missionTransition(initial,'env',env.id);
   s=missionTransition(s,'next');s=missionTransition(s,'plan-a',a.id);
   s=missionTransition(s,'next');s=missionTransition(s,'plan-b',b.id);
   check(s.step===2&&s.env===env.id&&s.a===a.id&&s.b===b.id&&!s.shown,'choose');
   s=missionTransition(s,'compare');const p=missionPresentation(s),r=model.missionCompare(c.id,env.id,a.id,b.id);
   check(s.shown&&s.step===3&&!!p,'reveal');
   check(JSON.stringify(p.rows)===JSON.stringify(r.rows)&&p.first.valid===r.first.valid&&p.second.valid===r.second.valid&&p.samePlan===r.samePlan,'model equal');
   check(p.rows.every(m=>m.delta===m.b-m.a),'delta');
   check(p.labels.a===a.label&&p.labels.b===b.label&&p.labels.env===env.label,'labels');
   for(const pr of c.priorities){const selected=missionTransition(s,'priority',pr.id);check(selected.priority===pr.id&&selected.shown,'priority');}
   const edit=missionTransition(s,'step','1');check(edit.step===1&&!edit.shown&&edit.priority===null&&edit.a===a.id,'edit resets');
   check(missionPresentation(edit)===null,'no stale result');
  }
  check(JSON.stringify(initial)===snapshot,'immutable');
  check(JSON.stringify(missionTransition({...initial,step:3,shown:true},'reset'))===snapshot,'reset');
 }
 return {checks:n,combinations:combos};
}
console.log(testMission(model,api));
