import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {loadEvidence,transitRevenueDecisionSlice} from '../cityos/evidence.js';
const fetcher=async path=>new Response(await readFile(new URL('../'+path,import.meta.url)));
const [finance,service]=await Promise.all(['transit-finance','transit'].map(id=>loadEvidence(id,{cutoff:'2026-12-04',fetcher})));
test('exact reviewed primary report reconciles historical revenue without budget credit',()=>{
 const r=transitRevenueDecisionSlice(finance,service,'2026-12-04');
 assert.deepEqual(r.rows.map(x=>x.varianceSourceDollars),[351158,200687,2349,554193]);
 assert.deepEqual(r.rows.map(x=>x.varianceBp),[105,771,91,153]);
 assert.deepEqual(r.bridge,{actualComponentSum:36814994,actualReportedTotal:36814993,actualComponentMinusReported:1,plannedComponentMinusReported:0,componentVarianceSum:554194,reportedOverallVariance:554193,varianceComponentMinusReported:1,sourceResidualCause:null});
 assert.equal(r.serviceContext.reliability.gapPercentagePoints,14);assert.equal(r.serviceContext.reliability.observationCounts,null);assert.equal(r.serviceContext.accessibleTripCategories.length,5);assert.equal(r.serviceContext.combinedDemand,null);assert.equal(r.serviceContext.causalRevenueServiceLinkEstablished,false);
 assert.equal(r.decision.eligibleBudgetReductionSourceDollars,null);assert.equal(r.decision.currentAuditedActuals,null);assert.equal(r.modelAdmissionAllowed,false);assert.deepEqual(r.actualLedgerPostings,[]);
 assert.equal(r.evidence[0].artifactSha256,finance.artifactSha256);assert.equal(r.evidence[1].receiptSha256,service.receiptSha256);
});
test('historical cutoff and altered source identity, revenue, or service scope fail closed',()=>{
 for(const d of ['2026-12-03','2026-02-30'])assert.throws(()=>transitRevenueDecisionSlice(finance,service,d));
 assert.throws(()=>transitRevenueDecisionSlice({...finance,artifactSha256:'0'.repeat(64)},service,'2026-12-04'));
 for(const mutate of [f=>f.bundle.revenueRecords[0].actual++,f=>f.bundle.revenueContext.annualExpensesEstablished=true,f=>f.bundle.parentSha256='0'.repeat(64)]){const f=structuredClone(finance);mutate(f);assert.throws(()=>transitRevenueDecisionSlice(f,service,'2026-12-04'));}
 for(const mutate of [s=>s.bundle.reliabilityContext.currentYearTarget.actualPercent=85,s=>s.bundle.accessContext.combinedDemandTotalEstablished=true]){const s=structuredClone(service);mutate(s);assert.throws(()=>transitRevenueDecisionSlice(finance,s,'2026-12-04'));}
});
