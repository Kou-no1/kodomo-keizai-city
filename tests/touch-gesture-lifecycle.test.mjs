import * as api from '../touch-objects.mjs';
function testGestureLifecycle(api){
 let n=0;const check=(ok,m)=>{if(!ok)throw Error(m);n++;};
 const dl={},rl={},clock={value:100},jobs=[];let clicked=0,removed=0,captures=0;
 const classes=()=>{const set=new Set();return {add(x){set.add(x)},remove(x){set.delete(x)},contains(x){return set.has(x)}}};
 const drop={dataset:{marketDrop:'basket'},classList:classes()};
 const grip={setPointerCapture(){captures++},hasPointerCapture(){return captures>0},releasePointerCapture(){captures--}};
 const source={dataset:{},disabled:false,isConnected:true,classList:classes(),matches(s){return s==='.market-pick-add'},contains(x){return x===grip},querySelector(s){return s==='[data-touch-grip]'?grip:null},click(){clicked++}};
 const target={closest(s){return s==='[data-touch-grip]'?grip:source}};
 const doc={addEventListener(k,f){dl[k]=f},elementFromPoint(x){return {closest(){return x>60?drop:null}}},createElement(){return {className:'',style:{},setAttribute(){},remove(){removed++}}},body:{append(){}}};
 const root={ownerDocument:doc,contains(x){return x===drop||x===source},querySelectorAll(){return [source]},addEventListener(k,f){rl[k]=f}};
 const win={PointerEvent:function(){},matchMedia(){return {matches:true}},performance:{now(){return clock.value}},setTimeout(fn){jobs.push(fn)}};
 api.attachTouchObjects(root,win);api.attachTouchObjects(root,win);
 const ev=(x=10)=>({pointerType:'touch',pointerId:1,isPrimary:true,isTrusted:true,detail:1,clientX:x,clientY:20,target,preventDefault(){this.prevented=true},stopImmediatePropagation(){this.stopped=true}});
 const start=()=>{const e=ev();dl.pointerdown(e);rl.pointerdown(e);return e;};
 const drag=()=>{start();rl.pointermove(ev(80));const end=ev(80);rl.pointerup(end);return end;};
 // No action before pointerup has finished; the subsequent compatibility click is consumed.
 drag();check(clicked===0&&jobs.length===1,'canonical action deferred');check(captures===0&&removed===1,'capture and ghost cleared');const ghost=ev(80);dl.click(ghost);check(ghost.prevented&&ghost.stopped,'drag compatibility click blocked');jobs.shift()();check(clicked===1,'one canonical action');
 // A new gesture outside main (e.g. the Home button) clears the suppressor.
 drag();const next=ev(5);dl.pointerdown(next);dl.click(next);check(!next.prevented&&!next.stopped,'next external real tap accepted');jobs.shift()();check(clicked===2,'next drag action once');
 // Keyboard and synthetic clicks are not blocked.
 drag();const keyboard=ev();keyboard.detail=0;dl.click(keyboard);check(!keyboard.prevented,'keyboard accepted');const synthetic=ev();synthetic.isTrusted=false;dl.click(synthetic);check(!synthetic.prevented,'canonical click accepted');jobs.shift()();
 // Invalid drop and pointer cancellation never execute the action.
 start();rl.pointermove(ev(40));rl.pointerup(ev(40));check(jobs.length===0&&clicked===3,'invalid drop not applied');
 start();rl.pointermove(ev(80));rl.pointercancel(ev(80));check(jobs.length===0&&captures===0&&!source.classList.contains('touch-object-held'),'cancel cleaned');
 start();rl.pointerup(ev(10));check(jobs.length===0,'tap left native');
 return n;
}
console.log('Touch gesture lifecycle: '+testGestureLifecycle(api)+' passed');
