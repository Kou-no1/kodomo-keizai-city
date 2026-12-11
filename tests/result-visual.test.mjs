import {resultMetrics,resultFold,resultEquation,installResultPrint} from '../result-visual.mjs';
function testResultVisual(){
 let checks=0;const assert=(ok,label)=>{if(!ok)throw Error(label);checks++;};
 const m=resultMetrics([{label:'代金',value:10,unit:'C',art:'products/bread'},{label:'のこり',value:0,unit:'C',emphasis:true},{label:'利益',value:-4,unit:'C',note:'<赤字>'}]);
 assert(m.includes('assets/products/bread.webp'),'art');assert(m.includes('>0<small>C'),'zero');assert(m.includes('>-4<small>C'),'negative');assert(m.includes('&lt;赤字&gt;')&&!m.includes('<赤字>'),'escaped note');assert((m.match(/class="result-metric(?: |")/g)||[]).length===3,'card count');
 const e=resultEquation({payment:20,total:10,change:10});assert(e.includes('>20<small>C')&&e.includes('>10<small>C'),'equation amounts');assert(resultEquation({payment:10,total:10,change:0}).includes('>0<small>C'),'exact payment');
 const f=resultFold('<詳細>','<p>帳簿</p>');assert(f.includes('&lt;詳細&gt;')&&f.includes('<p>帳簿</p>'),'fold');assert(resultFold('詳細','',true).includes(' open>'),'open fold');
 const closed={open:false},already={open:true},handlers={},target={addEventListener(k,cb){handlers[k]=cb;},removeEventListener(k){delete handlers[k];}};
 const root={querySelectorAll(){return [closed,already].filter(d=>!d.open);}};
 const dispose=installResultPrint(target,root);handlers.beforeprint();assert(closed.open&&already.open,'expand print');handlers.beforeprint();handlers.afterprint();assert(!closed.open&&already.open,'restore print');handlers.beforeprint();dispose();assert(!closed.open&&!handlers.beforeprint&&!handlers.afterprint,'dispose');return checks;
}
console.log('Result visual helper tests: '+testResultVisual()+' passed');
