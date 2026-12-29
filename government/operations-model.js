const need=(ok,message)=>{if(!ok)throw Error(message);};
const integer=n=>Number.isSafeInteger(n);
export function exactResidual(terms){
 // Validate every term even when another term is legitimately missing.
 for(const [m,sign] of terms){
  need([1,-1].includes(sign)&&(m?.presence==='missing'&&m.rawValue===null||m?.presence==='present'&&typeof m.rawValue==='string'&&/^-?\d{1,24}(?:\.\d{1,12})?$/.test(m.rawValue)),'Unsupported exact source number');
 }
 if(terms.some(([m])=>m?.presence==='missing'&&m.rawValue===null))return null;
 const parsed=terms.map(([m,sign])=>{
  need(m?.presence==='present'&&typeof m.rawValue==='string'&&/^-?\d{1,24}(?:\.\d{1,12})?$/.test(m.rawValue)&&[1,-1].includes(sign),'Unsupported exact source number');
  const [whole,fraction='']=m.rawValue.split('.');
  const magnitude=BigInt(whole.replace('-','')+fraction);
  return {amount:magnitude*BigInt((whole.startsWith('-')?-1:1)*sign),places:fraction.length};
 });
 const places=Math.max(0,...parsed.map(p=>p.places));
 const total=parsed.reduce((a,p)=>a+p.amount*10n**BigInt(places-p.places),0n);
 if(total===0n)return '0';
 const digits=(total<0n?-total:total).toString().padStart(places+1,'0');
 const number=places?digits.slice(0,-places)+'.'+digits.slice(-places).replace(/0+$/,''):digits;
 return (total<0n?'-':'')+number.replace(/\.$/,'');
}
export function operatingChecks(rows){
 need(rows.length===11&&new Set(rows.map(r=>r.fiscalYearLabel)).size===11,'Historical operating identity mismatch');
 const checks=rows.map(r=>{
  need(r.municipalityLabel==='HRM'&&r.municipalityType==='Regional Municipality'&&r.currency===null&&r.multiplier===null&&r.exactAccountingPolicyVerified===false,'Unqualified historical monetary interpretation');
  const m=r.measures;
  const a=exactResidual([[m.total_revenues,1],[m.total_expenditures,-1],[m.operating_surplus_deficit_before_financing_and_transfers,-1]]);
  const b=exactResidual([[m.operating_surplus_deficit_before_financing_and_transfers,1],[m.total_financing_and_transfers,1],[m.annual_surplus_deficit_,-1]]);
  return {id:r.id,year:r.fiscalYearLabel,sourceRowId:r.sourceRowId,operatingResidual:a,annualResidual:b};
 }).sort((a,b)=>a.year.localeCompare(b.year));
 return {classification:'historical_within_row_arithmetic_only',rows:checks,identityCount:checks.length*2,testable:checks.flatMap(r=>[r.operatingResidual,r.annualResidual]).filter(v=>v!==null).length,matched:checks.flatMap(r=>[r.operatingResidual,r.annualResidual]).filter(v=>v==='0').length,untestable:checks.flatMap(r=>[r.operatingResidual,r.annualResidual]).filter(v=>v===null).length,currency:null,multiplier:null,currentBalance:null,actualLedgerPostings:[],predictionAllowed:false};
}
// Reconcile the eight selected operating-fund expense fields within one source row.
// Intergovernmental service receipts are tested with revenue, not expenses; original period-specific definitions remain unverified.
export function operatingExpenditureBridge(row){
 need(row.municipalityLabel==='HRM'&&row.municipalityType==='Regional Municipality'&&row.stage==='reported_fir_observation'&&row.unit==='source_reported_monetary_unit'&&row.currency===null&&row.multiplier===null&&row.exactAccountingPolicyVerified===false,'Unexpected operating expenditure scope');
 const keys=['general_government_services','protective_services','transportation_services','environmental_health_services','public_health_services','environmental_development_services','recreation_and_cultural_services','extraordinary_or_special_items'];
 const m=row.measures;
 const value=k=>{const v=m[k];need(v&&(v.presence==='missing'&&v.rawValue===null||v.presence==='present'&&typeof v.rawValue==='string'&&/^-?\d{1,24}(?:\.\d{1,12})?$/.test(v.rawValue)),'Invalid expenditure measure');return v.rawValue;};
 const components=keys.map(key=>({key,rawValue:value(key)}));
 const total=value('total_expenditures');
 const terms=keys.map(k=>[m[k],1]);
 const sum=exactResidual(terms), residual=exactResidual([...terms,[m.total_expenditures,-1]]);
 return {classification:'historical_within_row_arithmetic_only',year:row.fiscalYearLabel,sourceRowId:row.sourceRowId,components,total,sum,residual,status:residual===null?'not_testable':residual==='0'?'matches':'does_not_match',currency:null,multiplier:null,currentBalance:null,availableFunds:null,actualLedgerPostings:[],predictionAllowed:false};
}
// Revenue layouts changed in 2016-17; never add obsolete and replacement fields together.
export function operatingRevenueBridge(row){
 need(row.municipalityLabel==='HRM'&&row.municipalityType==='Regional Municipality'&&row.stage==='reported_fir_observation'&&row.unit==='source_reported_monetary_unit'&&row.currency===null&&row.multiplier===null&&row.exactAccountingPolicyVerified===false,'Unexpected operating revenue scope');
 const early=['2013-14','2014-15','2015-16'],later=['2016-17','2017-18','2018-19','2019-20','2020-21','2021-22','2022-23','2023-24'];
 need(early.includes(row.fiscalYearLabel)||later.includes(row.fiscalYearLabel),'Unexpected revenue fiscal label');
 const old=['assessable_property_taxes_net_of_school_board_appropriations_corrections_housing_deficits_','conditional_transfers_from_federal_or_provincial_governments_or_agencies','conditional_transfers_from_other_local_governments'];
 const modern=['net_property_taxes_and_payments_in_lieu_of_taxes','conditional_transfers_from_other_governments'];
 const legacy=early.includes(row.fiscalYearLabel),m=row.measures;
 const keys=[...(legacy?old:modern),'grants_in_lieu_of_taxes','services_provided_to_other_governments','other_revenue_from_own_sources','sales_of_services','unconditional_transfers_from_other_governments'];
 const value=k=>{const v=m[k];need(v&&(v.presence==='missing'&&v.rawValue===null||v.presence==='present'&&typeof v.rawValue==='string'&&/^-?\d{1,24}(?:\.\d{1,12})?$/.test(v.rawValue)),'Invalid revenue measure');return v.rawValue;};
 for(const k of legacy?modern:old)need(value(k)===null,'Overlapping revenue schema');
 const components=keys.map(key=>({key,rawValue:value(key)})),total=value('total_revenues'),terms=keys.map(k=>[m[k],1]);
 const sum=exactResidual(terms),residual=exactResidual([...terms,[m.total_revenues,-1]]);
 return {classification:'historical_within_row_arithmetic_only',year:row.fiscalYearLabel,sourceRowId:row.sourceRowId,schema:legacy?'2013-16':'2016-24',components,total,sum,residual,status:residual===null?'not_testable':residual==='0'?'matches':'does_not_match',currency:null,multiplier:null,currentBalance:null,availableFunds:null,actualLedgerPostings:[],predictionAllowed:false};
}

 // Conditional stress on the existing source-local operating fund, not a funded decision.
export function municipalTransferStress(row){
 const revenue=operatingRevenueBridge(row);
 const m=row.measures;
 const annual=exactResidual([[m.operating_surplus_deficit_before_financing_and_transfers,1],[m.total_financing_and_transfers,1],[m.annual_surplus_deficit_,-1]]);
 const before=exactResidual([[m.total_revenues,1],[m.total_expenditures,-1],[m.operating_surplus_deficit_before_financing_and_transfers,-1]]);
 const keys=revenue.schema==='2013-16'?['conditional_transfers_from_federal_or_provincial_governments_or_agencies','conditional_transfers_from_other_local_governments','unconditional_transfers_from_other_governments']:['conditional_transfers_from_other_governments','unconditional_transfers_from_other_governments'];
 const fields=keys.map(k=>m[k].rawValue);
 const base=m.annual_surplus_deficit_.rawValue;
 const unavailable={status:'not_testable',year:row.fiscalYearLabel,sourceRowId:row.sourceRowId,scenarios:[],financingAlternative:null,actualAvailableFinancing:null,actualServiceOutcome:null,simulatedDecisionAdopted:false};
 if(revenue.status!=='matches'||annual!=='0'||before!=='0'||fields.some(v=>v===null||!/^\d{1,24}$/.test(v))||base===null||!/^-?\d{1,24}$/.test(base))return unavailable;
 const transfer=fields.reduce((s,v)=>s+BigInt(v),0n);
 const balance=BigInt(base);
 function format(n){const sign=n<0n?'-':'';const digits=(n<0n?-n:n).toString().padStart(5,'0');return sign+digits.slice(0,-4)+(digits.slice(-4).replace(/0+$/,'')?'.'+digits.slice(-4).replace(/0+$/,''):'');}
 const rates=[0,500,1000,2000];
 const scenarios=rates.map(bps=>{const loss=transfer*BigInt(bps),remaining=balance*10000n-loss;return {bps,loss:format(loss),balance:format(remaining),gap:format(remaining<0n?-remaining:0n)};});
 // The magnitude of negative net financing is a counterfactual cap only, not flexible funding.
 const financing=m.total_financing_and_transfers.rawValue;
 let financingAlternative=null;
 if(typeof financing==='string'&&/^-?\d{1,24}$/.test(financing)){
  const net=BigInt(financing),cap=net<0n?-net*10000n:0n;
  const baselineGap=balance<0n?-balance*10000n:0n;
  financingAlternative={classification:'mathematical_cap_not_verified_funding',netFinancingSourceUnits:financing,assumedCap:format(cap),baselineGap:format(baselineGap),actualFlexibleFinancing:null,actualServiceEffect:null,simulatedDecisionAdopted:false,scenarios:rates.map(bps=>{
   const fixed=balance*10000n-transfer*BigInt(bps),gap=fixed<0n?-fixed:0n,adjustment=gap<cap?gap:cap;
   return {bps,adjustment:format(adjustment),alternativeBalance:format(fixed+adjustment),remainingGap:format(gap-adjustment)};
  })};
 }
 return {...unavailable,status:'hypothetical_not_adopted',transferSourceUnits:transfer.toString(),baselineSourceUnits:base,scenarios,financingAlternative};
}

export function operatingHistory(rows){
 const audit=operatingChecks(rows);
 const expected=Array.from({length:11},(_,i)=>String(2013+i)+'-'+String(14+i).padStart(2,'0'));
 need(audit.rows.map(x=>x.year).join(',')===expected.join(','),'Historical fiscal year coverage changed');
 const keys=['total_revenues','total_expenditures','operating_surplus_deficit_before_financing_and_transfers','total_financing_and_transfers','annual_surplus_deficit_'];
 const byId=new Map(rows.map(r=>[r.id,r]));
 need(byId.size===rows.length,'Duplicate operating record identity');
 const series=audit.rows.map(x=>{
  const source=byId.get(x.id);
  need(source.stage==='reported_fir_observation'&&source.unit==='source_reported_monetary_unit'&&source.currencyDisplayMetadata==='CAD','Unexpected operating fund measure semantics');
  const values=Object.fromEntries(keys.map(k=>{
   const v=source.measures[k];need(v&&(v.presence==='missing'&&v.rawValue===null||v.presence==='present'&&typeof v.rawValue==='string'&&/^-?\d{1,24}(?:\.\d{1,12})?$/.test(v.rawValue)),'Invalid operating measure');
   return [k,v.rawValue];
  }));
  const difference=exactResidual([[source.measures.total_revenues,1],[source.measures.total_expenditures,-1]]);
  return {...x,sourceValues:values,displayedRevenueLessExpense:difference,
   operatingIdentity:x.operatingResidual===null?'not_testable':x.operatingResidual==='0'?'matches':'does_not_match',
   annualIdentity:x.annualResidual===null?'not_testable':x.annualResidual==='0'?'matches':'does_not_match'};
 });
 return {classification:'historical_source_number_comparison_not_audited_current_funds',series,identityCount:audit.identityCount,
  testable:audit.testable,matched:audit.matched,untestable:audit.untestable,currency:null,multiplier:null,currentBalance:null,
  availableFunds:null,actualLedgerPostings:[],predictionAllowed:false};
}
export function auditQueue(bundle){
 need(bundle.statusObservationAsOf===null&&bundle.assurance.level==='limited assurance','Historical scope mismatch');
 const ids=new Set(),groups=[],questions=[];
 for(const a of bundle.audits){
  const rows=bundle.records.filter(r=>r.auditId===a.id);
  need(rows.length===a.reportedTotal,'Audit group count mismatch');
  const completed=rows.filter(r=>r.statusAsReported==='Completed').length;
  need(completed===a.reportedCompleted,'Reported completion mismatch');
  groups.push({id:a.id,title:a.auditTitle,unit:a.businessUnitAsReported,total:rows.length,reportedCompleted:completed,reportedIncomplete:rows.length-completed});
  for(const r of rows){
   need(!ids.has(r.id)&&['Completed','Incomplete'].includes(r.statusAsReported)&&r.currentStatusVerified===false,'Audit record mismatch');ids.add(r.id);
   if(r.statusAsReported==='Incomplete')questions.push({id:r.id,audit:a.auditTitle,unit:a.businessUnitAsReported,recommendation:r.recommendationNumber,pdfPage:r.pdfPage,reportedStatus:r.statusAsReported,currentStatus:null,nextAction:'Obtain a dated follow-up and independently verify implementation.'});
  }
 }
 const total=groups.reduce((n,g)=>n+g.total,0),completed=groups.reduce((n,g)=>n+g.reportedCompleted,0);
 need(total===bundle.records.length&&total===bundle.reportedSummary.recommendations&&completed===bundle.reportedSummary.completed&&questions.length===total-completed,'Audit summary mismatch');
 return {classification:'historical_review_questions_not_current_backlog',groups,questions,total,reportedCompleted:completed,reportedIncomplete:questions.length,observationDate:null,reportMonth:bundle.reportMonth,assurance:bundle.assurance.level,currentBacklog:null,realWorldActionAllowed:false};
}
export function waterCloseouts(bundle){
 const groups=[],seen=new Set();
 for(const rec of bundle.reconciliations){
  const rows=bundle.records.filter(r=>r.serviceGroup===rec.serviceGroup);
  need(rows.length===rec.projectRecordIds.length&&rows.every(r=>rec.projectRecordIds.includes(r.id)),'Water subset identity mismatch');
  let budget=0,spent=0;
  for(const r of rows){
   need(!seen.has(r.id)&&r.cumulativeAmountSpent.asOf==='2024-03-31'&&r.cumulativeAmountSpent.isAnnualCashPayment===false&&r.projectBudget.originalVersusRevisedBasisVerified===false&&r.overBudgetAsReported.value===null&&r.underBudgetAsReported.availability==='reported'&&integer(r.projectBudget.value)&&integer(r.cumulativeAmountSpent.value),'Water project scope mismatch');
   need(r.cumulativeAmountSpent.value-r.projectBudget.value===r.underBudgetAsReported.value,'Water row arithmetic mismatch');
   seen.add(r.id);budget+=r.projectBudget.value;spent+=r.cumulativeAmountSpent.value;
  }
  need(integer(budget)&&integer(spent)&&budget===rec.calculatedProjectBudgets&&spent===rec.calculatedCumulativeSpent&&spent===rec.narrativeCumulativeSpent&&budget-spent===rec.calculatedBudgetLessSpent&&budget-spent===rec.narrativeNetSurplus&&rec.isAdditionalMoney===false,'Water narrative reconciliation mismatch');
  groups.push({serviceGroup:rec.serviceGroup,projectCount:rows.length,reportedProjectBudget:budget,reportedCumulativeSpent:spent,displayedBudgetLessSpent:budget-spent,projectIds:rows.map(r=>r.id),narrativePdfPage:rec.narrativeLocator.pdfPage});
 }
 need(seen.size===bundle.records.length&&groups.length===2,'Incomplete selected water population');
 return {classification:'historical_selected_utility_projects_only',perimeter:'halifax-water',asOf:'2024-03-31',groups,currency:'CAD',currencyExplicitlySpecified:false,unit:'source_dollars_contextual_currency_inference',availableFunding:null,verifiedSavings:null,currentUtilityBalance:null,actualLedgerPostings:[],realWorldActionAllowed:false};
}

// Historical report receipt coverage is not report validity or service performance.
export function winterReportReadiness(bundle){
 need(bundle.schemaVersion==='hrm-winter-operations-tables-v1'&&bundle.sourceSha256==='6ea71b5adfb05d2583caef8d73beff541f7c83f64efd7eb5cecdff0e77e5ab11'&&bundle.currentStatusVerified===false&&bundle.sampleContext?.populationExtrapolationAllowed===false&&bundle.sampleContext?.combinedRateAllowed===false,'Unexpected historical winter scope');
 // Keep the downstream decision slice bound to the exact reviewed sample, even after byte-verified loading.
 const expected=[
  ['hrm-winter-report-1','Operational Plan','All','Weather event',12,30,13],
  ['hrm-winter-report-2','Operations Status','Sidewalk Only','Weather event',0,10,13],
  ['hrm-winter-report-3','Post Event Summary','Two Contracts','Weather event',0,9,13],
  ['hrm-winter-report-4','Morning Report','Streets Only','Daily',59,60,13],
  ['hrm-winter-report-5','Contractor Diary','All','Weekly',58,90,13]
 ];
 const rows=bundle.records.filter(r=>r.groupId==='reports'),ids=expected.map(r=>r[0]);
 need(bundle.sourceURL==='https://hrmauditorgeneral.ca/themes/user/site/default/asset/img/common/Management_of_Winter_Operations_Audit_Report.pdf'&&bundle.statusObservationAsOf===null,'Winter source identity mismatch');
 need(expected.every(([id,label,scope,frequency,obtained,expectedCount,page])=>{
  const r=rows.find(x=>x.id===id);
  return r&&r.reportAsReported===label&&r.applicableContractsAsReported===scope&&r.frequencyAsReported===frequency&&r.reportsObtained===obtained&&r.reportsExpected===expectedCount&&r.pdfPage===page;
 }),'Winter reviewed report facts mismatch');
 need(rows.length===5&&new Set(rows.map(r=>r.id)).size===5&&ids.every(id=>rows.some(r=>r.id===id)),'Winter report identities mismatch');
 const categories=ids.map(id=>{const r=rows.find(x=>x.id===id);need(integer(r.reportsExpected)&&r.reportsExpected>0&&integer(r.reportsObtained)&&r.reportsObtained>=0&&r.reportsObtained<=r.reportsExpected,'Invalid winter sample counts');return {id,label:r.reportAsReported,contractScope:r.applicableContractsAsReported,expected:r.reportsExpected,obtained:r.reportsObtained,notObtained:r.reportsExpected-r.reportsObtained,validObtainedLower:0,validObtainedUpper:r.reportsObtained,sourcePage:r.pdfPage};});
 const recommendations=[
  [2,'Management planned a policy defining performance data, collection processes and indicators.',7],
  [7,'Management planned to revise required reports and centrally track reporting compliance.',14]
 ].map(([number,summary,page])=>{const matches=bundle.managementContext.filter(m=>m.recommendationNumber===number);need(matches.length===1&&matches[0].responseAsReported==='Agree'&&matches[0].implementationVerified===false&&matches[0].summary===summary&&matches[0].pdfPage===page,'Winter management scope mismatch');return {number,reportedPlan:matches[0].summary,sourcePage:matches[0].pdfPage,currentImplementation:null};});
 need(bundle.managementContext.length===2,'Winter management identities mismatch');
 return {classification:'historical_reporting_evidence_readiness_only',categories,recommendations,currentServicePerformance:null,currentImplementation:null,implementationCost:null,availableFunding:null,policyAdoptionAllowed:false,combinedRateAllowed:false};
}
