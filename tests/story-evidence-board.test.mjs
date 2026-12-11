import * as api from '../story-evidence-board.mjs';
import * as model from '../story.mjs';
function testStoryBoard(api,model){
 let checks=0,investigateCases=0,reasonCases=0;const check=(ok,m)=>{if(!ok)throw Error(m);checks++;};
 for(const c of model.STORY_CASES){
  const ids=c.evidence.map(e=>e[0]);
  for(let mask=0;mask<16;mask++){
   let d=model.storyDraft(c.id);for(let i=0;i<4;i++)if(mask&(1<<i))d=model.storyChange(d,'visit',ids[i]);
   investigateCases++;const v=api.storyBoardState(c,d),html=api.storyCollectBoard(c,d),snap=JSON.stringify(d);
   check(v.unopened.length+v.collected.length===4&&v.collected.length===d.seen.length,'conservation');
   check((html.match(/data-action="story-visit"/g)||[]).length===4-d.seen.length,'unread controls');
   check((html.match(/data-story-doc=/g)||[]).length===d.seen.length,'collected objects');
   for(const item of v.unopened)check(!html.includes('data-story-doc="'+item.id+'"'),'unopened not exposed');
   check(!!model.storyChange(d,'advance')===(d.seen.length===4),'advance guarded');
   check(JSON.stringify(d)===snap,'read only');
  }
  let ready=model.storyDraft(c.id);for(const id of ids)ready=model.storyChange(ready,'visit',id);ready=model.storyChange(ready,'advance');
  for(let mask=0;mask<16;mask++){const selected=ids.filter((_,i)=>mask&(1<<i));if(selected.length>2)continue;
   for(const hypothesis of [null,0,1,2]){
    let d={...ready,hypothesis};for(const id of selected)d=model.storyChange(d,'select',id);
    reasonCases++;const snap=JSON.stringify(d),v=api.storyBoardState(c,d),html=api.storyReasonBoard(c,d);
    check(v.desk.length+v.selected.length===4&&v.selected.length===selected.length,'exact partition');
    check((html.match(/data-story-source="board"/g)||[]).length===selected.length,'pinned documents');
    check((html.match(/data-story-source="desk"/g)||[]).length===4-selected.length,'desk documents');
    check((html.match(/data-action="story-select"/g)||[]).length===4,'exactly one per document');
    check(!/data-(correct|support)=/.test(html),'no encoded solution');
    for(const id of selected){const removed=model.storyChange(d,'select',id);check(!removed.selected.includes(id)&&removed.selected.length===selected.length-1,'undo');}
    const advance=model.storyChange(d,'advance');check(!!advance===model.storyDiagnosis(d),'original diagnosis');
    if(advance){check((api.storyProof(c,advance).match(/data-story-doc=/g)||[]).length===2,'confirmed evidence');for(const i of [0,1,2]){const answer=model.storyChange(advance,'comparison',i);check(!!model.storyChange(answer,'advance')===(i===c.answer),'canonical comparison');}}
    check(JSON.stringify(d)===snap,'read only');
   }
  }
  const docs=api.storyBoardState(c,ready).items;for(const doc of docs)for(const line of doc.lines){const fact=api.docFacts(doc);const colon=line.indexOf('：');check(colon<0?fact.includes(line):fact.includes(line.slice(0,colon))&&fact.includes(line.slice(colon+1).trim()),'all factual strings retained');}
 }
 const events=new Map();let clicks=0;const mk=(name,dataset)=>({dataset,disabled:false,click(){clicks++;},classList:{add(){},remove(){}},contains(){return false},addEventListener(k,f){events.set(name+':'+k,f);}});
 for(const [from,to,wrong] of [['unopened','notebook','board'],['desk','board','desk'],['board','desk','board']]){
  const s=mk('s',{storySource:from,id:'cost'}),a=mk('a',{storyDrop:to}),b=mk('b',{storyDrop:wrong});clicks=0;
  api.attachStoryDrag({querySelectorAll(q){return q==='[data-story-source]'?[s]:[a,b]}});
  const data={},dt={types:['application/x-keizai-evidence'],setData(k,v){data[k]=v},getData(k){return data[k]}},e={dataTransfer:dt,preventDefault(){}};
  events.get('s:dragstart')(e);events.get('b:drop')(e);check(clicks===0,'wrong drop');events.get('a:drop')(e);check(clicks===1,'correct drop');events.get('a:drop')(e);check(clicks===1,'duplicate');s.disabled=true;check(!api.storyDropTarget(s,a),'disabled');
 }
 check(!api.storyDropTarget({dataset:{storySource:'unknown'}},{dataset:{}}),'unknown source rejected');
 return {checks,investigateCases,reasonCases};
}
console.log(testStoryBoard(api,model));
