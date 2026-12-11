import * as api from '../touch-objects.mjs';
function testTouch(api){
 let checks=0;const check=(ok,m)=>{if(!ok)throw Error(m);checks++;};
 const btn=(dataset,match='')=>({dataset,disabled:false,click(){},matches(sel){return sel===match||sel==='[data-city-source]'&&dataset.citySource!==undefined;}});
 const civic=btn({civicAdd:'school'}),root={querySelectorAll(){return [civic];}};
 const cases=[
 [btn({},'.market-pick-add'),{marketDrop:'basket'},{}],
 [btn({shopSource:'true'}),{shopDrop:'shelf'},{shopDrop:'other'}],
 [btn({bankToken:'wallet-1'}),{bankDrop:'bank'},{bankDrop:'wallet'}],
 [btn({bankToken:'bank-0'}),{bankDrop:'wallet'},{bankDrop:'bank'}],
 [btn({civicToken:'pool-0'}),{civicDrop:'school'},{civicDrop:'pool'},civic],
 [btn({civicToken:'school-0'}),{civicDrop:'pool'},{civicDrop:'roads'}],
 [btn({cargoSource:'order'}),{cargoDrop:'order'},{cargoDrop:'other'}],
 [btn({citySource:'stock',key:'stock'}),{cityDrop:'stock'},{cityDrop:'buy'}],
 [btn({citySource:'buy-1',key:'buy'}),{cityDrop:'buy'},{cityDrop:'stock'}],
 [btn({citySource:'cycle-buy',key:'buy'}),{cityDrop:'cycle-buy'},{cityDrop:'buy'}],
 [btn({citySource:'cycle-produce',key:'produce'}),{cityDrop:'cycle-produce'},{cityDrop:'cycle-process'}],
 [btn({tradeSource:'import'}),{tradeDrop:'import'},{tradeDrop:'export'}],
 [btn({storySource:'unopened'}),{storyDrop:'notebook'},{storyDrop:'board'}],
 [btn({storySource:'desk'}),{storyDrop:'board'},{storyDrop:'desk'}],
 [btn({storySource:'board'}),{storyDrop:'desk'},{storyDrop:'notebook'}]
 ];
 for(const [s,yes,no,expected] of cases){check(api.touchDestination(s,{dataset:yes},root)===(expected??s),'correct destination');check(api.touchDestination(s,{dataset:no},root)===null,'wrong destination');s.disabled=true;check(api.touchDestination(s,{dataset:yes},root)===null,'disabled');s.disabled=false;}
 civic.disabled=true;check(api.touchDestination(btn({civicToken:'pool-1'}),{dataset:{civicDrop:'school'}},root)===null,'disabled recipient');
 check(api.touchDestination(btn({storySource:'unknown'}),{dataset:{}},root)===null,'unknown source rejected');
 check(!api.dragMoved({x:0,y:0},3,4)&&api.dragMoved({x:0,y:0},9,0),'drag threshold');
 const make=(label,open)=>({open,querySelector(){return {textContent:label}}}),first=make('詳細',true),other=make('帳簿',false),scroller={scrollLeft:45};
 const snapshot=api.snapshotControls({querySelectorAll(q){return q==='details'?[first,other]:[scroller]}});
 const second=make('詳細',false),changed=make('違う項目',true),scroll2={scrollLeft:0};
 api.restoreControls({querySelectorAll(q){return q==='details'?[second,changed]:[scroll2]}},snapshot);
 check(second.open&&changed.open&&scroll2.scrollLeft===45,'details and scroll restored safely');
 return checks;
}
console.log('touch routing checks: '+testTouch(api));
