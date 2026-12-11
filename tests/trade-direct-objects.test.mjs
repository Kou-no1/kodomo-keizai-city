import * as api from '../trade-direct-objects.mjs';
import * as model from '../trade.mjs';
function testTradeObjects(api,model){
 let checks=0,cases=0;const check=(ok,msg)=>{if(!ok)throw Error(msg);checks++;};
 for(const course of model.TRADE_COURSES)for(const rate of model.TRADE_RATES)for(let quantity=1;quantity<=10;quantity++)for(const imports of course.id==='balance'?Array.from({length:10},(_,i)=>i+1):[5])for(const freight of course.id==='division'?model.TRADE_FREIGHT:[200]){
  const d={...model.tradeDraft(course.id),rate,quantity,imports,freight},r=model.tradeCalc(d),before=JSON.stringify(d),lanes=api.tradeLanes(d,r);cases++;
  check(lanes.length===(course.id==='balance'?2:1),'lanes');
  const h=api.tradePlanBoard(d,r);
  check((h.match(/data-trade-piece=/g)||[]).length===quantity+(course.id==='balance'?imports:0),'planned crates');
  check((h.match(/data-trade-source=/g)||[]).length===lanes.length,'add controls');
  check(h.includes('予算オーバー')===(course.id==='import'&&!r.affordable),'affordability');
  for(const lane of lanes){
   check(lane.foreign===lane.q*lane.unit&&lane.goods===lane.foreign*rate,'exact currency conversion');
   const expected=course.id==='import'||course.id==='division'?r.goods:course.id==='export'?r.revenue:lane.id==='export'?r.exports:r.imports;
   check(lane.goods===expected,'canonical price');
   check(lane.q===(lane.field==='imports'?imports:quantity),'canonical quantity');
   const view=api.shipmentLaneView(lane,0,true);check(view.includes('<span>'+lane.from+'へ</span><strong>← '+lane.goods.toLocaleString('ja-JP')+'円</strong><span>'+lane.to+'から</span>'),'payment arrow opposite goods');
   for(let count=0;count<=lane.q;count++){const s=api.shipmentState(lane,count);check(s.waiting+s.arrived===lane.q&&s.arrived===count,'cargo conserved');}
   check(api.nextShipment(lane,0,'all')===(lane.valid?lane.q:0),'all');
   check(api.nextShipment(lane,lane.q,'one')===lane.q,'bound');
   check(api.nextShipment(lane,lane.q,'reset')===(lane.valid?0:lane.q),'reset');
  }
  const interactive=api.tradeShipmentBoard(d,r,true),readonly=api.tradeShipmentBoard(d,r,false);
  check(interactive.includes('data-trade-shipment=')&&!readonly.includes('data-trade-send=')&&!readonly.includes('data-trade-shipment-action='),'history read-only');
  if(course.id==='import'&&!r.affordable)check(!interactive.includes('data-trade-send=')&&!interactive.includes('data-trade-shipment-action='),'blocked unaffordable');
  check(JSON.stringify(d)===before,'no mutation');
 }
 let clicks=0;const handlers=new Map(),obj=(name,dataset)=>({dataset,disabled:false,click(){clicks++},classList:{add(){},remove(){}},contains(){return false},addEventListener(k,f){handlers.set(name+':'+k,f)}});
 const s=obj('s',{tradeSource:'import'}),a=obj('a',{tradeDrop:'import'}),b=obj('b',{tradeDrop:'export'});api.attachTradeObjects({querySelectorAll(q){return q==='[data-trade-source]'?[s]:[a,b]},querySelector(){return null}});
 const data={},dt={types:['application/x-keizai-trade'],setData(k,v){data[k]=v},getData(k){return data[k]}},e={dataTransfer:dt,preventDefault(){}};
 handlers.get('s:dragstart')(e);handlers.get('b:drop')(e);check(clicks===0,'wrong destination');handlers.get('a:drop')(e);check(clicks===1,'one click');handlers.get('a:drop')(e);check(clicks===1,'duplicate blocked');
 return {checks,cases};
}
console.log(testTradeObjects(api,model));
