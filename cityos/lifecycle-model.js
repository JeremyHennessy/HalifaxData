import {loadEvidence,recordsFor,recordId,tenderScan} from './evidence.js';
import {loadUtilityApprovalTrace} from '../government/utility-approval-model.js';

const need=(ok,m)=>{if(!ok)throw Error(m);};
const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const unique=(rows,id)=>{const m=rows.filter(r=>r.id===id);need(m.length===1,'Exact record identity required: '+id);return m[0];};
function ref(d){return {projectionId:d.entry.id,path:d.entry.path,artifactSha256:d.artifactSha256,receiptPath:d.entry.reviewPath,receiptSha256:d.receiptSha256,reviewId:d.receipt.evidenceId,reviewedOn:d.receipt.reviewedOn};}
function baseReport(kind,cutoff){return {schemaVersion:'cityos-evidence-dossier-v1',kind,cutoff,classification:'retained_historical_evidence_not_current_ledger',actualLedgerPostings:[],paymentVerified:false,legalEntityIdentityEstablished:false,collectionAuthorized:false,realWorldActionAllowed:false,publicationAllowed:false};}
export async function recordDossier(hit,opts){
 const doc=await loadEvidence(hit.entryId,opts);
 let row,index,shard=null;
 if(hit.entryId==='tenders'){
  need(hit.section==='records'&&typeof hit.row?.sourceRowId==='string','Exact tender identity required');
  await tenderScan(doc,{...opts,visit:(r,i,location)=>{if(r.id===hit.id&&r.sourceRowId===hit.row.sourceRowId){need(!row,'Duplicate tender membership');row=r;index=i;shard=location;}}});
  need(row&&shard,'Tender membership not verified');
 }else{
  need(Number.isSafeInteger(hit.index)&&hit.index>=0,'Explicit source section index required');
  const rows=recordsFor(doc,hit.section);index=hit.index;need(index<rows.length,'Record outside section');
  row=rows[index];need(recordId(row,index)===hit.id,'Record identity mismatch');
 }
 need(eq(hit.row,row),'Displayed record differs from exact verified source record');
 return {...baseReport('single_source_record',opts.cutoff),evidence:[ref(doc)],record:{section:hit.section,index,id:hit.id,shard,row},receipt:doc.receipt,sourceContext:Object.fromEntries(Object.entries(doc.bundle).filter(([,v])=>!Array.isArray(v))),limitations:['A reviewed projection and source row, not an independent new review of original publisher bytes.','Source amounts, periods, units, missingness and scope are unchanged.','No inferred transaction, payment, present status or government action.']};
}
export async function supplierDossier(label,opts){
 const d=await loadEvidence('suppliers',opts),doc=await loadEvidence('tenders',opts),rows=d.bundle.records;
 need(typeof label==='string'&&label.length>0&&label.length<=250,'Choose an exact retained supplier label');
 need(rows.length===d.bundle.recordCount&&new Set(rows.map(r=>r.supplierLabel)).size===d.bundle.reviewedLabelCount,'Supplier label population mismatch');
 const selected=rows.filter(r=>r.supplierLabel===label);
 need(selected.length>0,'No exact supplier label in retained projection');
 const expected=new Map();
 for(const r of selected){const key=r.observationId+'\0'+r.sourceRowId;need(!expected.has(key),'Duplicate supplier association');expected.set(key,r);}
 const links=[];
 await tenderScan(doc,{...opts,visit:(r,i,location)=>{
  const key=r.id+'\0'+r.sourceRowId,association=expected.get(key);
  if(association){links.push({association,tender:r,tenderIndex:i,shard:location});expected.delete(key);}
 }});
 need(expected.size===0&&links.length===selected.length,'Supplier associations do not completely match retained archive');
 const publishers=[...new Set(links.map(x=>x.tender.publisherEntityLabel))].sort().map(label=>({label,observations:links.filter(x=>x.tender.publisherEntityLabel===label).length}));
 return {...baseReport('exact_supplier_label_dossier',opts.cutoff),label,evidence:[ref(d),ref(doc)],associationCount:links.length,distinctTenderStrings:new Set(links.map(x=>x.tender.tenderId)).size,publishers,links,verifiedContractCount:null,totalPayments:null,amountAggregationAllowed:false,limitations:['Exact supplier label only; no alias merger, ownership or legal entity resolution.','Each association matches both observation ID and source row ID in the verified tender archive.','Tender observations include RFIs and do not establish execution, payment or final cost.']};
}
// Compare source column I with dated same-year budget observations. Exact equality is
// numerical context only: the basis of column I remains unestablished.
export async function yearEndAuthorizationContext(opts){
 const [a,b]=await Promise.all(['authorizations','province-budget'].map(id=>loadEvidence(id,opts)));
 return compareYearEnd(a,b);
}
function compareYearEnd(a,b){
 need(a.artifactSha256==='bca870a30c64807ef881d67d7c8680df748160bcd208b2f05bcdf4fc19f5c6c5'&&a.receiptSha256==='75bf1bcae5809787b104be211ab424343571b1b5add202723aeabefb484ea1ef'&&b.artifactSha256==='549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07'&&b.receiptSha256==='96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9','Exact reviewed authority and budget projections required');
 const order=unique(a.bundle.orders,'oic-2026-335');
 need(order.fiscalYear==='2025-26'&&order.fiscalYearEnd==='2026-03-31'&&order.orderDate==='2026-09-23'&&order.records.length===12&&order.totalReconciles===true,'Retrospective order scope mismatch');
 const integer=x=>{need(typeof x==='string'&&/^\d+$/.test(x),'Expected unsigned source integer');return BigInt(x);};
 const budget=(label,stage)=>{
  const cells=b.bundle.records.filter(x=>x.table==='2.2'&&x.section==='Expenses'&&x.label===label&&x.fiscalYearLabel==='2025-26'&&x.stage===stage);
  need(cells.length<=1,'Ambiguous budget cell');if(!cells.length)return null;
  const x=cells[0];need(x.currency==='CAD'&&x.unit==='CAD_thousands'&&x.multiplier===1000&&x.paymentEvidence===false&&x.latestForecastClaim===false&&x.presence==='present'&&x.financialBasis==='budget_presentation_including_non_cash_adjustments','Budget basis mismatch');
  return {id:x.id,stage,amountCAD:String(integer(x.rawValue)*1000n),sourceURL:x.sourceURL,sourceLocator:x.sourceLocator};
 };
 const ids=new Set(),labels=new Set();let total=0n;
 const rows=order.records.map(r=>{
  const label=r.appropriatedEntityAsReported;
  need(!ids.has(r.id)&&!labels.has(label)&&r.id===order.id+'-clause-'+r.clause&&r.fiscalYear===order.fiscalYear&&r.sourceColumn==='II'&&r.stage==='supplemental_appropriation_authorized'&&r.paymentEvidence===false&&r.unit==='source_dollars'&&r.multiplier===1&&r.currencyExplicitlySpecified===false&&r.columnIAsReported.meaning==='Source column I; its precise basis is not independently established here.','Authorization identity or basis mismatch');ids.add(r.id);labels.add(label);
  const reference=integer(r.columnIAsReported.rawValue),amount=integer(r.rawValue);total+=amount;
  const estimate=budget(label,'estimate_as_presented_in_addendum'),forecast=budget(label,'forecast_as_presented_in_addendum');need((estimate===null)===(forecast===null),'Incomplete comparison pair');
  const e=estimate!==null&&reference===BigInt(estimate.amountCAD),f=forecast!==null&&reference===BigInt(forecast.amountCAD);
  return {id:r.id,label,clause:r.clause,sourceLocator:r.sourceLocator,referenceSourceDollars:String(reference),additionalAuthorizationSourceDollars:String(amount),estimate,forecast,numericalMatch:estimate===null?'no_exact_comparator':e&&f?'both':e?'estimate_only':f?'forecast_only':'neither',actualExpense:null,verifiedPayment:null,availableFunding:null,acceptedDelivery:null,measuredOutcome:null};
 });
 need(String(total)===order.reportedSupplementalTotal,'Order does not reconcile');
 return {classification:'historical_reference_amount_comparison_not_accounting_reconciliation',fiscalYear:order.fiscalYear,orderNumber:order.orderNumber,orderDate:order.orderDate,sourceURL:order.pdfURL,evidence:[ref(a),ref(b)],rows,reportedOrderTotalSourceDollars:String(total),currencyBasis:'CAD contextually inferred for order; explicit CAD for budget',actualLedgerPostings:[],verifiedPayment:null,actualExpense:null,availableFunding:null,limitations:['Exact label and numerical comparison only; not an authenticated account link or identification of column I basis.','March addendum prior-year estimate and forecast, not current forecasts. Order is historical supplemental authorization, not expense, payment or delivery.']};
}

function compareCurrentAuthorization(a,b){
 const require=(ok,m)=>{if(!ok)throw Error(m);};
 require(a.artifactSha256==='bca870a30c64807ef881d67d7c8680df748160bcd208b2f05bcdf4fc19f5c6c5'&&a.receiptSha256==='75bf1bcae5809787b104be211ab424343571b1b5add202723aeabefb484ea1ef'&&b.artifactSha256==='549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07'&&b.receiptSha256==='96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9','Exact retained projections required');
 const orders=a.bundle.orders.filter(x=>x.id==='oic-2026-336');require(orders.length===1,'Exact order required');
 const o=orders[0];require(o.orderNumber==='2026-336'&&o.fiscalYear==='2026-27'&&o.fiscalYearEnd==='2027-03-31'&&o.orderDate==='2026-09-23'&&o.totalReconciles===true&&o.records.length===11,'Order scope mismatch');
 const integer=x=>{require(typeof x==='string'&&/^\d+$/.test(x),'Unsigned source integer required');return BigInt(x);};
 const ids=new Set(),labels=new Set();let total=0n;
 const rows=o.records.map(r=>{
  const label=r.appropriatedEntityAsReported;
  require(!ids.has(r.id)&&!labels.has(label)&&r.id===o.id+'-clause-'+r.clause&&r.fiscalYear===o.fiscalYear&&r.sourceColumn==='II'&&r.stage==='supplemental_appropriation_authorized'&&r.measureType==='authorization_flow'&&r.paymentEvidence===false&&r.unit==='source_dollars'&&r.multiplier===1&&r.currency==='CAD'&&r.currencyExplicitlySpecified===false&&r.columnIAsReported.meaning==='Source column I; its precise basis is not independently established here.','Clause identity or basis mismatch');
  ids.add(r.id);labels.add(label);
  const reference=integer(r.columnIAsReported.rawValue),amount=integer(r.rawValue);total+=amount;
  const budgetLabel=label==='Seniors and Long Term Care'?'Seniors and Long-term Care':label;
  const cells=b.bundle.records.filter(x=>x.table==='2.2'&&x.section==='Expenses'&&x.label===budgetLabel&&x.fiscalYearLabel==='2026-27'&&x.stage==='amended_estimate');
  require(cells.length<=1,'Ambiguous budget cell');
  let estimate=null;
  if(cells.length){const x=cells[0];require(x.currency==='CAD'&&x.unit==='CAD_thousands'&&x.multiplier===1000&&x.paymentEvidence===false&&x.latestForecastClaim===false&&x.presence==='present'&&x.financialBasis==='budget_presentation_including_non_cash_adjustments'&&integer(x.rawValue)*1000n===reference,'Comparator basis or value mismatch');estimate={id:x.id,label:x.label,stage:x.stage,amountCAD:String(reference),sourceLocator:x.sourceLocator,sourceURL:x.sourceURL,labelRelationship:label===budgetLabel?'exact_label':'explicit_spelling_variant_not_entity_identity'};}
  return {id:r.id,label,sourceLocator:r.sourceLocator,referenceSourceDollars:String(reference),additionalAuthorizationSourceDollars:String(amount),estimate,actualExpense:null,availableFunding:null,verifiedPayment:null,acceptedDelivery:null,measuredOutcome:null};
 });
 require(total===249635000n&&String(total)===o.reportedSupplementalTotal,'Order does not reconcile');
 const missing=rows.filter(r=>r.estimate===null);require(missing.length===1&&missing[0].label==='Elections Nova Scotia','Comparator coverage mismatch');
 const health=rows.filter(r=>['Health and Wellness','Seniors and Long Term Care'].includes(r.label));require(health.length===2,'Health and care coverage mismatch');
 const subtotal=health.reduce((s,r)=>s+BigInt(r.additionalAuthorizationSourceDollars),0n);
 return {classification:'historical_authorization_context_not_accounting_reconciliation',orderNumber:o.orderNumber,orderDate:o.orderDate,fiscalYear:o.fiscalYear,sourceURL:o.pdfURL,reportedOrderTotalSourceDollars:String(total),currencyBasis:'CAD contextually inferred for order; explicit CAD for estimate',rows,matchedReferenceCount:rows.length-missing.length,missingComparatorIds:missing.map(r=>r.id),healthAndCareAuthorizationSourceDollars:String(subtotal),healthAndCareClauseIds:health.map(r=>r.id),actualExpense:null,availableFunding:null,verifiedPayment:null,actualLedgerPostings:[],limitations:['No cross-year aggregation; reference equality is numerical context, not authenticated account identity. Column I basis remains unestablished.','No current funding balance, spending, savings, payment, delivery or outcome established.']};
}

export async function currentAuthorizationContext(opts){
 const [a,b]=await Promise.all(['authorizations','province-budget'].map(id=>loadEvidence(id,opts)));
 return {...compareCurrentAuthorization(a,b),evidence:[ref(a),ref(b)]};
}

export async function appropriationDossier(opts){
 const [a,p,g,f]=await Promise.all(['authorizations','authorization-purpose','governance','fiscal-facts'].map(id=>loadEvidence(id,opts)));
 let yearEndContext=null,currentContext=null;
 let budget=null;try{budget=await loadEvidence('province-budget',opts);}catch(e){if(opts.signal?.aborted)throw e;}
 if(budget){try{yearEndContext=compareYearEnd(a,budget);}catch(e){if(opts.signal?.aborted)throw e;}
 try{currentContext={...compareCurrentAuthorization(a,budget),evidence:[ref(a),ref(budget)]};}catch(e){if(opts.signal?.aborted)throw e;}}
 const target=p.bundle.target;
 need(target.bundleSha256===a.artifactSha256,'Purpose target artifact mismatch');
 const order=a.bundle.orders.filter(o=>o.orderNumber===target.orderNumber);
 need(order.length===1,'Exact order not found');
 const clause=unique(order[0].records,target.recordId);
 need(clause.clause===target.clause,'Clause identity mismatch');
 need(g.bundle.sharedSourceIdentifier===g.bundle.decision.orderNumber&&g.bundle.connectionMethod.includes('explicitly cites'),'Order and budget link mismatch');
 const comparisons=f.bundle.relationships.map(r=>{
  need(r.type==='same_metric_budget_version_comparison'&&r.inferredPaymentLink===false,'Unrecognized fiscal comparison');
  const from=unique(f.bundle.moneyFacts,r.fromFactId),to=unique(f.bundle.moneyFacts,r.toFactId);
  need(r.evidenceIds.every(id=>f.bundle.evidenceRecords.some(e=>e.id===id)),'Comparison provenance missing');
  return {relationship:r,from,to};
 });
 return {...baseReport('appropriation_and_budget_context',opts.cutoff),evidence:[a,p,g,f].map(ref),
  order:{...order[0],records:undefined},clause,purpose:p.bundle.purpose,governance:{sharedSourceIdentifier:g.bundle.sharedSourceIdentifier,decision:g.bundle.decision,budget:g.bundle.budget,connectionMethod:g.bundle.connectionMethod,limits:g.bundle.limits},
  comparisons,currentContext,currentContextStatus:currentContext?'exact_retained_context':'unavailable_or_withheld',yearEndContext,yearEndContextStatus:yearEndContext?'exact_retained_context':'unavailable_or_withheld',legalAuthorizationToActualPaymentLink:null,limitations:['Provincial orders and appropriations are not HRM Council approvals.','The responsibility order and appropriation-purpose annotation are separate explicitly identified evidence contexts, not stages of one transaction.','Only the existing reviewed compatible budget comparison is reproduced. No cross-fiscal sum, payment or project link.']};
}
export async function utilityDossier(opts){
 const ids=['water-projects','cowie','churchill','churchill-prior','akerley'];
 // Keep the same receipt-day admission rule before the existing specialized loader.
 await loadEvidence('water-projects',opts);
 const report=await loadUtilityApprovalTrace(opts);
 return {...baseReport('utility_capital_approval_trace',opts.cutoff),report,expectedProjectionIds:ids,limitations:['Selected utility projects only; all amounts remain source-reported, not a current balance.','Original approvals, revisions, inclusive estimates, staff budget and expenditure are distinct stages.','Payment, procurement-to-project and final-delivery identity are not established.']};
}

// Award-date coverage in already accepted public projections; never a contract or expense ledger.
export function summarizeHealthcareProcurement(rows){
 const labels=['Nova Scotia Health Authority','Health and Wellness','Seniors and Long Term Care','HealthPro Procurement Services Inc.','HealthPRO Procurement Services','I.W.K. Health Centre'];
 const seen=new Set();
 for(const r of rows){
  const key=JSON.stringify([r.observationId,r.sourceRowId]);
  if(!labels.includes(r.publisherEntityLabel)||typeof r.observationId!=='string'||!r.observationId||typeof r.sourceRowId!=='string'||!r.sourceRowId||seen.has(key))throw Error('Invalid or duplicate scoped observation');
  seen.add(key);
  const d=r.reportedAwardDate;
  if(d!==null&&(typeof d!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(d)||!Number.isFinite(Date.parse(d))||new Date(d).toISOString().slice(0,10)!==d))throw Error('Invalid award date');
 }
 return labels.map(label=>{
  const subset=rows.filter(r=>r.publisherEntityLabel===label),dates=subset.map(r=>r.reportedAwardDate).filter(d=>d!==null).sort();
  const year=d=>Number(d.slice(0,4))-(Number(d.slice(5,7))<4?1:0);
  return {label,observations:subset.length,distinctTenderStrings:new Set(subset.map(r=>r.tenderId).filter(v=>v!==null&&v!==undefined&&v!=='')).size,firstAwardDate:dates[0]??null,lastAwardDate:dates.at(-1)??null,missingAwardDates:subset.length-dates.length,fy2025_26:dates.filter(d=>year(d)===2025).length,fy2026_27:dates.filter(d=>year(d)===2026).length,verifiedContracts:null,verifiedPayments:null,legalEntityMatch:null};
 });
}
// Compare reported procurement dates with the exact order date, not an account or contract link.
export function summarizeHealthcareAwardTiming(rows,orderDate,fiscalYear){
 const valid=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d;
 need(valid(orderDate)&&fiscalYear==='2026-27','Exact authorization period required');
 const keys=['before','sameDay','after','unknown'];
 const bins=()=>Object.fromEntries(keys.map(k=>[k,0]));
 const start=bins(),close=bins(),award=bins();let observations=0;
 const add=(d,b)=>{need(d===null||valid(d),'Invalid reported procurement date');b[d===null?'unknown':d<orderDate?'before':d===orderDate?'sameDay':'after']++;};
 for(const r of rows){const d=r.reportedAwardDate;need(d===null||valid(d),'Invalid reported award date');if(d===null||d<'2026-04-01'||d>='2027-04-01')continue;observations++;add(r.reportedStartDate,start);add(r.reportedCloseDate,close);add(d,award);}
 return {orderDate,fiscalYear,observations,start,close,award,matchedAuthorization:null,verifiedPayment:null};
}

// Exact label and tender string grouping, never contract identity or funding.
export function summarizeHealthcareTenderGroups(rows){
 const valid=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d;
 const current=d=>d!==null&&d>='2026-04-01'&&d<'2027-04-01';
 const prior=d=>d!==null&&d>='2025-04-01'&&d<'2026-04-01';
 const groups=new Map(),seen=new Set();let currentAwardObservations=0,missingCurrentTenderIdentity=0;
 const key=r=>JSON.stringify([r.publisherEntityLabel,r.tenderId]);
 for(const r of rows){
  if(typeof r.publisherEntityLabel!=='string'||!r.publisherEntityLabel||typeof r.observationId!=='string'||!r.observationId||typeof r.sourceRowId!=='string'||!r.sourceRowId)throw Error('Exact observation identity required');
  const identity=JSON.stringify([r.observationId,r.sourceRowId]);if(seen.has(identity))throw Error('Duplicate scoped observation');seen.add(identity);
  if(r.reportedAwardDate!==null&&!valid(r.reportedAwardDate))throw Error('Invalid award date');
  if(r.tenderId!==null&&r.tenderId!==undefined&&typeof r.tenderId!=='string')throw Error('Invalid tender identity');
  if(!current(r.reportedAwardDate))continue;
  currentAwardObservations++;
  for(const d of [r.reportedStartDate,r.reportedCloseDate])if(d!==null&&!valid(d))throw Error('Invalid reported procurement date');
  if(!r.tenderId||!r.tenderId.trim()){missingCurrentTenderIdentity++;continue;}
  const k=key(r);
  if(!groups.has(k))groups.set(k,{label:r.publisherEntityLabel,tenderId:r.tenderId,currentAwardObservations:0,otherDatedAwardObservations:0,unknownAwardObservations:0,priorFiscalStartAndClose:0,matchedContractId:null,verifiedPayment:null,measuredOutcome:null});
  const g=groups.get(k);g.currentAwardObservations++;if(prior(r.reportedStartDate)&&prior(r.reportedCloseDate))g.priorFiscalStartAndClose++;
 }
 for(const r of rows){const g=groups.get(key(r));if(!g||current(r.reportedAwardDate))continue;if(r.reportedAwardDate===null)g.unknownAwardObservations++;else g.otherDatedAwardObservations++;}
 const results=[...groups.values()].sort((a,b)=>{const x=JSON.stringify([a.label,a.tenderId]),y=JSON.stringify([b.label,b.tenderId]);return x<y?-1:x>y?1:0;});
 return {currentAwardObservations,missingCurrentTenderIdentity,distinctGroups:results.length,allMatchingScopedObservations:results.reduce((n,g)=>n+g.currentAwardObservations+g.otherDatedAwardObservations+g.unknownAwardObservations,0),otherDatedAwardObservations:results.reduce((n,g)=>n+g.otherDatedAwardObservations,0),unknownAwardObservations:results.reduce((n,g)=>n+g.unknownAwardObservations,0),priorFiscalStartAndClose:results.reduce((n,g)=>n+g.priorFiscalStartAndClose,0),groups:results,matchedContractId:null,verifiedPayment:null};
}

export function summarizeHealthcareSupplierCoverage(scoped,records,archiveKeys){
 const require=(ok)=>{if(!ok)throw Error('Invalid retained supplier association coverage');};
 const key=(a,b)=>JSON.stringify([a,b]);
 const scopedMap=new Map(),seen=new Set(),links=[];
 for(const row of scoped){const k=key(row.observationId,row.sourceRowId);require(archiveKeys.has(k)&&!scopedMap.has(k));scopedMap.set(k,row);}
 for(const a of records){
  require(typeof a.observationId==='string'&&a.observationId.length>0&&typeof a.sourceRowId==='string'&&a.sourceRowId.length>0&&typeof a.supplierLabel==='string'&&a.supplierLabel.trim().length>0);
  const k=key(a.observationId,a.sourceRowId),triple=JSON.stringify([a.observationId,a.sourceRowId,a.supplierLabel]);require(archiveKeys.has(k)&&!seen.has(triple));seen.add(triple);
  if(scopedMap.has(k))links.push({observationId:a.observationId,sourceRowId:a.sourceRowId,supplierLabel:a.supplierLabel});
 }
 const current=d=>typeof d==='string'&&d>='2026-04-01'&&d<'2027-04-01';
 const groupKey=r=>key(r.publisherEntityLabel,r.tenderId);
 const groups=new Set(scoped.filter(r=>current(r.reportedAwardDate)&&typeof r.tenderId==='string'&&r.tenderId.trim()).map(groupKey));
 const matched=new Set(links.map(a=>key(a.observationId,a.sourceRowId)));
 const summarize=rows=>({observations:rows.length,withAssociation:rows.filter(r=>matched.has(key(r.observationId,r.sourceRowId))).length,withoutRetainedAssociation:rows.filter(r=>!matched.has(key(r.observationId,r.sourceRowId))).length});
 links.sort((a,b)=>{const x=JSON.stringify(a),y=JSON.stringify(b);return x<y?-1:x>y?1:0;});
 return {classification:'exact_retained_supplier_label_associations_only',archiveAssociationsVerified:seen.size,scoped:summarize(scoped),current:summarize(scoped.filter(r=>current(r.reportedAwardDate))),matchingGroups:summarize(scoped.filter(r=>groups.has(groupKey(r)))),distinctSupplierLabels:new Set(links.map(a=>a.supplierLabel)).size,links,verifiedContractCount:null,verifiedPayment:null,legalEntityMatch:null};
}

export function summarizeHealthcareAmountEvidence(rows){
 const counts=()=>({observations:0,literalReviewCount:0,unreportedCount:0,tokens:{'0':0,'1':0,'0.01':0}});
 const all=counts(),current=counts(),groups=new Map(),seen=new Set();
 let currentReviewWithoutTenderIdentity=0;
 for(const r of rows){
  const k=JSON.stringify([r.observationId,r.sourceRowId]);
  if(typeof r.observationId!=='string'||!r.observationId||typeof r.sourceRowId!=='string'||!r.sourceRowId||typeof r.publisherEntityLabel!=='string'||!r.publisherEntityLabel||seen.has(k))throw Error('Exact amount observation identity required');
  seen.add(k);
  const token=r.reportedAmountToken;
  if(token!==null&&(typeof token!=='string'||!/^-?\d+(?:\.\d+)?$/.test(token)))throw Error('Invalid retained amount token');
  const d=r.reportedAwardDate;
  if(d!==null&&(typeof d!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(d)||!Number.isFinite(Date.parse(d))||new Date(d).toISOString().slice(0,10)!==d))throw Error('Invalid award date');
  if(r.tenderId!==null&&r.tenderId!==undefined&&typeof r.tenderId!=='string')throw Error('Invalid tender identity');
  const flagged=token==='0'||token==='1'||token==='0.01';
  const add=b=>{b.observations++;if(flagged){b.literalReviewCount++;b.tokens[token]++;}if(token===null)b.unreportedCount++;};
  add(all);
  if(d===null||d<'2026-04-01'||d>='2027-04-01')continue;
  add(current);
  if(!flagged&&token!==null)continue;
  if(!r.tenderId||!r.tenderId.trim()){currentReviewWithoutTenderIdentity++;continue;}
  const key=JSON.stringify([r.publisherEntityLabel,r.tenderId]);
  if(!groups.has(key))groups.set(key,{label:r.publisherEntityLabel,tenderId:r.tenderId,...counts()});
  add(groups.get(key));
 }
 const currentReviewGroups=[...groups.entries()].sort(([a],[b])=>a<b?-1:a>b?1:0).map(([,g])=>g);
 return {classification:'literal_amount_token_review_not_price_or_payment',all,current,currentReviewWithoutTenderIdentity,currentReviewGroups,amountAggregationAllowed:false,verifiedContractPrice:null,verifiedPayment:null};
}

export function summarizeHealthcareDecisionReadiness(rows,supplierCoverage){
 const valid=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&Number.isFinite(Date.parse(d))&&new Date(d).toISOString().slice(0,10)===d;
 const key=r=>JSON.stringify([r.observationId,r.sourceRowId]);
 const current=d=>d!==null&&d>='2026-04-01'&&d<'2027-04-01';
 const links=new Map(),seen=new Set(),flags=[],leads=[];
 for(const a of supplierCoverage?.links??[]){const k=key(a);if(!links.has(k))links.set(k,[]);links.get(k).push(a.supplierLabel);}
 const bins=()=>({observations:0,flagged:0,incomplete:0,awardBeforeClose:0,awardBeforeStart:0,closeBeforeStart:0});
 const all=bins(),fy=bins();
 for(const r of rows){
  const k=key(r);if(typeof r.observationId!=='string'||!r.observationId||typeof r.sourceRowId!=='string'||!r.sourceRowId||seen.has(k))throw Error('Exact unique chronology observation required');seen.add(k);
  const a=r.reportedAwardDate,b=r.reportedStartDate,c=r.reportedCloseDate;
  if([a,b,c].some(d=>d!==null&&!valid(d)))throw Error('Invalid chronology date');
  const issues=[];
  if(a!==null&&c!==null&&a<c)issues.push('awardBeforeClose');
  if(a!==null&&b!==null&&a<b)issues.push('awardBeforeStart');
  if(c!==null&&b!==null&&c<b)issues.push('closeBeforeStart');
  const incomplete=[a,b,c].includes(null);
  const add=x=>{x.observations++;if(issues.length)x.flagged++;if(incomplete)x.incomplete++;for(const issue of issues)x[issue]++;};
  add(all);if(current(a))add(fy);
  if(issues.length)flags.push({observationId:r.observationId,sourceRowId:r.sourceRowId,publisherEntityLabel:r.publisherEntityLabel,tenderId:r.tenderId,reportedAwardDate:a,reportedStartDate:b,reportedCloseDate:c,issues});
  const token=r.reportedAmountToken,labels=links.get(k);
  if(current(a)&&supplierCoverage!==null&&labels?.length===1&&!incomplete&&!issues.length&&typeof token==='string'&&/^-?\d+(?:\.\d+)?$/.test(token)&&!['0','1','0.01'].includes(token)&&typeof r.tenderId==='string'&&r.tenderId.trim())leads.push({observationId:r.observationId,sourceRowId:r.sourceRowId,publisherEntityLabel:r.publisherEntityLabel,tenderId:r.tenderId,supplierLabel:labels[0],reportedAwardDate:a,executedContractId:null,verifiedPayment:null,acceptedDelivery:null});
 }
 if([...links.keys()].some(k=>!seen.has(k)))throw Error('Supplier association outside scoped rows');
 const order=(a,b)=>key(a)<key(b)?-1:key(a)>key(b)?1:0;
 return {classification:'reported_chronology_and_investigation_leads_not_contracts',all,current:fy,flaggedRows:flags.sort(order),followupLeads:supplierCoverage===null?null:leads.sort(order),actualElapsedProcurementTimeVerified:false,verifiedPayment:null};
}

export async function healthcareProcurementContext(opts){
 const [auth,doc]=await Promise.all([currentAuthorizationContext(opts),loadEvidence('tenders',opts)]);
 const labels=new Set(summarizeHealthcareProcurement([]).map(r=>r.label)),rows=[],archiveKeys=new Set();
 const scanned=await tenderScan(doc,{...opts,visit:(r,i,location)=>{
  archiveKeys.add(JSON.stringify([r.id,r.sourceRowId]));
  if(labels.has(r.publisherEntityLabel))rows.push({observationId:r.id,sourceRowId:r.sourceRowId,tenderId:r.tenderId,publisherEntityLabel:r.publisherEntityLabel,reportedAwardDate:r.dateFields.awarded_date??null,reportedStartDate:r.dateFields.tender_start_date??null,reportedCloseDate:r.dateFields.tender_close_date??null,reportedAmountToken:r.reportedAmount,shard:location,qualifiedContractId:null,qualifiedAuthorizationId:null,verifiedPayment:null,measuredOutcome:null});
 }});
 const coverage=summarizeHealthcareProcurement(rows);
 let supplierCoverage=null,supplierEvidence=null;
 try{const s=await loadEvidence('suppliers',opts);need(s.bundle.records.length===s.bundle.recordCount&&new Set(s.bundle.records.map(r=>r.supplierLabel)).size===s.bundle.reviewedLabelCount,'Supplier label population mismatch');supplierCoverage=summarizeHealthcareSupplierCoverage(rows,s.bundle.records,archiveKeys);supplierEvidence=ref(s);}catch(e){if(opts.signal?.aborted)throw e;}
 return {...baseReport('healthcare_procurement_coverage',opts.cutoff),evidence:[...auth.evidence,ref(doc),...(supplierEvidence?[supplierEvidence]:[])],supplierCoverage,supplierCoverageStatus:supplierCoverage?'exact_retained_associations':'unavailable_or_failed_verification',orderNumber:auth.orderNumber,orderDate:auth.orderDate,fiscalYear:auth.fiscalYear,healthAndCareAuthorizationSourceDollars:auth.healthAndCareAuthorizationSourceDollars,healthAndCareClauseIds:auth.healthAndCareClauseIds,scanned,scopedObservationCount:rows.length,coverage,tenderGroups:summarizeHealthcareTenderGroups(rows),amountEvidence:summarizeHealthcareAmountEvidence(rows),decisionReadiness:summarizeHealthcareDecisionReadiness(rows,supplierCoverage),awardTiming:summarizeHealthcareAwardTiming(rows,auth.orderDate,auth.fiscalYear),rows,matchedContractId:null,availableFunding:null,actualExpense:null,verifiedPayment:null,measuredOutcome:null,limitations:['Exact reported labels only, including purchasing intermediaries; no alias or legal-entity merger.','Retained award observations are not unique or executed contracts. Award-date fiscal windows are not accounting periods. Zero retained matches does not mean zero procurement.','No authorization-to-contract, expenditure, payment or delivery relationship established. No amount aggregation.']};
}
