import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {loadEvidence,searchEvidence} from '../cityos/evidence.js';
import {recordDossier,supplierDossier,appropriationDossier,utilityDossier,yearEndAuthorizationContext,currentAuthorizationContext,healthcareProcurementContext,summarizeHealthcareProcurement,summarizeHealthcareAwardTiming,summarizeHealthcareTenderGroups,summarizeHealthcareSupplierCoverage,summarizeHealthcareAmountEvidence,summarizeHealthcareDecisionReadiness} from '../cityos/lifecycle-model.js';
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

test('historical year-end authorization preserves exact comparator and missing stages',async()=>{
 const o={...opts,cutoff:'2026-12-30'};
 const r=await yearEndAuthorizationContext(o);
 assert.equal(r.reportedOrderTotalSourceDollars,'523086000');assert.equal(r.rows.length,12);
 const group={};for(const x of r.rows){group[x.numericalMatch]=(group[x.numericalMatch]||0)+1;for(const k of ['actualExpense','verifiedPayment','availableFunding','acceptedDelivery','measuredOutcome'])assert.equal(x[k],null);}
 assert.deepEqual(group,{forecast_only:4,estimate_only:2,neither:5,no_exact_comparator:1});
 assert.deepEqual(r,await yearEndAuthorizationContext(o));
 const p=await appropriationDossier(o);assert.deepEqual(p.yearEndContext,r);assert.equal(p.legalAuthorizationToActualPaymentLink,null);
 for(const path of ['data/authorizations/records.json','data/authorizations/publication-review.json','data/budget-tables/records.json','data/budget-tables/publication-review.json']){
  const mutate=async p=>{let v=await fs.readFile(p);if(p===path){v=Buffer.from(v);v[10]^=1;}return new Response(v);};
  await assert.rejects(yearEndAuthorizationContext({...o,fetcher:mutate}));
 }
 await assert.rejects(yearEndAuthorizationContext({...o,cutoff:'2026-10-28'}));
 const missing={...o,fetcher:async p=>p.includes('budget-tables')?new Response('not found',{status:404}):read(p)};
 await assert.rejects(yearEndAuthorizationContext(missing));
 const partial=await appropriationDossier(missing);assert.equal(partial.yearEndContext,null);assert.equal(partial.yearEndContextStatus,'unavailable_or_withheld');assert.equal(partial.clause.id,p.clause.id);assert.deepEqual(partial.comparisons,p.comparisons);
});

test('2026-27 authorization retains separate fiscal year, source spelling and missing payment evidence',async()=>{
 const o={...opts,cutoff:'2026-12-30'},r=await currentAuthorizationContext(o);
 assert.equal(r.reportedOrderTotalSourceDollars,'249635000');assert.equal(r.fiscalYear,'2026-27');assert.equal(r.rows.length,11);assert.equal(r.matchedReferenceCount,10);
 assert.equal(r.healthAndCareAuthorizationSourceDollars,'187323000');assert.deepEqual(r.missingComparatorIds,['oic-2026-336-clause-i']);
 assert.equal(r.rows.find(x=>x.label==='Seniors and Long Term Care').estimate.labelRelationship,'explicit_spelling_variant_not_entity_identity');
 assert.ok(r.rows.every(x=>x.verifiedPayment===null&&x.actualExpense===null&&x.availableFunding===null&&x.acceptedDelivery===null&&x.measuredOutcome===null));
 assert.deepEqual(r,await currentAuthorizationContext(o));
 const p=await appropriationDossier(o);assert.deepEqual(p.currentContext,r);assert.equal(p.yearEndContext.fiscalYear,'2025-26');
 await assert.rejects(currentAuthorizationContext({...o,cutoff:'2026-10-28'}));
 const missing={...o,fetcher:async p=>p.includes('budget-tables')?new Response('not found',{status:404}):read(p)};
 await assert.rejects(currentAuthorizationContext(missing));const partial=await appropriationDossier(missing);assert.equal(partial.currentContext,null);assert.equal(partial.yearEndContext,null);assert.equal(partial.clause.id,p.clause.id);
});

test('healthcare procurement coverage is exact-label retained observations, not contracts or payments',async()=>{
 const o={...opts,cutoff:'2026-12-30'},r=await healthcareProcurementContext(o);
 assert.equal(r.scanned,33670);assert.equal(r.scopedObservationCount,640);
 assert.deepEqual(r.awardTiming.start,{before:49,sameDay:0,after:0,unknown:0});assert.deepEqual(r.awardTiming.close,r.awardTiming.start);assert.deepEqual(r.awardTiming.award,{before:47,sameDay:0,after:2,unknown:0});assert.equal(r.awardTiming.matchedAuthorization,null);
 assert.deepEqual([r.tenderGroups.currentAwardObservations,r.tenderGroups.distinctGroups,r.tenderGroups.allMatchingScopedObservations,r.tenderGroups.otherDatedAwardObservations,r.tenderGroups.unknownAwardObservations,r.tenderGroups.missingCurrentTenderIdentity,r.tenderGroups.priorFiscalStartAndClose],[49,13,57,8,0,0,46]);
 assert.ok(r.tenderGroups.groups.every(g=>g.matchedContractId===null&&g.verifiedPayment===null&&g.measuredOutcome===null));
 assert.deepEqual(r.coverage.map(x=>[x.observations,x.fy2025_26,x.fy2026_27]),[[140,0,0],[62,0,0],[0,0,0],[238,100,45],[60,0,0],[140,11,4]]);
 assert.equal(r.supplierCoverageStatus,'exact_retained_associations');assert.deepEqual(r.supplierCoverage.scoped,{observations:640,withAssociation:25,withoutRetainedAssociation:615});assert.deepEqual(r.supplierCoverage.current,{observations:49,withAssociation:1,withoutRetainedAssociation:48});assert.deepEqual(r.supplierCoverage.matchingGroups,{observations:57,withAssociation:1,withoutRetainedAssociation:56});assert.equal(r.supplierCoverage.distinctSupplierLabels,9);assert.equal(r.supplierCoverage.archiveAssociationsVerified,4658);assert.equal(r.supplierCoverage.verifiedContractCount,null);assert.equal(r.supplierCoverage.verifiedPayment,null);
 assert.deepEqual(r.amountEvidence.all,{observations:640,literalReviewCount:123,unreportedCount:0,tokens:{'0':95,'1':20,'0.01':8}});
 assert.deepEqual(r.amountEvidence.current,{observations:49,literalReviewCount:16,unreportedCount:0,tokens:{'0':15,'1':0,'0.01':1}});
 assert.equal(r.amountEvidence.currentReviewGroups.length,2);assert.equal(r.amountEvidence.currentReviewWithoutTenderIdentity,0);
 assert.deepEqual(r.amountEvidence.currentReviewGroups.map(g=>[g.tenderId,g.literalReviewCount]),[['PH26RFPFORPREFILLEDFLUSHSYRINGES',1],['PI26BIOLOGICSANDBIOSIMILARS',15]]);
 assert.equal(r.amountEvidence.verifiedContractPrice,null);assert.equal(r.amountEvidence.verifiedPayment,null);assert.equal(r.amountEvidence.amountAggregationAllowed,false);
 assert.ok(r.rows.every(x=>typeof x.reportedAmountToken==='string'||x.reportedAmountToken===null));
 assert.deepEqual(r.decisionReadiness.all,{observations:640,flagged:9,incomplete:0,awardBeforeClose:9,awardBeforeStart:8,closeBeforeStart:0});
 assert.deepEqual(r.decisionReadiness.current,{observations:49,flagged:0,incomplete:0,awardBeforeClose:0,awardBeforeStart:0,closeBeforeStart:0});
 assert.equal(r.decisionReadiness.flaggedRows.length,9);assert.equal(r.decisionReadiness.followupLeads.length,1);
 assert.equal(r.decisionReadiness.followupLeads[0].tenderId,'IWK-2026-0201');assert.equal(r.decisionReadiness.followupLeads[0].supplierLabel,'Avondale Construction Limited');assert.equal(r.decisionReadiness.followupLeads[0].verifiedPayment,null);
 assert.equal(r.decisionReadiness.actualElapsedProcurementTimeVerified,false);
 assert.equal(r.coverage[3].distinctTenderStrings,50);assert.equal(r.healthAndCareAuthorizationSourceDollars,'187323000');
 assert.ok(r.rows.every(x=>x.qualifiedContractId===null&&x.qualifiedAuthorizationId===null&&x.verifiedPayment===null));
 assert.equal(r.verifiedPayment,null);assert.equal(r.matchedContractId,null);assert.equal(r.actualExpense,null);assert.equal(r.availableFunding,null);
 await assert.rejects(healthcareProcurementContext({...o,fetcher:async p=>p.endsWith('tenders-033.json')?new Response('',{status:404}):read(p)}));
 await assert.rejects(healthcareProcurementContext({...o,cutoff:'2026-10-28'}));
});
test('procurement summary keeps calendar boundaries, unknowns, separate labels and rejects malformed rows',()=>{
 const row=(id,date,label='Nova Scotia Health Authority')=>({observationId:id,sourceRowId:'s'+id,publisherEntityLabel:label,reportedAwardDate:date,tenderId:'t'});
 const r=summarizeHealthcareProcurement([row('1','2026-03-31'),row('2','2026-04-01'),row('3',null),row('4','2026-04-01','HealthPRO Procurement Services')]);
 assert.deepEqual([r[0].observations,r[0].distinctTenderStrings,r[0].fy2025_26,r[0].fy2026_27,r[0].missingAwardDates],[3,1,1,1,1]);
 assert.equal(r[2].observations,0);assert.equal(r[2].lastAwardDate,null);assert.equal(r[4].observations,1);
 assert.throws(()=>summarizeHealthcareProcurement([row('1','2026-02-30')]));
 assert.throws(()=>summarizeHealthcareProcurement([row('1',null),row('1',null)]));
 assert.throws(()=>summarizeHealthcareProcurement([row('1',null,'unknown')]));
});


test('award timing retains unknown and same-day dates without implying funding',()=>{
 const row={reportedAwardDate:'2026-10-08',reportedStartDate:null,reportedCloseDate:'2026-09-23'};
 const r=summarizeHealthcareAwardTiming([row],'2026-09-23','2026-27');
 assert.equal(r.start.unknown,1);assert.equal(r.close.sameDay,1);assert.equal(r.award.after,1);assert.equal(r.matchedAuthorization,null);
 assert.throws(()=>summarizeHealthcareAwardTiming([{...row,reportedStartDate:'2026-02-31'}],'2026-09-23','2026-27'));
 assert.throws(()=>summarizeHealthcareAwardTiming([row],'bad','2026-27'));
});

test('tender groups preserve exact labels, missing identity, fiscal boundaries and unknown award dates',()=>{
 const row=(i,d,label='A',tenderId='T',start='2025-06-01',close='2025-07-01')=>({observationId:String(i),sourceRowId:'s'+i,publisherEntityLabel:label,tenderId,reportedAwardDate:d,reportedStartDate:start,reportedCloseDate:close});
 const rows=[row(1,'2026-04-01'),row(2,'2026-03-31'),row(3,null),row(4,'2026-04-01','B'),row(5,'2026-04-01','A',null),row(6,'2026-04-01','A','T','2024-01-01','2025-01-01')];
 const r=summarizeHealthcareTenderGroups(rows);
 assert.deepEqual([r.currentAwardObservations,r.distinctGroups,r.allMatchingScopedObservations,r.otherDatedAwardObservations,r.unknownAwardObservations,r.missingCurrentTenderIdentity,r.priorFiscalStartAndClose],[4,2,5,1,1,1,2]);
 assert.deepEqual(r,summarizeHealthcareTenderGroups([...rows].reverse()));
 assert.throws(()=>summarizeHealthcareTenderGroups([row(1,'2026-02-30')]));
 assert.throws(()=>summarizeHealthcareTenderGroups([rows[0],rows[0]]));
 assert.throws(()=>summarizeHealthcareTenderGroups([row(1,'2026-04-01','A',42)]));
 assert.throws(()=>summarizeHealthcareTenderGroups([row(1,'2026-04-01','A','T','2025-02-30')]));
});


test('supplier coverage rejects ambiguous associations without inventing contract identity',()=>{
 const scoped=[{"observationId":"a","sourceRowId":"sa","publisherEntityLabel":"X","tenderId":"T","reportedAwardDate":"2026-04-01"},{"observationId":"b","sourceRowId":"sb","publisherEntityLabel":"X","tenderId":"T","reportedAwardDate":"2025-04-01"}],keys=new Set(["[\"a\",\"sa\"]","[\"b\",\"sb\"]"]),associations=[{"observationId":"a","sourceRowId":"sa","supplierLabel":"S"}];
 const r=summarizeHealthcareSupplierCoverage(scoped,associations,keys);assert.equal(r.current.withAssociation,1);assert.equal(r.matchingGroups.withoutRetainedAssociation,1);assert.equal(r.verifiedContractCount,null);
 assert.throws(()=>summarizeHealthcareSupplierCoverage(scoped,[...associations,...associations],keys));assert.throws(()=>summarizeHealthcareSupplierCoverage(scoped,[{...associations[0],sourceRowId:'sb'}],keys));assert.throws(()=>summarizeHealthcareSupplierCoverage(scoped,[{...associations[0],supplierLabel:''}],keys));
});

test('amount review distinguishes exact tokens, missingness, groups and rejects malformed evidence',()=>{
 const row=(i,t,d='2026-04-01',tenderId='T',label='A')=>({observationId:String(i),sourceRowId:'s'+i,publisherEntityLabel:label,tenderId,reportedAwardDate:d,reportedAmountToken:t});
 const rows=[row(1,'0'),row(2,'0.01'),row(3,'1','2026-03-31'),row(4,null,'2026-04-01',null),row(5,'100'),row(6,'0.00'),row(7,'1','2026-04-01','T','B')];
 const r=summarizeHealthcareAmountEvidence(rows);
 assert.deepEqual(r.all,{observations:7,literalReviewCount:4,unreportedCount:1,tokens:{'0':1,'1':2,'0.01':1}});
 assert.equal(r.current.literalReviewCount,3);assert.equal(r.current.unreportedCount,1);assert.equal(r.currentReviewWithoutTenderIdentity,1);assert.equal(r.currentReviewGroups.length,2);
 assert.deepEqual(r,summarizeHealthcareAmountEvidence([...rows].reverse()));
 assert.equal(r.verifiedContractPrice,null);assert.equal(r.verifiedPayment,null);assert.equal(r.amountAggregationAllowed,false);
 for(const bad of [[...rows,rows[0]],[row(9,0)],[row(9,'USD 1')],[row(9,'1','2026-02-30')]])assert.throws(()=>summarizeHealthcareAmountEvidence(bad));
});

test('chronology and follow-up preserve missingness, overlapping exceptions and supplier unavailability',()=>{
 const row=(i,a,b,c,t='100')=>({observationId:String(i),sourceRowId:'s'+i,publisherEntityLabel:'A',tenderId:'T'+i,reportedAwardDate:a,reportedStartDate:b,reportedCloseDate:c,reportedAmountToken:t});
 const rows=[row(1,'2026-04-01','2026-03-01','2026-03-31'),row(2,'2026-04-01','2026-04-03','2026-04-02'),row(3,'2026-04-01',null,'2026-03-31'),row(4,'2026-04-01','2026-04-01','2026-04-01','0')];
 const supp={links:rows.map(x=>({observationId:x.observationId,sourceRowId:x.sourceRowId,supplierLabel:'S'}))};
 const d=summarizeHealthcareDecisionReadiness(rows,supp);assert.deepEqual(d.all,{observations:4,flagged:1,incomplete:1,awardBeforeClose:1,awardBeforeStart:1,closeBeforeStart:1});assert.equal(d.followupLeads.length,1);assert.equal(d.followupLeads[0].observationId,'1');assert.deepEqual(d,summarizeHealthcareDecisionReadiness([...rows].reverse(),supp));assert.equal(summarizeHealthcareDecisionReadiness(rows,null).followupLeads,null);assert.throws(()=>summarizeHealthcareDecisionReadiness([...rows,rows[0]],null));assert.throws(()=>summarizeHealthcareDecisionReadiness([row(5,'2026-02-30',null,null)],null));assert.throws(()=>summarizeHealthcareDecisionReadiness(rows,{links:[{observationId:'unknown',sourceRowId:'unknown',supplierLabel:'S'}]}));
});
