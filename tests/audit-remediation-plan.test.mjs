import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {loadEvidence,auditRemediationPlan} from '../cityos/evidence.js';
const fetcher=async path=>new Response(await readFile(new URL('../'+path,import.meta.url)));
const doc=await loadEvidence('hrm-audits',{cutoff:'2026-12-04',fetcher});
const ids=doc.bundle.records.filter(x=>x.statusAsReported==='Incomplete').map(x=>x.id);
test('all historical incomplete recommendations are bound exactly and separate from current status',()=>{
 const r=auditRemediationPlan(doc,'2026-12-04',ids);
 const items=r.stages.flatMap(s=>s.items);
 assert.equal(items.length,18);assert.deepEqual(new Set(items.map(x=>x.id)),new Set(ids));
 assert.equal(r.prerequisiteIds.length,0);assert.deepEqual(r.historicalCohort,{recommendations:32,reportedCompleted:14,reportedIncomplete:18});
 assert.ok(items.every(x=>x.currentStatus===null&&x.completionVerified===false&&x.estimatedCostCents===null&&x.estimatedStaffHours===null));
 assert.equal(r.actualCurrentBacklogCount,null);assert.equal(r.totalEstimatedCostCents,null);assert.deepEqual(r.actualLedgerPostings,[]);assert.equal(r.simulatedPolicyAdopted,false);
});
test('dependency closure adds unique prerequisites and preserves proposed topological stages',()=>{
 for(const id of ids){
  const r=auditRemediationPlan(doc,'2026-12-04',[id]),items=r.stages.flatMap(s=>s.items),map=new Map(items.map(x=>[x.id,x.sequenceStage]));
  assert.equal(r.selectedIds.length,1);assert.equal(r.prerequisiteIds.length,items.length-1);assert.equal(map.size,items.length);
  assert.ok(items.every(x=>x.proposedDependencies.every(d=>map.has(d)&&map.get(d)<x.sequenceStage)));
 }
 const r=auditRemediationPlan(doc,'2026-12-04',['hrm-2024-business-continuity-07']);
 assert.deepEqual(new Set(r.stages.flatMap(s=>s.items.map(x=>x.id))),new Set(['hrm-2024-business-continuity-07','hrm-2024-business-continuity-05','hrm-2024-business-continuity-10','hrm-2024-business-continuity-04','hrm-2024-business-continuity-01','hrm-2024-business-continuity-03']));
});
test('earlier date, source mutations, completed or duplicate selections fail closed',()=>{
 for(const [cutoff,selected] of [['2026-12-03',ids],['2026-02-30',ids],['2026-12-04',[]],['2026-12-04',[ids[0],ids[0]]],['2026-12-04',['hrm-2024-diversity-inclusion-01']]])assert.throws(()=>auditRemediationPlan(doc,cutoff,selected));
 assert.throws(()=>auditRemediationPlan({...doc,artifactSha256:'0'.repeat(64)},'2026-12-04',ids));
 const mutated=structuredClone(doc);mutated.bundle.records.find(x=>x.id===ids[0]).statusAsReported='Completed';assert.throws(()=>auditRemediationPlan(mutated,'2026-12-04',ids));
});
