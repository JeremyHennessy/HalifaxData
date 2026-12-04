import test from 'node:test';
import assert from 'node:assert/strict';
import {utilityTrafficNoticeStatus,loadUtilityTrafficNotices} from '../cityos/evidence.js';

test('scheduled window does not establish completion',()=>{
 const n={startOn:'2026-12-03',endOn:'2026-12-03',endBasis:'announced_window',actualCompletionOn:null,currentConditionsVerified:false};
 assert.equal(utilityTrafficNoticeStatus(n,'2026-12-02'),'Future announced work window; confirm with publisher');
 assert.equal(utilityTrafficNoticeStatus(n,'2026-12-03'),'Announced work date; actual conditions unknown');
 assert.equal(utilityTrafficNoticeStatus(n,'2026-12-04'),'Announced work window elapsed; completion unverified');
});
test('minimum stated impact horizon does not establish reopening',()=>{
 const n={startOn:null,endOn:'2026-12-04',endBasis:'minimum_reported_impact_horizon',actualCompletionOn:null,currentConditionsVerified:false};
 assert.equal(utilityTrafficNoticeStatus(n,'2026-12-03'),'Publisher reported impacts through at least the stated date');
 for(const cutoff of ['2026-12-04','2026-12-05'])assert.equal(utilityTrafficNoticeStatus(n,cutoff),'Minimum reported impact horizon reached; reopening unverified');
 assert.throws(()=>utilityTrafficNoticeStatus({...n,actualCompletionOn:'2026-12-04'},'2026-12-05'));
 assert.throws(()=>utilityTrafficNoticeStatus({...n,currentConditionsVerified:true},'2026-12-04'));
 assert.throws(()=>utilityTrafficNoticeStatus({...n,endBasis:'unknown'},'2026-12-04'));
});
test('notice data cannot appear before its retained observation date',async()=>{
 assert.equal(await loadUtilityTrafficNotices({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadUtilityTrafficNotices({cutoff:'2026-02-30'}),/Valid evidence date/);
});
