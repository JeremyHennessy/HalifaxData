import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {reviewBissettPackage} from '../government/bissett-package-preflight.js';

const records=['bissett-run-funding-context','bissett-decision-readiness','bissett-historical-authority'].map(name=>readFileSync(new URL('../government/research/20261206/'+name+'.json',import.meta.url),'utf8'));
test('the three exact retained records produce one non-authorizing project brief',()=>{
 const r=reviewBissettPackage(...records);
 assert.equal(r.announcedEnvelope,6400000);
 assert.equal(r.additionalFundingAdmitted,0);
 assert.equal(r.potentialDuplicateFederalContribution,2560000);
 assert.equal(r.historicalEstimate,3600000);
 assert.equal(r.utilityAnnualPlanLine,100000);
 assert.equal(r.municipalImplementationReportLocators.length,2);
 assert.notEqual(...r.municipalImplementationReportLocators);
 assert.equal(r.blockingEvidence.length,7);
 for(const k of ['implementationReportIdentityVerified','implementationReportAccessAuthorized','collectionAuthorized','publicationAllowed','modelAdmissionAllowed','simulatedDecisionAdopted','realWorldActionAllowed'])assert.equal(r[k],false);
 for(const k of ['comparableCostOverrun','actualFundingAvailable','exactCouncilResolution','approvedMunicipalAppropriation','currentCostToComplete','noActionLifecycleCost','measuredFloodReduction','selectedAlternative'])assert.equal(r[k],null);
 for(const k of ['rankedAlternatives','actualLedgerPostings'])assert.deepEqual(r[k],[]);
});
test('changes to any retained record, including whitespace and unvalidated descriptive fields, fail before admission',()=>{
 for(let i=0;i<3;i++){
  for(const mutate of [s=>s+' ',s=>s.slice(0,-1),s=>s.replace('2026-12-06','2026-12-05'),s=>s.replace(/true/,'false')]){
   const copy=[...records];copy[i]=mutate(copy[i]);
   assert.notEqual(copy[i],records[i]);
   assert.throws(()=>reviewBissettPackage(...copy),/Git identity mismatch/);
  }
 }
 assert.throws(()=>reviewBissettPackage(records[1],records[0],records[2]),/Git identity mismatch/);
});
