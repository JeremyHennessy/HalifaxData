// Offline cross-record decision preflight. Never publishes or admits source evidence.
import {createHash} from 'node:crypto';
import {reviewBissettDecision} from './bissett-funding-model.js';
import {reviewBissettAuthority} from './bissett-historical-authority.js';

const pins = Object.freeze([
 '3b1b4eda4f78544e2f5457552ae9eea48068db76',
 '3a170da6b4f5805fcd5e42ec7f36c9aedd5bd17a',
 'a1a616685d6eb5ad2717f137e06da57284d6680b'
]);
function readPinned(text, expected) {
 if(typeof text !== 'string' || text.length > 16384 || !/^[\x00-\x7f]+$/.test(text)) throw Error('Exact bounded ASCII research record required');
 const hash = createHash('sha1').update('blob '+text.length+'\0').update(text).digest('hex');
 if(hash !== expected) throw Error('Research record Git identity mismatch');
 return JSON.parse(text);
}
export function reviewBissettPackage(announcementText, discoveryText, historicalText) {
 const [a,d,h] = [announcementText,discoveryText,historicalText].map((s,i)=>readPinned(s,pins[i]));
 const funding = reviewBissettDecision(a,d);
 const authority = reviewBissettAuthority(h);
 if(h.priorAnnouncementBlob!==pins[0] || h.priorReadinessBlob!==pins[1] ||
    d.announcementRecordGitBlob!==pins[0] || a.projectId!==h.projectId ||
    funding.announcedTotal!==authority.announcedFundingEnvelope) throw Error('Cross-record evidence identity mismatch');
 const earlier = d.otherDiscoveryLeads.find(x=>x.id==='municipal-implementation-report').url;
 const later = h.implementationLead.url;
 // Two indexed locators are not proof of two distinct reports or identical versions.
 if(earlier===later) throw Error('Historical locator discrepancy must remain visible');
 return {
  classification:'offline_research_decision_preflight_not_qualified',
  projectId:a.projectId, researchRecordBlobs:[...pins],
  announcedEnvelope:funding.announcedTotal,
  additionalFundingAdmitted:authority.additionalFundingAdmitted,
  potentialDuplicateFederalContribution:funding.duplicateCountingExposure,
  municipalImplementationReportLocators:[earlier,later],
  implementationReportIdentityVerified:false,
  implementationReportAccessAuthorized:false,
  historicalEstimate:authority.historicalApproximateEstimate,
  utilityAnnualPlanLine:authority.utilityAnnualPlanLine,
  comparableCostOverrun:null, actualFundingAvailable:null, exactCouncilResolution:null,
  approvedMunicipalAppropriation:null, currentCostToComplete:null,
  noActionLifecycleCost:null, measuredFloodReduction:null,
  blockingEvidence:[...funding.blockingEvidence,'reconcile-municipal-implementation-report-identities'],
  rankedAlternatives:[], selectedAlternative:null, actualLedgerPostings:[],
  collectionAuthorized:false, publicationAllowed:false, modelAdmissionAllowed:false,
  simulatedDecisionAdopted:false, realWorldActionAllowed:false
 };
}
