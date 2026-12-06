import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {reviewBissettAuthority} from '../government/bissett-historical-authority.js';
const r=JSON.parse(readFileSync(new URL('../government/research/20261206/bissett-historical-authority.json',import.meta.url)));
function verifyCases(model,r){
 let n=0;const eq=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error("Unexpected output");n++;};
 const q=model(r);
 for(const [k,v] of Object.entries({historicalApproximateEstimate:3600000,utilityAnnualPlanLine:100000,utilityProjectCode:"1.0000351",announcedFundingEnvelope:6400000,additionalFundingAdmitted:0,comparableCostOverrun:null,exactCouncilResolution:null,approvedMunicipalAppropriation:null,actualCurrentFunding:null,currentActualCost:null,ownershipTransferCompleted:null,actualLedgerPostings:[],rankedAlternatives:[],modelAdmissionAllowed:false,simulatedDecisionAdopted:false,realWorldActionAllowed:false}))eq(q[k],v);
 const mutations=[x=>x.utilityCapitalLine.displayScale=1,x=>x.utilityCapitalLine.countAsAdditionalFunding=true,x=>x.utilityCapitalLine.transactionIdentityVerified=true,x=>x.utilityCapitalLine.perimeter="hrm",x=>x.utilityCapitalLine.fiscalLabel="2026/27",x=>x.historicalEstimate.comparabilityToAnnouncementEstablished=true,x=>x.historicalEstimate.priceBasis="2026",x=>x.historicalEstimate.amount=6400000,x=>x.councilMinutesLead.appropriationMotionEstablished=true,x=>x.councilMinutesLead.matchesEstimateReportDate=true,x=>x.councilMinutesLead.referencedReportDate="2022-05-03",x=>x.implementationLead.signedAgreementEstablished=true,x=>x.implementationLead.conditionsReportedPending=[],x=>x.ownershipLead.transferCompleted=true,x=>x.publicationAllowed=true,x=>x.directAcquisitionAuthorized=true,x=>x.modelAdmissionAllowed=true,x=>x.actualCurrentFunding=6400000,x=>x.costOverrun=2800000,x=>x.actualLedgerPostings.push({amount:100000}),x=>x.simulatedDecisionAdopted=true,x=>x.realWorldActionAllowed=true];
 for(const m of mutations){const a=JSON.parse(JSON.stringify(r));m(a);let rejected=false;try{model(a)}catch{rejected=true}eq(rejected,true);}
 return n;
}
test('historical amounts and information items cannot become current funds or decision authority',()=>assert.equal(verifyCases(reviewBissettAuthority,r),38));
