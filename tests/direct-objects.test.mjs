import * as api from '../direct-objects.mjs';
import * as shop from '../shop.mjs';
import * as bank from '../bank.mjs';
function testBoards(api,shop,bank){
 let count=0;const check=(ok,m)=>{if(!ok)throw Error(m);count++;};
 for(const s of shop.SHOPS){
  let d=shop.shopDraft(s.id);
  for(let day=0;day<5;day++){
   const r=shop.shopReplay(s.id,d.decisions);
   const original=JSON.stringify(d);
   for(let qty=0;qty<=r.maxBuy;qty++){
    const plan={qty,price:d.plan.price},v=api.shopBoardState(s,r,plan),html=api.shopShelf(s,r,plan);
    check(v.total===r.stock+qty&&v.cashAfterPurchase===r.cash-qty*s.costs[day],'shelf quantities');
    check((html.match(/class="shop-slot shop-new"/g)||[]).length===qty,'new objects');
    check((html.match(/class="shop-slot shop-old"/g)||[]).length===r.stock,'old stock');
    check((html.match(/class="shop-slot /g)||[]).length===s.cap,'shelf capacity');
   }
   check(JSON.stringify(d)===original,'draft read only');
   for(let i=0;i<Math.min(r.maxBuy,7);i++)d=shop.shopAdjust(d,'qty',1);
   const opened=shop.shopOpenDay(d),row=shop.shopReplay(s.id,opened.decisions).rows.at(-1),html=api.shopSaleBoard(s,row);
   check((html.match(/class="shop-sale-piece sold"/g)||[]).length===row.sold,'sold pieces');
   check((html.match(/class="shop-sale-piece remaining"/g)||[]).length===row.stock,'remaining pieces');
   check(row.stockBefore+row.qty===row.sold+row.stock,'inventory conservation');
   d=shop.shopNext(opened);
  }
 }
 for(let n=0;n<=72;n++){const coins=api.coinPieces(n);check(coins.reduce((a,b)=>a+b,0)===n&&coins.every(v=>v===1||v===5),'coin sum');}
 let d=bank.bankDraft('account');
 for(let month=0;month<4;month++){
  const original=JSON.stringify(d);const next=bank.bankAccountReplay([...d.decisions,d.plan]);
  const html=api.bankCoinBoard(d,next,v=>!!bank.bankAdjust(d,'transfer',v));
  check((html.match(/data-bank-token=/g)||[]).length===api.coinPieces(next.wallet).length+api.coinPieces(next.deposit).length,'coin objects');
  check(JSON.stringify(d)===original,'bank read only');
  for(const dir of [-5,-1,1,5]){
   const after=bank.bankAdjust(d,'transfer',dir);
   if(after){const n=bank.bankAccountReplay([...after.decisions,after.plan]);check(n.wallet===next.wallet-dir&&n.deposit===next.deposit+dir&&n.wallet+n.deposit===next.wallet+next.deposit,'exact transfer');}
  }
  for(let i=0;i<3;i++){const n=bank.bankAdjust(d,'transfer',5);if(n)d=n;}
  d=bank.bankAdvance(d);
 }
 check(d.stage==='reflect','four months complete');
 const sources=[],drops=[],hooks=new Map(),mk=(dataset)=>({dataset,disabled:false,classList:{add(){},remove(){}},addEventListener(k,f){hooks.set(this.dataset.bankToken??this.dataset.bankDrop??'shop'+k+':'+k,f)},contains(){return false}});
 let clicks=0;
 const source=mk({bankToken:'wallet-0'});source.click=()=>clicks++;
 const dest=mk({bankDrop:'bank'}),same=mk({bankDrop:'wallet'});
 const hook=(obj,k)=>hooks.get(obj.dataset.bankToken??obj.dataset.bankDrop); // use isolated mock below with exact event keys
 const listeners=new Map();
 for(const o of [source,dest,same])o.addEventListener=(k,f)=>listeners.set((o.dataset.bankToken??o.dataset.bankDrop)+':'+k,f);
 api.attachObjectDrag({querySelectorAll(sel){return sel==='.bank-coin[data-bank-token]'?[source]:sel==='[data-bank-drop]'?[dest,same]:[];}});
 const data={},dt={types:['application/x-keizai-coin'],setData(k,v){data[k]=v;},getData(k){return data[k];}};
 const event={dataTransfer:dt,preventDefault(){}};
 listeners.get('wallet-0:dragstart')(event);listeners.get('wallet:drop')(event);check(clicks===0,'same side blocked');
 listeners.get('bank:drop')(event);check(clicks===1,'one canonical click');
 listeners.get('bank:drop')(event);check(clicks===1,'duplicate drop blocked');
 check(api.animateSales({querySelectorAll(){throw Error('reduced motion accessed DOM');}},{matchMedia(){return {matches:true}}})===0,'reduce motion');
 return count;
}
console.log('Direct objects checks: '+testBoards(api,shop,bank)+' passed');
