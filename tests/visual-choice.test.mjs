import assert from 'node:assert/strict';
import {visualCard,visualMenu} from '../visual-choice.mjs';
import {visualFacilityMenu} from '../visual-facility-menu.mjs';
import {fresh} from '../core.mjs';
const state=fresh(),before=JSON.stringify(state);
for(const [kind,count,action] of [['family',6,'lesson'],['market',8,'market-start'],['shop',3,'shop-start'],['bank',3,'bank-start'],['mayor',3,'mayor-start'],['logistics',4,'logistics-start'],['cycle',3,'cycle-start'],['story',6,'story-start'],['trade',4,'trade-start']]){
 const html=visualFacilityMenu(kind,state);
 assert.equal((html.match(new RegExp('data-action="'+action+'"','g'))||[]).length,count,kind);
 assert(!html.includes('undefined.webp'),kind);
 assert(html.includes('data-action="town-return"'),kind);
}
assert.equal(JSON.stringify(state),before);
assert(visualCard({href:'review.html?grade=p1',title:'復習',art:'city-map'}).startsWith('<a '));
assert(visualCard({action:'x',title:'<test>',art:'city-map'}).includes('&lt;test&gt;'));
assert(visualMenu({title:'x',action:'x',items:[],hasDraft:true,resume:'x-resume'}).includes('x-resume'));
console.log('visual facility routes checked');
