import {RESEARCH_CASES,compareResearch} from '../research.mjs';
import * as api from '../research-visual-state.mjs';
function runResearchStateTests(cases,api,models){
 const {createResearchState,researchProgress,researchTransition,researchComparisonRows}=api;
 let checks=0;const check=(ok,m)=>{if(!ok)throw Error(m);checks++;};
 for(const c of cases){
  const initial=createResearchState(c.id),copy=JSON.stringify(initial);
  check(initial.question===0&&initial.answers.every(x=>x===null),'initial '+c.id);
  check(researchTransition(initial,'reveal')===initial,'locked reveal '+c.id);
  check(researchTransition(initial,'condition',c.baseline)===initial,'locked condition '+c.id);
  check(researchTransition(initial,'answer','1-0')===initial,'inactive question '+c.id);
  check(researchTransition(initial,'answer','x')===initial,'invalid answer '+c.id);
  check(researchTransition(initial,'question','99')===initial,'invalid navigation '+c.id);
  let s=initial;
  for(let i=0;i<c.questions.length;i++){
   s=researchTransition(s,'question',String(i));const q=c.questions[i],bad=q.choices.findIndex((_,j)=>j!==q.correct);
   s=researchTransition(s,'answer',i+'-'+bad);check(!researchProgress(s).correct[i],'incorrect '+c.id+' '+i);
   s=researchTransition(s,'answer',i+'-'+q.correct);check(researchProgress(s).correct[i],'correct '+c.id+' '+i);
  }
  check(researchProgress(s).complete,'unlocked '+c.id);
  for(const choice of c.choices){
   s=researchTransition(s,'condition',choice.value);check(s.value===choice.value&&!s.shown,'valid condition '+c.id);
   const rows=researchComparisonRows(c.id,choice.value),actual=models.compareResearch(c.id,choice.value);
   check(rows.rows.length===actual.baseline.length,'metric count '+c.id);
   check(rows.rows.every((row,i)=>row.before===actual.baseline[i].value&&row.after===actual.selected[i].value&&row.delta===Math.round((row.after-row.before)*100)/100&&row.unit===actual.selected[i].unit),'exact comparison '+c.id);
   s=researchTransition(s,'reveal');check(s.shown,'reveal '+c.id);s=researchTransition(s,'reveal');check(!s.shown,'hide '+c.id);
  }
  s=researchTransition(s,'reveal');s=researchTransition(s,'question','0');
  const wrong=c.questions[0].choices.findIndex((_,i)=>i!==c.questions[0].correct);
  s=researchTransition(s,'answer','0-'+wrong);check(!s.shown&&!researchProgress(s).complete,'relock after answer changed '+c.id);
  check(JSON.stringify(initial)===copy,'immutable '+c.id);
  check(researchTransition(s,'reset').answers.every(x=>x===null),'reset '+c.id);
 }
 const start=createResearchState(cases[0].id);check(researchTransition(start,'topic',cases.at(-1).id).id===cases.at(-1).id,'topic switch');check(researchTransition(start,'topic','wrong')===start,'invalid topic');
 return checks;
}
console.log('Research state and model checks: '+runResearchStateTests(RESEARCH_CASES,api,{compareResearch})+' passed');
