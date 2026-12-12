import assert from 'node:assert/strict';
import {freeFresh,freeChoose,freeConfirm,freeNext,freeUndo,freeReplay} from '../city-free.mjs';
import {FREE_SAVE_KEY,FREE_SAVE_MAX,encodeFreeSave,decodeFreeSave,readFreeSlot,checkFreeSlot,writeFreeSlot,removeFreeSlot} from '../city-free-save.mjs';
import {STORAGE_KEY} from '../core.mjs';
const db=new Map([[STORAGE_KEY,'original primary bytes']]);
let failRead=false,failWrite=false,writes=0;
const storage={getItem(k){if(failRead)throw Error('blocked');return db.get(k)??null;},setItem(k,v){if(failWrite)throw Error('quota');writes++;db.set(k,v);},removeItem(k){if(failWrite)throw Error('blocked');writes++;db.delete(k);}};
assert.notEqual(FREE_SAVE_KEY,STORAGE_KEY);
assert.deepEqual(readFreeSlot(storage),{raw:null,saved:null,error:null});
const fresh=freeChoose(freeFresh('harvest'),'produce',8);
let r=writeFreeSlot(storage,null,fresh);
assert(r.ok);assert.deepEqual(decodeFreeSave(r.raw),fresh);
assert.deepEqual(readFreeSlot(storage).saved,fresh);
let raw=r.raw;
let s=freeConfirm(fresh);
for(let i=0;i<5;i++){
 const report=decodeFreeSave(encodeFreeSave(s));
 assert.deepEqual(report,s);assert.equal(freeReplay(report).total,300);
 if(i===0)assert.deepEqual(freeUndo(report),fresh);
 const next=freeNext(report);
 assert.deepEqual(decodeFreeSave(encodeFreeSave(next)),next);
 s=i<4?freeConfirm(next):next;
}
assert.equal(s.phase,'final');
assert.equal(freeReplay(s).days.length,5);
assert.equal(writeFreeSlot(storage,null,s).reason,'changed');
assert.equal(removeFreeSlot(storage,null).reason,'changed');
assert.equal(db.get(FREE_SAVE_KEY),raw);
assert(checkFreeSlot(storage,raw).ok);
failWrite=true;assert.equal(writeFreeSlot(storage,raw,s).reason,'write-failed');assert.equal(removeFreeSlot(storage,raw).reason,'write-failed');failWrite=false;
failRead=true;assert.equal(readFreeSlot(storage).error,'unreadable');assert.equal(writeFreeSlot(storage,raw,s).reason,'unreadable');failRead=false;
const invalids=[
 {...fresh,phase:'report'},
 {...fresh,phase:'final'},
 {...fresh,scenario:'unknown'},
 {...fresh,plan:{...fresh.plan,price:100}},
 {...fresh,extra:'unexpected'},
 {...fresh,plans:Array.from({length:6},()=>fresh.plan)},
 {...freeConfirm(fresh),plan:{...fresh.plan,price:5}},
 {...fresh,plan:{...fresh.plan,deposit:1}}
];
for(const invalid of invalids){
 assert.throws(()=>decodeFreeSave(JSON.stringify({version:1,state:invalid})));
 assert.equal(writeFreeSlot(storage,raw,invalid).reason,'invalid');
}
assert.throws(()=>decodeFreeSave('x'.repeat(FREE_SAVE_MAX+1)));
assert.throws(()=>decodeFreeSave(JSON.stringify({version:2,state:fresh})));
assert.throws(()=>decodeFreeSave(JSON.stringify({version:1,state:fresh,extra:true})));
db.set(FREE_SAVE_KEY,'broken original');const damaged=readFreeSlot(storage);
assert.equal(damaged.error,'invalid');assert.equal(damaged.raw,'broken original');
assert.equal(writeFreeSlot(storage,raw,s).reason,'changed');assert.equal(db.get(FREE_SAVE_KEY),'broken original');
const restored=writeFreeSlot(storage,damaged.raw,s);
assert(restored.ok);assert.deepEqual(readFreeSlot(storage).saved,s);
assert(removeFreeSlot(storage,restored.raw).ok);
assert.equal(db.get(STORAGE_KEY),'original primary bytes');
assert.equal(readFreeSlot(storage).raw,null);
console.log('RC77: one isolated slot, strict phase/plan validation, replay, stale writes, quota and malformed originals verified');
