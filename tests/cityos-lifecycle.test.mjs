import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {loadEvidence,searchEvidence} from '../cityos/evidence.js';
import {recordDossier,supplierDossier,appropriationDossier,utilityDossier} from '../cityos/lifecycle-model.js';
const read=async url=>new Response(await fs.readFile(url));
const opts={fetcher:read,cutoff:'2026-11-30'};
test('export checks exact record membership, provenance and unchanged missing values',async()=>{
 const d=await loadEvidence('hrm-audits',opts),row=d.bundle.records[0],hit={entryId:'hrm-audits',section:'records',index:0,id:row.id,row};
 const r=await recordDossier(hit,opts);
 assert.deepEqual(r.record.row,row);assert.equal(r.record.shard,null);assert.equal(r.evidence[0].artifactSha256,d.artifactSha256);assert.equal(r.receipt.status,'accepted');assert.equal(r.paymentVerified,false);
 await assert.rejects(recordDossier({...hit,row:{...row,statusAsReported:'Changed'}},opts));
 await assert.rejects(recordDossier({...hit,index:1},opts));
 await assert.rejects(recordDossier(hit,{...opts,cutoff:'2026-11-11'}));
});
test('tender dossier verifies complete archive and exact shard membership',async()=>{
 const s=await searchEvidence({...opts,ids:['tenders'],query:'',publisher:'Halifax Water',limit:1}),h=s.hits[0],r=await recordDossier(h,opts);
 assert.deepEqual(r.record.row,h.row);assert.match(r.record.shard.path,/^data\/tenders\/tenders-\d{3}\.json$/);assert.match(r.record.shard.sha256,/^[a-f0-9]{64}$/);
 await assert.rejects(recordDossier({...h,row:{...h.row,reportedAmount:'0'}},opts));
 await assert.rejects(recordDossier(h,{...opts,fetcher:async p=>p.endsWith('tenders-033.json')?new Response('',{status:404}):read(p)}));
});
test('exact supplier label joins both retained identifiers and no amounts are aggregated',async()=>{
 const d=await loadEvidence('suppliers',opts),label=d.bundle.records[0].supplierLabel,r=await supplierDossier(label,opts);
 const expected=d.bundle.records.filter(x=>x.supplierLabel===label);
 assert.equal(r.associationCount,expected.length);assert.ok(r.links.every(x=>x.association.observationId===x.tender.id&&x.association.sourceRowId===x.tender.sourceRowId&&x.association.supplierLabel===label));assert.equal(r.totalPayments,null);assert.equal(r.legalEntityIdentityEstablished,false);
 await assert.rejects(supplierDossier(label+' fabricated',opts));
});
test('separate appropriation, governance and fiscal context links remain nonpayment',async()=>{
 const r=await appropriationDossier(opts);
 assert.equal(r.order.orderNumber,'2026-335');assert.equal(r.clause.id,'oic-2026-335-clause-k');assert.equal(r.governance.sharedSourceIdentifier,'2025-366');
 assert.equal(r.comparisons.length,1);assert.equal(r.comparisons[0].relationship.inferredPaymentLink,false);assert.equal(r.legalAuthorizationToActualPaymentLink,null);
 await assert.rejects(appropriationDossier({...opts,cutoff:'2026-10-28'}));
});
test('utility trace uses exact contexts and retains all unknown financial stages',async()=>{
 const d=await utilityDossier(opts);assert.deepEqual([d.report.selectedProjectCount,d.report.reportedMatterReferenceCount,d.report.verifiedContextProjectCount,d.report.verifiedContextMatterLowerBound],[6,10,3,4]);assert.equal(d.report.actualUtilityBalance,null);assert.equal(d.paymentVerified,false);assert.deepEqual(d.actualLedgerPostings,[]);
 await assert.rejects(utilityDossier({...opts,cutoff:'2026-10-28',fetcher:async()=>{throw Error('cutoff should prevent fetch');}}),/Evidence unavailable at selected cutoff/);
 const first=await utilityDossier({...opts,cutoff:'2026-10-29'});assert.equal(first.report.verifiedContextProjectCount,3);assert.equal(first.report.actualUtilityBalance,null);
 const partial=await utilityDossier({...opts,fetcher:async p=>p.endsWith('cowie-review.json')?new Response('',{status:404}):read(p)});assert.equal(partial.report.verifiedContextProjectCount,2);assert.equal(partial.report.rows.length,6);
});
