import test from 'node:test';
import assert from 'node:assert/strict';
import {serviceBenefitLedger} from '../cityos/evidence.js';

const row=(id,kind,amount=0,hours=0,recurring=0,implementation=0,bp=10000)=>({id,scope:'scope '+id,kind,annualAmountCents:amount,annualHours:hours,recurringCostCents:recurring,implementationCostCents:implementation,firstYearBenefitBp:bp});
test('cash, revenue, avoided costs and capacity stay distinct',()=>{
 const v=serviceBenefitLedger(1200000000,[row('a','cash_reduction',600000000,0,100000000,200000000,5000),row('b','incremental_revenue',200000000,0,10000000,0,10000),row('c','avoided_cost',500000000,0,20000000,0,0),row('d','staff_capacity',0,15000,10000000,0,0)]);
 assert.equal(v.annualCashReductionCents,600000000);assert.equal(v.annualRevenueCents,200000000);assert.equal(v.annualAvoidedCostCents,500000000);assert.equal(v.annualReleasedHours,15000);
 assert.equal(v.conditionalRecurringNetCashCents,660000000);assert.equal(v.conditionalFirstYearNetCashCents,160000000);
 assert.equal(v.conditionalRecurringGapCents,540000000);assert.equal(v.conditionalFirstYearGapCents,1040000000);
 assert.equal(v.rows.reduce((n,r)=>n+r.conditionalFirstYearNetCashCents,0),v.conditionalFirstYearNetCashCents);
 assert.equal(v.verifiedSavingsCents,null);assert.equal(v.nonOverlapVerified,false);assert.equal(v.adopted,false);assert.deepEqual(v.actualLedgerPostings,[]);
});
test('fail closed on duplicate or invalid assumptions',()=>{
 const a=row('a','cash_reduction',100);
 for(const b of [{...row('B','avoided_cost',100),scope:' SCOPE   A '},{...row(' A ','cash_reduction',100)},{...row('b','staff_capacity',100,1)},{...row('b','cash_reduction',100,1)},{...row('b','cash_reduction',100),firstYearBenefitBp:10001},{...row('b','cash_reduction',100),recurringCostCents:-1},{...row('b','cash_reduction',100),scope:''}]){
  assert.throws(()=>serviceBenefitLedger(100,[a,b]));
 }
 assert.throws(()=>serviceBenefitLedger(0,[]));assert.throws(()=>serviceBenefitLedger(0,Array.from({length:11},(_,i)=>row(String(i),'cash_reduction'))));
 assert.throws(()=>serviceBenefitLedger(NaN,[a]));
});
test('bounded cent arithmetic matches independent BigInt oracle',()=>{
 for(const amount of [0,1,2,49,50,101,123456789,99999999999])for(const bp of [0,1,3333,5000,9999,10000]){
  const v=serviceBenefitLedger(0,[row('a','cash_reduction',amount,0,1,2,bp)]);
  assert.equal(v.conditionalFirstYearNetCashCents,Number((BigInt(amount)*BigInt(bp)+5000n)/10000n)-3);
  assert.equal(v.conditionalRecurringNetCashCents,amount-1);
 }
});
