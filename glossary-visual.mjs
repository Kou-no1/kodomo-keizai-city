// RC8 term-specific illustrations and exact fictional examples. No persistence.
import {shopReplay} from './shop.mjs';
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
export const SHOP_ART=Object.freeze(Object.fromEntries(Object.entries({
 "purchase": [
  "仕入れ",
  "文房具店の店主が配送員からノートの入った箱を受け取る。",
  "お店を開く前に、売る品物を用意する。仕入れ代金は先に支払う。"
 ],
 "sales": [
  "売上",
  "文房具店のレジでノートを買う子どもと店主。",
  "売れた品物の代金を合計すると売上になる。"
 ],
 "cost": [
  "原価",
  "仕入れたノートと原価を確認する店主、コインと帳簿。",
  "売れた分の原価と、まだ残っている品物の原価を分けて考えよう。"
 ],
 "profit": [
  "利益",
  "文房具店の店主がコインを用途ごとに分けて収支を確認している。",
  "売上から売れた分の原価と店の費用を引く。結果がマイナスのこともある。"
 ],
 "stock": [
  "在庫",
  "棚に残っているノートを店主が確認している。",
  "売れなかった品物も在庫として残る。数と価値を確かめよう。"
 ]
}).map(([id,[label,alt,caption]])=>[id,Object.freeze({path:'glossary/'+id+'.webp',label,alt,caption})])));
export const SHOP_OVERVIEW='glossary/shop-overview.webp';
export const TERM_ART=Object.freeze({...MONEY_ART,...SHOP_ART});
export const CATEGORY_ART=Object.freeze({money:MONEY_OVERVIEW,shop:SHOP_OVERVIEW});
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

// Same first-day stationery model as the existing shop game.
// Fixed price 6C and fee 4C; up to 7 notebooks sold; initial cash 60C.
const day=qty=>shopReplay('stationery',[{qty,price:6}]).rows[0];
const atPrice=price=>shopReplay('stationery',[{qty:10,price}]).rows[0];
const purchases=[4,7,10,12].map(v=>({id:v,label:v+'冊'}));
const prices=[3,5,6,8].map(v=>({id:v,label:v+' C'}));
const shopExamples={
 purchase:{prompt:'1冊3Cのノートを何冊仕入れる？ 先に払う代金と、仕入れた数を比べよう。',control:'仕入れる冊数',values:purchases,initial:10,fixed:'初日の文房具店・1冊3C・開店前・仕入れ前の現金60C',labels:['仕入れ代金','仕入れ直後の現金'],calc:v=>[day(v).purchase,60-day(v).purchase],formula:v=>v+'冊 × 3C ＝ '+day(v).purchase+' C。60 − '+day(v).purchase+' ＝ '+(60-day(v).purchase)+' C'},
 sales:{prompt:'売値を変えると売れる数と売上はどう変わる？',control:'ノート1冊の売値',values:prices,initial:6,fixed:'初日・仕入れ10冊・原価3C・店の費用4C。希望数は架空の需要モデルで変化する。',labels:['売れた数','売上'],units:['冊','C'],calc:v=>[atPrice(v).sold,atPrice(v).sales],formula:v=>atPrice(v).sold+'冊 × '+v+'C ＝ '+atPrice(v).sales+' C'},
 cost:{prompt:'仕入れた数を変え、売れた分と残った品の原価を分けよう。',control:'仕入れる冊数',values:purchases,initial:10,fixed:'初日・原価1冊3C・売値6C・最大7冊の購入希望',labels:['仕入れ代金','売れた分の原価','在庫の原価'],calc:v=>[day(v).purchase,day(v).cogs,day(v).stockValue],formula:v=>day(v).purchase+' ＝ '+day(v).cogs+' ＋ '+day(v).stockValue+' C（仕入れ代金＝売れた分の原価＋在庫の原価）'},
 profit:{prompt:'同じ10冊を仕入れて売値を変える。売上と利益はいつも同じ動きをする？',control:'ノート1冊の売値',values:prices,initial:6,fixed:'初日・仕入れ10冊・原価3C・店の費用4C。売れる数は架空の需要モデルで変化する。',labels:['売上','売れた分の原価','店の費用','利益'],calc:v=>[atPrice(v).sales,atPrice(v).cogs,atPrice(v).fee,atPrice(v).profit],formula:v=>atPrice(v).sales+' − '+atPrice(v).cogs+' − '+atPrice(v).fee+' ＝ '+atPrice(v).profit+' C'},
 stock:{prompt:'仕入れる冊数を変えて、売れた数と棚に残る在庫を比べよう。',control:'仕入れる冊数',values:purchases,initial:10,fixed:'初日・仕入れ前の在庫0冊・売値6C・最大7冊の購入希望',labels:['仕入れた数','売れた数','残った在庫','在庫の原価'],units:['冊','冊','冊','C'],calc:v=>[v,day(v).sold,day(v).stock,day(v).stockValue],formula:v=>v+' − '+day(v).sold+' ＝ '+day(v).stock+' 冊。'+day(v).stock+'冊 × 3C ＝ '+day(v).stockValue+' C'}
};

const examples={
 ...shopExamples,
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
 return {metrics:e.calc(value).map((amount,i)=>({label:e.labels[i],amount,unit:e.units?.[i]||'C'})),formula:e.formula(value)};
}
