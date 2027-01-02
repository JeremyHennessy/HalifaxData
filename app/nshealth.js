import {verifiedJSON} from './tenders.js';
export const NSHEALTH_HASH='9ec619b70614e8696fa920b7c040e269c749f4c0e2029d9b1e8993ae0b7da8ac';
export const NSHEALTH_REVIEW_HASH='b8030aec1948b53cdc5ba2ee778495f432b04fe1d9df9ffc809257af17006b86';
export const FUNDING_HASH='948a879fe1dce70cff7aff8c83829d8e23d578a93d6296f49a8c9af75b9a0613';
export const FUNDING_REVIEW_HASH='a8f483e9df0ba42b37dded416364fa597dc804930219c74ee04ec80f5ec6f110';
const need=(ok,msg)=>{if(!ok)throw Error(msg);};
const integer=v=>{need(typeof v==='string'&&/^-?\d+$/.test(v),'Expected signed integer source units');return BigInt(v);};
const tokenValue=v=>{need(typeof v==='string'&&/^(?:[\d,]+|\([\d,]+\))$/.test(v),'Unknown numeric source token');return v.startsWith('(')?'-'+v.slice(1,-1).replaceAll(',',''):v.replaceAll(',','');};
function reviewGate(b,r,hash,schema){const p=b.publication;need(b.schemaVersion===schema&&p.allowed===true&&p.consequentialAllegation===false&&p.requiresMatchingIndependentReceipt===true&&r.status==='accepted'&&r.bundleSha256===hash&&r.evidenceId===p.reviewId&&r.reviewedOn===p.reviewedOn,'Health exact independent review mismatch');}
function factDimensions(f,source){need(f.currency==='CAD'&&f.currencyBasis==='explicit_source_label'&&f.unit==='thousands_of_Canadian_dollars'&&f.multiplier===1000&&f.measureType==='flow'&&f.periodStart===null&&['2026-03-31','2025-03-31'].includes(f.periodEnd)&&f.sourceSnapshotSha256===source.sha256&&Number.isInteger(f.sourceLocator.pdfPage)&&f.sourceLocator.pdfPage>0&&f.sourceLocator.pdfPage<=source.pages,'Health accounting dimensions/source mismatch');}
export function validateNSHealth(b,r){reviewGate(b,r,NSHEALTH_HASH,'nshealth-consolidated-expense-evidence-v1');need(b.id==='nshealth-2026-expense-budget-context'&&b.accountingContext.reportingEntity==='Nova Scotia Health Authority including the Provincial Drug Distribution Program (PDDP)'&&b.facts.length===78&&b.equations.length===6&&b.sameTotalLinks.length===3&&b.budgetActualComparisons.length===9,'Health statement perimeter/count mismatch');
 const fields='currency,currencyBasis,id,measureType,multiplier,periodBasis,periodEnd,periodStart,rawToken,role,sourceColumn,sourceLabel,sourceLocator,sourceSnapshotSha256,stage,table,unit,value'.split(',').sort().join('|'),facts=new Map();
 for(const f of b.facts){need(Object.keys(f).sort().join('|')===fields&&!facts.has(f.id)&&['service-expenses','object-expenses','budget-expense-bridge'].includes(f.table),'Health fact shape/identity mismatch');factDimensions(f,b.source);need(tokenValue(f.rawToken)===f.value&&['component','total'].includes(f.role)&&['Budget','2026','2025'].includes(f.sourceColumn)&&f.periodEnd===(f.sourceColumn==='2025'?'2025-03-31':'2026-03-31')&&f.stage===(f.sourceColumn==='Budget'?'source_reported_consolidated_budget':'audited_consolidated_expense_actual'),'Health stage/period/source token mismatch');integer(f.value);facts.set(f.id,f);}
 for(const [table,count]of [['service-expenses',27],['object-expenses',46],['budget-expense-bridge',5]])need(b.facts.filter(f=>f.table===table).length===count,'Health table scope mismatch');
 need(new Set(b.equations.map(e=>e.id)).size===6&&new Set(b.budgetActualComparisons.map(c=>c.actualFactId)).size===9,'Health repeated equation/comparison identity');
 for(const e of b.equations){const total=facts.get(e.reportedTotalFactId),inputs=e.inputFactIds.map(id=>facts.get(id));need(total?.role==='total'&&new Set(e.inputFactIds).size===inputs.length&&inputs.length===b.facts.filter(f=>f.role==='component'&&f.table===total.table&&f.sourceColumn===total.sourceColumn).length&&inputs.every(f=>f?.role==='component'&&f.table===total.table&&f.sourceColumn===total.sourceColumn)&&e.unit==='thousands_of_Canadian_dollars','Health explicit equation scope mismatch');const sum=inputs.reduce((n,f)=>n+integer(f.value),0n);need(String(sum)===e.sum&&e.sum===e.reportedTotal&&e.reportedTotal===total.value&&e.residual==='0','Health explicit equation arithmetic mismatch');}
 for(const l of b.sameTotalLinks){const a=facts.get(l.leftFactId),z=facts.get(l.rightFactId);need(l.equal===true&&l.mustNotAddTogether===true&&a?.role==='total'&&z?.role==='total'&&a.value===z.value&&a.sourceColumn===z.sourceColumn&&a.table!==z.table,'Health alternative classification boundary mismatch');}
 for(const c of b.budgetActualComparisons){const a=facts.get(c.actualFactId),z=facts.get(c.budgetFactId);need(a?.table==='service-expenses'&&z?.table==='service-expenses'&&a.sourceColumn==='2026'&&z.sourceColumn==='Budget'&&a.sourceLabel===z.sourceLabel&&c.sourceLabel===a.sourceLabel&&c.unit==='thousands_of_Canadian_dollars'&&String(integer(a.value)-integer(z.value))===c.difference,'Health same-statement variance mismatch');}
 need(facts.get('nshealth-service-expenses-r9-2026')?.value==='4388788'&&facts.get('nshealth-service-expenses-r9-budget')?.value==='4206188','Health reviewed total mismatch');return b;
}
export function validateFundingBridge(b,r,parent){reviewGate(b,r,FUNDING_HASH,'nshealth-funding-basis-bridge-v1');need(b.target.expenseBundleSha256===NSHEALTH_HASH&&b.target.expenseBundleId===parent.id&&b.target.sourceSnapshotSha256===parent.source.sha256&&b.source.sha256===parent.source.sha256&&b.target.sameInstitutionAndStatementOnly===true&&b.facts.length===16&&b.calculations.length===2&&b.sameMeasureLinks.length===2&&b.legalContext.applicableLawVersionVerified===false,'Funding context exact parent/scope mismatch');
 const fields='availability,currency,currencyBasis,id,measureType,multiplier,periodBasis,periodEnd,periodStart,rawToken,sourceColumn,sourceLabel,sourceLocator,sourceSnapshotSha256,stage,unit,value'.split(',').sort().join('|');const facts=new Map();for(const f of b.facts){need(Object.keys(f).sort().join('|')===fields,'Funding fact shape mismatch');factDimensions(f,b.source);need(!facts.has(f.id)&&['2026','2025'].includes(f.sourceColumn)&&f.periodEnd===f.sourceColumn+'-03-31'&&f.stage==='source_reported_audited_note_or_statement','Funding fact identity/stage mismatch');if(f.value!==null)need(f.availability==='reported_number'&&tokenValue(f.rawToken)===f.value,'Funding source numeric token mismatch');else need(f.id==='nshealth-note21-r6-2025'?f.rawToken===null&&f.availability==='blank':f.id==='nshealth-note21-r7-2026'&&f.rawToken==='-'&&f.availability==='source_dash','Funding missingness mismatch');facts.set(f.id,f);}
 need(b.facts.filter(f=>f.value!==null).length===14&&facts.get('nshealth-note21-r6-2025')?.value===null&&facts.get('nshealth-note21-r7-2026')?.value===null,'Funding blank/dash must remain nonnumeric');
 for(const l of b.sameMeasureLinks){const a=facts.get(l.leftFactId),z=facts.get(l.rightFactId);need(l.equal===true&&l.mustNotAddTogether===true&&a?.value===z?.value&&a?.sourceColumn===z?.sourceColumn&&a?.sourceLocator.pdfPage===31&&z?.sourceLocator.pdfPage===7,'Funding same-measure nonadditive link mismatch');}
 const current=b.calculations.find(c=>c.id==='nshealth-note21-2026-component-arithmetic'),prior=b.calculations.find(c=>c.id==='nshealth-note21-2025-component-arithmetic');need(current&&prior&&current.inputFactIds.length===6&&new Set(current.inputFactIds).size===6&&current.inputFactIds.every(id=>facts.get(id)?.sourceColumn==='2026'&&facts.get(id)?.sourceLocator.pdfPage===31&&facts.get(id)?.value!==null),'Funding exact six-component scope mismatch');need(current.inputFactIds.reduce((n,id)=>n+integer(facts.get(id).value),0n)===0n&&current.calculatedResult==='0'&&current.sourceReportedValue===null&&current.sourceResultRawToken==='-'&&current.sourceResultFactId==='nshealth-note21-r7-2026'&&current.comparisonToReportedResult==='not_performed_source_result_is_dash'&&current.status==='component_arithmetic_explained_only','Funding calculated zero cannot replace source dash');need(prior.inputFactIds.length===6&&new Set(prior.inputFactIds).size===6&&prior.inputFactIds.every(id=>facts.get(id)?.sourceColumn==='2025'&&facts.get(id)?.sourceLocator.pdfPage===31)&&prior.sourceResultFactId==='nshealth-note21-r7-2025'&&facts.get(prior.sourceResultFactId)?.value==='-1017'&&prior.calculatedResult===null&&prior.status==='insufficient_evidence'&&prior.sourceReportedValue==='-1017'&&prior.inputFactIds.includes('nshealth-note21-r6-2025'),'Funding prior blank prevents full arithmetic');return b;
}
export async function getNSHealth(signal,fetcher=fetch){const review=await verifiedJSON('data/nshealth/publication-review.json',NSHEALTH_REVIEW_HASH,null,signal,fetcher);return{bundle:validateNSHealth(await verifiedJSON('data/nshealth/records.json',NSHEALTH_HASH,null,signal,fetcher),review),review};}
export async function getFundingBridge(parent,signal,fetcher=fetch){const review=await verifiedJSON('data/nshealth/funding-bridge-review.json',FUNDING_REVIEW_HASH,null,signal,fetcher);return{bundle:validateFundingBridge(await verifiedJSON('data/nshealth/funding-bridge.json',FUNDING_HASH,null,signal,fetcher),review,parent),review};}

// Called only after the existing exact reviewed bundle loader succeeds.
export function annualExpenseChange(b){
 const require=(ok)=>{if(!ok)throw Error('Annual expense comparison scope or reconciliation mismatch');};
 require(b.id==='nshealth-2026-expense-budget-context'&&b.source.sha256==='7139704b83705b60baef78c906c79b5cacd8dd391a7ec8c55e28317a1339729d'&&b.accountingContext.reportingEntity==='Nova Scotia Health Authority including the Provincial Drug Distribution Program (PDDP)');
 const classifications=[];
 for(const [table,count,page] of [['service-expenses',9,7],['object-expenses',23,34]]){
  const selected=b.facts.filter(f=>f.table===table&&['2025','2026'].includes(f.sourceColumn));
  require(selected.length===count*2&&new Set(selected.map(f=>f.id)).size===count*2);
  const rows=[];
  for(let row=1;row<=count;row++){
   const role=row===count?'total':'component';
   const pair=['2025','2026'].map(year=>{
    const f=selected.find(x=>x.id===`nshealth-${table}-r${row}-${year}`);
    require(f&&f.sourceColumn===year&&f.periodEnd===year+'-03-31'&&f.periodStart===null&&f.stage==='audited_consolidated_expense_actual'&&f.currency==='CAD'&&f.currencyBasis==='explicit_source_label'&&f.unit==='thousands_of_Canadian_dollars'&&f.multiplier===1000&&f.measureType==='flow'&&f.role===role&&f.sourceSnapshotSha256===b.source.sha256&&f.sourceLocator.pdfPage===page&&f.sourceLocator.row===row&&typeof f.value==='string'&&/^-?\d+$/.test(f.value)&&typeof f.rawToken==='string'&&/^(?:[\d,]+|\([\d,]+\))$/.test(f.rawToken)&& (f.rawToken.startsWith('(')?'-'+f.rawToken.slice(1,-1).replaceAll(',',''):f.rawToken.replaceAll(',',''))===f.value);
    return f;
   });
   require(pair[0].sourceLabel===pair[1].sourceLabel);
   rows.push({label:pair[1].sourceLabel,role,prior:pair[0].value,current:pair[1].value,change:String(BigInt(pair[1].value)-BigInt(pair[0].value)),sourceFactIds:pair.map(f=>f.id),pdfPage:page,row});
  }
  const total=rows.pop();
  for(const field of ['prior','current','change'])require(rows.reduce((sum,x)=>sum+BigInt(x[field]),0n)===BigInt(total[field]));
  classifications.push({table,total,rows:rows.sort((a,z)=>BigInt(a.change)>BigInt(z.change)?-1:BigInt(a.change)<BigInt(z.change)?1:a.row-z.row)});
 }
 const [a,z]=classifications.map(c=>c.total);
 require(['prior','current','change'].every(k=>a[k]===z[k])&&BigInt(a.prior)>0n);
 const growthBasisPoints=String((BigInt(a.change)*10000n+BigInt(a.prior)/2n)/BigInt(a.prior));
 return {classification:'derived_historical_same_statement_comparison',sourceSnapshotSha256:b.source.sha256,reportingEntity:b.accountingContext.reportingEntity,priorPeriodEnd:'2025-03-31',currentPeriodEnd:'2026-03-31',unit:'thousands_of_Canadian_dollars',growthBasisPoints,nonadditiveClassifications:true,classifications,crossClassificationAttribution:crossClassificationAttribution(classifications),serviceBudgetBridge:serviceBudgetBridge(b),expenseGrowthComposition:expenseGrowthComposition(classifications[1]),amortizationExpenseBridge:amortizationExpenseBridge(b)};
}

// Separate the reported amortization component from all other recognized expenses.
// This is not a cash-flow or operating-funding reconciliation.
export function amortizationExpenseBridge(b){
 const check=ok=>need(ok,'Amortization bridge source or accounting scope mismatch');
 check(b.id==='nshealth-2026-expense-budget-context'&&b.source.sha256==='7139704b83705b60baef78c906c79b5cacd8dd391a7ec8c55e28317a1339729d'&&b.accountingContext.reportingEntity==='Nova Scotia Health Authority including the Provincial Drug Distribution Program (PDDP)');
 const get=(id,table,column,row,page,label,role)=>{
  const rows=b.facts.filter(f=>f.id===id);check(rows.length===1);const f=rows[0];factDimensions(f,b.source);
  check(f.table===table&&f.sourceColumn===column&&f.periodEnd===(column==='2025'?'2025-03-31':'2026-03-31')&&f.stage===(column==='Budget'?'source_reported_consolidated_budget':'audited_consolidated_expense_actual')&&f.sourceLocator.pdfPage===page&&f.sourceLocator.row===row&&f.sourceLocator.column===column&&f.sourceLabel===label&&f.role===role&&tokenValue(f.rawToken)===f.value);
  return f;
 };
 const columns=['2025','Budget','2026'].map(column=>{
  const key=column.toLowerCase(),budget=column==='Budget';
  const total=get('nshealth-service-expenses-r9-'+key,'service-expenses',column,9,7,'Total expenses','total');
  const cross=budget?get('nshealth-budget-expense-bridge-r5-budget','budget-expense-bridge',column,5,33,'Total budgeted expenses per consolidated statement of operations','total'):get('nshealth-object-expenses-r23-'+key,'object-expenses',column,23,34,'Total expenses','total');
  const amort=budget?get('nshealth-budget-expense-bridge-r4-budget','budget-expense-bridge',column,4,33,'Amortization','component'):get('nshealth-object-expenses-r6-'+key,'object-expenses',column,6,34,'Amortization','component');
  check(total.value===cross.value&&integer(amort.value)>=0n&&integer(total.value)>=integer(amort.value));
  return {column,total:total.value,amortization:amort.value,otherRecognizedExpenses:String(integer(total.value)-integer(amort.value)),sourceFactIds:[total.id,cross.id,amort.id]};
 });
 const difference=(from,to)=>Object.fromEntries(['total','amortization','otherRecognizedExpenses'].map(k=>[k,String(integer(columns[to][k])-integer(columns[from][k]))]));
 const annualChange=difference(0,2),budgetVariance=difference(1,2);
 for(const r of [annualChange,budgetVariance])check(integer(r.amortization)+integer(r.otherRecognizedExpenses)===integer(r.total));
 return {classification:'derived_same_statement_amortization_partition',unit:'thousands_of_Canadian_dollars',sourceSnapshotSha256:b.source.sha256,columns,annualChange,budgetVariance,cashFlow:null,actualSavings:null,serviceOutcome:null,limitations:['Other recognized expenses may contain noncash items; excluding amortization does not turn accrual expenses into cash spending.','The budget amortization component is from Note 24, not a separate appropriation. Prior year is the reclassified comparative in the same statement.','No actual payment, operating-funding result, savings, efficiency or clinical outcome is inferred.']};
}

// Margins do not identify their intersections. Bounds below are mathematical
// counterexamples only under an explicitly nonnegative allocation assumption.
function crossClassificationAttribution(classifications){
 const [services,objects]=classifications;
 const support=services.rows.filter(r=>[2,7].includes(r.row));
 const compensation=objects.rows.find(r=>r.row===1);
 need(support.length===2&&support.some(r=>r.label==='Corporate support')&&support.some(r=>r.label==='Operational support services')&&compensation?.label==='Compensation','Unexpected support/compensation rows');
 const nonnegative=classifications.every(c=>c.rows.every(r=>integer(r.prior)>=0n&&integer(r.current)>=0n));
 const bounds=nonnegative?['prior','current'].map(field=>{
  const total=integer(services.total[field]),s=support.reduce((n,r)=>n+integer(r[field]),0n),c=integer(compensation[field]);
  const lower=s+c-total>0n?s+c-total:0n,upper=s<c?s:c;
  return {periodEnd:field==='prior'?'2025-03-31':'2026-03-31',lower:String(lower),upper:String(upper)};
 }):null;
 return {classification:'derived_historical_identification_limit',status:'joint_allocation_not_reported',actualSupportCompensation:null,actualSupportCompensationChange:null,savings:null,unit:'thousands_of_Canadian_dollars',sourceFactIds:[...support.flatMap(r=>r.sourceFactIds),...compensation.sourceFactIds],conditionalNonnegativeAllocationBounds:bounds,conditionalAssumption:'All service-by-expense-type cells are nonnegative; mathematical feasible ranges only, not estimates or evidence that actual cells obey this assumption.',requiredEvidence:['Matched cost-centre by expense-type ledger for both years','Reconciled internal allocations and scope changes','Paid staffing hours, compensation composition and purchased-service contracts','Matched service volumes, complexity, quality and access outcomes']};
}

// Conditional retention of historical below-budget offsets; not a forecast or policy.
function serviceOffsetStress(rows,total,positive,scenarios){
 const negative=rows.filter(r=>BigInt(r.actualVsBudget)<0n).sort((a,b)=>a.row-b.row);
 need(negative.length===2&&negative[0].row===7&&negative[1].row===8&&negative[0].label==='Corporate support'&&negative[1].label==='Research, innovation and discovery','Service offset identity mismatch');
 const gap=BigInt(total.actualVsBudget),pool=positive.reduce((n,r)=>n+BigInt(r.actualVsBudget),0n);
 const cases=[0,2,1,3].map(mask=>{
  const restored=negative.filter((_,i)=>Boolean(mask&(1<<i)));
  const offsetRestored=restored.reduce((n,r)=>n-BigInt(r.actualVsBudget),0n);
  const stressedGap=gap+offsetRestored;
  const results=scenarios.map(s=>{
   const available=pool-BigInt(s.protectedVariance);
   const maximum=available<stressedGap?available:stressedGap;
   return {protectionMask:s.mask,maximumArithmeticReduction:String(maximum),remainingGap:String(stressedGap-maximum),exactClosurePossible:maximum===stressedGap};
  });
  return {offsetMask:mask,restoredLabels:restored.map(r=>r.label),offsetRestored:String(offsetRestored),stressedGap:String(stressedGap),exactClosureCount:results.filter(s=>s.exactClosurePossible).length,scenarios:results};
 });
 return {classification:'conditional_historical_offset_restoration_not_adopted',offsets:negative.map(r=>({row:r.row,label:r.label,amount:String(-BigInt(r.actualVsBudget)),sourceFactIds:r.sourceFactIds})),cases,actualSavings:null,clinicalEffect:null,clinicalFeasibility:null};
}

// Source-bound three-column reconciliation; no new transport or clinical attribution.
function serviceProtectionFrontier(rows,total){
 const need=ok=>{if(!ok)throw Error('Service protection frontier reconciliation mismatch');};
 need(rows.length===8&&new Set(rows.map(r=>r.row)).size===8&&new Set(rows.map(r=>r.label)).size===8&&rows.every(r=>Array.isArray(r.sourceFactIds)&&r.sourceFactIds.length===3));
 const gap=BigInt(total.actualVsBudget);
 const positive=rows.filter(r=>BigInt(r.actualVsBudget)>0n).sort((a,b)=>a.row-b.row);
 const pool=positive.reduce((n,r)=>n+BigInt(r.actualVsBudget),0n);
 need(gap>0n&&positive.length===6&&rows.reduce((n,r)=>n+BigInt(r.actualVsBudget),0n)===gap&&pool>=gap);
 const scenarios=Array.from({length:2**positive.length},(_,mask)=>{
  const protectedRows=positive.filter((_,i)=>Boolean(mask&(1<<i)));
  const protectedVariance=protectedRows.reduce((n,r)=>n+BigInt(r.actualVsBudget),0n);
  const unprotected=pool-protectedVariance, maximum=unprotected<gap?unprotected:gap;
  return {mask,protectedLabels:protectedRows.map(r=>r.label),protectedRows:protectedRows.map(r=>r.row),protectedVariance:String(protectedVariance),maximumArithmeticReduction:String(maximum),remainingGap:String(gap-maximum),exactClosurePossible:maximum===gap};
 });
 return {classification:'conditional_historical_accounting_not_adopted',unit:'thousands_of_Canadian_dollars',gap:String(gap),positiveVariancePool:String(pool),categories:positive.map(r=>({row:r.row,label:r.label,variance:r.actualVsBudget,sourceFactIds:r.sourceFactIds})),totalSourceFactIds:total.sourceFactIds,scenarios,offsetStress:serviceOffsetStress(rows,total,positive,scenarios),exactClosureCount:scenarios.filter(s=>s.exactClosurePossible).length,actualSavings:null,serviceEffect:null,clinicalFeasibility:null,limits:['Protected categories and below-budget categories are held at historical recognized expense; other categories may hypothetically reduce only to their own aligned budgets.','This is an arithmetic bound, not an operationally feasible reduction, a spending recommendation, cash, or a simulated adoption.','Matched clinical workload, staffing, fixed commitments, quality, access, equity and safety constraints are required before considering any intervention.']};
}

export function serviceBudgetBridge(b){
 const require=(ok)=>{if(!ok)throw Error('Service budget bridge scope or reconciliation mismatch');};
 require(b.id==='nshealth-2026-expense-budget-context'&&b.source.sha256==='7139704b83705b60baef78c906c79b5cacd8dd391a7ec8c55e28317a1339729d'&&b.accountingContext.reportingEntity==='Nova Scotia Health Authority including the Provincial Drug Distribution Program (PDDP)');
 const selected=b.facts.filter(f=>f.table==='service-expenses');
 require(selected.length===27&&new Set(selected.map(f=>f.id)).size===27&&b.budgetActualComparisons.length===9);
 const rows=[];
 for(let row=1;row<=9;row++){
  const role=row===9?'total':'component';
  const [prior,budget,current]=['2025','Budget','2026'].map(col=>{
   const f=selected.find(x=>x.id===`nshealth-service-expenses-r${row}-${col.toLowerCase()}`);
   require(f&&f.role===role&&f.sourceColumn===col&&f.sourceLocator.pdfPage===7&&f.sourceLocator.row===row&&f.sourceLocator.column===col&&f.currency==='CAD'&&f.currencyBasis==='explicit_source_label'&&f.unit==='thousands_of_Canadian_dollars'&&f.multiplier===1000&&f.measureType==='flow'&&f.periodStart===null&&f.periodEnd===(col==='2025'?'2025-03-31':'2026-03-31')&&f.sourceSnapshotSha256===b.source.sha256&&f.stage===(col==='Budget'?'source_reported_consolidated_budget':'audited_consolidated_expense_actual')&&typeof f.value==='string'&&/^-?\d+$/.test(f.value)&&typeof f.rawToken==='string'&&/^(?:[\d,]+|\([\d,]+\))$/.test(f.rawToken)&&(f.rawToken.startsWith('(')?'-'+f.rawToken.slice(1,-1).replaceAll(',',''):f.rawToken.replaceAll(',',''))===f.value);
   return f;
  });
  require(prior.sourceLabel===budget.sourceLabel&&budget.sourceLabel===current.sourceLabel);
  const budgetVsPrior=BigInt(budget.value)-BigInt(prior.value),actualVsBudget=BigInt(current.value)-BigInt(budget.value),annualChange=BigInt(current.value)-BigInt(prior.value);
  const matches=b.budgetActualComparisons.filter(x=>x.actualFactId===current.id&&x.budgetFactId===budget.id);
  require(matches.length===1&&matches[0].sourceLabel===current.sourceLabel&&matches[0].unit===current.unit&&matches[0].difference===String(actualVsBudget)&&budgetVsPrior+actualVsBudget===annualChange);
  rows.push({row,label:current.sourceLabel,prior:prior.value,budget:budget.value,current:current.value,budgetVsPrior:String(budgetVsPrior),actualVsBudget:String(actualVsBudget),annualChange:String(annualChange),sourceFactIds:[prior.id,budget.id,current.id],varianceId:matches[0].id,pdfPage:7});
 }
 const total=rows.pop();
 for(const field of ['prior','budget','current','budgetVsPrior','actualVsBudget','annualChange'])require(rows.reduce((sum,x)=>sum+BigInt(x[field]),0n)===BigInt(total[field]));
 const note=b.facts.filter(f=>f.id==='nshealth-budget-expense-bridge-r5-budget');
 require(note.length===1&&note[0].role==='total'&&note[0].sourceColumn==='Budget'&&note[0].stage==='source_reported_consolidated_budget'&&note[0].sourceLocator.pdfPage===33&&note[0].value===total.budget);
 const adverse=rows.filter(r=>BigInt(r.actualVsBudget)>0n),favourable=rows.filter(r=>BigInt(r.actualVsBudget)<0n);
 const grossAdverse=adverse.reduce((sum,r)=>sum+BigInt(r.actualVsBudget),0n),favourableOffsets=favourable.reduce((sum,r)=>sum-BigInt(r.actualVsBudget),0n);
 require(grossAdverse-favourableOffsets===BigInt(total.actualVsBudget));
 const largest=adverse.reduce((a,r)=>!a||BigInt(r.actualVsBudget)>BigInt(a.actualVsBudget)?r:a,null);
 const varianceComposition={grossAdverse:String(grossAdverse),favourableOffsets:String(favourableOffsets),net:String(grossAdverse-favourableOffsets),adverseCount:adverse.length,favourableCount:favourable.length,largestAdverse:largest?{label:largest.label,amount:largest.actualVsBudget,sourceFactIds:largest.sourceFactIds,shareBasisPoints:String((BigInt(largest.actualVsBudget)*10000n+grossAdverse/2n)/grossAdverse)}:null};
 // A second ranking of the same eight source-bound service rows; never add the two lenses.
 const annualOrder=rows.slice().sort((a,z)=>BigInt(a.annualChange)>BigInt(z.annualChange)?-1:BigInt(a.annualChange)<BigInt(z.annualChange)?1:a.row-z.row);
 const budgetOrder=rows.slice().sort((a,z)=>BigInt(a.actualVsBudget)>BigInt(z.actualVsBudget)?-1:BigInt(a.actualVsBudget)<BigInt(z.actualVsBudget)?1:a.row-z.row);
 const leaders=annualOrder.slice(0,2), growthSum=leaders.reduce((n,r)=>n+BigInt(r.annualChange),0n), varianceSum=leaders.reduce((n,r)=>n+BigInt(r.actualVsBudget),0n), netGrowth=BigInt(total.annualChange);
 require(netGrowth>0n&&leaders.every(r=>BigInt(r.annualChange)>0n));
 const serviceInvestigation={classification:'derived_historical_two_lens_investigation',annualGrowthOrder:annualOrder.map(r=>r.row),budgetVarianceOrder:budgetOrder.map(r=>r.row),topAnnualGrowthRows:leaders.map(r=>({row:r.row,label:r.label,annualChange:r.annualChange,actualVsBudget:r.actualVsBudget,sourceFactIds:r.sourceFactIds})),topAnnualGrowthCombined:String(growthSum),topAnnualGrowthCombinedVariance:String(varianceSum),topAnnualGrowthShareOfNetBasisPoints:String((growthSum*10000n+netGrowth/2n)/netGrowth),netAnnualGrowth:total.annualChange,savings:null,outcomeEffect:null,limitations:['Rankings describe the same expenses under different financial comparisons, not two additive costs.','Investigate cost-centre allocations, staffing and contract scope for the support categories; match clinical workload, staffing hours and quality for inpatient care.','No evidence of avoidable expenditure, excess administration or achievable savings.']};
 return {classification:'derived_historical_same_statement_service_budget_bridge',varianceComposition,serviceInvestigation,serviceProtectionFrontier:serviceProtectionFrontier(rows,total),unit:'thousands_of_Canadian_dollars',sourceSnapshotSha256:b.source.sha256,priorPeriodEnd:'2025-03-31',currentPeriodEnd:'2026-03-31',reportingEntity:b.accountingContext.reportingEntity,budgetBasis:b.accountingContext.budgetBasis,comparativeBasis:b.accountingContext.comparativeBasis,total,rows:rows.sort((a,z)=>BigInt(a.actualVsBudget)>BigInt(z.actualVsBudget)?-1:BigInt(a.actualVsBudget)<BigInt(z.actualVsBudget)?1:a.row-z.row),note24BudgetTotalFactId:note[0].id,clinicalOutcome:null,clinicalCapacity:null,limitations:['Budget compared with reclassified prior-year actual is not an original approved year-over-year budget change.','Consolidated budget versus actual is not proof of unauthorized expenditure, waste, cash outflow or future savings.','No matched clinical activity, case mix, staffed capacity, quality or access denominators in this financial bundle.']};
}

// Disjoint expense type partition from the already validated same-statement rows.
function expenseGrowthComposition(c){
 const need=(ok)=>{if(!ok)throw Error('Expense growth partition scope or reconciliation mismatch');};
 need(c.table==='object-expenses'&&c.rows.length===22&&new Set(c.rows.map(r=>r.row)).size===22&&BigInt(c.total.change)>0n);
 const definitions=[['compensation','Compensation',[1]],['contracted','Contracted Services',[5]],['amortization','Amortization',[6]],['professional','Professional Fees',[4]],['other','All other expense types',Array.from({length:22},(_,i)=>i+1).filter(i=>![1,4,5,6].includes(i))]];
 const groups=definitions.map(([id,label,indices])=>{
  const rows=indices.map(i=>c.rows.find(r=>r.row===i));need(rows.every(Boolean));if(id!=='other')need(rows[0].label===label);
  const sum=field=>String(rows.reduce((n,r)=>n+BigInt(r[field]),0n));
  return {id,label,prior:sum('prior'),current:sum('current'),change:sum('change'),sourceFactIds:rows.flatMap(r=>r.sourceFactIds)};
 });
 need(new Set(groups.flatMap(g=>g.sourceFactIds)).size===44&&groups.flatMap(g=>g.sourceFactIds).length===44);
 for(const field of ['prior','current','change'])need(groups.reduce((n,g)=>n+BigInt(g[field]),0n)===BigInt(c.total[field]));
 const share=n=>String((n*10000n+BigInt(c.total.change)/2n)/BigInt(c.total.change));
 return {classification:'derived_historical_expense_type_partition',unit:'thousands_of_Canadian_dollars',pdfPage:34,groups,netIncrease:c.total.change,compensationShareBasisPoints:share(BigInt(groups[0].change)),compensationAndContractedShareBasisPoints:share(BigInt(groups[0].change)+BigInt(groups[1].change)),limitations:['Analytical partition of expense types, not additional expenses or an attribution of service budget variance.','No inference of agency staffing, productive hours, avoidable costs, cash savings or patient outcomes.']};
}


// Conditional workload and allocation sensitivity, using only reviewed financial rows.
export function conditionalHealthUnitExpense(b,row,volumeGrowth,shareGrowth){
 const service=annualExpenseChange(b).classifications[0].rows.find(x=>x.row===row);
 need(service&&[1,4].includes(row)&&BigInt(service.prior)>0n&&BigInt(service.current)>0n,'Unsupported service expense scope');
 const parse=v=>{if(v==='')return null;need(typeof v==='string'&&/^-?\d{1,4}(?:\.\d{1,2})?$/.test(v),'Enter a percentage with at most two decimal places');const n=Math.round(Number(v)*100);need(n>-10000&&n<=100000,'Percentage must be above -100 and at most 1000');return BigInt(n);};
 const volume=parse(volumeGrowth),share=parse(shareGrowth),p=BigInt(service.prior),c=BigInt(service.current),base=10000n;
 const percent=(n,d)=>{const sign=n<0n?'-':'';const v=n<0n?-n:n;const bp=(v*10000n+d/2n)/d;return sign+String(bp/100n)+'.'+String(bp%100n).padStart(2,'0');};
 const result={classification:'conditional_unverified_workload_and_allocation',sourceFactIds:service.sourceFactIds,sourceSnapshotSha256:b.source.sha256,reportingEntity:b.accountingContext.reportingEntity,priorPeriodEnd:'2025-03-31',currentPeriodEnd:'2026-03-31',label:service.label,expenseGrowthPercent:percent(c-p,p),assumedVolumeGrowthPercent:volumeGrowth||null,assumedRelativeAllocationShareGrowthPercent:shareGrowth||null,requiredRelativeShareChangePercent:null,minimumWorkloadGrowthPercent:null,workloadThresholdWithinInputRange:null,conditionalUnitExpenseChangePercent:null,actualUnitExpenseChangePercent:null};
 // Round upward to the first admissible hundredth of a percentage point, not nearest.
 if(share!==null){const minimum=(c*(base+share)+p-1n)/p-base;result.minimumWorkloadGrowthPercent=percent(minimum,base);result.workloadThresholdWithinInputRange=minimum>-10000n&&minimum<=100000n;}
 if(volume!==null){result.requiredRelativeShareChangePercent=percent(p*(base+volume)-c*base,c*base);if(share!==null){const denominator=p*(base+volume);result.conditionalUnitExpenseChangePercent=percent(c*(base+share)-denominator,denominator);}}
 return result;
}

// Conditional rectangular uncertainty envelope. No measured workload or allocation is inferred.
export function conditionalHealthExpenseRange(b,row,volumeLow,volumeHigh,shareLow,shareHigh){
 const service=annualExpenseChange(b).classifications[0].rows.find(x=>x.row===row);
 need(service&&[1,4].includes(row)&&BigInt(service.prior)>0n&&BigInt(service.current)>0n,'Unsupported service expense scope');
 const parse=v=>{if(v==='')return null;need(typeof v==='string'&&/^-?\d{1,4}(?:\.\d{1,2})?$/.test(v),'Enter a percentage with at most two decimal places');const n=Math.round(Number(v)*100);need(n>-10000&&n<=100000,'Percentage must be above -100 and at most 1000');return BigInt(n);};
 const [vl,vh,sl,sh]=[volumeLow,volumeHigh,shareLow,shareHigh].map(parse);
 need(vl===null||vh===null||vl<=vh,'Workload minimum must not exceed maximum');
 need(sl===null||sh===null||sl<=sh,'Allocation-share minimum must not exceed maximum');
 const result={classification:'conditional_unverified_rectangular_envelope',label:service.label,sourceFactIds:service.sourceFactIds,sourceSnapshotSha256:b.source.sha256,reportingEntity:b.accountingContext.reportingEntity,priorPeriodEnd:'2025-03-31',currentPeriodEnd:'2026-03-31',assumptions:{volumeLow:volumeLow||null,volumeHigh:volumeHigh||null,shareLow:shareLow||null,shareHigh:shareHigh||null},lower:null,upper:null,conclusion:'unknown',actualUnitExpenseChangePercent:null,clinicalEffect:null,savings:null};
 if([vl,vh,sl,sh].includes(null))return result;
 const p=BigInt(service.prior),c=BigInt(service.current),base=10000n;
 const floor=(n,d)=>n>=0n?n/d:-((-n+d-1n)/d),ceil=(n,d)=>-floor(-n,d);
 const fmt=n=>(n<0n?'-':'')+String((n<0n?-n:n)/100n)+'.'+String((n<0n?-n:n)%100n).padStart(2,'0');
 const bound=(v,s,round)=>{const denominator=p*(base+v),numerator=c*(base+s)-denominator;return {numerator:String(numerator),denominator:String(denominator),outwardRoundedPercent:fmt(round(numerator*10000n,denominator))};};
 result.lower=bound(vh,sl,floor);result.upper=bound(vl,sh,ceil);
 result.conclusion=BigInt(result.upper.numerator)<=0n?'non_increase_throughout':BigInt(result.lower.numerator)>0n?'increase_throughout':'depends_on_assumptions';
 return result;
}

// Already reviewed same-statement source cells; no new evidence admission.
export function recognizedStatementBalance(expenses,funding){
 const require=ok=>{if(!ok)throw Error('Recognized balance source or accounting scope mismatch');};
 require(expenses.id==='nshealth-2026-expense-budget-context'&&expenses.accountingContext.reportingEntity==='Nova Scotia Health Authority including the Provincial Drug Distribution Program (PDDP)'&&expenses.source.sha256===funding.source.sha256&&funding.target.expenseBundleSha256==='9ec619b70614e8696fa920b7c040e269c749f4c0e2029d9b1e8993ae0b7da8ac'&&funding.target.expenseBundleId===expenses.id&&funding.target.sourceSnapshotSha256===expenses.source.sha256&&funding.target.sameInstitutionAndStatementOnly===true);
 const get=(bundle,id,year,label,page,stage)=>{
  const hits=bundle.facts.filter(x=>x.id===id);require(hits.length===1);const x=hits[0];
  require(x.sourceLabel===label&&x.sourceColumn===year&&x.periodEnd===year+'-03-31'&&x.periodStart===null&&x.currency==='CAD'&&x.currencyBasis==='explicit_source_label'&&x.unit==='thousands_of_Canadian_dollars'&&x.multiplier===1000&&x.measureType==='flow'&&x.stage===stage&&x.sourceSnapshotSha256===expenses.source.sha256&&x.sourceLocator.pdfPage===page&&x.sourceLocator.column===year&&typeof x.value==='string'&&/^\d+$/.test(x.value)&&typeof x.rawToken==='string'&&/^(?:\d+|\d{1,3}(?:,\d{3})+)$/.test(x.rawToken)&&x.rawToken.replaceAll(',','')===x.value);
  return x;
 };
 const rows=['2025','2026'].map(year=>{
  const e=get(expenses,'nshealth-service-expenses-r9-'+year,year,'Total expenses',7,'audited_consolidated_expense_actual');
  const s=get(funding,'nshealth-statement-annual-surplus-'+year,year,'Annual surplus',7,'source_reported_audited_note_or_statement');
  const n=get(funding,'nshealth-note21-r1-'+year,year,'Annual surplus, reported on the consolidated statement of operations',31,'source_reported_audited_note_or_statement');
  require(e.table==='service-expenses'&&e.role==='total'&&e.sourceLocator.row===9&&s.sourceLocator.table==='Consolidated Statement of Operations'&&s.sourceLocator.rowLabel==='Annual surplus'&&s.availability==='reported_number'&&n.sourceLocator.note==='21'&&n.sourceLocator.row===1&&n.availability==='reported_number'&&n.value===s.value);
  return {periodEnd:year+'-03-31',recognizedExpenses:e.value,reportedSurplus:s.value,impliedAccountingBalance:String(BigInt(e.value)+BigInt(s.value)),sourceFactIds:[e.id,s.id,n.id],reportedRevenue:null,governmentTransfers:null,cashReceived:null};
 });
 const change=Object.fromEntries(['recognizedExpenses','reportedSurplus','impliedAccountingBalance'].map(k=>[k,String(BigInt(rows[1][k])-BigInt(rows[0][k]))]));
 require(BigInt(change.recognizedExpenses)+BigInt(change.reportedSurplus)===BigInt(change.impliedAccountingBalance));
 return {classification:'derived_same_statement_accounting_balance_not_reported_revenue',unit:'thousands_of_Canadian_dollars',sourceSnapshotSha256:expenses.source.sha256,rows,change,reportedRevenue:null,governmentTransfers:null,cashReceived:null,serviceOutcome:null,limitations:['Expenses plus annual surplus is a derived balancing amount, not an authenticated reported revenue line; other gains or adjustments may be included.','The Note 21 annual surplus duplicates the statement caption and is not added again.','No transfer, available funds, cash payment, savings or clinical outcome is inferred.']};
}
