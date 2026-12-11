import {GUIDE_PLANS,GUIDE_AUDIENCES,getGuidePlan,guideSelection,guideHref} from './guide-model.mjs';
const selected=guideSelection(location.search),nav=document.querySelector('#guide-audiences'),list=document.querySelector('#guide-plans'),detail=document.querySelector('#guide-detail');
function node(tag,text,cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;}
function link(text,href,cls='guide-link'){const a=node('a',text,cls);a.href=href;return a;}
function url(a,id){return 'guide.html?audience='+encodeURIComponent(a)+(id?'&plan='+encodeURIComponent(id)+'#guide-detail':'');}
nav.replaceChildren(...GUIDE_AUDIENCES.map(a=>{const n=link(a.label,url(a.id),'guide-audience');if(a.id===selected.audience)n.setAttribute('aria-current','page');return n;}));
list.append(node('h2',selected.audience==='teacher'?'授業の活動案':'家庭の活動案'));
list.firstChild.id='guide-heading';
if(selected.invalid){const notice=node('p','指定された活動が見つかりません。一覧から選んでください。','guide-notice');notice.setAttribute('role','status');list.append(notice);}
list.append(node('p','学年は目安です。興味や理解に合わせて好きな活動を選べます。'));
const grid=node('div',undefined,'guide-grid');
for(const p of GUIDE_PLANS.filter(x=>x.audience===selected.audience)){
 const card=node('article',undefined,'guide-card');card.dataset.guidePlan=p.id;
 const pic=node('img');pic.src='assets/'+p.art;pic.alt='';pic.width=500;pic.height=500;pic.loading='lazy';pic.addEventListener('error',()=>pic.hidden=true,{once:true});
 const copy=node('div',undefined,'guide-copy'),a=link('活動案を見る →',url(p.audience,p.id));if(selected.id===p.id)a.setAttribute('aria-current','page');
 copy.append(node('small',p.band+' · '+p.minutes+'分'),node('h3',p.title),node('p',p.goal),a);card.append(pic,copy);grid.append(card);
}list.append(grid);
const p=getGuidePlan(selected.id);
if(p){
 detail.hidden=false;detail.className='guide-panel guide-detail';detail.dataset.plan=p.id;detail.setAttribute('aria-labelledby','guide-detail-heading');
 const h=node('h2',p.title);h.id='guide-detail-heading';detail.append(node('small',p.band+' ／ '+p.minutes+'分の活動案'),h,node('p','ねらい：'+p.goal),node('h3','準備するもの'),node('p',p.prep),node('h3','活動の流れ'));
 const timeline=node('ol',undefined,'guide-timeline');for(const s of p.steps){const li=node('li');li.dataset.minutes=String(s.minutes);const text=node('div');text.append(node('h4',s.label+'（'+s.minutes+'分）'),node('p',s.activity));li.append(text);timeline.append(li);}detail.append(timeline);
 const prompt=node('div',undefined,'guide-prompt');prompt.append(node('h3','発問の例'),node('p',p.prompt),node('h3','見取りの観点'),node('p',p.evidence));detail.append(prompt,node('h3','対応する教材・体験'));
 const links=node('div',undefined,'guide-links');for(const l of p.links)links.append(link(l.label,guideHref(l)));detail.append(links);
 const print=node('button','この活動案を印刷する','guide-print');print.type='button';print.addEventListener('click',()=>window.print());detail.append(print,link('活動案一覧へ',url(p.audience),'guide-back'));
 if(location.hash==='#guide-detail'){detail.focus({preventScroll:true});detail.scrollIntoView({block:'start'});}
}
if('serviceWorker' in navigator&&/^https?:$/.test(location.protocol))navigator.serviceWorker.register('./sw.js').catch(()=>{});
