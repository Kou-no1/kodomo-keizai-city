import * as api from '../family-direct-objects.mjs';
import * as family from '../core.mjs';
function testFamily(api,family){
 let checks=0,cases=0;const check=(ok,m)=>{if(!ok)throw Error(m);checks++;};
 for(const s of family.SCENARIOS)for(let stock=1;stock<=6;stock++)for(let price=5;price<=12;price++){
  const input={...family.defaults(s.id,'budget'),stock,price,buy:0},rr=family.simulate(input);if(rr.stock!==stock)continue;
  for(let buy=0;buy<=rr.maxBuy;buy++){
   const d={...input,buy},before=JSON.stringify(d),r=family.simulate(d);cases++;
   const shelf=api.familyStockBoard(d,r,s,family.START.shop),basket=api.familyPurchaseBoard(d,r,s);
   check((shelf.match(/data-city-piece="stock-/g)||[]).length===r.stock,'stock pieces');
   check((basket.match(/data-city-source="buy-/g)||[]).length===r.unsold,'unsold pieces');
   check((basket.match(/data-city-piece="buy-/g)||[]).length===r.bought,'basket pieces');
   check(r.unsold+r.bought===r.stock&&r.sales===r.bought*price,'product and money');
   check(basket.includes(r.balances.home+' C'),'wallet exact');
   check(JSON.stringify(d)===before,'read only');
  }
 }
 for(const s of family.SCENARIOS)for(let bits=0;bits<16;bits++){
  const d={...family.defaults(s.id,'budget'),services:family.SERVICES.filter((_,i)=>bits&(1<<i)).map(x=>x.id)},r=family.simulate(d),h=api.familyServiceBoard(family.SERVICES,d,r);
  check((h.match(/aria-pressed="true"/g)||[]).length===d.services.length,'service selection');check(h.includes(r.affordable?'残る予算':'予算超過'),'budget status');
 }
 const listeners=new Map();let clicks=0;const make=(name,dataset)=>({dataset,disabled:false,click(){clicks++;},classList:{add(){},remove(){}},contains(){return false},addEventListener(k,f){listeners.set(name+':'+k,f);}});
 const source=make('source',{key:'buy',citySource:'buy-0'}),right=make('right',{cityDrop:'buy'}),wrong=make('wrong',{cityDrop:'stock'});
 api.attachCityDrag({querySelectorAll(q){return q==='[data-city-source]'?[source]:q==='[data-city-drop]'?[right,wrong]:[];}});
 const values={},dt={types:['application/x-keizai-city-object'],setData(k,v){values[k]=v;},getData(k){return values[k];}},event={dataTransfer:dt,preventDefault(){}};
 listeners.get('source:dragstart')(event);listeners.get('wrong:drop')(event);check(clicks===0,'wrong target blocked');listeners.get('right:drop')(event);check(clicks===1,'single action');listeners.get('right:drop')(event);check(clicks===1,'duplicate blocked');
 const cycleSource=make('cycle-source',{key:'buy',citySource:'cycle-buy'}),cycleDrop=make('cycle-drop',{cityDrop:'cycle-buy'}),familyDrop=make('family-drop',{cityDrop:'buy'});
 api.attachCityDrag({querySelectorAll(q){return q==='[data-city-source]'?[cycleSource]:q==='[data-city-drop]'?[cycleDrop,familyDrop]:[];}});
 listeners.get('cycle-source:dragstart')(event);
 listeners.get('family-drop:drop')(event);check(clicks===1,'cycle buy cannot drop in family');
 listeners.get('cycle-drop:drop')(event);check(clicks===2,'cycle buy native drag works');
 listeners.get('cycle-drop:drop')(event);check(clicks===2,'cycle buy duplicate blocked');
 return {checks,cases};
}
console.log(testFamily(api,family));
