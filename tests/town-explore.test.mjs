import {districtRecords,townMapView,attachTownExplorer} from '../town-explore.mjs';
const RECOMMENDATIONS={"p1":"market","p2":"market","p3":"store","p4":"store","p5":"logistics","p6":"mayor","j1":"family","j2":"bank","j3":"mayor","high":"bank"};
function testTownExplorer(){
 const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
 let n=0;const sample={grade:'p5',history:[{id:'a'}],draft:null,shopping:{draft:{},history:[{}]},store:{history:[]},bank:{history:[]},mayor:{history:[]},logistics:{history:[]}};
 const original=JSON.stringify(sample),rows=districtRecords(sample);
 assert(rows.length===6,'six facilities');n++;
 assert(new Set(rows.map(x=>x.id)).size===6,'unique IDs');n++;
 assert(rows.find(x=>x.id==='logistics').recommended,'grade recommendation');n++;
 assert(rows.find(x=>x.id==='market').draft&&rows.find(x=>x.id==='market').done===1,'draft and completion coexist');n++;
 assert(districtRecords({grade:'free'}).every(x=>!x.recommended),'free exploration');n++;
 assert(districtRecords({grade:'constructor'}).every(x=>!x.recommended),'invalid grade');n++;
 assert(districtRecords(null).every(x=>x.done===0&&!x.draft),'empty state');n++;
 for(const [grade,id] of Object.entries(RECOMMENDATIONS)){assert(districtRecords({grade}).filter(x=>x.recommended).map(x=>x.id).join()===id,'recommendation '+grade);n++;}
 const html=townMapView(sample,'list');
 assert(html.includes('data-town-layout="list"')&&html.includes('体験済み 2 / 6'),'list layout and visited count');n++;
 assert(html.includes('途中の体験 1 施設'),'draft count');n++;
 assert((html.match(/data-district=/g)||[]).length===6,'one actionable control per district');n++;
 assert(rows.every(d=>html.includes('data-action="'+d.action+'"')&&html.includes('assets/'+d.art+'.webp')),'all action and art routes');n++;
 assert(html.includes('途中あり')&&html.includes('おすすめ'),'visible labels');n++;
 assert(townMapView(sample,'wrong').includes('data-town-layout="map"'),'layout fallback');n++;
 assert(JSON.stringify(sample)===original,'no learner state mutation');n++;
 function el(){return {handlers:{},attrs:{},dataset:{},textContent:'',hidden:false,disabled:false,complete:false,naturalWidth:1,addEventListener(k,f){this.handlers[k]=f;},setAttribute(k,v){this.attrs[k]=v;}}}
 let map=el(),list=el(),art=el(),section=el(),pref={layout:'map'};
 section.querySelector=q=>q.includes('mode="map"')?map:q.includes('mode="list"')?list:art;
 attachTownExplorer({querySelector:()=>section},pref);
 assert(map.attrs['aria-pressed']==='true'&&list.attrs['aria-pressed']==='false','initial controls');n++;
 list.handlers.click();assert(pref.layout==='list'&&list.attrs['aria-pressed']==='true','list switch');n++;
 map.handlers.click();assert(pref.layout==='map'&&section.dataset.townLayout==='map','map switch');n++;
 art.handlers.error();assert(art.hidden&&map.disabled&&pref.layout==='list','image failure fallback');n++;
 map.handlers.click();assert(pref.layout==='list','map unavailable remains list');n++;
 return n;
}
console.log('town-explore model and mock tests: '+testTownExplorer()+' passed');
