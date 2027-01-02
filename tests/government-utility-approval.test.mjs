import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {loadUtilityApprovalTrace,churchillFundingSensitivity} from '../government/utility-approval-model.js';
const read=async url=>new Response(await fs.readFile(url));
test('exact decision chains keep selected projects, matter references and stages separate',async()=>{
 const r=await loadUtilityApprovalTrace({fetcher:read});
 assert.deepEqual([r.selectedProjectCount,r.reportedMatterReferenceCount,r.verifiedContextProjectCount,r.verifiedContextMatterLowerBound],[6,10,3,4]);
 assert.equal(r.allExpectedRetainedContextsVerified,true);
 assert.deepEqual(r.rows.slice(0,3).map(p=>p.approval.facts.length),[6,13,5]);
 const val=(i,id)=>r.rows[i].approval.facts.find(f=>f.id===id).displayedAmount;
 assert.deepEqual(['cowie-initial-total','cowie-additional','cowie-revised-total'].map(id=>val(0,id)),['7910000','800000','8710000']);
 assert.equal(val(1,'m10687-approved-estimate'),'8825000');
 assert.equal(val(2,'akerley-approved-total'),'8930000');
 assert.deepEqual(r.rows.slice(0,3).map(p=>p.staffBudget),[8710000,9805000,8520000]);
 assert.ok(r.rows.slice(3).every(p=>p.approval.status==='no_retained_context'&&p.approval.verifiedMatterIds===null&&p.approval.facts===null));
 assert.ok(r.rows.every(p=>p.actualAvailableFunding===null));
 assert.ok(r.rows.slice(0,3).every(p=>!p.approval.budgetAccountingBasisReconciled&&!p.approval.amendmentHistoryComplete&&!p.approval.actualPaymentVerified));
 assert.equal(r.actualUtilityBalance,null);assert.deepEqual(r.actualLedgerPostings,[]);assert.equal(r.realWorldActionAllowed,false);
});
test('individual context failure preserves parent and other verified contexts',async()=>{
 const r=await loadUtilityApprovalTrace({fetcher:async url=>url.endsWith('cowie-review.json')?new Response('',{status:404}):read(url)});
 assert.deepEqual([r.selectedProjectCount,r.reportedMatterReferenceCount,r.verifiedContextProjectCount,r.verifiedContextMatterLowerBound],[6,10,2,2]);
 assert.equal(r.allExpectedRetainedContextsVerified,false);assert.equal(r.unavailableExpectedContexts,1);
 assert.equal(r.rows[0].staffBudget,8710000);assert.equal(r.rows[0].approval.status,'retained_context_unavailable');assert.equal(r.rows[0].approval.facts,null);
 const prior=await loadUtilityApprovalTrace({fetcher:async url=>url.endsWith('m10687-v1.json')?new Response((await fs.readFile(url,'utf8'))+' '):read(url)});
 assert.equal(prior.rows[1].approval.status,'retained_context_unavailable');assert.equal(prior.verifiedContextMatterLowerBound,3);
});
test('parent tamper rejects all results before context requests',async()=>{
 for(const path of ['data/water-projects/records.json','data/water-projects/publication-review.json']){
  const calls=[];await assert.rejects(loadUtilityApprovalTrace({fetcher:async url=>{calls.push(url);return url===path?new Response((await fs.readFile(url,'utf8'))+' '):read(url);}}));
  assert.ok(calls.every(p=>!p.includes('water-approvals')&&!p.includes('m10687')));
 }
});

test('every retained approval fact resolves to a source and closeout locator without inferring delivery',async()=>{
 const r=await loadUtilityApprovalTrace({fetcher:read});
 assert.deepEqual(r.rows.slice(0,3).map(p=>p.approval.sources.length),[3,4,2]);
 for(const p of r.rows){
  assert.match(p.staffSource.url,/^https:\/\//);
  assert.deepEqual(p.staffSource.pdfPages,[39]);
  assert.ok(p.staffSource.locator.includes(p.projectNumber));
  assert.match(p.reportedDeliveryContext,/staff reporting/);
  assert.ok(Object.values(p.decisionEvidence).every(x=>x===null));
  if(p.approval.facts){
   for(const f of p.approval.facts){
    const s=p.approval.sources.find(s=>s.id===f.sourceId);
    assert.ok(s);assert.match(s.url,/^https:\/\//);assert.match(s.sourceSha256,/^[a-f0-9]{64}$/);
    assert.ok(s.locator||s.pdfPages);
   }
  }else assert.equal(p.approval.sources,null);
 }
});
test('missing context exposes only the exact staff source and unknown stages',async()=>{
 const r=await loadUtilityApprovalTrace({fetcher:async url=>url.endsWith('cowie-review.json')?new Response('',{status:404}):read(url)});
 assert.equal(r.rows[0].approval.sources,null);assert.equal(r.rows[0].approval.facts,null);
 assert.match(r.rows[0].staffSource.locator,/300002718/);
 assert.ok(Object.values(r.rows[0].decisionEvidence).every(x=>x===null));
});

test('Churchill conditional historical allocation conserves the approved estimate and never credits unverified actual funding',async()=>{
 const r=await loadUtilityApprovalTrace({fetcher:read}),f=r.rows[1].approval.fundingSensitivity;
 assert.equal(f.classification,'conditional_historical_funding_allocation_not_current_funding');
 assert.deepEqual(f.cases.map(c=>c.conditionalAdditionalRequirement),[8218000,8364000,8258000,8254000,8440000]);
 assert.deepEqual(f.cases.map(c=>c.increaseFromReportedRequest),[0,146000,40000,36000,222000]);
 for(const c of f.cases)assert.equal(c.conditionalAdditionalRequirement+c.assumedSeparateAllocation+f.priorSpendIncludedAsReported,f.approvedEstimatedCost);
 assert.equal(f.actualAvailableFunding,null);assert.equal(f.actualPayment,null);assert.equal(f.currentFundingGap,null);assert.equal(f.currentCostToComplete,null);assert.equal(f.adoptionAllowed,false);
 assert.equal(r.rows[0].approval.fundingSensitivity,null);assert.equal(r.rows[2].approval.fundingSensitivity,null);
 const b=JSON.parse(await fs.readFile('data/water-projects/m10687.json','utf8'));
 assert.deepEqual(churchillFundingSensitivity(b),f);
 for(const mutate of [x=>x.facts.find(f=>f.id==='m10687-funding-1').value++,x=>x.fundingPlan.previousSpendIsAdditional=true,x=>x.facts.find(f=>f.id==='m10687-additional-funding').value++,x=>x.facts.push(x.facts.find(f=>f.id==='m10687-funding-2')),x=>x.facts.find(f=>f.id==='m10687-funding-3').currency='CAD',x=>x.integration.parentRecordId='wrong',x=>x.fundingPlan.sourceFactIds.reverse()]){
  const copy=structuredClone(b);mutate(copy);assert.throws(()=>churchillFundingSensitivity(copy),/identity or arithmetic mismatch/);
 }
});
