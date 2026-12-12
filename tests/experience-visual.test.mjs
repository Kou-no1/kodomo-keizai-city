import assert from 'node:assert/strict';
import {shopForecastView,bankSavingsView,civicBudgetView,routeOutcomeView,cycleBalanceView} from '../experience-visual.mjs';
import {SHOPS,shopDraft,shopAdjust,shopReplay} from '../shop.mjs';
import {BANK_GOAL,bankAccountReplay} from '../bank.mjs';
import {MAYOR_SCENARIOS,MAYOR_SERVICES,mayorDraft,mayorAdjust,mayorReplay} from '../mayor.mjs';
import {LOGISTICS_SCENARIOS,LOGISTICS_ROUTES,logisticsDraft,logisticsCalc} from '../logistics.mjs';
import {CYCLE_SCENARIOS,CYCLE_NAMES,cycleReplay,cycleDefault} from '../cycle.mjs';
for(const s of SHOPS){
 let d=shopDraft(s.id);
 for(let q=0;q<=shopReplay(s.id,[]).maxBuy;q++){
  for(let price=s.minPrice;price<=s.maxPrice;price++){
   const row=shopReplay(s.id,[{qty:q,price}]).rows[0],before=JSON.stringify(row),html=shopForecastView(row,s.item);
   assert(html.includes('data-sold="'+row.sold+'"')&&html.includes('data-sales="'+row.sales+'"'));
   assert.equal(row.sold+row.stock,q);
   assert.equal(row.sold+row.unmet,row.demand);
   assert.equal(JSON.stringify(row),before);
  }
 }
}
const opening=bankAccountReplay([]);
for(const transfer of [0,1,5,10,20,40]){
 const after=bankAccountReplay([{spend:0,transfer}]),html=bankSavingsView(opening,after,BANK_GOAL);
 assert(html.includes('data-total="48"'));
 assert(html.includes('data-deposit="'+after.deposit+'"'));
}
for(const s of MAYOR_SCENARIOS){
 const d=mayorDraft(s.id),p=mayorAdjust(d,'school',4);
 const row=mayorReplay(s.id,[p.plan]).rows[0],html=civicBudgetView(row,MAYOR_SERVICES);
 assert.equal(row.extra+row.closing,row.available);
 assert(html.includes('data-allocated="4"')&&html.includes('data-remaining="'+row.closing+'"'));
 assert(html.includes('data-unfunded="'+Object.values(row.gap).reduce((a,b)=>a+b,0)+'"'));
}
for(const s of LOGISTICS_SCENARIOS)for(const route of LOGISTICS_ROUTES){
 const d=logisticsDraft(s.id),r=logisticsCalc(s.id,{...d.plan,route:route.id}),html=routeOutcomeView(r);
 assert(html.includes('data-shipped="'+r.shipped+'"')&&html.includes('data-price="'+r.price+'"'));
}
for(const s of CYCLE_SCENARIOS){
 const r=cycleReplay(s.id,Array.from({length:5},cycleDefault)),start=r.days[0].before,before=JSON.stringify(r),html=cycleBalanceView(start,r.cash,CYCLE_NAMES,{savings:r.savings});
 assert(html.includes('data-before-total="300"')&&html.includes('data-after-total="300"'));
 assert.equal((html.match(/data-balance-place=/g)||[]).length,7);
 assert.equal(Object.keys(start).reduce((sum,k)=>sum+r.cash[k]-start[k],0),0);
 assert.equal(JSON.stringify(r),before);
}
console.log('RC60–64 canonical forecasts, allocations, route results and conserved balances verified');
