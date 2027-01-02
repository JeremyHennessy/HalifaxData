import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {fundingBridge,reviewBissettDecision} from '../government/bissett-funding-model.js';
const read=p=>readFileSync(new URL('../government/research/20261206/'+p,import.meta.url));
const raw=read('bissett-run-funding-context.json');
const record=JSON.parse(raw);
const discovery=JSON.parse(read('bissett-decision-readiness.json'));
test('the discovery references the immutable original announcement record',()=>{
 const blob=createHash('sha1').update(`blob ${raw.length}\0`).update(raw).digest('hex');
 assert.equal(blob,discovery.announcementRecordGitBlob);
 const r=reviewBissettDecision(record,discovery);
 assert.equal(r.announcedTotal,6400000);
 assert.equal(r.reportedFederalContribution,2560000);
 assert.equal(r.duplicateCountingExposure,2560000);
 assert.equal(r.disclosureAddedToTotal,false);
 assert.equal(r.transactionIdentityVerified,false);
 assert.equal(r.disclosureReference,'278-2025-2026-Q2-00001');
});
test('all eight announcement stresses conserve the original envelope without a disclosure addition',()=>{
 const ids=['federal','municipal','utility'];
 const expected=[0,2560000,2819999,5379999,1020001,3580001,3840000,6400000];
 for(let mask=0;mask<8;mask++){
  const r=fundingBridge(record,ids.filter((_,i)=>mask&(1<<i)));
  assert.equal(r.conditionalUnrealized,expected[mask]);
  assert.equal(r.conditionalRemaining+r.conditionalUnrealized,6400000);
  assert.equal(r.actualMunicipalLiability,null);
 }
});
test('no action and package remain unranked until funding, costs and effects are qualified',()=>{
 const r=reviewBissettDecision(record,discovery);
 for(const k of ['actualFundingAvailable','actualMunicipalLiability','currentCostToComplete','noActionLifecycleCost','measuredFloodReduction','selectedAlternative'])assert.equal(r[k],null);
 assert.deepEqual(r.rankedAlternatives,[]);
 assert.deepEqual(r.actualLedgerPostings,[]);
 assert.equal(r.blockingEvidence.length,6);
 assert.equal(r.modelAdmissionAllowed,false);
 assert.equal(r.simulatedDecisionAdopted,false);
 assert.equal(r.realWorldActionAllowed,false);
});
test('reject mutations that fabricate authority, identity, evidence or duplicate money',()=>{
 const mutations=[x=>x.directAcquisitionAuthorized=true,x=>x.sharedEndpointClearanceEstablished=true,x=>x.publicationAllowed=true,x=>x.originalBytesRetained=true,x=>x.modelAdmissionAllowed=true,x=>x.exactCouncilResolution='approved',x=>x.approvedMunicipalAppropriation=0,x=>x.executedAgreementVerified=true,x=>x.federalConditionsSatisfied=true,x=>x.currentFundingAvailable=0,x=>x.measuredFloodReduction=0,x=>x.selectedAlternative='announced-package',x=>x.federalDisclosureLead.transactionIdentityVerified=true,x=>x.federalDisclosureLead.countAsAdditionalFunding=true,x=>x.federalDisclosureLead.recipientPerimeter='halifax-water',x=>x.federalDisclosureLead.reportedAmount++,x=>x.federalDisclosureLead.reportedEnd='2026-12-31',x=>x.federalDisclosureLead.sharedEndpointConcern=false,x=>x.otherDiscoveryLeads.pop(),x=>x.actualLedgerPostings.push({amount:1})];
 for(const mutate of mutations){const d=structuredClone(discovery);mutate(d);assert.throws(()=>reviewBissettDecision(record,d));}
 for(const mutate of [x=>x.alternatives[0].lifecycleCost=0,x=>x.alternatives[1].measuredFloodEffect=1,x=>x.alternatives.pop()]){const d=structuredClone(record);mutate(d);assert.throws(()=>reviewBissettDecision(d,discovery));}
});
