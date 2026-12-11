import * as api from '../civic-cargo-objects.mjs';
import * as mayor from '../mayor.mjs';
import * as logistics from '../logistics.mjs';
function testBoards(api,mayor,logistics){
 let n=0,plans=0;const check=(v,m)=>{if(!v)throw Error(m);n++;};
 for(let v=0;v<=160;v++){const t=api.budgetTokens(v);check(t.tokens*4+t.remainder===v&&t.remainder<4,'pool conservation');}
 for(const scenario of mayor.MAYOR_SCENARIOS){
  let d=mayor.mayorDraft(scenario.id);
  for(let year=0;year<3;year++){
   for(const rate of mayor.MAYOR_RATES){
    let dd=mayor.mayorAdjust(d,'rate',rate);if(!dd)continue;
    for(const service of mayor.MAYOR_SERVICES){
     for(let i=0;i<4;i++){
      const row=mayor.mayorReplay(dd.scenario,[...dd.decisions,dd.plan]).rows.at(-1),html=api.mayorBoard(mayor.MAYOR_SERVICES,row,(key,by)=>!!mayor.mayorAdjust(dd,key,by));
      check((html.match(/class="civic-coin civic-allocated"/g)||[]).length*4===row.extra,'allocated tokens');
      check((html.match(/class="civic-coin civic-pool-token"/g)||[]).length===Math.floor(row.closing/4),'pool tokens');
      check(row.extra+row.closing===row.available,'budget conservation');
      check((html.match(/data-civic-add=/g)||[]).length===5,'all sites');
      const next=mayor.mayorAdjust(dd,service.id,4);if(!next)break;const back=mayor.mayorAdjust(next,service.id,-4);check(JSON.stringify(back)===JSON.stringify(dd),'undo');dd=next;
     }
    }
   }
   for(const s of mayor.MAYOR_SERVICES){const next=mayor.mayorAdjust(d,s.id,4);if(next)d=next;}
   d=mayor.mayorAdvance(d);
  }
  check(d.stage==='reflect','three years');
 }
 for(const s of logistics.LOGISTICS_SCENARIOS)for(const origin of logistics.LOGISTICS_ORIGINS)for(const route of logistics.LOGISTICS_ROUTES)for(const order of logistics.LOGISTICS_ORDERS)for(const markup of logistics.LOGISTICS_MARKUPS){
  const plan={origin:origin.id,route:route.id,order,markup},d=logistics.logisticsDraft(s.id,plan),r=logistics.logisticsCalc(s.id,plan);plans++;
  const snapshot=JSON.stringify(d),orderHTML=api.orderBoard(d,logistics.LOGISTICS_ORDERS,v=>!!logistics.logisticsAdjust(d,'order',v)),routeHTML=api.routeBoard(d,s,r,logistics.LOGISTICS_ROUTES,v=>!!logistics.logisticsAdjust(d,'route',v));
  check((orderHTML.match(/data-cargo-piece=/g)||[]).length*4===order,'order pieces');
  check((routeHTML.match(/class="cargo-load-piece"/g)||[]).length===r.shipped,'truck exact shipment');
  check((routeHTML.match(/class="cargo-load-(?:piece|empty)"/g)||[]).length===s.freight[origin.id][route.id].cap,'truck capacity');
  for(let step=0;step<5;step++){
   const p=api.cargoStage(r,step);
   check(Object.values(p).every(v=>Number.isInteger(v)&&v>=0)&&Object.values(p).reduce((a,b)=>a+b,0)===r.received,'conservation stage '+step);
   const html=api.cargoStageView(r,step,true);check((html.match(/data-cargo-item=/g)||[]).length===r.received,'one piece per unit');
  }
  const final=api.cargoStage(r,4);
  check(final.raw===r.rawLeft&&final.factory===r.factoryLeft&&final.truck===0&&final.store===r.storeLeft&&final.sold===r.sold,'final positions');
  check(!api.cargoStory(r,false).includes('data-cargo-step=')&&api.cargoStory(r,true).includes('data-cargo-step="next"'),'read-only history');
  check(JSON.stringify(d)===snapshot,'read only');
 }
 let click=0;const events=new Map(),mk=(dataset)=>({dataset,disabled:false,classList:{add(){},remove(){}},contains(){return false},click(){click++;},addEventListener(k,f){events.set((dataset.civicToken??dataset.civicDrop??dataset.cargoSource??dataset.cargoDrop)+':'+k,f);}});
 const token=mk({civicToken:'pool-0'}),site=mk({civicDrop:'school'}),pool=mk({civicDrop:'pool'}),add=mk({civicAdd:'school'});
 const root={querySelector(q){return null;},querySelectorAll(q){return q==='[data-civic-token]'?[token]:q==='[data-civic-drop]'?[site,pool]:q==='[data-civic-add]'?[add]:[];}};
 api.attachCivicCargo(root);
 const data={},dt={types:['application/x-keizai-budget'],setData(k,v){data[k]=v;},getData(k){return data[k];}},e={dataTransfer:dt,preventDefault(){}};
 events.get('pool-0:dragstart')(e);events.get('pool:drop')(e);check(click===0,'same pool blocked');events.get('school:drop')(e);check(click===1,'canonical add click');events.get('school:drop')(e);check(click===1,'duplicate blocked');
 return {checks:n,plans};
}
console.log(testBoards(api,mayor,logistics));
