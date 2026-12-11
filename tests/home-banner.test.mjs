import {mountHomeBanner} from '../home-banner.mjs';
async function testHomeBanner(mount){
  const assert=(a,m)=>{if(!a)throw Error(m)};
  class Target{
    constructor(){this.handlers=new Map();this.attrs={};this.hidden=false;this.disabled=false;this.textContent='';}
    addEventListener(k,f){if(!this.handlers.has(k))this.handlers.set(k,new Set());this.handlers.get(k).add(f);}
    removeEventListener(k,f){this.handlers.get(k)?.delete(f);}
    emit(k){for(const f of [...(this.handlers.get(k)||[])])f();}
    setAttribute(k,v){this.attrs[k]=v;}
    hasAttribute(k){return k in this.attrs;}
    removeAttribute(k){delete this.attrs[k];}
  }
  class Video extends Target{
    constructor(){super();this.paused=true;this.ended=false;this.calls=0;this.loads=0;this.held=false;this.reject=false;this.classes=new Set();this.classList={add:k=>this.classes.add(k),remove:k=>this.classes.delete(k)};}
    set src(v){this.attrs.src=v;} get src(){return this.attrs.src;}
    play(){this.calls++;if(this.reject)return Promise.reject(Error('blocked'));if(this.held)return new Promise(resolve=>{this.release=()=>{this.paused=false;this.emit('playing');resolve();};});this.paused=false;this.emit('playing');return Promise.resolve();}
    pause(){this.paused=true;this.emit('pause');}
    load(){this.loads++;}
  }
  const settle=async()=>{await Promise.resolve();await Promise.resolve();await Promise.resolve();};
  function setup({reduced=false,saveData=false,online=true,contrast=false,hidden=false,paused=false,hold=false,reject=false}={}){
    const video=new Video(),toggle=new Target(),doc=new Target(),motion=new Target(),events=new Target(),nav={onLine:online,connection:{saveData}},preference={paused};
    doc.hidden=hidden;motion.matches=reduced;video.held=hold;video.reject=reject;
    const destroy=mount({video,toggle,preference,contrast,doc,nav,motion,events});
    return {video,toggle,doc,motion,events,nav,preference,destroy};
  }
  let n=0;
  let x=setup();await settle();assert(x.video.calls===1&&x.video.classes.has('is-playing')&&x.toggle.textContent.includes('停止'),'autoplay');n++;
  x.toggle.emit('click');assert(x.video.paused&&x.preference.paused&&!x.video.classes.has('is-playing'),'manual stop');n++;
  x.toggle.emit('click');await settle();assert(!x.video.paused&&!x.preference.paused,'manual restart');n++;
  x.doc.hidden=true;x.doc.emit('visibilitychange');assert(x.video.paused,'hidden pause');n++;
  x.destroy();assert([...x.doc.handlers.values()].every(s=>!s.size),'listener cleanup');n++;
  for(const [opt,name] of [[{reduced:true},'reduced'],[{saveData:true},'save-data'],[{paused:true},'user preference'],[{hidden:true},'hidden'],[{online:false},'offline'],[{contrast:true},'contrast']]){x=setup(opt);assert(x.video.calls===0,name+' autoplay blocked');x.destroy();n++;}
  x=setup({hold:true});assert(x.toggle.textContent.includes('読み込み'),'pending label');n++;x.toggle.emit('click');x.video.release();await settle();assert(x.video.paused&&x.preference.paused,'cancel late playback');n++;x.destroy();
  x=setup({reject:true});await settle();assert(x.toggle.textContent.includes('再試行'),'play rejection');n++;x.video.reject=false;x.toggle.emit('click');await settle();assert(!x.video.paused&&x.video.loads===1,'retry');n++;
  x.motion.matches=true;x.motion.emit('change');assert(x.video.paused,'motion change');n++;x.destroy();
  x=setup({online:false});assert(x.toggle.disabled&&x.toggle.textContent.includes('オフライン'),'offline disabled reason');n++;x.nav.onLine=true;x.events.emit('online');assert(!x.toggle.disabled&&x.video.calls===0,'online no surprise autoplay');n++;x.destroy();
  x=setup({hold:true});x.destroy();x.video.release();await settle();assert(x.video.paused,'unmounted late playback');n++;
  return n;
}
const count=await testHomeBanner(mountHomeBanner);console.log(`home-banner mock checks: ${count} passed`);
