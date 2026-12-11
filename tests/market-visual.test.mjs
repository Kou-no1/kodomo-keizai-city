import {marketVisual} from '../market-visual.mjs';
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function testMarket(){
 let n=0;const check=(ok,msg)=>{if(!ok)throw Error(msg);n++;};
 const items={water:['水','💧'],bread:['パン','🥖'],cookie:['クッキー','🍪']},m={id:'first',title:'はじめて',goal:'水とパンを買う',budget:20,reserve:3,offers:[{id:'water',item:'water',price:4,max:1},{id:'bread',item:'bread',price:6,max:1},{id:'cookie',item:'cookie',price:7,max:1}]};
 const r={total:4,remaining:16,needs:[{item:'water',quantity:1,required:1,missing:0},{item:'bread',quantity:0,required:1,missing:1}],lines:[{id:'water',item:'water',quantity:1,price:4,subtotal:4}],needsMet:false,reserveMet:true};
 const d={cart:{water:1},step:'cart',payment:0,answer:null,reflection:''},snapshot=JSON.stringify(d);
 const make=(d,r,options=[],coinSupport='')=>marketVisual({d,m,r,items,options,coinSupport,escape:esc});
 let html=make(d,r,[],'<div>coins</div>');
 check((html.match(/data-action="market-adjust"/g)||[]).length===4,'one shelf action per product and one basket removal');check(html.includes('✓ かごにあり')&&html.includes('商品をえらぼう')&&html.includes('data-piece="1"'),'direct selection');check(html.includes('あと1個')&&html.includes('✓ そろった'),'needs');check(html.includes('よさん 20C · のこり')&&html.includes('>16 C</strong>'),'budget and remainder');check(!html.includes('market-pick-count')&&!html.includes('market-wallet'),'no duplicate controls or wallet');check(html.includes('コインで数える'),'coin support');check(make(d,{...r,remaining:0}).includes('お金が足りない'),'budget disabled');check(make({...d,cart:{}},{...r,total:0,remaining:20,lines:[]}).includes('data-action="market-pay" disabled'),'empty checkout');
 html=make({...d,step:'pay',payment:10},r,[4,5,10,20]);check((html.match(/data-action="market-payment"/g)||[]).length===4,'payment options');check(html.includes('id="market-change-form"')&&html.includes('id="change-answer"'),'submit');check((html.match(/data-market-key=/g)||[]).length===12,'keypad');check(html.includes('id="market-hint" hidden'),'hint');check(html.includes('data-change-max="20"')&&html.includes('data-change-zero')&&!html.includes('data-change-remove='),'empty change tray');
 html=make({...d,step:'reflect',payment:10,answer:6,reflection:'<tag>'},r);check(html.includes('&lt;tag&gt;')&&!html.includes('<tag>'),'escaped note');check(html.includes('data-action="market-finish"')&&html.includes('id="market-reflection"'),'finish');check(JSON.stringify(d)===snapshot,'read-only');
 return n;
}
console.log('Market visual fixture checks: '+testMarket()+' passed');
