import test from 'node:test';
import assert from 'node:assert/strict';
import {millCoveFundingCase,loadMillCoveContext} from '../cityos/evidence.js';
test('conditional capital requirement never implies verified funding or actual liability',()=>{
 for(const cost of [0,259661000,285627100,324576250,519322000,9999999999])for(const ext of [0,1,10000000,259661000,9999999999]){
  const q=millCoveFundingCase({assumedCapitalNeed:cost,additionalExternalContribution:ext}),funding=259661000+ext;
  assert.equal(q.uncoveredGap,Math.max(0,cost-funding));assert.equal(q.excessAssumedFunding,Math.max(0,funding-cost));assert.equal(q.municipalContributionIfItCoversAllGap,38974016+q.uncoveredGap);assert.deepEqual(q.actualLedgerPostings,[]);assert.equal(q.adopted,false);assert.equal(q.currentCostVerified,false);assert.equal(q.currentFundingVerified,false);
 }
});
test('invalid inputs and prior cutoff fail closed',async()=>{
 for(const x of [-1,0.5,'0',NaN,Infinity,10000000000]){assert.throws(()=>millCoveFundingCase({assumedCapitalNeed:x,additionalExternalContribution:0}));assert.throws(()=>millCoveFundingCase({assumedCapitalNeed:0,additionalExternalContribution:x}));}
 assert.equal(await loadMillCoveContext({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadMillCoveContext({cutoff:'2026-02-30'}),/Valid evidence date/);
});
