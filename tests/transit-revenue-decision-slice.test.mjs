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

test('exact consumed transit labels, counts, source locator and receipt hashes fail closed after object mutation',()=>{
 const cases=[
  ([f])=>{f.receiptSha256='0'.repeat(64);},
  ([,s])=>{s.receiptSha256='0'.repeat(64);},
  ([f])=>{f.bundle.revenueRecords[0].serviceAsReported='Ferry';},
  ([,s])=>{s.bundle.records.find(x=>x.id==='transit-access-not-provided-2024-25').value=0;},
  ([,s])=>{s.bundle.records.find(x=>x.id==='transit-access-not-provided-2024-25').measureAsReported='Actual Trips Operated';},
  ([,s])=>{s.bundle.records.find(x=>x.id==='transit-access-not-provided-2024-25').id='invented';},
  ([f,s])=>{f.bundle.sourceURL=s.bundle.sourceURL='https://example.com/changed';},
 ];
 for(const mutate of cases){const docs=structuredClone([finance,service]);mutate(docs);assert.throws(()=>transitRevenueDecisionSlice(...docs,'2026-12-04'));}
 const r=transitRevenueDecisionSlice(finance,service,'2026-12-04');
 assert.deepEqual(r.rows.map(x=>x.service),['Conventional','Ferry','Access-A-Bus','Halifax Transit overall']);
 assert.deepEqual(r.serviceContext.accessibleTripCategories.map(x=>[x.label,x.count]),[['Actual Trips Operated',157381],['Not Provided',6974],['Cancelled',39294],['No Shows',5763],['User Trip Refusals',879]]);
 assert.equal(r.evidence[0].receiptSha256,'73533a1d3cd5865591a403e41046b6c29376776fa117e056a8552e4dd47d3c7c');
 assert.equal(r.evidence[1].receiptSha256,'fe25249bb223ba7a22cd3997ba0136b28a2088dce98a0c80f849e55c34e263b4');
 assert.equal(r.decision.eligibleBudgetReductionSourceDollars,null);
 assert.equal(r.modelAdmissionAllowed,false);
});
