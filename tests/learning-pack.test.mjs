import assert from 'node:assert/strict';
import {PRODUCT,PACK_TOPICS,NOTE_ACCOUNT,PACK_REVISION,purchaseInfo,publicNoteUrl} from '../learning-pack-model.mjs';
import {WORKSHEETS} from '../worksheet-route.mjs';
import {readFileSync,existsSync} from 'node:fs';
assert.equal(PRODUCT.worksheets,14);
assert.equal(PRODUCT.files.reduce((n,x)=>n+x.pages,0),26);
assert.equal(PACK_TOPICS.length,14);
assert.equal(PACK_REVISION,'S09-PACK-01-RC83-official-qr-r2');
for(const [id,label,grade,art,href] of PACK_TOPICS){
 assert(existsSync(new URL('../assets/'+art+'.webp',import.meta.url)),id+' artwork missing');
 const path=href.split('?')[0];
 assert(['index.html','city-lab.html','city-free.html'].includes(path),id+' route invalid');
 assert(existsSync(new URL('../'+path,import.meta.url)),id+' route missing');
 if(id.startsWith('W')){
  const route=WORKSHEETS.find(r=>r.worksheetId==='S09-'+id);
  assert(route&&route.label===label,id+' print-to-app label mismatch');
 }
}
assert.deepEqual(PACK_TOPICS.slice(10).map(x=>[x[0],x[4]]),[['PLUS-01','city-lab.html?mode=job'],['PLUS-02','city-lab.html?mode=event'],['PLUS-03','city-free.html'],['PLUS-04','city-free.html']]);
assert.equal(new Set(PACK_TOPICS.map(x=>x[0])).size,14);
for(const [id,,, ,href] of PACK_TOPICS.slice(0,10))assert(WORKSHEETS.some(x=>x.worksheetId==='S09-'+id&&href==='index.html?worksheet='+x.worksheetId));
assert(['preparing','published','paused'].includes(PRODUCT.status));
if(PRODUCT.status==='published')assert(purchaseInfo(),'published state requires validated actual price and review');
else {
 assert.equal(purchaseInfo(),null);
 if(PRODUCT.status==='preparing'){assert.equal(PRODUCT.price,null);assert.equal(PRODUCT.noteUrl,'');assert.equal(PRODUCT.publicationReview,null);}
}
const url='https://note.com/'+NOTE_ACCOUNT+'/n/n123456789abc';
const review={checkedOn:'2026-12-13',articleConfirmed:true,priceConfirmed:true,paidAttachmentConfirmed:true,attachmentRevision:PACK_REVISION};
const published={status:'published',noteUrl:url,price:980,publicationReview:review};
assert.deepEqual(purchaseInfo(published),{url,price:980});
assert.equal(publicNoteUrl(published),url);
assert.equal(purchaseInfo({...published,publicationReview:{...review,attachmentRevision:'S09-PACK-01-RC83-official-qr'}}),null,'superseded attachment revision must not activate note link');
for(const noteUrl of ['',url+'/',url+'?token=secret',url+'#pay','http://note.com/manabitane_jp/n/n123456789abc','https://note.com.evil.invalid/manabitane_jp/n/n123456789abc','https://note.com/other/n/n123456789abc','https://note.com/manabitane_jp','https://note.com:8443/manabitane_jp/n/n123456789abc','https://user@note.com/manabitane_jp/n/n123456789abc'])assert.equal(purchaseInfo({...published,noteUrl}),null);
for(const price of [null,0,-1,980.5,'980',Infinity,NaN])assert.equal(purchaseInfo({...published,price}),null);
for(const publicationReview of [null,{}, {...review,articleConfirmed:false},{...review,priceConfirmed:false},{...review,paidAttachmentConfirmed:false},{...review,attachmentRevision:'old'},{...review,checkedOn:'2026-02-30'}])assert.equal(purchaseInfo({...published,publicationReview}),null);
for(const status of ['preparing','paused','unknown'])assert.equal(purchaseInfo({...published,status}),null);
const html=readFileSync(new URL('../learning-pack-sample.html',import.meta.url),'utf8');
const qr=readFileSync(new URL('../assets/pack-w01-qr.svg',import.meta.url),'utf8');
const official='https://manabitane.jp/kodomo-keizai-city/index.html?worksheet=S09-W01';
assert(!html.includes('kou-no1.github.io'));
assert.equal(html.split('data-pack-official-link href="'+official+'"').length-1,2);
assert.equal(html.split('src="assets/pack-w01-qr.svg"').length-1,2);
assert(qr.includes('<desc>'+official+'</desc>'));
console.log('14 topics, 26 pages, validated note account/price/review, paused/preparing states, canonical sample links');
