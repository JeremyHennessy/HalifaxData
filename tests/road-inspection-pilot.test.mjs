import test from 'node:test';
import assert from 'node:assert/strict';
import {roadInspectionPilotScreen,loadRoadInspectionPilot} from '../cityos/evidence.js';
const manual={tp:72,fp:18,fn:28,tn:82,costCents:1200000},assisted={tp:85,fp:25,fn:15,tn:75,costCents:1500000};
test('conditional screen retains reference denominators, accuracy and cost without adoption',()=>{
 const q=roadInspectionPilotScreen({manual,assisted});
 assert.equal(q.reviewedSegments,200);
 assert.deepEqual(q.methods.map(x=>[x.recallBp,x.precisionBp,x.falsePositiveRateBp,x.costPerSegmentCents,x.costPerCorrectlyFlaggedSegmentCents]),[[7200,8000,1800,6000,16667],[8500,7727,2500,7500,17647]]);
 assert.equal(q.difference.recallBp,1300);assert.equal(q.difference.costCents,300000);
 assert.equal(q.actualPairingVerified,false);assert.equal(q.statisticalSignificanceEstablished,false);assert.equal(q.cashSavingsVerified,false);assert.deepEqual(q.actualLedgerPostings,[]);
});
test('undefined rates are not zero and invalid comparisons fail closed',()=>{
 const emptyPositive={tp:0,fp:0,fn:0,tn:10,costCents:0};
 const q=roadInspectionPilotScreen({manual:emptyPositive,assisted:emptyPositive});
 assert.equal(q.methods[0].recallBp,null);assert.equal(q.methods[0].precisionBp,null);assert.equal(q.methods[0].costPerCorrectlyFlaggedSegmentCents,null);
 for(const bad of [{...assisted,fn:16},{...assisted,tn:-1},{...assisted,costCents:NaN},{...assisted,tp:1.5},{...assisted,fp:1000001}])assert.throws(()=>roadInspectionPilotScreen({manual,assisted:bad}));
 assert.throws(()=>roadInspectionPilotScreen({manual:{tp:0,fp:0,fn:0,tn:0,costCents:0},assisted:{tp:0,fp:0,fn:0,tn:0,costCents:0}}));
});
test('protocol unavailable before evidence cutoff',async()=>{
 assert.equal(await loadRoadInspectionPilot({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadRoadInspectionPilot({cutoff:'2026-02-30'}),/Valid evidence date/);
});
