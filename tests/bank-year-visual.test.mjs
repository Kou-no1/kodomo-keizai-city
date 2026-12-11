import * as api from '../bank-year-visual.mjs';
import * as model from '../bank.mjs';
function testBankVisual(api,model){
 let checks=0,cases=0;const check=(ok,m)=>{if(!ok)throw Error(m);checks++;};
 for(const mode of ['interest','loan'])for(const principal of model.BANK_PRINCIPALS)for(const rate of model.BANK_RATES)for(const years of mode==='interest'?model.BANK_YEARS:model.BANK_LOAN_YEARS){
  const r=(mode==='interest'?model.bankInterest:model.bankLoan)(principal,rate,years),before=JSON.stringify(r),f=api.bankFrames(mode,r);cases++;
  check(f.length===years+1&&f[0].year===0&&f.at(-1).year===years,'years');
  for(const [i,row] of f.entries()){
   if(mode==='interest'){check(row.simple>=r.initial&&row.compound>=row.simple,'balances');if(i){check(row.simple===f[i-1].simple+row.simpleInterest&&row.compound===f[i-1].compound+row.compoundInterest,'interest conservation');}}
   else{check(row.paidPrincipal+row.remaining===r.initial&&row.payment===row.principalPaid+row.interest,'principal and interest');if(i)check(row.remaining===f[i-1].remaining-row.principalPaid,'repayment');}
   const markup=api.bankFrameMarkup(mode,row,r.initial,mode==='interest'?r.compound:r.initial,i,f.length,true);check(markup.includes('data-bank-year="'+i+'"'),'exact year');
  }
  check(mode==='interest'?f.at(-1).compound===r.compound&&f.at(-1).simple===r.simple:f.at(-1).remaining===0&&f.at(-1).paidInterest===r.totalInterest,'final');
  check(api.bankYearBoard(mode,r,true).includes('data-bank-year-action="next"')&&!api.bankYearBoard(mode,r,false).includes('data-bank-year-action='),'read-only history');
  check(JSON.stringify(r)===before,'no mutation');
 }
 for(const transfer of [0,5,10,20,40,45]){let d=model.bankDraft('account');for(let i=0;i<transfer/5;i++){const n=model.bankAdjust(d,'transfer',5);if(n)d=n;}
  for(const amount of [0,4,8]){const n=model.bankAdjust(d,'spend',amount);if(!n)continue;const h=api.spendingBoard(amount,v=>!!model.bankAdjust(n,'spend',v));check((h.match(/data-spend-piece=/g)||[]).length===amount/4,'spend coins');const r=model.bankAccountReplay([...n.decisions,n.plan]);check(r.wallet+r.deposit===48-amount,'actual balance');}}
 check(api.nextBankYear(0,'back',6)===0&&api.nextBankYear(5,'next',6)===5,'bounds');check(api.nextBankYear(1,'all',6)===5&&api.nextBankYear(5,'reset',6)===0,'navigation');
 return {checks,cases};
}
console.log(testBankVisual(api,model));
