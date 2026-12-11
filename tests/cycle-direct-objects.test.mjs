import * as api from '../cycle-direct-objects.mjs';
import * as cycle from '../cycle.mjs';
function testCycle(api,cycle){
 let checks=0,days=0;const check=(ok,m)=>{if(!ok)throw Error(m);checks++;};
 const variants=[{}, {produce:0,process:0,order:0,buy:0,price:12,tax:0,service:0,deposit:0},{produce:8,process:8,order:8,buy:6,price:5,tax:20,service:8,deposit:10},{produce:3,process:8,order:8,buy:6,price:12,tax:10,service:4,deposit:-10},{produce:8,process:0,order:0,buy:0,price:8,tax:10,service:8,deposit:5},{produce:0,process:8,order:8,buy:6,price:5,tax:0,service:0,deposit:-5}];
 for(const s of cycle.CYCLE_SCENARIOS)for(let offset=0;offset<variants.length;offset++){
  const plans=Array.from({length:5},(_,i)=>({...cycle.cycleDefault(),...variants[(i+offset)%variants.length]})),r=cycle.cycleReplay(s.id,plans);
  for(const day of r.days){
   days++;
   const before=JSON.stringify(day),frames=api.cycleTrace(day),last=frames.at(-1);
   check(frames.length===8,'eight stages');
   check(JSON.stringify(frames[0].cash)===JSON.stringify(day.before)&&JSON.stringify(frames[0].stock)===JSON.stringify(day.stockBefore),'opening');
   check(JSON.stringify(last.cash)===JSON.stringify(day.cash)&&JSON.stringify(last.stock)===JSON.stringify(day.stock)&&last.savings===day.savings,'closing');
   check(JSON.stringify(frames.flatMap(f=>f.transactions))===JSON.stringify(day.ledger),'all transactions in order');
   check(frames.every(f=>Object.values(f.cash).reduce((a,b)=>a+b,0)===300),'cash conservation');
   check(frames.every((f,i)=>Object.values(f.stock).reduce((a,b)=>a+b,0)+f.sold===Object.values(day.stockBefore).reduce((a,b)=>a+b,0)+(i>=1?day.produced:0)),'stock conservation');
   const h=api.cycleObjectPlan(day.plan,cycle.CYCLE_FIELDS);
   for(const key of ['produce','process','order','buy'])check((h.match(new RegExp('data-city-piece="'+key+'-','g'))||[]).length===day.plan[key],'plan tokens');
   check(api.cycleTraceBoard(day,cycle.CYCLE_NAMES,true).includes('data-cycle-trace-action="next"')&&!api.cycleTraceBoard(day,cycle.CYCLE_NAMES,false).includes('data-cycle-trace-action='),'trace read-only mode');
   check(JSON.stringify(day)===before,'day read only');
  }
 }
 for(const k of ['produce','process','order','buy']){const [lo,hi]=cycle.CYCLE_FIELDS[k];for(let n=lo;n<=hi;n++){const d=cycle.cycleDraft('normal');d.plan[k]=n;const h=api.cycleObjectPlan(d.plan,cycle.CYCLE_FIELDS);check((h.match(new RegExp('data-city-piece="'+k+'-','g'))||[]).length===n,'all planned quantities');check(!!cycle.cycleAdjust(d,k,1)===(n<hi)&&!!cycle.cycleAdjust(d,k,-1)===(n>lo),'canonical bounds');}}
 check(api.nextTraceIndex(0,'back',8)===0,'lower bound');check(api.nextTraceIndex(7,'next',8)===7,'upper bound');check(api.nextTraceIndex(2,'all',8)===7,'all');check(api.nextTraceIndex(7,'reset',8)===0,'reset');check(api.nextTraceIndex(3,'invalid',8)===3,'unknown action');
 return {checks,days};
}
console.log(testCycle(api,cycle));
