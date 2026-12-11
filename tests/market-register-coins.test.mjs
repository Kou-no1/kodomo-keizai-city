import * as api from '../market-register-coins.mjs';
import * as model from '../shopping.mjs';
function testRegister(api,model){
 let checks=0,plans=0;const check=(ok,m)=>{if(!ok)throw Error(m);checks++;};
 for(let v=0;v<=100;v++){const c=api.coinBreakdown(v);check(api.coinSum(c)===v&&c.every(x=>[1,5,10].includes(x)),'exact denomination');const s=api.changeTransition(api.initialChange(),'manual',String(v),100);check(s.entered&&api.coinSum(s.coins)===v,'manual sync');}
 let s=api.initialChange();s=api.changeTransition(s,'add',5,20);s=api.changeTransition(s,'add',5,20);check(s.coins.join()==='5,5','independent coins retained');
 const snapshot=JSON.stringify(s);let t=api.changeTransition(s,'remove',0,20);check(api.coinSum(t.coins)===5&&JSON.stringify(s)===snapshot,'one removed');t=api.changeTransition(t,'remove',0,20);check(t.entered&&t.coins.length===0,'remove last equals zero');
 check(api.changeTransition(s,'add',10,15)===s,'budget ceiling');check(api.changeTransition(s,'add',2,20)===s,'denomination guard');check(api.changeTransition(s,'remove',99,20)===s,'index guard');check(!api.changeTransition(s,'clear',null,20).entered,'clear');check(api.changeTransition(s,'zero',null,20).entered,'explicit zero');check(api.changeTransition(s,'manual','21',20).invalid,'invalid manual');check(api.changeTransition(s,'manual','1.5',20).invalid,'noninteger');check(!api.changeTransition(s,'manual','',20).entered,'blank not zero');check(api.changeTrayMarkup(s).includes('data-change-remove="1"'),'individual remove control');
 for(const m of model.MARKETS){
  let d=model.marketDraft(m.id);for(const offer of m.offers){const next=model.marketAdd(d,offer.id,1);if(next)d=next;}
  const r=model.marketCalc(m.id,d.cart);for(const payment of model.paymentOptions(d)){
   plans++;const amount=payment-r.total,state=api.changeTransition(api.initialChange(),'manual',String(amount),m.budget);
   check(api.coinSum(state.coins)===amount,'canonical change');check(model.validateMarketDraft({...d,step:'reflect',payment,answer:amount}).answer===amount,'canonical validator');
   const h=api.changeBoard(payment,m.budget);check(!h.includes('data-change-remove=')&&h.includes('— C'),'answer not prefilled');
   check(api.tenderChoices([payment],payment).includes('data-id="'+payment+'"'),'canonical payment');
  }
 }
 return {checks,plans};
}
console.log(testRegister(api,model));
