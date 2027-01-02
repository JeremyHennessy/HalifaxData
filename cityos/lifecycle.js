import {supplierDossier,appropriationDossier,utilityDossier,healthcareProcurementContext} from './lifecycle-model.js';
import {loadEvidence,isStatic,loadPublishedTransfer} from './evidence.js';
import {validateBudgetTables} from '../app/budget-tables.js';
import {validateTransfers,validateTransferLinks} from '../app/transfers.js';

const el=(tag,text='',cls='')=>{const n=document.createElement(tag);if(text!=='')n.textContent=String(text);if(cls)n.className=cls;return n;};
const money=n=>n===null||n===undefined?'Not established':typeof n==='number'?n.toLocaleString('en-CA',{maximumFractionDigits:2}):String(n);
const section=title=>{const s=el('section','','section');s.append(el('h2',title));return s;};
const notice=t=>el('p',t,'notice');
function table(headers,rows,responsive=false){
 const w=el('div','','table-wrap');w.tabIndex=0;w.setAttribute('role','region');w.setAttribute('aria-label','Scrollable lifecycle evidence');
 const t=el('table'),h=el('thead'),head=el('tr'),body=el('tbody');
 for(const title of headers){const c=el('th',title);c.scope='col';head.append(c);}h.append(head);t.append(h,body);
 for(const r of rows){const tr=el('tr');for(const v of r){const c=el('td');c.append(v instanceof Node?v:document.createTextNode(money(v)));tr.append(c);}body.append(tr);}
 if(responsive){
  w.classList.add('treasury-responsive');w.setAttribute('aria-label','Healthcare procurement evidence by reported organization');
  t.setAttribute('role','table');t.querySelectorAll('thead,tbody').forEach(group=>group.setAttribute('role','rowgroup'));
  t.querySelectorAll('tr').forEach(row=>row.setAttribute('role','row'));
  t.querySelectorAll('th').forEach(th=>th.setAttribute('role','columnheader'));
  t.querySelectorAll('tbody tr').forEach(row=>Array.from(row.cells,(cell,i)=>{cell.setAttribute('role',i===0?'rowheader':'cell');cell.dataset.columnLabel=headers[i];}));
 }
 w.append(t);return w;
}
function details(title,obj){const d=el('details');d.append(el('summary',title),el('pre',JSON.stringify(obj,null,2)));return d;}
function link(title,id,s){const a=el('a',title);a.href='#/evidence/'+encodeURIComponent(id)+(s?'?section='+encodeURIComponent(s):'');return a;}
function button(text,fn){const b=el('button',text);b.type='button';b.addEventListener('click',fn);return b;}
export function downloadDossier(obj,filename='halifax-retained-evidence.json'){
 const raw=JSON.stringify(obj,null,2);if(new TextEncoder().encode(raw).length>2_000_000)throw Error('Dossier exceeds the explicit 2 MB export bound');
 const url=URL.createObjectURL(new Blob([raw],{type:'application/json'})),a=el('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function runPanel(title,intro,label,load,render,ctx,exportLabel='Export exact dossier'){
 const s=section(title),status=el('p','Not loaded.','muted'),out=el('div');status.setAttribute('role','status');
 let report=null;
 const exportButton=button(exportLabel,()=>{try{downloadDossier(report);}catch(e){status.textContent=e.message;}});exportButton.disabled=true;
 const run=button(label,async()=>{run.disabled=true;exportButton.disabled=true;report=null;out.replaceChildren();status.textContent='Checking retained evidence…';try{const r=await load(status);if(ctx.signal.aborted)return;render(out,r);report=r;exportButton.disabled=false;status.textContent='Historical evidence dossier checked. No actual payment or action established.';}catch{if(!ctx.signal.aborted){out.replaceChildren();status.textContent='Unavailable or withheld at the selected evidence cutoff. No zero or partial chain substituted.';}}finally{if(!ctx.signal.aborted)run.disabled=false;}});
 const toolbar=el('div','','toolbar');toolbar.append(run,exportButton);s.append(el('p',intro),toolbar,status,out);return {s,status,out,run};
}
export function renderUtilityTrace(out,d){
  const r=d.report;out.append(el('p',r.verifiedContextProjectCount+' of '+r.selectedProjectCount+' selected projects have verified retained decision context covering '+r.verifiedContextMatterLowerBound+' of '+r.reportedMatterReferenceCount+' reported matter references.'));
  out.append(table(['Project','Staff budget (source dollars)','Cumulative cost (source dollars)','Original decision context'],r.rows.map(x=>[x.label,x.staffBudget,x.cumulativeSpent,x.approval.status.replaceAll('_',' ')])));
  for(const row of r.rows){const d=el('details');d.append(el('summary',row.label+' · '+row.projectNumber),el('p',row.approval.note));
   if(row.approval.facts)d.append(table(['Fact ID','Financial stage','Displayed amount','Source','PDF pages'],row.approval.facts.map(f=>[f.id,f.stage,f.displayedAmount,f.sourceId,f.pdfPages.join(', ')])));
   const f=row.approval.fundingSensitivity;
   if(f){
    const box=el('div');box.id='churchill-funding-sensitivity';
    box.append(el('h3','Churchill Drive: conditional historical funding allocation'),el('p','Original approved estimate: '+money(f.approvedEstimatedCost)+' source dollars. Included prior-spend component: '+money(f.priorSpendIncludedAsReported)+' (not an additional funding source).'),notice(f.assumption),table(['Assumed historical allocation','Conditional additional requirement','Increase from reported request'],f.cases.map(c=>[c.label,c.conditionalAdditionalRequirement,c.increaseFromReportedRequest])),el('p','Actual available funding, current funding gap and cost to complete: not established.'),el('p',f.nextAction),link('Inspect original approved funding components and request','churchill','facts'));
    d.append(box);
   }
   d.append(link('Inspect staff project records','water-projects','records'));out.append(d);}
  out.append(notice('Do not sum overlapping approvals or infer an overrun, savings, verified funding, procurement link, payment or final delivery. Missing context is not absence of approval.'));
}
export function utilityPanel(ctx,opts){
 return runPanel('Utility capital lifecycle','Trace exact retained staff project rows to independently reviewed regulatory decision contexts. Other project stages remain unknown.','Verify utility approval trace',()=>utilityDossier(opts),renderUtilityTrace,ctx).s;
}
export function supplierPanel(ctx,opts,inspect){
 const p=section('Supplier investigation'),label=el('select');label.id='lifecycle-supplier';label.disabled=true;const l=el('label','Exact publisher-supplied supplier label');l.htmlFor=label.id;
 const run=runPanel('Verified tender associations','Select a retained exact supplier label. The full retained archive is checked on request; no alias or ownership merger.','Trace selected supplier',async status=>{if(!label.value)throw Error('No label');return supplierDossier(label.value,{...opts,onProgress:(n,m)=>{if(!ctx.signal.aborted)status.textContent='Checking tender shard '+n+' / '+m;}});},(out,r)=>{
  out.append(el('h3',r.label),el('p',r.associationCount+' exact source-row associations; '+r.distinctTenderStrings+' distinct tender strings (not contract count).'),table(['Exact publisher label','Observations'],r.publishers.map(x=>[x.label,x.observations])));
  let page=0;const rows=el('div'),bar=el('div','','toolbar'),prev=button('Previous',()=>{page--;update();}),next=button('Next',()=>{page++;update();}),count=el('span');
  function update(){const max=Math.max(1,Math.ceil(r.links.length/25));prev.disabled=page===0;next.disabled=page===max-1;count.textContent='Page '+(page+1)+' / '+max;rows.replaceChildren(table(['Tender string','Publisher','Reported award date','Raw amount',''],r.links.slice(page*25,page*25+25).map(x=>{const t=x.tender,b=button('Inspect',()=>inspect({entryId:'tenders',section:'records',index:x.tenderIndex,id:t.id,row:t},b));return [t.tenderId,t.publisherEntityLabel,t.dateFields.awarded_date,t.reportedAmount,b];})));}
  bar.append(prev,count,next);out.append(bar,rows,notice('Tender and supplier labels are not executed contracts or payments. Currency, amount basis, legal identity and municipal vendor-payment links remain unqualified.'));update();
 },ctx);
 run.run.disabled=true;p.append(l,label,run.s);
 loadEvidence('suppliers',opts).then(d=>{if(ctx.signal.aborted)return;const names=[...new Set(d.bundle.records.map(r=>r.supplierLabel))].sort();if(names.length!==d.bundle.reviewedLabelCount)throw Error('Label count mismatch');for(const name of names)label.append(new Option(name,name));label.disabled=false;run.run.disabled=false;run.status.textContent=names.length+' exact reviewed labels available.';}).catch(()=>{if(!ctx.signal.aborted)run.status.textContent='Supplier label evidence unavailable.';});
 return p;
}
export function renderYearEndContext(out,r){
 const fmt=x=>x===null?'Not established':BigInt(x).toLocaleString('en-CA');
 const match={forecast_only:'Forecast only',estimate_only:'Estimate only',both:'Both',neither:'Neither',no_exact_comparator:'No exact comparator'};
 const panel=el('div');panel.id='year-end-authorization-context';
 panel.append(el('h3','Year-end provincial authorization · '+r.orderNumber),el('p','Reported additional authorization: '+fmt(r.reportedOrderTotalSourceDollars)+' source dollars; fiscal '+r.fiscalYear+'.'),notice('Historical authorization, not expenditure or available funding. Column I basis is unestablished. Exact numerical matches are investigation leads only.'));
 for(const row of r.rows){const d=el('details');d.append(el('summary',row.label+' · '+fmt(row.additionalAuthorizationSourceDollars)+' authorized'),el('p','Reference: '+fmt(row.referenceSourceDollars)+' source dollars · '+match[row.numericalMatch]),el('p','Earlier estimate: '+fmt(row.estimate?.amountCAD??null)+' CAD; earlier forecast: '+fmt(row.forecast?.amountCAD??null)+' CAD.'),details('Exact source locators and unknown stages',row));panel.append(d);}
 const links=el('p');links.append(link('Inspect order evidence','authorizations','orders[].records'),document.createTextNode(' · '),link('Inspect historical budget cells','province-budget','records'));panel.append(links);out.append(panel);
}
export function renderCurrentAuthorization(out,r){
 const fmt=x=>BigInt(x).toLocaleString('en-CA');
 const panel=el('div');panel.id='current-year-authorization-context';
 panel.append(el('h3','2026–27 provincial authorization · '+r.orderNumber),el('p','Reported additional authorization: '+fmt(r.reportedOrderTotalSourceDollars)+' source dollars. Order dated '+r.orderDate+'.'),el('p',r.matchedReferenceCount+' of '+r.rows.length+' references numerically match March amended estimates. Health and Wellness plus Seniors and Long Term Care: '+fmt(r.healthAndCareAuthorizationSourceDollars)+' source dollars authorized within this order.'),notice('Separate fiscal year; do not add to the year-end order. Column I basis is unestablished. Reference matches do not authenticate account identity or establish available funding, actual expense, payment or delivery. Elections Nova Scotia has no exact comparator.'));
 for(const row of r.rows){const d=el('details');d.append(el('summary',row.label+' · '+fmt(row.additionalAuthorizationSourceDollars)+' authorized'),el('p','Reference: '+fmt(row.referenceSourceDollars)+' source dollars.'),el('p',row.estimate?'March amended estimate: '+fmt(row.estimate.amountCAD)+' CAD'+(row.estimate.labelRelationship==='exact_label'?'.':' (source spelling: '+row.estimate.label+'; not verified legal identity).'):'No exact amended estimate comparator. Next evidence: source-native appropriation account and matched budget reference.'),details('Exact source locators and unknown stages',row));panel.append(d);}
 const links=el('p');links.append(link('Inspect order evidence','authorizations','orders[].records'),document.createTextNode(' · '),link('Inspect historical budget cells','province-budget','records'));panel.append(links);out.append(panel);
}
export function appropriationPanel(ctx,opts){
 return runPanel('Approvals and budget relationships','Inspect existing explicit provincial order, appropriation-purpose and budget-version comparisons. These are separate evidence contexts, not a complete municipal transaction chain.','Verify approval and budget context',()=>appropriationDossier(opts),(out,r)=>{
  if(r.currentContext){
   renderCurrentAuthorization(out,r.currentContext);
   const procurement=runPanel('Healthcare procurement coverage','Check existing reviewed tender observations against the current-year authorization context. The entire retained archive is verified on request.','Verify healthcare procurement coverage',status=>healthcareProcurementContext({...opts,onProgress:(n,m)=>{if(!ctx.signal.aborted)status.textContent='Checking tender shard '+n+' / '+m;}}),(target,p)=>{
    target.append(el('h3','Retained healthcare award observations'),el('p',p.scopedObservationCount+' observations across six exact labels, among '+p.scanned.toLocaleString('en-CA')+' retained observations checked.'),el('p',BigInt(p.healthAndCareAuthorizationSourceDollars).toLocaleString('en-CA')+' source dollars in health and care authorization; no matched contract, payment or delivery established.'),el('p',p.awardTiming.observations+' FY2026–27 award-date observations: '+p.awardTiming.start.before+' reported starts and '+p.awardTiming.close.before+' reported closes before the '+p.awardTiming.orderDate+' authorization. '+p.awardTiming.award.after+' reported awards after that date. Timing does not establish funding.'),el('p',p.tenderGroups.currentAwardObservations+' FY2026–27 award observations across '+p.tenderGroups.distinctGroups+' exact reported organization/tender groups; '+p.tenderGroups.missingCurrentTenderIdentity+' observations without a tender identity. '+p.tenderGroups.allMatchingScopedObservations+' matching observations across the retained scoped archive, including '+p.tenderGroups.otherDatedAwardObservations+' with award dates outside FY2026–27 and '+p.tenderGroups.unknownAwardObservations+' without an award date. '+p.tenderGroups.priorFiscalStartAndClose+' grouped current-year observations started and closed in FY2025–26. These groups are not verified contracts; exact group keys and underlying rows are in the export.'),el('p',p.supplierCoverage?p.supplierCoverage.scoped.withAssociation+' of '+p.supplierCoverage.scoped.observations+' scoped observations have exact retained supplier-label associations; '+p.supplierCoverage.current.withAssociation+' of '+p.supplierCoverage.current.observations+' current fiscal-year award observations and '+p.supplierCoverage.matchingGroups.withAssociation+' of '+p.supplierCoverage.matchingGroups.observations+' observations in matching tender groups. Missing association is not proof of no supplier. These labels are not verified contract counterparties.':'Supplier association coverage unavailable at this cutoff or failed exact verification; procurement observations remain available.'),table(['Exact reported label','Observations','Distinct tender strings','Last reported award','2025–26 award dates','2026–27 award dates'],p.coverage.map(x=>[x.label,x.observations,x.distinctTenderStrings,x.lastAwardDate,x.fy2025_26,x.fy2026_27]),true),notice(p.limitations.join(' ')),link('Investigate retained tender evidence','tenders','records'));
    const a=p.amountEvidence,amountReview=el('details'),list=el('ul');
    amountReview.append(el('summary','Current-year amount evidence requiring clarification'));
    for(const g of a.currentReviewGroups){
     const item=el('li',g.label+' — '+g.tenderId+': '+g.literalReviewCount+' literal review tokens; '+g.unreportedCount+' unreported amount fields.');item.style.overflowWrap='anywhere';list.append(item);
    }
    amountReview.append(list,el('p',a.currentReviewWithoutTenderIdentity+' review observations without an exact tender identity. Individual source row identifiers, raw tokens and shard locations are retained in the dossier.'));
    target.append(el('h4','Can these awards establish contract prices?'),el('p',a.all.literalReviewCount+' of '+a.all.observations+' retained observations have literal amount tokens 0, 1 or 0.01; '+a.current.literalReviewCount+' of '+a.current.observations+' current fiscal-year award observations. Unreported amount fields: '+a.all.unreportedCount+' retained, '+a.current.unreportedCount+' current-year. These are source-token review flags, not proof of prices, placeholders or payments. Other reported amounts are also not verified contract prices.'),amountReview);
    const review=p.decisionReadiness,chronology=el('details'),exceptions=el('ul');
    chronology.append(el('summary','Reported chronology exceptions'));
    for(const row of review.flaggedRows){
     const item=el('li',row.publisherEntityLabel+' — '+(row.tenderId||'Tender identity unavailable')+': reported open '+(row.reportedStartDate||'unknown')+', close '+(row.reportedCloseDate||'unknown')+', award '+(row.reportedAwardDate||'unknown')+'.');item.style.overflowWrap='anywhere';exceptions.append(item);
    }
    chronology.append(exceptions,el('p','Exact observation and source-row identities are included in the dossier. Do not use flagged or incomplete records for unqualified elapsed-time analysis.'));
    target.append(el('h4','Can these dates support procurement timing decisions?'),el('p',review.all.flagged+' of '+review.all.observations+' retained observations have reported date-order exceptions; '+review.current.flagged+' of '+review.current.observations+' current fiscal-year award observations. Incomplete date triples: '+review.all.incomplete+' retained, '+review.current.incomplete+' current-year. These are reported-data exceptions, not evidence of misconduct or verified actual elapsed times.'),chronology);
    const follow=el('div'),leads=review.followupLeads;
    follow.append(el('h4','Which current awards should be investigated first?'),el('p',leads===null?'Supplier associations unavailable; follow-up leads cannot be determined.':leads.length+' current award observations have a single retained supplier label, exact tender identity, complete ordered reported dates and no literal amount review flag. These are investigation leads only, not verified contracts.'));
    if(leads!==null){const list=el('ul');for(const lead of leads){const item=el('li',lead.tenderId+' — '+lead.supplierLabel+' ('+lead.publisherEntityLabel+'); reported award '+lead.reportedAwardDate+'.');item.style.overflowWrap='anywhere';list.append(item);}follow.append(list);}
    follow.append(el('p','Next evidence: executed agreement and amendments, matched funding and invoice/payment records, accepted delivery and measured service outcome. No payment or delivery is established.'));
    target.append(follow);
   },ctx,'Export procurement coverage dossier');
   procurement.s.id='healthcare-procurement-coverage';out.append(procurement.s);
  }else out.append(notice('2026–27 authorization comparison unavailable at this evidence cutoff or failed exact verification.'));
  if(r.yearEndContext)renderYearEndContext(out,r.yearEndContext);else out.append(notice('Year-end budget comparison unavailable at this evidence cutoff or failed exact verification. Original approval context retained.'));
  out.append(el('h3','Supplemental appropriation · '+r.order.orderNumber+' / clause '+r.clause.clause),details('Original source clause and purpose',{clause:r.clause,purpose:r.purpose}),link('Inspect original appropriation records','authorizations','orders[].records'),el('h3','Responsibility order and budget footnote · '+r.governance.sharedSourceIdentifier),el('p',r.governance.connectionMethod),table(['Fiscal label','Budget stage','Displayed value','Unit'],r.governance.budget.observations.map(x=>[x.fiscalYear,x.stage,x.rawValue,x.unit])),link('Inspect original order and budget context','governance','@'),el('h3','Existing comparable fiscal observations'),...r.comparisons.map(x=>details('Exact paired facts · '+x.relationship.id,x)),notice('No provincial appropriation is treated as HRM budget authority or payment. No common vendor/project transaction identifier is established.'));
 },ctx).s;
}
// A concise combined total for the already-verified matched-window report.
// Reject incomplete windows, unsafe scopes and inconsistent prior-period differences.
export function regularTransferSummary(r){
 const require=(v)=>{if(!v)throw Error('Incomplete or incompatible regular transfer windows');};
 require(r?.status==='historical_context_replayed'&&r.realWorldActionAllowed===false&&r.currentHrmAllocation===null&&r.currentHrmRevenue===null&&r.accountingReconciliationEstablished===false&&r.netChtTotal===null&&r.annualizationAllowed===false&&r.actualLedgerPostings?.length===0&&r.currencyExplicitlySpecified===false&&Array.isArray(r.matchedWindows)&&r.matchedWindows.length===12);
 const years=['2023-24','2024-25','2025-26','2026-27'],programs=['CHT','CST','EQ'],ids=new Set();
 const rows=years.map((year,i)=>{
  const amounts={},observationIds={};
  for(const program of programs){
   const cells=r.matchedWindows.filter(x=>x.fiscalYear===year&&x.program===program);require(cells.length===1);const x=cells[0];
   require(x.months?.join(',')==='4,5,6,7,8,9,10'&&x.slots===14&&x.reportedSlots===14&&x.blankSlots===0&&Number.isSafeInteger(x.reportedOnlySum)&&x.reportedOnlySum>0&&Array.isArray(x.observationIds)&&x.observationIds.length===14&&x.observationIds.every(id=>typeof id==='string'&&id.startsWith('federal-transfer-')&&!ids.has(id))&&new Set(x.observationIds).size===14);
   x.observationIds.forEach(id=>ids.add(id));amounts[program]=BigInt(x.reportedOnlySum);observationIds[program]=x.observationIds;
   if(i===0)require(x.priorWindowFiscalYear===null&&x.differenceFromPriorWindow===null);else{const prior=r.matchedWindows.find(y=>y.fiscalYear===years[i-1]&&y.program===program);require(prior&&Number.isSafeInteger(prior.reportedOnlySum)&&Number.isSafeInteger(x.differenceFromPriorWindow)&&amounts[program]-BigInt(prior.reportedOnlySum)===BigInt(x.differenceFromPriorWindow)&&x.priorWindowFiscalYear===years[i-1]);}
  }
  amounts.total=programs.reduce((n,p)=>n+amounts[p],0n);
  return {year,amounts:Object.fromEntries(Object.entries(amounts).map(([p,v])=>[p,String(v)])),observationIds};
 });
 const comparisons=rows.slice(1).map((x,i)=>({year:x.year,priorYear:rows[i].year,changes:Object.fromEntries([...programs,'total'].map(p=>{const prior=BigInt(rows[i].amounts[p]),delta=BigInt(x.amounts[p])-prior,a=delta<0n?-delta:delta,q=(a*10000n+prior/2n)/prior;return [p,{dollars:String(delta),percentHundredths:String(delta<0n?-q:q)}];}))}));
 return {classification:'historical_regular_program_disclosure_not_provincial_receipts',window:'April–October inclusive; 14 reported dates per program per fiscal year',currency:'CAD contextually inferred; source dollars',rows,comparisons,limits:['Primary program columns only; no net CHT or adjustments combined.','No full-year extrapolation, confirmed provincial booking, actual service outcome or municipal allocation.']};
}

// Full-year historical program mapping; never add deductions to primary payments.
export function transferPortfolioContext(budgetDoc,transferDoc,linksDoc){
 const budget=validateBudgetTables(budgetDoc.bundle,budgetDoc.receipt), transfers=validateTransfers(transferDoc.bundle,transferDoc.receipt), links=validateTransferLinks(linksDoc.bundle,linksDoc.receipt,transfers,budget);
 const require=ok=>{if(!ok)throw Error('Incomplete or incompatible historical transfer portfolio');};
 const year='2025-26',programs=['CHT','CST','EQ'];
 const rows=programs.map(program=>{
  const candidates=links.links.filter(l=>l.fiscalYear===year&&l.programCode===program);require(candidates.length===1);
  const l=candidates[0];require(l.budget.stage==='forecast_as_presented_in_addendum'&&l.budget.sourceLocator.columnIndex===1&&l.payments.paymentDateCount===24);
  const forecast=BigInt(l.comparison.scaledBudgetNumber),payment=BigInt(l.comparison.reportedPrimaryPaymentSum);
  return {program,forecast:String(forecast),primaryDisclosure:String(payment),arithmeticDifference:String(payment-forecast),linkId:l.id,budgetObservationId:l.budget.observationId,paymentObservationIds:l.payments.observationIds};
 });
 const sum=key=>rows.reduce((a,r)=>a+BigInt(r[key]),0n);
 const adjustments=['CHT_DEDUCTION','CHT_REIMBURSEMENT'].map(program=>{
  const cells=transfers.records.filter(r=>r.fiscalYear===year&&r.programCode===program);
  // A blank or absent cell is not zero; only total the exact reported rows if complete.
  const present=cells.filter(r=>r.presence==='present');
  require(cells.every(r=>r.paymentDate.startsWith('2026-03-')));
  return {program,sourceSlots:cells.length,presentSlots:present.length,reportedColumnSum:cells.length===2&&present.length===2?String(present.reduce((n,r)=>n+BigInt(r.rawValue),0n)):null,observations:cells.map(r=>({id:r.id,date:r.paymentDate,presence:r.presence,rawValue:r.rawValue}))};
 });
 const evidence=[budgetDoc,transferDoc,linksDoc].map(d=>({projectionId:d.entry.id,artifactSha256:d.artifactSha256,receiptSha256:d.receiptSha256,reviewId:d.receipt.evidenceId}));
 return {classification:'historical_program_portfolio_arithmetic_not_accounting_reconciliation',year,rows,totals:{forecast:String(sum('forecast')),primaryDisclosure:String(sum('primaryDisclosure')),arithmeticDifference:String(sum('arithmeticDifference'))},adjustments,evidence,netChtTotal:null,actualProvincialReceipts:null,accountingReconciliationEstablished:false,limits:'Historical forecast printed in the March addendum, not an audited actual or current forecast. Federal primary-column disclosures are cash context, contextual CAD. Differences are arithmetic only, not missing money, additional revenue or forecast error. Deduction and reimbursement columns remain separate; no net CHT or causal explanation established.'};
}

export function matchedTransferPanel(ctx,opts){
 return runPanel('Matched April–October funding windows',isStatic()?'Inspect the historical comparison generated by the existing Python engine at build time, rechecking its exact public evidence. These are federal-to-provincial disclosures, never municipal revenue.':'Replay the independently tested historical transfer comparison using the existing local Python engine. These are federal-to-provincial disclosures, never municipal revenue.',isStatic()?'Verify matched funding windows':'Replay matched funding windows',async()=>{
  const withSummary=async r=>{let regularProgramSummary=null,portfolioContext=null;try{regularProgramSummary=regularTransferSummary(r);}catch{}
   try{if(regularProgramSummary){const docs=await Promise.all(['province-budget','federal-transfers','transfer-links'].map(id=>loadEvidence(id,opts)));portfolioContext=transferPortfolioContext(...docs);}}catch{}
   return {...r,regularProgramSummary,portfolioContext};};
  if(isStatic())return withSummary(await loadPublishedTransfer(opts));
  const url=new URL('api/transfer-context',import.meta.url);url.searchParams.set('cutoff',ctx.cutoff);
  const response=await fetch(url,{signal:ctx.signal,redirect:'error'});if(!response.ok)throw Error('Local report unavailable');
  const r=await response.json();if(r.status!=='historical_context_replayed'||r.realWorldActionAllowed!==false||r.currentHrmAllocation!==null||r.actualLedgerPostings.length!==0)throw Error('Withheld or unsafe report');return withSummary(r);
 },(out,r)=>{
  const m=r.regularProgramSummary;
  if(m){const last=m.rows.at(-1),change=m.comparisons.at(-1).changes.total,fmt=v=>BigInt(v).toLocaleString('en-CA'),pct=v=>{const n=BigInt(v),a=n<0n?-n:n;return (n<0n?'-':n>0n?'+':'')+String(a/100n)+'.'+String(a%100n).padStart(2,'0')+'%';};
   out.append(el('h3','Combined regular federal transfer disclosures'),el('p',last.year+' April–October: '+fmt(last.amounts.total)+' source dollars (contextual CAD); '+fmt(change.dollars)+' change ('+pct(change.percentHundredths)+') versus the same prior-year window.'),notice(m.limits.join(' ')));
   const d=el('details');d.append(el('summary','Combined amounts and annual changes'),table(['Fiscal year','Combined source dollars','Change vs same prior window','Change %'],m.rows.map((x,i)=>[x.year,fmt(x.amounts.total),i?fmt(m.comparisons[i-1].changes.total.dollars):null,i?pct(m.comparisons[i-1].changes.total.percentHundredths):null])));out.append(d);
  }else out.append(notice('Combined regular-program comparison unavailable; individual reported source windows remain below.'));
  const p=r.portfolioContext;
  if(p){const d=el('details'),fmt=v=>v===null?null:BigInt(v).toLocaleString('en-CA');d.append(el('summary','Historical full-year forecast and payment context · '+p.year),notice(p.limits),el('p','Combined arithmetic difference: '+fmt(p.totals.arithmeticDifference)+' contextual CAD. Not reconciled provincial revenue.'),table(['Program','Historical forecast (CAD)','Regular disclosure (source dollars)','Arithmetic difference'],[...p.rows.map(x=>[({CHT:'Canada Health Transfer (CHT)',CST:'Canada Social Transfer (CST)',EQ:'Equalization (EQ)'})[x.program]??x.program,fmt(x.forecast),fmt(x.primaryDisclosure),fmt(x.arithmeticDifference)]),['Combined',fmt(p.totals.forecast),fmt(p.totals.primaryDisclosure),fmt(p.totals.arithmeticDifference)]]),el('h3','Separate March health-transfer source columns'),table(['Source column','Reported slots','Reported column sum (source dollars)'],p.adjustments.map(x=>[x.program,x.presentSlots+' / '+x.sourceSlots,fmt(x.reportedColumnSum)])));const links=el('ul');for(const a of [link('Inspect reviewed program relationships','transfer-links','links'),link('Inspect original budget cells','province-budget','records'),link('Inspect original federal observations','federal-transfers','records')]){const li=el('li');li.append(a);links.append(li);}d.append(el('h3','Supporting evidence'),links);out.append(d);}
  out.append(table(['Fiscal year','Program','Reported April–October sum (source dollars)','Source slots','Difference from prior window'],r.matchedWindows.map(x=>[x.fiscalYear,x.program,x.reportedOnlySum,x.reportedSlots,x.differenceFromPriorWindow])),notice('Equal calendar windows do not establish cash-to-accrual reconciliation or annualized funding. October may include prior-year adjustments. No HRM allocation or causal effect.'),details('Complete replay evidence and limits',r));
 },ctx).s;
}
