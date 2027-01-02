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
export function churchillFundingSensitivity(bundle){
 const fail=()=>{throw Error('Churchill historical funding plan identity or arithmetic mismatch');};
 const ids=['m10687-funding-1','m10687-funding-2','m10687-funding-3','m10687-funding-4','m10687-funding-5'];
 const find=(id,stage)=>{
  const rows=bundle.facts.filter(f=>f.id===id);
  if(rows.length!==1)fail();
  const f=rows[0];if(f.stage!==stage||f.unit!=='source_dollars'||f.currency!==null||!Number.isSafeInteger(f.value)||f.value<=0)fail();return f;
 };
 if(bundle.matterId!=='M10687'||bundle.integration.parentRecordId!=='halifax-water-project-300003121-2024-closeout'||bundle.fundingPlan.sourceFactIds.join('|')!==ids.join('|')||bundle.fundingPlan.unit!=='source_dollars'||bundle.fundingPlan.currency!==null||bundle.fundingPlan.previousSpendIsAdditional!==false)fail();
 const parts=ids.map(id=>find(id,'approved_proposed_funding_plan_component'));
 const approved=find('m10687-approved-estimate','approved_estimated_capital_expenditure_request'),requested=find('m10687-additional-funding','additional_funding_request_component');
 if(parts.some(f=>f.sourceId!=='m10687-decision-letter'||f.pdfPages.join(',')!=='2'||typeof f.label!=='string'||!f.label)||approved.sourceId!=='m10687-decision-letter'||requested.sourceId!=='m10687-public-responses-h2'||requested.pdfPages.join(',')!=='45')fail();
 const [lead,wastewater,stormwater,transmission,previous]=parts;
 if(parts.reduce((s,f)=>s+f.value,0)!==approved.value||approved.value!==bundle.fundingPlan.total||previous.value!==bundle.fundingPlan.previousSpendIncluded||transmission.value!==requested.value)fail();
 const separate=[lead,wastewater,stormwater];
 const cases=[{label:'Reported proposed allocation',missing:[]},...separate.map(f=>({label:'Without '+f.label,missing:[f.id]})),{label:'Without all three separately allocated programs',missing:separate.map(f=>f.id)}].map(c=>{
  const gap=separate.filter(f=>c.missing.includes(f.id)).reduce((s,f)=>s+f.value,0);
  const remaining=separate.filter(f=>!c.missing.includes(f.id)).reduce((s,f)=>s+f.value,0);
  const requirement=requested.value+gap;
  if(requirement+remaining+previous.value!==approved.value)fail();
  return {label:c.label,assumedUnavailableComponentIds:c.missing,conditionalAdditionalRequirement:requirement,increaseFromReportedRequest:gap,assumedSeparateAllocation:remaining};
 });
 return {classification:'conditional_historical_funding_allocation_not_current_funding',matterId:bundle.matterId,unit:'source_dollars',currency:null,approvedEstimatedCost:approved.value,reportedAdditionalRequest:requested.value,priorSpendIncludedAsReported:previous.value,components:parts.map(f=>({id:f.id,label:f.label,value:f.value,sourceId:f.sourceId,pdfPages:f.pdfPages})),approvedEstimateFactId:approved.id,additionalRequestFactId:requested.id,cases,actualAvailableFunding:null,actualPayment:null,currentCostToComplete:null,currentFundingGap:null,adoptionAllowed:false,assumption:'Keep the original approved estimate fixed and assume the source-reported prior-spend component is already accounted for. Vary only hypothetical coverage by the three separate program allocations. This is not a claim that the programs were funded, funds were withheld, prior expenditure was paid, or the project still needs this amount.',nextAction:'Authenticate program-specific appropriations, encumbrances, the dated revised project budget, payment and acceptance records before any present funding or delivery decision.'};
}
function detail(c,result){
 const b=result.bundle,review=result.review,sourceIds=new Set(b.sources.map(s=>s.id));
 need(b.integration.parentRecordId===c.record&&new Set(b.facts.map(f=>f.id)).size===b.facts.length&&b.facts.every(f=>sourceIds.has(f.sourceId)&&f.currency===null&&Number.isFinite(f.value)&&Array.isArray(f.pdfPages)&&f.pdfPages.length>0),'Approval fact or locator mismatch');
 need(sourceIds.size===b.sources.length,'Duplicate approval source ID');
 const sources=b.sources.map(sourceReference);
 need(b.facts.every(f=>f.pdfPages.every(p=>Number.isSafeInteger(p)&&p>0)),'Invalid fact page');
 const pin=c.kind==='churchill'?{artifactSha256:WATER_HASHES.context,receiptSha256:WATER_HASHES.contextReview,priorArtifactSha256:WATER_HASHES.priorContext,priorReceiptSha256:WATER_HASHES.priorContextReview}:{artifactSha256:WATER_APPROVALS[c.kind].sha,receiptSha256:WATER_APPROVALS[c.kind].receipt};
 return {status:'retained_decision_context_verified',fundingSensitivity:c.kind==='churchill'?churchillFundingSensitivity(b):null,reviewId:review.evidenceId,reviewedOn:review.reviewedOn,...pin,verifiedMatterIds:c.matters,sources,facts:b.facts.map(f=>({id:f.id,stage:f.stage,displayedAmount:String(f.value),unit:'source_dollars',currencyCode:null,sourceId:f.sourceId,pdfPages:f.pdfPages})),note:c.note,budgetAccountingBasisReconciled:false,amendmentHistoryComplete:false,actualPaymentVerified:false,actualDeliveryVerified:false};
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
