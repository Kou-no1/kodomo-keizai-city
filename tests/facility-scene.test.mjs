import {facilityContext,facilityMarkup,attachFacilityScene} from '../facility-scene.mjs';
const FACILITIES={"family":{"name":"おうちのダイニング","role":"家族のくらしを考える人","goal":"必要なものを選び、お金の使い方を計画しよう。","look":"おさいふ・買い物袋・家計ノートを探してみよう。","alt":"買い物袋、財布と家計ノートがある明るいダイニング","steps":["街の条件を選ぶ","お店と家計のお金を考える","公共サービスとお金の流れを確かめる"],"reflection":"選んだ条件で、家計・お店・行政のお金がどう変わったか比べよう。"},"market":{"name":"買い物通りの売り場","role":"お客さん","goal":"予算の中で必要な品物を選び、おつりを確かめよう。","look":"商品棚・かご・レジを見つけよう。","alt":"野菜や果物、パンが並ぶ売り場と買い物かご、レジ","steps":["必要な品物を選ぶ","代金を支払い、おつりを考える","残るお金を振り返る"],"reflection":"必要なものを選べたかな。代金・おつり・残ったお金の関係を説明しよう。"},"store":{"name":"お店の仕事場","role":"お店の店長","goal":"仕入れと売値を決め、売上と利益の違いを確かめよう。","look":"商品棚とレジを探そう。イラストは文房具店の例だよ。","alt":"文房具店のノート、鉛筆、商品棚とレジ","steps":["仕入れと売値を決める","お店を開いて結果を見る","5日間の経営を振り返る"],"reflection":"売上・利益・在庫・手元の現金は、どのように違ったかな。"},"bank":{"name":"銀行の窓口","role":"お金の計画を立てる人","goal":"貯金・利息・返済を、それぞれのコースで試してみよう。","look":"窓口・貯金箱・記録ノートを見つけよう。","alt":"銀行の窓口と待合席、貯金箱とノート","steps":["体験するコースを選ぶ","金額や期間などの条件を決める","結果を比べて考える"],"reflection":"お金を使う・貯める・借りて返すとき、どんな条件を確かめたいかな。"},"mayor":{"name":"市役所の予算会議室","role":"街の予算を考える市長役","goal":"税と公共サービスの関係を考え、予算案を作ろう。","look":"学校・公園・医療施設の模型を探そう。","alt":"学校、公園、医療施設の街の模型と資料が並ぶ会議室","steps":["税の条件と予算を確かめる","使い道を選び、3年間試す","何を大切にしたか説明する"],"reflection":"予算の使い道を選んだ理由と、ほかの選択肢を比べてみよう。"},"logistics":{"name":"工場の製造・出荷ライン","role":"商品を届ける物流担当","goal":"品物の通り道を追い、運び方と値段の関係を調べよう。","look":"原料のお米・加工機械・袋・トラックを見つけよう。","alt":"米の原料、包装機、米袋の搬送ラインと出荷トラック","steps":["産地と運び方を選ぶ","数量と費用の変化を見る","値段や不足の理由を説明する"],"reflection":"どの条件が品物の数や価格に影響したかな。一つ変えるなら何を変える？"}};
const MENUS={"town-home":"family","market-menu":"market","shop-menu":"store","bank-menu":"bank","mayor-menu":"mayor","logistics-menu":"logistics"};
const AREAS={"market":"market","shop":"store","bank":"bank","mayor":"mayor","logistics":"logistics"};
function testFacilities(){
 const assert=(ok,m)=>{if(!ok)throw Error(m)};
 let count=0;const check=(ok,m)=>{assert(ok,m);count++;};
 const state={draft:{step:0},shopping:{draft:{step:'cart'}},store:{draft:{stage:'plan'}},bank:{draft:{stage:'plan',mode:'account'}},mayor:{draft:{stage:'plan'}},logistics:{draft:{stage:'plan'}}};
 const initial=JSON.stringify(state);
 for(const [view,id] of Object.entries(MENUS)){
  const c=facilityContext(view,state),html=facilityMarkup(c);
  check(c.id===id&&c.mode==='menu','menu '+view);
  check(html.includes('assets/interior-'+id+'.webp')&&html.includes(FACILITIES[id].goal)&&html.includes('data-action="town-return"'),'menu content '+id);
  check((html.match(/<li>/g)||[]).length===3,'menu route '+id);
 }
 for(const [i,id] of ['family','store','family','mayor'].entries()){
  const c=facilityContext('mission',{draft:{step:i}});
  check(c.id===id&&c.mode==='play'&&c.label,'mission step '+i);
 }
 const phaseChecks=[
 ['market','shopping',{step:'cart'},'品物を選ぶ'],['market','shopping',{step:'pay'},'支払いをする'],['market','shopping',{step:'reflect'},'買い物を振り返る'],
 ['shop','store',{stage:'plan'},'開店準備'],['shop','store',{stage:'report'},'今日の営業結果'],['shop','store',{stage:'reflect'},'5日間の振り返り'],
 ['bank','bank',{stage:'plan',mode:'account'},'貯金の計画'],['bank','bank',{stage:'plan',mode:'interest'},'利息の比較'],['bank','bank',{stage:'plan',mode:'loan'},'返済の計画'],['bank','bank',{stage:'reflect'},'結果の振り返り'],
 ['mayor','mayor',{stage:'plan'},'予算案を作る'],['mayor','mayor',{stage:'reflect'},'予算の振り返り'],
 ['logistics','logistics',{stage:'plan'},'配送計画'],['logistics','logistics',{stage:'reflect'},'物流の振り返り']
 ];
 for(const [view,key,d,label] of phaseChecks){const c=facilityContext(view,{[key]:{draft:d}}),html=facilityMarkup(c);check(c.label===label&&html.includes(label)&&!html.includes('data-action="town-return"'),'play '+label);}
 for(const [view,id] of Object.entries(AREAS)){const c=facilityContext(view+'-result',state);check(c.id===id&&c.mode==='result'&&facilityMarkup(c).includes(FACILITIES[id].reflection),'result '+view);}
 check(facilityContext('result',state).mode==='result','family result');
 for(const view of ['home','history','cycle','story-menu','trade-result','constructor','market-unknown',null])check(facilityContext(view,state)===null,'unrelated '+view);
 check(facilityContext('mission',{draft:{step:4}})===null,'invalid step');
 check(facilityContext('bank',{bank:{draft:{stage:'plan',mode:'constructor'}}}).label==='体験中','unknown course fallback');
 check(JSON.stringify(state)===initial,'read only');
 let inserted='',error=null,added=false;
 const image={complete:false,naturalWidth:0,addEventListener(k,f){if(k==='error')error=f;},closest(){return {classList:{add(v){added=v==='image-unavailable';}}};}};
 const header={insertAdjacentHTML(where,html){check(where==='afterend','anchor position');inserted=html;}};
 const root={querySelector(q){return q==='.mission-header'?header:q==='[data-interior-image]'?image:null;}};
 check(attachFacilityScene(root,'market-menu',state)&&inserted.includes('facility-scene'),'mount');
 error();check(added,'image fallback');
 added=false;image.complete=true;attachFacilityScene(root,'market-menu',state);check(added,'already failed image');
 check(!attachFacilityScene({querySelector(){return null;}},'market-menu',state),'missing header safe');
 return count;
}
console.log('facility scene model and mock checks: '+testFacilities()+' passed');
