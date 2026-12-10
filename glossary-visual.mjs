// RC7 term-specific illustrations and exact fictional examples. No persistence.
export const MONEY_ART=Object.freeze(Object.fromEntries(Object.entries({
 "budget": [
  "予算",
  "財布と計画ノート、用途別に分けたコイン、パンと水。",
  "お金を何に使い、何を残すか、買う前に考えよう。"
 ],
 "income": [
  "収入",
  "パン屋で仕事の報酬を受け取る場面。",
  "仕事の報酬など、入ってくるお金を考えよう。"
 ],
 "spending": [
  "支出",
  "買い物客がレジでパンと水の代金を支払う場面。",
  "買い物で財布から出ていくお金を考えよう。"
 ],
 "change": [
  "おつり",
  "レジ係が買い物客の手にコインを返す場面。",
  "出したお金と代金の差が、おつりになるよ。"
 ],
 "saving": [
  "貯蓄",
  "貯金箱にコインを入れる子どもと、カレンダー。",
  "今すぐ使わず、後で使えるように残すお金を考えよう。"
 ]
}).map(([id,[label,alt,caption]])=>[id,Object.freeze({path:'glossary/'+id+'.webp',label,alt,caption})])));
export const MONEY_OVERVIEW='glossary/money-overview.webp';
export const RELATED=Object.freeze(Object.fromEntries(Object.entries({
 "budget": [
  "income",
  "spending",
  "saving"
 ],
 "income": [
  "spending",
  "budget",
  "saving"
 ],
 "spending": [
  "income",
  "budget",
  "change"
 ],
 "change": [
  "spending",
  "budget",
  "sales"
 ],
 "saving": [
  "income",
  "deposit",
  "interest"
 ],
 "purchase": [
  "cost",
  "stock",
  "sales"
 ],
 "sales": [
  "profit",
  "cost",
  "purchase"
 ],
 "cost": [
  "purchase",
  "profit",
  "stock"
 ],
 "profit": [
  "sales",
  "cost",
  "stock"
 ],
 "stock": [
  "purchase",
  "supply",
  "demand"
 ],
 "deposit": [
  "saving",
  "interest",
  "spending"
 ],
 "interest": [
  "deposit",
  "simple",
  "compound"
 ],
 "simple": [
  "interest",
  "compound",
  "repayment"
 ],
 "compound": [
  "interest",
  "simple",
  "saving"
 ],
 "repayment": [
  "interest",
  "simple",
  "budget"
 ],
 "tax": [
  "revenue",
  "public",
  "allocation"
 ],
 "public": [
  "tax",
  "allocation",
  "revenue"
 ],
 "revenue": [
  "tax",
  "allocation",
  "carry"
 ],
 "allocation": [
  "revenue",
  "public",
  "carry"
 ],
 "carry": [
  "allocation",
  "budget",
  "revenue"
 ],
 "production": [
  "logistics",
  "supply",
  "stock"
 ],
 "logistics": [
  "production",
  "supply",
  "prices"
 ],
 "supply": [
  "production",
  "demand",
  "logistics"
 ],
 "demand": [
  "supply",
  "prices",
  "sales"
 ],
 "prices": [
  "supply",
  "demand",
  "exchange"
 ],
 "import": [
  "exchange",
  "logistics",
  "trade-balance"
 ],
 "export": [
  "exchange",
  "sales",
  "trade-balance"
 ],
 "exchange": [
  "weak-yen",
  "import",
  "export"
 ],
 "weak-yen": [
  "exchange",
  "import",
  "export"
 ],
 "trade-balance": [
  "export",
  "import",
  "exchange"
 ]
}).map(([id,links])=>[id,Object.freeze(links)])));
export const relatedTerms=id=>RELATED[id]||[];
const examples={
 budget:{prompt:'パン6Cと水4Cを買う。予算20Cで、追加の品を選んでみよう。',control:'追加する品',values:[{id:0,label:'追加しない'},{id:5,label:'5Cのシール'},{id:7,label:'7Cのお菓子'}],initial:0,fixed:'予算20C・パン6C・水4C',labels:['買い物の合計','残るお金'],calc:v=>[10+v,20-10-v],formula:v=>'20 − (6 ＋ 4 ＋ '+v+') ＝ '+(10-v)+' C'},
 income:{prompt:'財布に40C。入ってくるお金の額を変えると、支出前の財布はいくら？',control:'入ってくるお金',values:[10,20,30].map(v=>({id:v,label:v+' C'})),initial:20,fixed:'最初の財布40C・支出なし',labels:['最初の財布','収入','支出前の財布'],calc:v=>[40,v,40+v],formula:v=>'40 ＋ '+v+' ＝ '+(40+v)+' C'},
 spending:{prompt:'財布に30C。使う額によって残るお金がどう変わるか比べよう。',control:'使うお金',values:[4,8,12].map(v=>({id:v,label:v+' C'})),initial:8,fixed:'最初の財布30C・収入なし',labels:['支出','残るお金'],calc:v=>[v,30-v],formula:v=>'30 − '+v+' ＝ '+(30-v)+' C'},
 change:{prompt:'代金6C。出すお金の額を変えて、おつりを確かめよう。',control:'レジで出すお金',values:[6,10,20].map(v=>({id:v,label:v+' C'})),initial:10,fixed:'代金6C',labels:['出すお金','代金','おつり'],calc:v=>[v,6,v-6],formula:v=>v+' − 6 ＝ '+(v-6)+' C'},
 saving:{prompt:'毎月5Cずつ残せるとき、期間を変えると合計はいくら？',control:'残す期間',values:[1,2,3,4].map(v=>({id:v,label:v+'か月'})),initial:4,fixed:'毎月5C・利息なし・最初の貯蓄0C',labels:['貯蓄の合計'],calc:v=>[5*v],formula:v=>'5 × '+v+' ＝ '+5*v+' C'}
};
function freeze(v){if(v&&typeof v==='object'&&!Object.isFrozen(v)){Object.values(v).forEach(freeze);Object.freeze(v);}return v;}
export const VISUAL_EXAMPLES=freeze(Object.fromEntries(Object.entries(examples).map(([id,{calc,formula,...data}])=>[id,data])));
export function visualResult(id,value){
 const e=examples[id];if(!e||!e.values.some(x=>x.id===value))return null;
 return {metrics:e.calc(value).map((amount,i)=>({label:e.labels[i],amount})),formula:e.formula(value)};
}
