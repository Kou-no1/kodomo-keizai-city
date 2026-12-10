import {CATEGORIES,TERMS,getTerm,getCategory,searchTerms,checkTerm} from './glossary.mjs';
import {applyFurigana} from './reading.mjs';
const list=document.querySelector('#word-list'),detail=document.querySelector('#word-detail'),search=document.querySelector('#word-search'),cats=document.querySelector('#word-categories'),count=document.querySelector('#word-count');
let category='all',selected=null,answer=null,ruby=false;
function el(tag,value,cls){const e=document.createElement(tag);if(value!==undefined)e.textContent=value;if(cls)e.className=cls;return e;}
function button(text,action,id){const b=el('button',text);b.type='button';b.dataset.wordAction=action;if(id!==undefined)b.dataset.id=id;return b;}
function link(text,href){const a=el('a',text,'glossary-link');a.href=href;return a;}
function image(c){const pic=el('img');pic.src='assets/'+c.art;pic.alt='';pic.width=160;pic.height=112;pic.loading='lazy';pic.addEventListener('error',()=>pic.hidden=true);return pic;}
function drawCategories(){cats.replaceChildren(...[{id:'all',name:'すべて'},...CATEGORIES].map(c=>{const b=button(c.name,'category',c.id);b.setAttribute('aria-pressed',String(category===c.id));return b;}));}
function drawList(){const terms=searchTerms(category,search.value);count.textContent=terms.length+' / '+TERMS.length+' 語';if(!terms.length){list.replaceChildren(el('p','見つかりませんでした。違うことばで検索するか、分野を選び直してね。','glossary-empty'));return;}
 list.replaceChildren(...terms.map(t=>{const c=getCategory(t.category),b=button(undefined,'term',t.id);b.className='word-card';b.setAttribute('aria-expanded',String(selected===t.id));const copy=el('div',undefined,'word-copy');copy.append(el('small',c.name),el('strong',t.title),el('span',t.reading,'word-reading'),el('p',t.short),el('span','くわしく見る →','word-cta'));b.append(image(c),copy);return b;}));
}
function drawDetail(){const t=getTerm(selected);if(!t){detail.hidden=true;detail.replaceChildren();return;}const c=getCategory(t.category);
 const article=el('article',undefined,'word-detail-card'),head=el('div',undefined,'word-detail-head'),heading=el('div');const h=el('h2',t.title);h.id='selected-word-title';h.tabIndex=-1;heading.append(el('small',c.name),h,el('p',t.reading,'word-reading'));head.append(image(c),heading,button('閉じる','close'));article.append(head);
 article.append(el('p',t.short,'word-definition'),el('p',t.detail));
 const controls=el('div',undefined,'word-actions');const toggle=button('説明のふりがな','ruby');toggle.setAttribute('aria-pressed',String(ruby));controls.append(toggle);article.append(controls);
 const example=el('section',undefined,'word-example');example.append(el('h3','たとえば'),el('p',t.example));article.append(example);
 const quiz=el('section',undefined,'word-quiz');quiz.append(el('h3','わかったかな？'),el('p',t.question));const choices=el('div',undefined,'word-choices');t.choices.forEach((v,i)=>{const b=button(v,'answer',String(i));b.setAttribute('aria-pressed',String(answer===i));choices.append(b);});quiz.append(choices);
 if(answer!==null){const r=checkTerm(t.id,answer);const feedback=el('p',r.correct?'正解！ '+r.why:r.why,r.correct?'word-correct':'word-retry');feedback.setAttribute('role','status');quiz.append(feedback);if(!r.correct)quiz.append(button('もう一度えらぶ','retry'));}article.append(quiz);
 const next=el('section',undefined,'word-next');next.append(el('h3','体験につなげよう'),el('p','街の学習で「'+c.lesson+'」を選んでみよう。'),link('街の学習に戻る','index.html'),link('関連する比較デモ（記録なし）','teacher.html?topic='+encodeURIComponent(c.demo)),link('ニュース研究所へ','research.html?case='+({money:'wages',shop:'prices',bank:'interest',city:'tax',supply:'fuel',world:'exchange'}[c.id]||'prices')));article.append(next);
 detail.replaceChildren(article);detail.hidden=false;
 if(ruby)applyFurigana(article,true);
}
function filter(){selected=null;answer=null;drawDetail();drawList();}
search.addEventListener('input',filter);
document.querySelector('#word-clear').addEventListener('click',()=>{search.value='';filter();search.focus();});
document.addEventListener('click',e=>{const b=e.target.closest('[data-word-action]');if(!b)return;const a=b.dataset.wordAction,id=b.dataset.id;
 if(a==='category'){if(id!=='all'&&!getCategory(id))return;category=id;drawCategories();filter();cats.querySelector('[data-id="'+CSS.escape(id)+'"]')?.focus();}
 else if(a==='term'){if(!getTerm(id))return;selected=id;answer=null;drawList();drawDetail();detail.querySelector('h2').focus();detail.scrollIntoView({block:'start'});}
 else if(a==='close'){const old=selected;selected=null;answer=null;drawDetail();drawList();list.querySelector('[data-id="'+CSS.escape(old)+'"]')?.focus();}
 else if(a==='ruby'){ruby=!ruby;drawDetail();detail.querySelector('[data-word-action=ruby]')?.focus();}
 else if(a==='answer'){if(!checkTerm(selected,Number(id)))return;answer=Number(id);drawDetail();detail.querySelector('[data-word-action=answer][data-id="'+CSS.escape(id)+'"]')?.focus({preventScroll:true});}
 else if(a==='retry'){answer=null;drawDetail();detail.querySelector('[data-word-action=answer]')?.focus();}
});
const requestedTerm=getTerm(new URLSearchParams(location.search).get('term'));
if(requestedTerm){selected=requestedTerm.id;category=requestedTerm.category;}
drawCategories();drawList();drawDetail();
if('serviceWorker' in navigator&&/^https?:$/.test(location.protocol))navigator.serviceWorker.register('./sw.js').catch(()=>{});
