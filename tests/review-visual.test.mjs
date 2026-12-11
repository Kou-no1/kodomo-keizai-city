import * as model from '../review-model.mjs';
import * as api from '../review-visual.mjs';
function testReview(model,api){
 let checks=0,questions=0,illustrated=0;const check=(v,m)=>{if(!v)throw Error(m);checks++;};
 const outcomes=['independent','supported','explained'];
 for(const c of model.REVIEW_COURSES){
  const initial=model.startReview(c.grade),snapshot=JSON.stringify(initial);check(initial.answers.length===4&&initial.index===0&&!initial.done,'start');
  for(const q of c.questions){
   questions++;const v=api.reviewVisual(q.id);check(!!v&&v.art==='glossary/'+q.term&&Array.isArray(v.facts),'visual '+q.id);
   check(v.facts.every(x=>x.length>=2&&typeof x[0]==='string'&&typeof x[1]==='string'&&x[0]&&x[1]),'facts '+q.id);
   if(v.facts.length)illustrated++;
  }
  for(const outcome of outcomes){
   let s=model.startReview(c.grade);
   for(let i=0;i<c.questions.length;i++){
    const q=c.questions[i];check(model.reviewAction(s,'next')===null,'next locked');
    check(model.reviewAction(s,'answer',-1)===null,'invalid answer');
    if(outcome==='supported'){
     const wrong=q.choices.findIndex((_,j)=>j!==q.correct);
     s=model.reviewAction(s,'answer',wrong);check(s.answers[i].wrong===1&&s.answers[i].hint&&!s.answers[i].outcome,'retry');
     s=model.reviewAction(s,'hint');check(s.answers[i].hint,'hint');
    }
    s=outcome==='explained'?model.reviewAction(s,'explain'):model.reviewAction(s,'answer',q.correct);
    check(s.answers[i].outcome===outcome,'outcome '+outcome);
    check(model.reviewAction(s,'answer',q.correct)===null,'answer locked');
    const next=model.reviewAction(s,'next');check(!!next,'next');s=next;
   }
   check(s.done&&model.reviewSummary(s).every(x=>x.outcome===outcome),'summary');
   check(model.reviewAction(s,'next')===null,'complete locked');
  }
  check(JSON.stringify(initial)===snapshot,'immutable');
 }
 check(api.reviewVisual('not-a-question')===null,'unknown');
 check(model.startReview('invalid').grade==='free','fallback');
 return {checks,questions,illustrated,courses:model.REVIEW_COURSES.length};
}
console.log(testReview(model,api));
