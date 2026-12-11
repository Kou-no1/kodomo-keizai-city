import * as api from '../market-basket-board.mjs';
function testBasket(api){
 const {basketPieces,basketBoard,attachMarketDrag,animateBasketPiece}=api;
 let n=0;const check=(ok,m)=>{if(!ok)throw Error(m);n++;};
 const items={bread:['パン'],water:['水'],pencil:['えんぴつ']},r={total:18,remaining:2,lines:[{id:'bread',item:'bread',quantity:2,price:6},{id:'pencil-a',item:'pencil',quantity:1,price:6}]},before=JSON.stringify(r);
 const p=basketPieces(r.lines);check(p.length===3&&p[1].index===2,'one object per item');check(p[2].id==='pencil-a','store identity');check(basketPieces([]).length===0,'empty');
 const html=basketBoard({r,items,editable:true});check((html.match(/data-piece=/g)||[]).length===3,'visible objects');check((html.match(/data-by="-1"/g)||[]).length===3,'direct remove');check(html.includes('えんぴつ A店'),'store label');check(html.includes('>18<small> C')&&html.includes('>2 C'),'exact displayed total and remainder');
 check(!basketBoard({r,items,editable:false}).includes('data-action='),'read-only register');check(basketBoard({r,items,editable:false}).includes('かごの中'),'unpaid items not called purchased');check(basketBoard({r:{...r,lines:[],total:0,remaining:20},items,editable:true}).includes('ここに商品が入るよ'),'empty board');
 check(JSON.stringify(r)===before,'read-only');
 const handlers={},sh={},classes=new Set();let calls=0,blocked=0;
 const tile={dataset:{id:'bread'},disabled:false,click(){calls++;}};
 const board={classList:{add(k){classes.add(k)},remove(k){classes.delete(k)}},addEventListener(k,f){handlers[k]=f},contains(){return false}};
 const shelf={addEventListener(k,f){sh[k]=f},querySelectorAll(){return [tile]}};
 const root={querySelector(q){return q.includes('basket-tray')?board:shelf}};
 attachMarketDrag(root);const payload={},dataTransfer={types:['application/x-keizai-offer'],setData(k,v){payload[k]=v},getData(k){return payload[k]??''}};
 sh.dragstart({target:{closest(){return tile}},dataTransfer,preventDefault(){blocked++}});
 check(payload['application/x-keizai-offer']==='bread','drag stores id');
 handlers.dragover({dataTransfer,preventDefault(){}});check(classes.has('basket-drop-active'),'drop target');
 handlers.drop({dataTransfer,preventDefault(){}});check(calls===1&&!classes.has('basket-drop-active'),'single canonical click');
 handlers.drop({dataTransfer,preventDefault(){}});check(calls===1,'repeated native drop ignored');
 sh.dragstart({target:{closest(){return tile}},dataTransfer,preventDefault(){blocked++}});tile.disabled=true;handlers.drop({dataTransfer,preventDefault(){}});check(calls===1,'disabled not bypassed');
 let animation=0;const animRoot={querySelectorAll(){return [{dataset:{id:'bread'},getBoundingClientRect(){return {left:20,top:20,width:80,height:80}},animate(){animation++}}]}};
 check(animateBasketPiece(animRoot,'bread',{left:0,top:0,width:80,height:80},{matchMedia(){return {matches:true}}})===false&&animation===0,'reduced motion');
 check(animateBasketPiece(animRoot,'bread',{left:0,top:0,width:80,height:80},{matchMedia(){return {matches:false}}})&&animation===1,'animate one object');
 return n;
}
console.log('Basket board checks: '+testBasket(api)+' passed');
