import {verifiedJSON} from './tenders.js';
const keys=["checks", "coverage", "limitations", "records", "schemaVersion", "sourceId", "sourcePdfSha256", "sourceURL", "visualReview"],rowKeys=["currency", "financialBasis", "fiscalYearLabel", "id", "label", "latestForecastClaim", "multiplier", "paymentEvidence", "presence", "provenance", "rawToken", "rawValue", "reportingPerimeter", "section", "sourceLocator", "sourceURL", "stage", "table", "unit"];
const exact=(v,keys)=>v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).sort().join('|')===[...keys].sort().join('|');
export function validateBudgetTables(b,review){
 if(!exact(b,keys)||b.schemaVersion!=='budget-addendum-tables-v1'||review.status!=='accepted'||b.sourcePdfSha256!==review.sourcePdfSha256||b.coverage.completeDocument!==false||b.coverage.publicationDateVerified!==false)throw new Error('Unreviewed budget scope');
 const ids=new Set(),rows=new Set();let present=0;for(const r of b.records){if(!exact(r,rowKeys)||ids.has(r.id)||r.currency!=='CAD'||r.unit!=='CAD_thousands'||r.multiplier!==1000||r.paymentEvidence!==false||r.latestForecastClaim!==false||!['amended_estimate','estimate_as_presented_in_addendum','forecast_as_presented_in_addendum'].includes(r.stage)||r.provenance.sourcePdfSha256!==b.sourcePdfSha256)throw new Error('Unverified budget value');const columns=[['2025-26','estimate_as_presented_in_addendum'],['2025-26','forecast_as_presented_in_addendum'],['2026-27','amended_estimate']];const expected=columns[r.provenance.columnIndex];if(!expected||r.fiscalYearLabel!==expected[0]||r.stage!==expected[1]||!['2.1','2.2'].includes(r.table)||r.provenance.pdfPage!==({'2.1':2,'2.2':3})[r.table])throw new Error('Budget column or source page mismatch');ids.add(r.id);rows.add(JSON.stringify([r.table,r.section,r.label]));
  if(r.presence==='source_dash'){if(r.rawValue!==null||r.rawToken!=='---')throw new Error('Dash must remain nonnumeric');}
  else if(r.presence==='present'&&typeof r.rawValue==='string'&&/^-?\d+$/.test(r.rawValue)){present++;let token=r.rawToken.replaceAll(',','');if(token.startsWith('(')&&token.endsWith(')'))token='-'+token.slice(1,-1);if(token!==r.rawValue)throw new Error('Original token mismatch');}else throw new Error('Invalid budget presence');
 }if(ids.size!==b.coverage.slots||present!==b.coverage.present||rows.size!==b.coverage.rows)throw new Error('Incomplete budget scope');return b;
}
export function filterBudgetTables(rows,{query='',stage='',table=''}={}){const q=query.trim().toLowerCase();return rows.filter(r=>(!q||(r.label+' '+r.section+' '+r.id).toLowerCase().includes(q))&&(!stage||r.stage===stage)&&(!table||r.table===table));}
export async function getBudgetTables(signal,fetcher=fetch){const review=await verifiedJSON('data/budget-tables/publication-review.json',null,null,signal,fetcher);if(review.status!=='accepted'||!/^[a-f0-9]{64}$/.test(review.bundleSha256))throw new Error('Budget table review unavailable');return{review,bundle:validateBudgetTables(await verifiedJSON('data/budget-tables/records.json',review.bundleSha256,null,signal,fetcher),review)};}

// Historical, same-document departmental subtotal bridge; the caller uses CityOS exact-byte loadEvidence.
export function departmentalBudgetBridge(doc){
 const require=(condition,message)=>{if(!condition)throw Error(message);};
 const b=doc?.bundle,r=doc?.receipt;
 require(doc?.entry?.id==='province-budget'&&doc.artifactSha256==='549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07'&&doc.receiptSha256==='96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9'&&r?.status==='accepted'&&r.bundleSha256===doc.artifactSha256&&r.sourcePdfSha256===b?.sourcePdfSha256&&b?.sourcePdfSha256==='70062dc21b08f9d30e7c4d474a0c3a21c925be197b7731c6ed8a3ffb43f23747'&&b.schemaVersion==='budget-addendum-tables-v1','Exact reviewed provincial budget document required');
 const labels=['Advanced Education','Agriculture','Communities, Culture, Tourism and Heritage','Cyber Security and Digital Solutions','Education and Early Childhood Development','Emergency Management','Energy','Environment and Climate Change','Finance and Treasury Board','Fisheries and Aquaculture','Growth and Development','Health and Wellness','Justice','Labour, Skills and Immigration','Municipal Affairs','Natural Resources','Opportunities and Social Development','Public Service','Public Works','Seniors and Long-term Care','Service Nova Scotia','Restructuring Costs'];
 const columns=[['2025-26','estimate_as_presented_in_addendum'],['2025-26','forecast_as_presented_in_addendum'],['2026-27','amended_estimate']];
 const ids=new Set();
 const cell=(table,label,i)=>{
  const matches=b.records.filter(x=>x.table===table&&x.section==='Expenses'&&x.label===label&&x.provenance?.columnIndex===i);
  require(matches.length===1,'Missing or duplicate provincial budget cell');
  const x=matches[0],value=Number(x.rawValue);
  require(typeof x.id==='string'&&!ids.has(x.id)&&x.fiscalYearLabel===columns[i][0]&&x.stage===columns[i][1]&&x.currency==='CAD'&&x.unit==='CAD_thousands'&&x.multiplier===1000&&x.financialBasis==='budget_presentation_including_non_cash_adjustments'&&x.reportingPerimeter==='GRF presentation with separate consolidation/accounting adjustment; surplus rows include that adjustment'&&x.paymentEvidence===false&&x.latestForecastClaim===false&&x.presence==='present'&&typeof x.rawValue==='string'&&/^\d+$/.test(x.rawValue)&&Number.isSafeInteger(value)&&value<=100000000&&typeof x.rawToken==='string'&&x.rawToken.replaceAll(',','')===x.rawValue&&x.provenance.sourcePdfSha256===b.sourcePdfSha256&&x.provenance.pdfPage===(table==='2.1'?2:3)&&typeof x.sourceLocator==='string'&&typeof x.sourceURL==='string','Provincial expense cell scope or value mismatch');
  ids.add(x.id);return {value,id:x.id,sourceLocator:x.sourceLocator,sourceURL:x.sourceURL};
 };
 const rows=labels.map(label=>{const cells=columns.map((_,i)=>cell('2.2',label,i));return {label,cells,forecastChange:cells[1].value-cells[0].value};});
 const totals=columns.map((_,i)=>cell('2.1','Departmental Expenses',i));
 require(columns.every((_,i)=>rows.reduce((sum,x)=>sum+x.cells[i].value,0)===totals[i].value),'Departmental lines do not reconcile to reported subtotal');
 const change=totals[1].value-totals[0].value;
 const healthChange=rows.find(x=>x.label==='Health and Wellness').forecastChange;
 const careChange=rows.find(x=>x.label==='Seniors and Long-term Care').forecastChange;
 return {classification:'historical_budget_vintage_comparison_not_actual_spending',unit:'CAD_thousands',columns:columns.map(([fiscalYearLabel,stage])=>({fiscalYearLabel,stage})),rows,totals,forecastChange:change,healthChange,careChange,combinedHealthCareChange:healthChange+careChange,otherNetChange:change-healthChange-careChange,source:{artifactSha256:doc.artifactSha256,receiptSha256:doc.receiptSha256,sourcePdfSha256:b.sourcePdfSha256,reviewId:r.evidenceId,reviewedOn:r.reviewedOn},actualExpenditure:null,serviceOutcome:null,currentForecast:null};
}

// Native reuse of the historical fiscal variance research contract; exact loader precedes this calculation.
function fiscalVariance(bundle,review){
 const need=(v,m)=>{if(!v)throw Error(m)};
 need(review.status==="accepted"&&review.bundleSha256==="549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07"&&bundle.sourcePdfSha256===review.sourcePdfSha256&&bundle.sourcePdfSha256==="70062dc21b08f9d30e7c4d474a0c3a21c925be197b7731c6ed8a3ffb43f23747"&&bundle.schemaVersion==="budget-addendum-tables-v1","Source scope mismatch");
 const labels=["Ordinary Revenues","Ordinary Recoveries","Net Income from Government Business Enterprises","Total Revenues","Departmental Expenses","Refundable Tax Credits","Pension Valuation Adjustment","Debt Servicing Costs","Total Expenses","Consolidation and Accounting Adjustments","Provincial Surplus (Deficit) - Before Contingency","Contingency","Provincial Surplus (Deficit) - After Contingency"];
 const cols=[["2025-26","estimate_as_presented_in_addendum"],["2025-26","forecast_as_presented_in_addendum"],["2026-27","amended_estimate"]];
 const used=new Set();
 function read(table,section,label,i){
  const matches=bundle.records.filter(x=>x.table===table&&x.section===section&&x.label===label&&x.provenance?.columnIndex===i);
  need(matches.length===1,"Missing or duplicate cell");
  const x=matches[0];
  need(typeof x.id==="string"&&!used.has(x.id)&&x.fiscalYearLabel===cols[i][0]&&x.stage===cols[i][1]&&x.currency==="CAD"&&x.unit==="CAD_thousands"&&x.multiplier===1000&&x.financialBasis==="budget_presentation_including_non_cash_adjustments"&&x.reportingPerimeter==="GRF presentation with separate consolidation/accounting adjustment; surplus rows include that adjustment"&&x.paymentEvidence===false&&x.latestForecastClaim===false&&x.provenance.sourcePdfSha256===bundle.sourcePdfSha256&&x.provenance.pdfPage===(table==="2.1"?2:3)&&typeof x.sourceLocator==="string","Cell scope mismatch");
  used.add(x.id);let value=null;
  if(x.presence==="source_dash")need(x.rawValue===null&&x.rawToken==="---"&&label==="Contingency","Unexpected dash");
  else {need(x.presence==="present"&&typeof x.rawValue==="string"&&/^-?\d+$/.test(x.rawValue)&&Number.isSafeInteger(Number(x.rawValue))&&Math.abs(Number(x.rawValue))<=100000000&&typeof x.rawToken==="string","Invalid value");let t=x.rawToken.replaceAll(",","");if(t.startsWith("(")&&t.endsWith(")"))t="-"+t.slice(1,-1);need(t===x.rawValue,"Token mismatch");value=Number(x.rawValue)}
  return {id:x.id,value,token:x.rawToken,locator:x.sourceLocator};
 }
 const stages=cols.map(([year,stage],i)=>{
  const cells=labels.map((l,j)=>read("2.1",j<4?"Revenues":"Expenses",l,i)),v=cells.map(x=>x.value);
  const dup=labels.map((l,j)=>[3,8,9,10,11,12].includes(j)?read("2.2","summary",l,i):null);
  need(dup.every((x,j)=>x===null||(x.value===v[j]&&x.token===cells[j].token)),"Duplicate summary differs");
  need(v.slice(0,3).reduce((s,x)=>s+x,0)===v[3]&&v.slice(4,8).reduce((s,x)=>s+x,0)===v[8]&&v[3]-v[8]+v[9]===v[10],"Fiscal identity does not reconcile");
  const impliedContingencyEffect=v[12]-v[10];need(v[11]===null||v[11]===impliedContingencyEffect,"Contingency differs");
  return {year,stage,cells:Object.fromEntries(labels.map((l,j)=>[l,cells[j]])),duplicateCells:dup.filter(Boolean),before:v[10],after:v[12],reportedContingency:v[11],impliedContingencyEffect};
 });
 function compare(a,b,scope){
  const x=stages[a],y=stages[b];let effects=labels.slice(0,3).map(l=>({label:l,effect:y.cells[l].value-x.cells[l].value})).concat(labels.slice(4,8).map(l=>({label:l,effect:x.cells[l].value-y.cells[l].value})),[{label:labels[9],effect:y.cells[labels[9]].value-x.cells[labels[9]].value}]);
  const before=y.before-x.before,after=y.after-x.after,contingency=y.impliedContingencyEffect-x.impliedContingencyEffect;
  need(effects.reduce((s,e)=>s+e.effect,0)===before&&before+contingency===after,"Variance bridge does not reconcile");
  return {scope,from:a,to:b,effects,before,after,contingencyEffectDifference:contingency,reportedContingencyDifference:x.reportedContingency===null||y.reportedContingency===null?null:y.reportedContingency-x.reportedContingency};
 }
 return {classification:"historical_same_document_budget_variance_not_actuals",unit:"CAD_thousands",sourcePdfSha256:bundle.sourcePdfSha256,sourceReviewId:review.evidenceId,uniqueSourceCells:used.size,stages,comparisons:[compare(0,1,"same_fiscal_year_estimate_to_forecast"),compare(1,2,"different_fiscal_year_and_stage_not_overrun")],actualExpenditure:null,currentForecast:null,limitations:["Source contingency dash stays null; displayed after-minus-before is a derived arithmetic effect, not observed spending or unused cash.","No causal explanation, current authority or service outcome is inferred."]};
}

export function provincialFiscalVariance(doc){
 if(doc?.entry?.id!=='province-budget'||doc.artifactSha256!=='549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07'||doc.receiptSha256!=='96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9')throw Error('Exact reviewed provincial budget document required');
 return {...fiscalVariance(doc.bundle,doc.receipt),source:{artifactSha256:doc.artifactSha256,receiptSha256:doc.receiptSha256}};
}
// Exact reviewed historical Table 2.2 revenue-source bridge; no cash or current forecast inference.
export function provincialRevenueBridge(doc){
 const need=(ok,msg)=>{if(!ok)throw Error(msg);};
 const b=doc?.bundle,r=doc?.receipt;
 need(doc?.entry?.id==='province-budget'&&doc.artifactSha256==='549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07'&&doc.receiptSha256==='96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9'&&r?.status==='accepted'&&r.bundleSha256===doc.artifactSha256&&r.sourcePdfSha256===b?.sourcePdfSha256&&b?.sourcePdfSha256==='70062dc21b08f9d30e7c4d474a0c3a21c925be197b7731c6ed8a3ffb43f23747','Exact reviewed provincial budget required');
 validateBudgetTables(b,r);
 const specs=[['Provincial Revenue Sources','Total - Provincial Sources',['Personal Income Tax','Corporate Income Tax','Harmonized Sales Tax','Cannabis Tax','Vaping Tax','Non-resident Deed Transfer Tax','Motive Fuel Tax','Tobacco Tax','Other Tax Revenue',"Prior Years' Adjustments - Provincial Taxes",'Registry of Motor Vehicles','Other Provincial Sources','TCA Cost Shared Revenue','Other Fees and Charges','Gain (Loss) on Disposal of Crown Assets','Interest Revenues','Sinking Fund Earnings','Ordinary Recoveries','Net Income from Government Business Enterprises']],['Federal Revenue Sources','Total - Federal Sources',['Equalization Payments','Canada Health Transfer','Canada Social Transfer','Other Federal Sources','TCA Cost Shared Revenue',"Prior Years' Adjustments",'Ordinary Recoveries']]];
 const ids=new Set();
 const read=(section,label,i)=>{
  const cells=b.records.filter(x=>x.table==='2.2'&&x.section===section&&x.label===label&&x.provenance.columnIndex===i);
  need(cells.length===1,'Missing or repeated revenue cell');const x=cells[0];
  need(!ids.has(x.id)&&x.financialBasis==='budget_presentation_including_non_cash_adjustments'&&x.reportingPerimeter==='GRF presentation with separate consolidation/accounting adjustment; surplus rows include that adjustment'&&typeof x.sourceLocator==='string'&&typeof x.sourceURL==='string','Revenue scope mismatch');ids.add(x.id);
  const value=x.rawValue===null?null:Number(x.rawValue);need(value===null||(Number.isSafeInteger(value)&&Math.abs(value)<=100000000),'Revenue value out of range');
  return {id:x.id,value,token:x.rawToken,locator:x.sourceLocator,url:x.sourceURL};
 };
 const sum=a=>a.reduce((s,x)=>s+x,0);
 const groups=specs.map(([section,totalLabel,labels])=>{
  const rows=labels.map(label=>({label,cells:[0,1,2].map(i=>read(section,label,i))}));
  need(b.records.filter(x=>x.table==='2.2'&&x.section===section).length===(labels.length+1)*3,'Revenue group coverage mismatch');
  const totals=[0,1,2].map(i=>read(section,totalLabel,i));
  const stages=totals.map((t,i)=>{need(t.value!==null,'Missing revenue subtotal');const numeric=rows.map(x=>x.cells[i].value).filter(x=>x!==null),unavailable=rows.filter(x=>x.cells[i].value===null).map(x=>x.cells[i].id);const residual=t.value-sum(numeric);need(residual===0,'Reported revenue subtotal does not reconcile to numeric components');return {reportedSubtotal:t,knownNumericSum:sum(numeric),unavailableCellIds:unavailable,arithmeticResidual:residual};});
  const comparisons=[[0,1,'same_fiscal_year_estimate_to_forecast'],[1,2,'different_fiscal_year_and_stage']].map(([from,to,scope])=>{const changes=rows.map(x=>({label:x.label,from:x.cells[from],to:x.cells[to],change:x.cells[from].value===null||x.cells[to].value===null?null:x.cells[to].value-x.cells[from].value}));const reportedChange=totals[to].value-totals[from].value,knownChange=sum(changes.filter(x=>x.change!==null).map(x=>x.change));return {from,to,scope,reportedChange,knownChange,unattributedArithmeticDifference:reportedChange-knownChange,changes};});
  return {section,rows,stages,comparisons};
 });
 const stages=[0,1,2].map(i=>{const total=read('summary','Total Revenues',i);const p=groups[0].stages[i].reportedSubtotal.value,f=groups[1].stages[i].reportedSubtotal.value;need(total.value===p+f&&total.value>0,'Revenue source subtotals do not reconcile');return {year:i===2?'2026-27':'2025-26',stage:['estimate_as_presented_in_addendum','forecast_as_presented_in_addendum','amended_estimate'][i],total,provincial:p,federal:f,federalShareBasisPoints:Math.round(f*10000/total.value)};});
 return {classification:'historical_reviewed_budget_revenue_mix_not_current_forecast_or_cash',unit:'CAD_thousands',source:{artifactSha256:doc.artifactSha256,receiptSha256:doc.receiptSha256,sourcePdfSha256:b.sourcePdfSha256,reviewId:r.evidenceId},uniqueSourceCells:ids.size,stages,groups,actualRevenue:null,currentForecast:null,limitations:['Source dashes remain unknown: a zero arithmetic residual is not evidence of the value of any unavailable cell.','Changes with an unavailable endpoint remain null; the unattributed arithmetic difference is not an imputed change.','Federal source revenue is not equivalent to cash received or discretionary funding; the next-year column is not a same-year variance.']};
}

// Historical continuing-care decision context: two independently admitted documents, no account join.
export function continuingCareAuthorityContext(budgetDoc,authorizationDoc){
 const require=(ok,message)=>{if(!ok)throw Error(message);};
 const bridge=departmentalBudgetBridge(budgetDoc);
 const doc=authorizationDoc,b=doc?.bundle,r=doc?.receipt;
 require(doc?.entry?.id==='authorizations'&&doc.artifactSha256==='bca870a30c64807ef881d67d7c8680df748160bcd208b2f05bcdf4fc19f5c6c5'&&doc.receiptSha256==='75bf1bcae5809787b104be211ab424343571b1b5add202723aeabefb484ea1ef'&&r?.bundleSha256===doc.artifactSha256&&r.status==='accepted','Exact reviewed authorization required');
 require(b?.schemaVersion==='supplemental-appropriations-v1'&&b.publication?.allowed===true&&b.publication.reviewId===r.evidenceId&&Array.isArray(b.orders),'Authorization scope mismatch');
 const orders=b.orders.filter(x=>x.id==='oic-2026-336');require(orders.length===1,'Exact order required');const order=orders[0];
 const rows=order.records.filter(x=>x.id==='oic-2026-336-clause-g');require(rows.length===1,'Exact continuing-care clause required');const a=rows[0];
 const c=bridge.rows.find(x=>x.label==='Seniors and Long-term Care');
 require(order.fiscalYear==='2026-27'&&order.effectiveDate==='2026-09-23'&&a.appropriatedEntityAsReported==='Seniors and Long Term Care'&&a.clause==='g'&&a.fiscalYear==='2026-27'&&c?.cells[2].id==='budget-table-6bcfa5165ac7f66b74422018','Entity, period or source cell mismatch');
 require(a.sourceColumn==='II'&&a.measureType==='authorization_flow'&&a.stage==='supplemental_appropriation_authorized'&&a.paymentEvidence===false&&a.unit==='source_dollars'&&a.multiplier===1&&a.currency==='CAD'&&a.currencyExplicitlySpecified===false&&a.sourceLocator?.schedule==='A'&&a.sourceLocator?.htmlClause==='g'&&a.sourceLocator?.pdfSchedulePage===3&&a.sourceLocator?.scheduleRowLabel===a.appropriatedEntityAsReported&&a.columnIAsReported?.meaning==='Source column I; its precise basis is not independently established here.','Authorization basis mismatch');
 for(const v of [a,a.columnIAsReported])require(typeof v.rawValue==='string'&&/^\d+$/.test(v.rawValue)&&typeof v.rawToken==='string'&&v.rawToken.replaceAll(',','')===v.rawValue,'Invalid authorization token');
 const estimate=String(BigInt(c.cells[2].value)*1000n),columnI=a.columnIAsReported.rawValue;
 require(estimate===columnI,'Historical numeric correspondence differs');
 return {classification:'historical_numeric_correspondence_not_account_link',fiscalYear:'2026-27',budget:{entity:c.label,stage:'March amended estimate',amount:estimate,unit:'CAD',sourceId:c.cells[2].id,sourceLocator:c.cells[2].sourceLocator,sourceURL:c.cells[2].sourceURL,artifactSha256:budgetDoc.artifactSha256,receiptSha256:budgetDoc.receiptSha256},authorization:{entity:a.appropriatedEntityAsReported,orderNumber:order.orderNumber,effectiveDate:order.effectiveDate,recordId:a.id,columnIAsReported:columnI,columnIIAsReported:a.rawValue,unit:'source dollars; CAD contextually inferred',sourceLocator:a.sourceLocator,sourceURL:order.sourceURL,pdfURL:order.pdfURL,artifactSha256:doc.artifactSha256,receiptSha256:doc.receiptSha256},numericCorrespondence:true,accountLinkEstablished:false,combinedBudget:null,availableAuthority:null,actualProviderPayments:null,deliveredHomeCareHours:null,staffedResidentDays:null,qualityOutcome:null,adopted:false,decisionReadiness:'not_established',evidenceNeeded:['Current appropriation and uncommitted authority, including intervening changes','Matched program commitments, provider transfers and payment records','Funded and delivered home-care hours, recipient counts and comparable marginal costs','Staffed capacity, occupied resident-days, case mix and staffing hours','Comparable waiting, safety and quality measures','Common eligible population, feasible alternatives and validated attribution'],limitations:['The two source amounts are numerically equal after unit conversion. The basis of order Column I is not independently established. Equality does not prove a ledger or account join.','Do not add Column II to the March estimate to report a current budget, uncommitted funds or actual payments.','Neither document establishes service delivery or policy efficacy.']};
}


// Explicit scenario assumptions only; no source admission or policy adoption.
export function continuingCareQueueScenario(input){
 const keys=['opening','arrivals','baselineAdmissions','otherExits','budgetCAD','costCAD','staffHours','hoursPerAdmission','opportunities'];
 if(!input||Object.keys(input).sort().join('|')!==[...keys].sort().join('|'))throw Error('Exact scenario inputs required');
 const v={};for(const k of keys){const s=input[k],max=k==='budgetCAD'?100000000:1000000;if(typeof s!=='string'||!/^(0|[1-9]\d{0,8})$/.test(s)||Number(s)>max)throw Error('Missing or invalid whole-number assumption: '+k);v[k]=Number(s);}
 if(v.costCAD===0||v.hoursPerAdmission===0)throw Error('Positive costs and staff requirements required');
 const remaining=v.opening+v.arrivals-v.baselineAdmissions-v.otherExits;if(remaining<0)throw Error('Baseline exits exceed available queue');
 function plan(label,cost,hours,cap,enabled){const admissions=enabled?Math.min(remaining,cap,Math.floor(v.budgetCAD/cost),Math.floor(hours/v.hoursPerAdmission)):0;return {label,extraAdmissions:admissions,closingQueue:remaining-admissions,assumedSpendCAD:admissions*cost,unallocatedCAD:v.budgetCAD-admissions*cost,staffHoursUsed:admissions*v.hoursPerAdmission,staffHoursUnused:hours-admissions*v.hoursPerAdmission,assumedCostPerAdmissionCAD:cost,availableStaffHours:hours,availableIncrementalOpportunities:cap};}
 return {classification:'hypothetical_queue_accounting_not_forecast',period:'one hypothetical month',assumptions:v,baselineClosingQueue:remaining,alternatives:[plan('No incremental intervention',v.costCAD,v.staffHours,v.opportunities,false),plan('Maximum conditional admissions',v.costCAD,v.staffHours,v.opportunities,true),plan('Stress: 25% higher unit cost and 25% fewer staff hours',Math.ceil(v.costCAD*5/4),Math.floor(v.staffHours*3/4),v.opportunities,true)],actualAvailableFunding:null,actualWaitList:null,actualWaitDays:null,actualServiceOutcome:null,simulatedDecisionAdopted:false,actualDecisionAdopted:false,realWorldActionAllowed:false,limitations:['All entries are hypothetical for the same month and eligible queue, not derived from the historical appropriations. Incremental opportunities must represent feasible admissions over that month, not rooms or bed-days.','Baseline admissions and other exits must be disjoint. This closed accounting exercise does not model acuity, admission priority, timing within the month, unmet need outside the queue, clinical safety or wait duration.','Costs and hours are incremental per admission episode for the same period; the stress case is illustrative and reoptimizes under the same money envelope. No policy or staffing feasibility is established.']};
}


// Inverse planning uses the same validated hypothetical queue and stress contract.
export function continuingCareQueueTarget(input,target){
 const scenario=continuingCareQueueScenario(input);
 if(typeof target!=='string'||!/^(0|[1-9]\d{0,6})$/.test(target)||Number(target)>2000000)throw Error('Invalid closing queue target');
 const v=scenario.assumptions,q=scenario.baselineClosingQueue,t=Number(target),n=Math.max(0,q-t);
 return {classification:'hypothetical_target_resource_thresholds_not_forecast',period:scenario.period,assumptions:v,targetClosingQueue:t,baselineClosingQueue:q,requiredExtraAdmissions:n,alternatives:scenario.alternatives.slice(1).map((a,i)=>{
  const money=n*a.assumedCostPerAdmissionCAD,effectiveHours=n*v.hoursPerAdmission,hours=i?Math.ceil(effectiveHours*4/3):effectiveHours;
  return {label:a.label,minimumIncrementalBudgetCAD:money,minimumPreStressStaffHours:hours,minimumOpportunities:n,budgetShortfallCAD:Math.max(0,money-v.budgetCAD),staffShortfallHours:Math.max(0,hours-v.staffHours),opportunityShortfall:Math.max(0,n-v.opportunities),meetsTarget:a.closingQueue<=t,withinModelInputBounds:money<=100000000&&hours<=1000000&&n<=1000000};
 }),actualAvailableFunding:null,actualFeasibleCapacity:null,actualWaitTime:null,simulatedDecisionAdopted:false,actualDecisionAdopted:false,realWorldActionAllowed:false,limitations:[...scenario.limitations,'Thresholds are total incremental requirements for this hypothetical target, not additional amounts on top of the current envelope. Pre-stress hours allow for the existing adverse staffing reduction. A threshold outside the bounded model is not an executable scenario.']};
}
