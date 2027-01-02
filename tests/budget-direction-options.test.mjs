import test from 'node:test';
import assert from 'node:assert/strict';
import {fiscalOptions,illustrativeBill} from '../cityos/evidence.js';

test('conditional package separates recurring from temporary savings and costs',()=>{
 const x=fiscalOptions({targetCents:1200000000,recurringSavingsCents:700000000,recurringCostsCents:100000000,oneTimeSavingsCents:500000000,implementationCostsCents:200000000});
 assert.equal(x.recurringNetCents,600000000);
 assert.equal(x.firstYearNetCents,900000000);
 assert.equal(x.recurringGapCents,600000000);
 assert.equal(x.firstYearGapCents,300000000);
 assert.equal(x.adopted,false);assert.deepEqual(x.actualLedgerPostings,[]);
 const loss=fiscalOptions({targetCents:100,recurringSavingsCents:0,recurringCostsCents:200,oneTimeSavingsCents:0,implementationCostsCents:10});
 assert.equal(loss.recurringNetCents,-200);assert.equal(loss.firstYearGapCents,310);
 const surplus=fiscalOptions({targetCents:100,recurringSavingsCents:120,recurringCostsCents:0,oneTimeSavingsCents:0,implementationCostsCents:0});
 assert.equal(surplus.recurringGapCents,-20);
 for(const bad of [-1,NaN,0.5,1e12,undefined])assert.throws(()=>fiscalOptions({targetCents:bad,recurringSavingsCents:0,recurringCostsCents:0,oneTimeSavingsCents:0,implementationCostsCents:0}));
});
test('illustrative municipal portion bill uses exact basis points and integer cent rounding',()=>{
 assert.deepEqual(illustrativeBill(300000,680),{baseCents:300000,increaseCents:20400,illustrativeBillCents:320400});
 assert.equal(illustrativeBill(300000,540).illustrativeBillCents,316200);
 assert.equal(illustrativeBill(1,5000).increaseCents,1);
 assert.throws(()=>illustrativeBill(-1,540));assert.throws(()=>illustrativeBill(300000,540.5));
});
