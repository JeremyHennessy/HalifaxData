import {getWater,getWaterContext,WATER_HASHES,WATER_CONTEXT_RECORD} from '../app/water-projects.js';
import {getAdditionalApproval,WATER_APPROVALS} from '../app/water-approvals.js';

const CONTRACTS=[
 {kind:'cowie',record:WATER_APPROVALS.cowie.recordId,matters:['M09997','M10305'],note:'Explicit additional-funding decision. Later staff budget numerically matches the revised approval, but accounting basis is not fully reconciled.'},
 {kind:'churchill',record:WATER_CONTEXT_RECORD,matters:['M10687'],note:'Original approval and later staff budget have unreconciled scope; pre-decision arithmetic does not establish a later amendment.'},
 {kind:'akerley',record:WATER_APPROVALS.akerley.recordId,matters:['M10446'],note:'Original rehabilitation approval and later Design Work budget have unreconciled scope; actual floor work and revisions are unknown.'}
];
const need=(ok,msg)=>{if(!ok)throw Error(msg);};
function sourceReference(s){
 const pages=s.pdfPages??(s.pdfPage===undefined?null:[s.pdfPage]);
 const url=new URL(s.url);
 need(url.protocol==='https:'&&!url.username&&!url.password&&typeof s.title==='string'&&s.title.length>0&&typeof s.publisher==='string'&&/^[a-f0-9]{64}$/.test(s.sha256),'Approval source reference mismatch');
 need(pages===null||(Array.isArray(pages)&&pages.length>0&&pages.every(p=>Number.isSafeInteger(p)&&p>0)),'Approval source page mismatch');
 return {id:s.id??null,title:s.title,publisher:s.publisher,url:s.url,locator:s.locator??null,pdfPages:pages,sourceSha256:s.sha256,decisionDate:s.decisionDate??s.date??null,boardPackageDate:s.boardPackageDate??null};
}
function detail(c,result){
 const b=result.bundle,review=result.review,sourceIds=new Set(b.sources.map(s=>s.id));
 need(b.integration.parentRecordId===c.record&&new Set(b.facts.map(f=>f.id)).size===b.facts.length&&b.facts.every(f=>sourceIds.has(f.sourceId)&&f.currency===null&&Number.isFinite(f.value)&&Array.isArray(f.pdfPages)&&f.pdfPages.length>0),'Approval fact or locator mismatch');
 need(sourceIds.size===b.sources.length,'Duplicate approval source ID');
 const sources=b.sources.map(sourceReference);
 need(b.facts.every(f=>f.pdfPages.every(p=>Number.isSafeInteger(p)&&p>0)),'Invalid fact page');
 const pin=c.kind==='churchill'?{artifactSha256:WATER_HASHES.context,receiptSha256:WATER_HASHES.contextReview,priorArtifactSha256:WATER_HASHES.priorContext,priorReceiptSha256:WATER_HASHES.priorContextReview}:{artifactSha256:WATER_APPROVALS[c.kind].sha,receiptSha256:WATER_APPROVALS[c.kind].receipt};
 return {status:'retained_decision_context_verified',reviewId:review.evidenceId,reviewedOn:review.reviewedOn,...pin,verifiedMatterIds:c.matters,sources,facts:b.facts.map(f=>({id:f.id,stage:f.stage,displayedAmount:String(f.value),unit:'source_dollars',currencyCode:null,sourceId:f.sourceId,pdfPages:f.pdfPages})),note:c.note,budgetAccountingBasisReconciled:false,amendmentHistoryComplete:false,actualPaymentVerified:false,actualDeliveryVerified:false};
}
export async function loadUtilityApprovalTrace({signal,fetcher=fetch}={}){
 const {bundle,review}=await getWater(signal,fetcher);
 const rows=[];
 for(const r of bundle.records){
  const c=CONTRACTS.find(c=>c.record===r.id);
  let approval={status:'no_retained_context',verifiedMatterIds:null,sources:null,facts:null,note:'Exact original decisions and dated revision records are still needed. No absence of approval is inferred.'};
  if(c){
   try{
    const result=c.kind==='churchill'?await getWaterContext(bundle,signal,fetcher):await getAdditionalApproval(c.kind,bundle,signal,fetcher);
    approval=detail(c,result);
   }catch(error){
    if(signal?.aborted)throw error;
    approval={status:'retained_context_unavailable',verifiedMatterIds:null,sources:null,facts:null,note:'Retained decision context failed verification; no decision amount substituted.'};
   }
  }
  const loc=r.sourceLocator;
  need(loc.rowProjectNumber===r.projectNumberAsReported&&Number.isSafeInteger(loc.pdfPage)&&loc.pdfPage>0&&typeof r.reportedPopulation==='string','Closeout locator mismatch');
  rows.push({staffSource:{...sourceReference(bundle.source),pdfPages:[loc.pdfPage],locator:loc.table+' — project '+loc.rowProjectNumber},reportedDeliveryContext:r.reportedPopulation,decisionEvidence:{actualAvailableFunding:null,authenticatedContractId:null,verifiedPayment:null,individualAcceptance:null,measuredServiceOutcome:null},recordId:r.id,projectNumber:r.projectNumberAsReported,label:r.projectNameAsReported,serviceGroup:r.serviceGroup,reportedMatterIds:r.regulatoryMatterIdsAsReported,reportedDateText:r.regulatoryApprovalDateTextAsReported,staffBudget:r.projectBudget.value,cumulativeSpent:r.cumulativeAmountSpent.value,costAsOf:r.cumulativeAmountSpent.asOf,staffCurrencyCodeExplicit:false,approval,actualAvailableFunding:null});
 }
 const verified=rows.filter(r=>r.approval.status==='retained_decision_context_verified');
 const matterCount=rows.reduce((n,r)=>n+r.reportedMatterIds.length,0);
 need(rows.length===6&&matterCount===10,'Unexpected project population');
 return {classification:'historical_utility_approval_trace_not_actual_ledger',perimeter:'halifax-water',parentEvidence:{artifactSha256:WATER_HASHES.records,receiptSha256:WATER_HASHES.review,reviewId:review.evidenceId},selectedProjectCount:rows.length,reportedMatterReferenceCount:matterCount,verifiedContextProjectCount:verified.length,verifiedContextMatterLowerBound:verified.reduce((n,r)=>n+r.approval.verifiedMatterIds.length,0),allExpectedRetainedContextsVerified:verified.length===CONTRACTS.length,unavailableExpectedContexts:CONTRACTS.length-verified.length,rows,actualUtilityBalance:null,actualLedgerPostings:[],fundingAvailable:null,currentInfrastructureCondition:null,collectionAuthorized:false,publicationAllowed:false,realWorldActionAllowed:false};
}
