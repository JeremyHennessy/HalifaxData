import {departmentalBudgetBridge,provincialFiscalVariance,provincialRevenueBridge,continuingCareAuthorityContext,continuingCareQueueScenario,continuingCareQueueTarget} from '../app/budget-tables.js';
import {CATALOG,DOMAINS,entry} from './catalog.js';
import {collegeRevenueDecision,collegeLiquidityDecision} from '../app/institution.js';
import {loadEvidence,available,recordsFor,recordTitle,recordId,preview,matching,searchEvidence,linkedTender,tenderScan,loadResponsibilityIndex,loadResearch,loadAutonomousExperiment,loadLongitudinalExperiment,loadPopulationHistory,loadCitywideExperiment,loadPopulationBenchmark,loadCitywideFrontier,loadCitywideTrajectory,loadSourceOperations,loadOperatingAgenda,loadOperatingWorld,loadMatchedAuthority,loadLinkedGovernment,loadEvidenceCheckins,loadLibraryEvidence,loadReportedEntities,loadHousingSpaContext,loadBudgetApprovalContext,loadCommunityWellbeingContext,loadHomelessnessCountContext,loadSupportiveHousingContext,loadPlanningRequirementsContext,loadDevelopmentPipelineContext,loadPlanningDecisionReview,loadBuildingPermitContext,loadPairedGovernment,loadHousingConstructionContext,loadHousingTransitAccessContext,loadLabourMarketContext,loadGovernmentContinuation,loadUtilityRateContext,loadDevelopmentValueContext,loadPriceIndexContext,loadOperatingReassessment,loadCouncilIntelligenceLeads,loadBudgetDirectionContext,fiscalOptions,illustrativeBill,loadAdaptiveSignalContext,signalBreakEven,loadCouncilDecisionBriefs,loadEngagementCalendar,engagementNoticeStatus,loadTransitDraftBudget,transitDraftStress,transitDraftIncrementRisk,transitReliabilityBenchmark,loadMillCoveContext,millCoveFundingCase,loadMarketStockContext,loadEngagementFollowup,engagementFollowupStatus,loadConstructionPriceContext,constructionCostBridge,loadCouncilCapitalDocket,loadUtilityTrafficNotices,utilityTrafficNoticeStatus,loadBudgetCalendarContext,budgetCalendarStatus,loadMunicipalRoadAdvisory,municipalRoadAdvisoryStatus,serviceBenefitLedger,loadProvincialAffordability,loadNovemberLabourRelease,capitalLifecycleOptions,loadProvincialBudgetEngagement,loadWindsorExchangeContext,loadRobieCorridorReadiness,robieCostEffectiveness,auditRemediationPlan,capitalAuditFollowup,transitRevenueDecisionSlice,loadExecutiveAgenda,loadSchoolTravelResearch,loadHerringCoveDecision,provincialFiscalStress,provincialRepeatedPressure,provincialBudgetProtection,provincialStressedBudgetProtection,provincialBudgetResponseLimits,provincialBudgetFirstYearResponse,historicalOffloadBounds,ambulanceFeeControl,offloadResourceFeasibility} from './evidence.js';
import {cents,compareAssessmentAlternatives,evaluateMatchedSchoolTravel} from '../government/model.js';
import {operatingChecks,operatingHistory,operatingExpenditureBridge,operatingRevenueBridge,municipalTransferStress,winterReportReadiness} from '../government/operations-model.js';
import {loadProcurement} from '../government/procurement-model.js';
import {loadFunding} from '../government/funding-model.js';
import {cyclePanel} from './policy-cycle.js';
import {recordDossier,utilityDossier} from './lifecycle-model.js';
import {utilityPanel,renderUtilityTrace,supplierPanel,appropriationPanel,matchedTransferPanel,downloadDossier} from './lifecycle.js';

const $=id=>document.getElementById(id);
const root=$('content');
const fetcher=(path,options)=>fetch(new URL('../'+path,document.baseURI),{...options,redirect:'error'});
const nav=[['briefing','Briefing'],['territory','Territory'],['services','Services'],['money','Treasury'],['delivery','Delivery'],['investigate','Investigate'],['policy','Government'],['assurance','Assurance']];
let controller,version=0,inspectorVersion=0,returnFocus=null;
const num=v=>v===null||v===undefined?'Unknown':typeof v==='number'?v.toLocaleString('en-CA'):String(v);
const money=v=>new Intl.NumberFormat('en-CA',{style:'currency',currency:'CAD'}).format(v/100);
function el(tag,text='',cls=''){const n=document.createElement(tag);if(text!=='')n.textContent=String(text);if(cls)n.className=cls;return n;}
function append(parent,...nodes){parent.append(...nodes.filter(Boolean));return parent;}
function link(text,path){const a=el('a',text);a.href='#/'+path;return a;}
function button(text,fn,cls=''){const b=el('button',text,cls);b.type='button';b.addEventListener('click',fn);return b;}
function note(text){return el('p',text,'notice');}
function tag(text,kind='historical'){return el('span',text,'tag '+kind);}
function head(label,title,description){const n=el('div','','page-head'),left=el('div');append(left,el('p',label,'eyebrow'),el('h1',title),el('p',description));return append(n,left);}
function section(title,meta=''){const n=el('section','','section'),h=el('div','','section-title');append(h,el('h2',title),meta?el('span',meta):null);return append(n,h);}
function table(headers,rows){const w=el('div','','table-wrap');w.tabIndex=0;w.setAttribute('role','region');w.setAttribute('aria-label','Scrollable evidence table');const t=el('table'),h=el('thead'),tr=el('tr');for(const x of headers){const th=el('th',x);th.scope='col';tr.append(th);}h.append(tr);const b=el('tbody');for(const r of rows){const row=el('tr');for(const v of r){const td=el('td');td.append(v instanceof Node?v:document.createTextNode(num(v)));row.append(td);}b.append(row);}return append(w,append(t,h,b));}
function field(label,input){const d=el('div','','field'),l=el('label',label);l.htmlFor=input.id;return append(d,l,input);}
function input(id,type,value='',max){const n=el('input');n.id=id;n.type=type;n.value=value;if(max!==undefined)n.max=max;return n;}
function select(id,options){const s=el('select');s.id=id;for(const [v,l] of options)s.append(new Option(l,v));return s;}
function status(text=''){const n=el('p',text,'muted');n.setAttribute('role','status');return n;}
function scopePanel(node,scope){node.dataset.world=scope;return node;}
function context(ctx){return {cutoff:ctx.cutoff,signal:ctx.signal,fetcher};}
function active(ctx){return !ctx.signal.aborted&&ctx.version===version;}
function go(route){location.hash='#/'+route;}
function docPath(id,section){return 'evidence/'+encodeURIComponent(id)+(section?'?section='+encodeURIComponent(section):'');}
function clearInspector(restore=false){inspectorVersion++;$('inspector').hidden=true;$('layout').classList.remove('inspecting');$('inspector-content').replaceChildren();if(restore&&returnFocus?.isConnected)returnFocus.focus();returnFocus=null;}
$('close-inspector').addEventListener('click',()=>clearInspector(true));
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('inspector').hidden){e.preventDefault();clearInspector(true);}});
function disclose(title,obj){const d=el('details');append(d,el('summary',title),el('pre',JSON.stringify(obj,null,2)));return d;}
function fields(row){const d=el('dl','','field-list');for(const [key,v] of Object.entries(row??{})){if(typeof v==='object'&&v!==null)continue;append(d,el('dt',key),el('dd',v===null?'Unknown / not reported':String(v)));}return d;}
async function inspect(ctx,hit,opener){
 const token=++inspectorVersion;returnFocus=opener??document.activeElement;$('inspector').hidden=false;$('layout').classList.add('inspecting');const pane=$('inspector-content');pane.replaceChildren(status('Checking exact record provenance…'));$('close-inspector').focus();
 try{
  const d=await loadEvidence(hit.entryId,context(ctx));if(token!==inspectorVersion||!active(ctx))return;
  const title=recordTitle(hit.row,hit.index);pane.replaceChildren(el('p',d.entry.title,'eyebrow'),el('h2',title),tag('Reviewed historical evidence'),el('p','Section: '+hit.section+' · '+hit.id,'mono'),fields(hit.row));
  for(const [k,v] of Object.entries(hit.row??{}))if(v!==null&&typeof v==='object')pane.append(disclose(k,v));
  const metadata=Object.fromEntries(Object.entries(d.bundle).filter(([k,v])=>!Array.isArray(v)&&k!=='records'));
  pane.append(disclose('Source context and limits',metadata),disclose('Exact retained review receipt',d.receipt),el('p','Artifact SHA-256: '+d.artifactSha256,'mono'),el('p','Review SHA-256: '+d.receiptSha256,'mono'),link('Browse this projection',docPath(hit.entryId,hit.section)));
  if(d.entry.sections.includes(hit.section)&&hit.section!=='receipt context'){
   const exportStatus=status(),exp=button('Export verified record',async()=>{exp.disabled=true;exportStatus.textContent='Rechecking exact record membership…';try{const report=await recordDossier(hit,context(ctx));if(token===inspectorVersion&&active(ctx)){downloadDossier(report);exportStatus.textContent='Exact historical record exported.';}}catch{if(token===inspectorVersion&&active(ctx))exportStatus.textContent='Export unavailable; record identity could not be verified.';}finally{exp.disabled=false;}});pane.append(exp,exportStatus);
  }
  if(hit.entryId==='suppliers'){
   const s=status(),b=button('Find exact linked tender',async()=>{b.disabled=true;s.textContent='Scanning retained tender partitions…';try{const r=await linkedTender(hit.row,context(ctx));if(token!==inspectorVersion||!active(ctx))return;if(!r){s.textContent='Exact paired observation and source row not found; no identity inferred.';return;}await inspect(ctx,{entryId:'tenders',section:'records',id:r.id,row:r,index:0},opener);}catch{if(token===inspectorVersion)s.textContent='Link unavailable; archive verification failed.';}finally{b.disabled=false;}});pane.append(b,s);
  }
  if(hit.entryId==='water-projects'){
   const rel={'300002718':'cowie','300003121':'churchill','300003356':'akerley'}[hit.row.projectNumberAsReported];if(rel)pane.append(el('h3','Retained exact-project context'),link(entry(rel).title,docPath(rel,'facts')));
  }
 }catch{if(token===inspectorVersion&&active(ctx))pane.replaceChildren(note('Record provenance could not be verified.'));}
}
function resultRows(ctx,items,container,{label='records',total=items.length,pageSize=25,offset=0}={}){
 let page=0;
 const update=()=>{const max=Math.max(1,Math.ceil(items.length/pageSize)),slice=items.slice(page*pageSize,(page+1)*pageSize),bar=el('div','','pagebar'),controls=el('div'),prev=button('Previous',()=>{page--;update();}),next=button('Next',()=>{page++;update();});prev.disabled=page===0;next.disabled=page+1>=max;append(controls,prev,next);append(bar,el('span',num(total)+' '+label+' · '+(items.length?'showing '+num(offset+page*pageSize+1)+'–'+num(offset+page*pageSize+slice.length)+' · page '+(page+1)+' of '+max+' in this block':'no results in this block')),controls);
  const rows=slice.map(h=>{const b=button('Inspect',()=>inspect(ctx,h,b));return [recordTitle(h.row,h.index),entry(h.entryId).title+' / '+h.section,preview(h.row),b];});
  container.replaceChildren(bar,items.length?table(['Record','Evidence section','Source fields',''],rows):el('p','No matching retained records in this selection.','muted'));
 };update();
}
function directory(ctx,domain){
 const s=section('Evidence paths','Open and inspect records inside the workbench');
 for(const e of CATALOG.filter(x=>!domain||x.domain===domain)){
  const d=el('div','','entry'),left=el('div');append(left,el('strong',e.title),el('p',e.id+' · reviewed '+e.reviewedOn+' · '+e.sections.length+' record section(s)'));
  d.append(left,available(e,ctx.cutoff)?link('Open records',docPath(e.id)):tag('Withheld','unknown'));s.append(d);
 }
 return s;
}
// One verified history per active briefing render; linked periods never replace the original detailed archive.
const commandHistories=new WeakMap();
function commandHistory(ctx){
 if(!commandHistories.has(ctx))commandHistories.set(ctx,(async()=>{
  const world=await loadOperatingWorld(context(ctx));let matched=null,linked=null,paired=null,progression=null,transitAlternative=null,transitFeedback=null,transitMargin=null,serviceRecovery=null,coordinatedRecovery=null,correctiveRecovery=null,eighthExecution=null;
  if(ctx.cutoff>='2026-12-03')try{matched=await loadMatchedAuthority(context(ctx),world);linked=await loadLinkedGovernment(context(ctx),matched);}catch{if(!active(ctx))throw Error('Inactive government history');}
  if(linked)try{({paired,progression,transitAlternative,transitFeedback,transitMargin,serviceRecovery,coordinatedRecovery,correctiveRecovery,eighthExecution}=await loadGovernmentContinuation(context(ctx),linked));}catch{if(!active(ctx))throw Error('Inactive government history');}
  return {world,matched,linked,paired,progression,transitAlternative,transitFeedback,transitMargin,serviceRecovery,coordinatedRecovery,correctiveRecovery,eighthExecution};
 })());
 return commandHistories.get(ctx);
}
async function nativeHistory(ctx){
 const {world,linked,paired,progression}=await commandHistory(ctx);
 return {...world,periods:[...world.periods,...(linked?.periodDetails.map(x=>x.realistic)??[]),...(paired?[paired.periodDetails.realistic]:[]),...(progression?[progression.periodDetails.realistic]:[])],originalPeriodCount:world.periods.length,linkedProof:linked??null,pairedProof:paired??null,progressionProof:progression??null};
}
function periodProof(history,p){
 if(p.period===7&&history.progressionProof){const q=history.progressionProof;return {classification:'Atomically executed matched synthetic progression',projectionId:q.projectionId,resultId:q.resultId,receiptSha256:q.receiptSha256,execution:q.execution,pairedRecordId:p.pairedRecordId};}
 if(p.period===6&&history.pairedProof){const q=history.pairedProof;return {classification:'Atomically executed paired synthetic successor',projectionId:q.projectionId,resultId:q.resultId,receiptSha256:q.receiptSha256,execution:q.execution,pairedRecordId:p.pairedRecordId};}
 return p.period>history.originalPeriodCount?{classification:'Semantically replayed linked successor detail',projectionId:history.linkedProof.projectionId,resultId:history.linkedProof.resultId,receiptSha256:history.linkedProof.receiptSha256,execution:history.linkedProof.execution}:{classification:'Original exact retained period archive',projectionId:history.projectionId,archiveCommit:history.archiveCommit,manifestSha256:history.manifestSha256,execution:history.execution};
}
function historyProof(history){
 return {progression:history.progressionProof?periodProof(history,history.periods.find(p=>p.period===7)):null,paired:history.pairedProof?periodProof(history,history.periods.find(p=>p.period===6)):null,original:{projectionId:history.projectionId,archiveCommit:history.archiveCommit,manifestSha256:history.manifestSha256,execution:history.execution},linked:history.linkedProof?{projectionId:history.linkedProof.projectionId,resultId:history.linkedProof.resultId,receiptSha256:history.linkedProof.receiptSha256,execution:history.linkedProof.execution}:null};
}
async function commandOverview(ctx){
 const host=section('City conditions and government activity','Use the shared city perspective above');host.id='command-overview';root.append(host);
 const loading=status('Checking dated city evidence and retained simulated operations…');host.append(loading);
 const [population,housing,transit,facilities,world,budget,community,homelessness,labour,novemberLabour]=await Promise.allSettled([loadPopulationHistory(context(ctx)),loadHousingSpaContext(context(ctx)),loadEvidence('transit',context(ctx)),loadEvidence('facilities',context(ctx)),commandHistory(ctx),loadBudgetApprovalContext(context(ctx)),loadCommunityWellbeingContext(context(ctx)),loadHomelessnessCountContext(context(ctx)),loadLabourMarketContext(context(ctx)),loadNovemberLabourRelease(context(ctx))]);
 if(!active(ctx))return;
 loading.remove();
 const pv=population.status==='fulfilled'?population.value.latestEstimate:null;
 const h=housing.status==='fulfilled'?housing.value.record.proposal.facts.find(f=>f.measure==='units_approved_to_advance'):null;
 const t=transit.status==='fulfilled'?transit.value.bundle.reliabilityContext.currentYearTarget:null;
 const f=facilities.status==='fulfilled'?facilities.value.bundle.groups.find(g=>g.id==='never-assessed'):null;
 const history=world.status==='fulfilled'?world.value:null,w=history?.world,linked=history?.linked,paired=history?.paired,progression=history?.progression,latest=progression?{period:progression.result.period,...progression.result.worlds}:paired?{period:paired.result.period,...paired.result.worlds}:linked?.result.periods.at(-1);
 const p=latest?{period:latest.period,closingState:latest.realistic.closingState,simulatedBudget:latest.realistic.budget}:w?.periods.at(-1),c=p?.closingState.core,periodCount=latest?latest.period:w?.periods.length;
 const linkedPath=latest?'policy?matchedPeriod='+latest.period:null;
 const b=budget.status==='fulfilled'?budget.value.record.proposal:null,operating=b?.facts.find(f=>f.measure==='operating-budget');
 const communityFacts=community.status==='fulfilled'?community.value.record.proposal.facts:[],rentRatio=communityFacts.find(f=>f.measure==='average-rent-income-ratio'&&f.year===2025),lowLife=communityFacts.find(f=>f.measure==='low-life-satisfaction'&&f.year===2026);
 const pit=homelessness.status==='fulfilled'?homelessness.value.record.proposal.facts.at(-1):null;
 const labourRate=labour.status==='fulfilled'?labour.value.record.proposal.facts.find(x=>x.key==='oct-rate'):null;
 const novemberRate=novemberLabour.status==='fulfilled'?novemberLabour.value?.record.facts.find(x=>x.id==='unemployment_rate'):null;
 const rateTenths=novemberRate?.november??labourRate?.displayedValue??null;
 const rateContext=novemberRate?'November 2026 · Halifax CMA · three-month seasonally adjusted estimate; not current HRM unemployment':labourRate?'October 2026 · Halifax and East Hants CMA · three-month seasonally adjusted estimate; not current HRM unemployment'+(ctx.cutoff>='2026-12-04'?' · November update unavailable':''):'Reported labour estimates unavailable at selected cutoff';
 const observed=[
  ['Population',pv?num(pv.persons):'Unknown',pv?'Annual population estimate · '+pv.referenceDate+' · HRM 2021 CSD geography':'Qualified annual estimate unavailable','territory',pv?'Estimated':'Unknown'],
  ['Housing programme',h?num(h.value):'Unknown',h?'Proposed dwellings approved to advance · '+h.referenceDate+' · not completed housing stock':'Qualified historical programme evidence unavailable','services?department=planning',h?'Historical':'Unknown'],
  ['Transit reliability',t?t.actualPercent+'% / '+t.percent+'%':'Unknown',t?('2024/25 reported result / target · '+(Number.isFinite(t.actualPercent)&&Number.isFinite(t.percent)?(t.actualPercent===t.percent?'Met target. ':num(Math.abs(t.actualPercent-t.percent))+' percentage points '+(t.actualPercent<t.percent?'below':'above')+' target. '):'')+'Current performance unknown; not current reliability'):'Qualified historical service report unavailable','services?department=mobility',t?'Historical':'Unknown'],
  ['Municipal finances',operating?b.sourceCurrencySymbol+operating.displayedValue+' '+operating.unit:'Unknown',operating?'2026/27 original operating budget as reported · planned spending, not actual spending or current audited balance':'Current audited financial position is not qualified. Historical financial evidence is available in Treasury.','money',operating?'Historical':'Unknown'],
  ['Public buildings',f?num(f.count):'Unknown',f?'Buildings reported as never assessed in an earlier audit · current condition unknown':'Qualified historical audit cohort unavailable','services?department=works',f?'Historical':'Unknown'],
  ['Rental affordability',rentRatio?(rentRatio.tenths/10).toFixed(1)+'%':'Unknown',rentRatio?'2025 ratio of average rent to average after-tax household income · Halifax Index · geography as reported':'Published affordability ratio unavailable','services?department=planning',rentRatio?'Historical':'Unknown'],
  ['Community well-being',lowLife?(lowLife.tenths/10).toFixed(1)+'%':'Unknown',lowLife?'2026 City Matters respondents rating life satisfaction 0–4 · not population prevalence':'Published survey context unavailable','services?department=wellbeing',lowLife?'Historical':'Unknown'],
  ['Homelessness count',pit?num(pit.count):'Unknown',pit?'Minimum people enumerated on '+pit.countDate+' · not current population or total housing need':'Published count unavailable','services?department=planning',pit?'Historical':'Unknown'],
  ['Unemployment rate',rateTenths===null?'Unknown':(rateTenths/10).toFixed(1)+'%',rateContext,'services?department=economy',rateTenths===null?'Unknown':'Estimated']
 ];
 const simulated=[
  ['Government operating period',p?String(p.period)+' / '+periodCount:'Unknown',latest?'Realistic authority · latest verified linked period; not elapsed real time':p?'Original retained realistic history; linked continuation unavailable at this cutoff or failed verification':'No retained simulated period available',linkedPath??'policy',p?'Simulated':'Unknown'],
  ['Housing workload remaining',c?num(c.housingEligible):'Unknown','Eligible units remaining in the experiment; not actual housing need',linkedPath??'services?department=planning',c?'Simulated':'Unknown'],
  ['Transit service equivalents',c?num(c.transitOnTime)+' / '+num(w.registeredAssumptions.coreProfile.mobility.observations):'Unknown','Modeled on-time equivalents / assumed observations',linkedPath??'services?department=mobility',c?'Simulated':'Unknown'],
  ['Government allocations',p?money(p.simulatedBudget.allocatedCents):'Unknown','Hypothetical allocation; no public funds spent',linkedPath??'money',p?'Simulated':'Unknown'],
  ['Facility assessments remaining',c?num(c.facilityRemaining):'Unknown','Buildings remaining in the modeled assessment programme; not actual backlog',linkedPath??'services?department=works',c?'Simulated':'Unknown']
 ];
 const picker=$('command-perspective');
 const panel=el('div');panel.id='command-perspective-content';
 host.append(panel);
 const actionLabels={'Population':'View population history','Housing programme':'View housing and planning','Transit reliability':'View transit performance','Municipal finances':'View municipal finances','Public buildings':'View public works','Rental affordability':'View housing affordability','Community well-being':'View community well-being','Homelessness count':'View housing and homelessness','Unemployment rate':'View labour market','Government operating period':'View government decisions','Housing workload remaining':'View modeled housing work','Transit service equivalents':'View modeled transit results','Government allocations':'View hypothetical spending','Facility assessments remaining':'View modeled facility work'};
 const card=([label,value,description,path,classification])=>{
  const metric=el('strong',value,'command-value');
  if(/^\$[\d,]+(?:\.\d+)?$/.test(value))metric.classList.add('command-money');
  if(/^[\d,]+%? \/ [\d,]+%?$/.test(value))metric.classList.add('command-ratio');
  return append(el('article','','command-card'),tag(classification,classification==='Simulated'?'synthetic':classification==='Unknown'?'unknown':'historical'),el('h3',label),metric,el('p',description),link(actionLabels[label]??'View details',path));
 };
 const group=(title,items)=>append(el('div','','command-group'),el('h3',title),append(el('div','','command-grid'),...items.map(card)));
 const render=()=>{
  const mode=picker.value;
  if(mode==='real')panel.replaceChildren(group('Real Halifax · latest qualified historical evidence',observed));
  else if(mode==='ai')panel.replaceChildren(group('AI Halifax · retained hypothetical government',simulated));
  else {
   const real=group('Real Halifax',observed),ai=group('AI Halifax',simulated);
   const realHeading=real.firstElementChild,aiHeading=ai.firstElementChild;
   realHeading.id='command-real-heading';aiHeading.id='command-ai-heading';
   realHeading.tabIndex=-1;aiHeading.tabIndex=-1;
   const jump=target=>{target.focus({preventScroll:true});target.scrollIntoView({block:'start',behavior:'instant'});};
   const toAI=button('Jump to AI Halifax',()=>jump(aiHeading),'command-jump'),toReal=button('Back to Real Halifax',()=>jump(realHeading),'command-jump');
   toAI.setAttribute('aria-controls',aiHeading.id);toReal.setAttribute('aria-controls',realHeading.id);
   realHeading.after(toAI);aiHeading.after(toReal);
   panel.replaceChildren(note('These measures have different scopes, baselines or accounting periods. They are shown for context only; no numerical difference or policy effect is calculated.'),append(el('div','','command-comparison'),real,ai));
  }
 };
 picker.addEventListener('change',render,{signal:ctx.signal});render();
}
async function recentEvidenceDevelopments(ctx,target=root){
 const host=section('Recent evidence developments','Latest retained operating receipts, not a live incident feed');host.id='command-evidence-developments';target.append(host);
 try{
  const h=await loadEvidenceCheckins(context(ctx));if(!active(ctx))return;
  const latest=h.records.at(-1);
  if(!latest){host.append(note('No archived evidence check-ins available at selected cutoff.'));return;}
  const b=latest.body;
  const labels={initial_retained_evidence_checkpoint:'Initial evidence checkpoint',retained_evidence_changed:'Retained evidence changed',source_or_agenda_changed:'Source status or agenda changed',no_change_in_retained_evidence_or_source_status:'No retained evidence or source status change'};
  host.append(el('h3',labels[b.status]),el('p','Latest archived check-in #'+num(b.sequence)+' · '+b.observedAt+' · '+b.workflowEvent+' trigger'),
   table(['Recorded activity','Result'],[['New source requests',num(b.sourceRequestsDuringCheck)],['New observations admitted',num(b.observationsAdmittedDuringCheck)],['Policy adoption','None']]));
  const changed=h.records.slice().reverse().find(r=>r.body.changes&&Object.values(r.body.changes).some(Boolean));
  if(changed){
   const c=changed.body,prior=h.records.find(r=>r.receiptId===c.previousReceiptId);
   host.append(el('h3','Latest recorded material change · #'+num(c.sequence)),el('p',c.observedAt),
    table(['Evidence dimension','Change'],[['Retained evidence',c.changes.retainedEvidence?'Changed':'Unchanged'],['Source status',c.changes.sourceStatus?'Changed':'Unchanged'],['Evidence agenda',c.changes.agenda?'Changed':'Unchanged']]));
   if(prior&&c.changes.retainedEvidence)host.append(el('p','Retained evidence components: '+num(prior.body.checkpoint.evidenceComponentCount)+' → '+num(c.checkpoint.evidenceComponentCount)+'.'));
   if(prior&&c.changes.sourceStatus&&!c.changes.retainedEvidence)host.append(el('p','Retained evidence components unchanged: '+num(c.checkpoint.evidenceComponentCount)+'.'));
   const evidenceChange=h.records.slice().reverse().find(r=>r.body.changes?.retainedEvidence);if(evidenceChange&&evidenceChange.receiptId!==changed.receiptId){const before=h.records.find(r=>r.receiptId===evidenceChange.body.previousReceiptId);if(before)host.append(el('p','Most recent retained evidence increase · #'+num(evidenceChange.body.sequence)+': '+num(before.body.checkpoint.evidenceComponentCount)+' → '+num(evidenceChange.body.checkpoint.evidenceComponentCount)+'.'));}
  }else host.append(el('p','No change after the initial checkpoint is recorded at this cutoff.'));
  host.append(note('This is archived evidence processing, not newly collected city observations, actual municipal developments or government policy implementation. '+num(h.scheduledCount)+' archived schedule-triggered check-in(s).'),link('Inspect operating receipt history','assurance'));
 }catch{if(active(ctx))host.append(note('Archived evidence developments unavailable or verification failed.'));}
}
function operatingReassessmentPanel(ctx){
 const s=section('Government reassessment','Recorded candidate operation, not a recurring government decision');s.id='operating-reassessment';
 loadOperatingReassessment(context(ctx)).then(r=>{
  if(!active(ctx))return;
  const p=r.receipt.review.body;
  s.append(tag('Archived candidate workflow · no adoption','synthetic'),
   el('h3','New evidence retained; government state unchanged'),
   el('p','Reviewed '+p.observedAt+' · after simulated period '+p.parent.period+'.'),
   table(['Review measure','Recorded result'],[['Retained evidence components',num(p.retainedCheckpoint.evidenceComponentCount)+' → '+num(p.currentCheckpoint.evidenceComponentCount)],['Model-facing components',num(p.frozenModelFacingComponentCount)+' → '+num(p.currentModelFacingComponentCount)],['New simulated periods',num(p.newSimulatedPeriods)],['New source requests',num(p.sourceRequestsDuringReview)],['Policy adoption','None']]),
   el('p','Next action: retain the current government state and qualify decision inputs.'),
   note('This was a pull-request workflow, not a scheduled government cycle. Evidence component counts are not newly acquired city observations or calibrated model parameters. No real or simulated policy was adopted during the review.'),
   append(el('div','','toolbar'),link('Government history','policy?matchedPeriod=7'),link('Evidence and operational readiness','assurance')),
   disclose('Exact archived reassessment provenance',{receipt:r.receipt,receiptSha256:r.receiptSha256,receiptGitBlob:r.receiptGitBlob,sourceTree:r.sourceTree,workflowArtifactId:r.workflowArtifactId,workflowArtifactZipSha256:r.workflowArtifactZipSha256,projectionId:r.projectionId}));
 }).catch(()=>{if(active(ctx))s.append(note('Archived government reassessment unavailable at selected cutoff.'));});
 return s;
}
function planningReviewPanel(ctx){
 const s=section('Planning decision readiness','Experimental evidence review, not adopted policy');s.id='planning-decision-review';
 loadPlanningDecisionReview(context(ctx)).then(r=>{
  if(!active(ctx))return;
  const p=r.record.proposal,labels={upcoming:'Upcoming reported deadline',within_review_window:'Within 30-day review window',reported_deadline_on_selected_date:'Reported deadline on selected date',reported_deadline_elapsed_compliance_unknown:'Reported deadline elapsed; compliance unknown',expected_window_no_exact_deadline:'Expected window; no exact deadline'};
  s.append(tag('Experimental review · no adoption','synthetic'),el('p','Calendar comparison at '+r.selectedCutoff+' · retained evidence as of '+r.availableByDate),
   table(['Planning task','Reported date / window','Calendar status','Lead workstream','Next evidence action'],r.selectedTasks.map(x=>[x.topic,x.deadline??x.reportedWindow,labels[x.calendarStatus],x.department,x.nextAction])),
   el('h3','Capital decision gate'),el('p','No new capital commitment: cost, servicing capacity, funding, authority and current compliance remain unqualified.'),
   table(['Alternative','Disposition','Estimated cost'],p.options.map(x=>[x.description,x.status.replaceAll('_',' '),x.estimatedCostCents])),
   note('Calendar comparison only; not evidence of actual compliance or future implementation. The 30-day review window is an experimental rule. Early 2027 is not a precise deadline. No actual or simulated allocation or adoption is recorded.'),
   append(el('div','','toolbar'),link('Planning evidence','services?department=planning'),link('Servicing and project evidence','delivery'),link('Fiscal evidence','money')),
   disclose('Exact planning review provenance',{recordId:r.record.id,projectionId:r.projectionId,sources:p.sources,readiness:p.readiness,limitations:p.limitations}));
 }).catch(()=>{if(active(ctx))s.append(note('Planning decision readiness unavailable at selected cutoff.'));});
 return s;
}
function councilIntelligencePanel(ctx,{capitalOnly=false}={}){
 const s=capitalOnly?section('Wrights Cove transit terminal','Historical project decision · no authenticated funding or delivery outcome'):section('Council and community research leads','Source discovery only · no live monitoring or admitted decisions');s.id=capitalOnly?'delivery-wrights-cove':'council-intelligence-leads';
 if(!capitalOnly){
 const st=status('Checking dated research leads…'),out=el('div');s.append(st,out);
 loadCouncilIntelligenceLeads(context(ctx)).then(r=>{
  if(!active(ctx))return;
  if(!r){st.textContent='Research leads unavailable at selected cutoff.';return;}
  st.textContent='Discovery checkpoint '+r.availableByDate+' · no currentness guarantee'+(ctx.cutoff>r.availableByDate?' · not refreshed for selected date':'')+'.';
  out.append(note('Research navigation only. No official resolution, consultation outcome, allocation, model input or recurring source collection has been established.'));
  const labels={secondary_agenda_index:'Secondary agenda index',publisher_public_notice:'Publisher notice',publisher_project_catalogue:'Publisher project catalogue'};
  for(const item of r.entries){
   const row=el('div','','entry'),left=el('div'),source=el('a','Open source lead');
   source.href=item.url;source.rel='noopener noreferrer';source.target='_blank';
   append(left,el('strong',item.topic),el('p',labels[item.sourceRole]+' · Event date: '+(item.eventOn??'Unknown')+' · '+item.locator),el('p',item.question),source);
   row.append(left,link('Open related workspace',item.route));out.append(row);
  }
  out.append(disclose('Discovery identity and limitations',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,collectionAuthorized:r.collectionAuthorized,modelAdmissionAllowed:r.modelAdmissionAllowed,monitoringEstablished:r.monitoringEstablished}));
 }).catch(()=>{if(active(ctx))st.textContent='Research leads unavailable or verification failed. No decisions inferred.';});
 }
 let capital=el('div');capital.id='council-capital-docket';s.append(capital);
 loadCouncilCapitalDocket(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected||!r)return;
  const d=r.record,t=d.tender,amt=x=>x===null?'Not reported':'$'+num(x);
  if(r.designArchive&&r.awardFollowup){
    const h=r.designArchive,a=r.awardFollowup.record,brief=el('section');brief.id='wrights-cove-decision-brief';
    const decision='No funding or delivery alternative can be selected from the retained evidence. Reconcile CR000007 before recommending additional commitments.';
    const options=[
     ['Maintain existing scope; no new commitment','Establish existing contractual obligations and consequences of deferral. This is not an instruction to stop contracted work.'],
     ['Complete verified contracted scope','Authenticate Council authority, executed contract, remaining work, payments, commitments and eligible funding.'],
     ['Phase or extend the project','Establish separable scope, incremental and lifecycle costs, funding conditions, schedule and service effects.']
    ];
    const missing=['Approved and amended appropriation, funding received and eligibility','Executed contract and amendments, payments, outstanding commitments and remaining cost','Measured transit service, accessibility, safety and delivery outcomes'];
    const sources=[...d.sources.map(x=>x.url),a.sourceURL,h.archiveSourceURL];
    const lines=['Wrights Cove Transit Terminal — decision brief','Evidence cutoff: '+ctx.cutoff,'Historical research; not a Council decision or simulated adoption.','',decision,'','Retained evidence (do not add these amounts):','Construction portal award: '+num(a.reportedAwardDisplayed)+' displayed monetary units; currency and tax basis unknown; vendor summary conflict.','Design archive: '+h.row.tenderId+' / '+h.row.reportedAmount+' source monetary units; phase and payments unknown.','',...options.map(([name,gate])=>name+' — '+gate+' Cost, funding and outcome: unknown.'),'','Evidence needed:',...missing,'','Source links:',...sources,'Projection: '+r.projectionId,'Award source SHA-256: '+r.awardFollowup.sourceRecordSha256,'Design observation: '+h.row.id,'Design shard SHA-256: '+h.shardSha256,'No real or simulated adoption; no ledger postings.'];
    brief.append(el('h3','Wrights Cove: decision before additional funding'),note(decision),el('p','Historical research; not a Council decision or simulated adoption. Cost, available funding and measured outcomes are unknown for all alternatives.'));
    for(const [name,gate] of options)brief.append(el('h4',name),el('p',gate));
    brief.append(el('h4','Evidence needed to decide'),append(el('ul'),...missing.map(x=>el('li',x))),button('Download readable Wrights Cove brief',()=>{
     if(!active(ctx)||!s.isConnected)return;
     const url=URL.createObjectURL(new Blob([lines.join('\n')+'\n'],{type:'text/plain;charset=utf-8'})),a=el('a');a.href=url;a.download='halifax-wrights-cove-brief.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    }));
    capital.append(brief);
   }
   if(capitalOnly){const detail=append(el('details'),el('summary','Retained project records and source links'));capital.append(detail);capital=detail;}
   capital.append(el('h3','December 1 capital proposal follow-up'),note('Secondary agenda recommendations, not authenticated Council approvals. Historical municipal tender notice retained '+r.availableByDate+'.'),table(['Agenda project','Proposed funding increase','Proposed tender amount'],d.proposals.map(x=>[x.project+' · '+x.projectId,amt(x.proposedBudgetIncrease),amt(x.proposedTenderAmount)])),note('Displayed source dollars; net HST included as reported by the agenda index. A funding transfer and a contract amount are different measures. Do not combine them as a project total, funding shortfall or actual expenditure.'));
  capital.append(el('h4','Municipal tender notice'),el('p',t.tenderId+' · Portal status: '+t.portalStatus+' · Published '+t.publishedOn+' · Closing '+t.closedOn),note(r.awardFollowup?'Historical notice at the earlier cutoff; see the dated portal update below.':'Actual award, contract value and delivery date remain unknown. The portal notice does not authenticate a Council decision.'));
  if(r.awardFollowup){const f=r.awardFollowup,a=f.record;capital.append(el('h4','Wrights Cove award notice update'),el('p','Portal status: '+a.portalStatus+' · Reported award '+a.reportedAwardOn+' · '+a.reportedVendor+' · '+amt(a.reportedAwardDisplayed)),note('Public portal rendering reviewed December 8 Halifax time (known by '+f.availableByDate+' UTC). The award summary and empty awarded-vendor table disagree. Tax basis and currency code are unknown. The agenda proposal includes net HST; do not infer savings, a tax adjustment or an executed contract from the two displayed amounts. Council resolution, executed contract, actual expenditure, commitments and delivery date remain unverified. Original source bytes and broad reuse licence not established.'),disclose('Award update evidence identity',{sourceGitBlob:f.sourceGitBlob,sourceRecordSha256:f.sourceRecordSha256,sourceLocator:a.sourceLocator,sourceURL:a.sourceURL}));}
  if(r.designArchive){
   const h=r.designArchive,p=h.row,source=el('a','Indexed design amendment report (unverified)');source.href=h.identifierLeadURL;source.target='_blank';source.rel='noopener noreferrer';
   const archive=el('a','Reviewed historical procurement source');archive.href=h.archiveSourceURL;archive.target='_blank';archive.rel='noopener noreferrer';
   capital.append(el('h4','Wrights Cove historical design tender'),el('p',p.tenderId+' · '+p.dateFields.awarded_date+' · '+p.reportedAmount+' source monetary units'),note(h.identifierLead+' Currency, tax, contract phase and actual payments unknown. Do not add this amount to the construction award or treat it as a Phase 2 obligation.'),el('p',h.decisionGate),append(el('p'),source),append(el('p'),archive),disclose('Design archive identity and financial limits',h),button('Export Wrights Cove decision evidence',()=>{if(active(ctx)&&s.isConnected)downloadDossier(r,'halifax-wrights-cove-decision.json');}));
  }
  for(const x of d.proposals){capital.append(el('h4',x.project),el('p','Proposed funding source: '+x.fundingSourceId),el('p',x.decisionQuestion),link('Inspect related workspace',x.route));}
  for(const source of d.sources){const a=el('a',source.role==='primary_public_tender_notice'?'View primary municipal tender notice':'View secondary agenda index');a.href=source.url;a.target='_blank';a.rel='noopener noreferrer';capital.append(el('p'),a);}
  capital.append(disclose('Exact source identity and limitations',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,accessObservation:d.accessObservation,limitations:d.limitations}));
 }).catch(()=>{if(active(ctx)&&s.isConnected)capital.append(note('Capital proposal context unavailable or verification failed. No decisions inferred.'));});
 return s;
}
function utilityTrafficNoticesPanel(ctx){
 const s=section('Utility work and traffic notices','Dated publisher announcements · not live conditions');s.id='utility-traffic-notices';
 const st=status('Checking retained utility notices…'),out=el('div');s.append(st,out);
 loadUtilityTrafficNotices(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Utility traffic notices unavailable at selected cutoff.';return;}
  const d=r.record;
  st.textContent='Observed '+r.availableByDate+' · Halifax local dates · not a live incident feed';
  out.append(note('These publisher notices describe expected impacts. They do not establish actual traffic conditions, outages, completion or reopening.'));
  for(const n of d.notices){
   const src=el('a','View Halifax Water notice');src.href=n.sourceURL;src.target='_blank';src.rel='noopener noreferrer';
   const dates=n.endBasis==='announced_window'?n.startOn+' · '+n.dailyStartLocal+'–'+n.dailyEndLocal:'Reported impacts through at least '+n.endOn;
   out.append(el('h3',n.street+' · '+n.community),el('p',dates),el('p',utilityTrafficNoticeStatus(n,ctx.cutoff)),el('p',n.traffic),n.trails.length?el('p','Reported trail closures: '+n.trails.join(', ')):el('p',n.sidewalks),note('Publisher expected no utility service interruption; actual status unverified.'),src);
  }
  out.append(el('h3','Coordination before changing project schedules'),el('p','Obtain confirmed closure updates, measured traffic and transit delays and accessible detour observations. Assess overlapping work windows before estimating network effects or proposing an alternative schedule.'),link('Inspect Transportation department','services?department=mobility'),link('Inspect Utility coordination department','services?department=water'),disclose('Source identity and research limits',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,accessObservation:d.accessObservation,limitations:d.limitations}));
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Utility traffic notices unavailable or verification failed. No current conditions inferred.';});
 return s;
}
function municipalRoadAdvisoryPanel(ctx){
 const s=section('Municipal road and transit disruptions','December 4 reported notices - not live conditions');s.id='municipal-road-advisory';
 const st=status('Checking retained road advisories...'),out=el('div');s.append(st,out);
 loadMunicipalRoadAdvisory(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Road advisories unavailable at selected cutoff.';return;}
  const d=r.record;
  st.textContent='Reported December 4; updated 10:08 local; secondary source';
  out.append(note('Reported municipal announcements; primary notices and actual road conditions have not been authenticated. No measured delay or verified completion.'));
  for(const n of d.notices)out.append(el('h3',n.label),el('p',n.reportedHorizon),el('p',municipalRoadAdvisoryStatus(n,ctx.cutoff)),el('p',n.reportedImpact));
  const src=el('a','View December 4 secondary traffic bulletin');src.href=d.source.url;src.target='_blank';src.rel='noopener noreferrer';
  out.append(src,el('h3','Coordination before recommending changes'),el('p','Confirm notices using eligible official evidence; measure person-throughput, transit travel times, accessibility, simultaneous closures and reopening before recommending changes.'),link('Inspect Transportation department','services?department=mobility'),disclose('Source identity and limits',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,accessObservation:d.accessObservation,limitations:d.limitations}));
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Road advisories unavailable or verification failed. No current conditions inferred.';});
 return s;
}
function provincialBudgetEngagementPanel(ctx){
 const s=section('Provincial budget engagement','December 4 provincial report summary · not an HRM mandate');s.id='provincial-budget-engagement';
 const st=status('Checking the retained provincial release…'),out=el('div');s.append(st,out);
 loadProvincialBudgetEngagement(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Provincial budget engagement unavailable at selected cutoff.';return;}
  const d=r.record;
  st.textContent='Nova Scotia · 2027/28 provincial budget consultation · published December 4, 2026';
  const labels={approximate:'Approximately',reported:'Reported',strictly_more_than:'More than',approximate_expected_not_actual:'Approximately; expected cost, not actual',reported_participant_choice_not_budget:'Reported hypothetical participant choice, not adopted budget'};
  const fmt=f=>f.unit==='displayed_source_dollars'?'$'+num(f.value)+' (source dollars)':num(f.value)+' '+f.unit;
  out.append(tag('Primary release: provincial context','historical'),table(['Reported measure','Value','Qualification'],d.facts.map(f=>[f.measure,fmt(f),labels[f.precision]])),note('Do not add participation channels: people can overlap, and organizations and submissions have different units. No HRM-specific sample or representative municipal mandate established. The consultation cost is expected, not actual expenditure; online budget choices are not funding decisions.'),el('h3','Reported priorities and municipal relevance'),table(['Provincial topic','Reported basis','Independent municipal research question'],d.priorities.map(x=>[x.topic,x.basis,x.municipalRelevance])),el('h3','Proposed municipal engagement improvements'),append(el('ul'),...d.proposedMunicipalFollowup.map(x=>el('li',x))),note('The full report could not be accessed during this review. No underlying response records, representative polling methodology, individual data or current Halifax budget impacts are inferred.'));
  const src=el('a','View December 4 provincial news release');src.href=d.source.url;src.target='_blank';src.rel='noopener noreferrer';out.append(src,el('p',d.source.attribution,'muted'),link('Review municipal budget and options','money'),disclose('Exact source and limitations',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,source:d.source,accessObservation:d.accessObservation,limitations:d.limitations}));
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Provincial budget engagement unavailable or verification failed. No figures inferred.';});
 return s;
}
function engagementCalendarPanel(ctx){
 const s=section('Community engagement calendar','Dated municipal notices · not a live consultation feed');s.id='engagement-calendar';
 const st=status('Checking retained engagement notices…'),out=el('div');s.append(st,out);
 Promise.all([loadEngagementCalendar(context(ctx)),loadEngagementFollowup(context(ctx)).then(value=>({value,failed:false})).catch(()=>({value:null,failed:true})),loadSchoolTravelResearch(context(ctx)).then(value=>({value,failed:false})).catch(()=>({value:null,failed:true}))]).then(([r,follow,school])=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Engagement calendar unavailable at selected cutoff.';return;}
  const d=r.record,extra=follow.value;
  const items=[...d.items,...(extra?extra.record.items.map(item=>({...item,project:item.title,startOn:null,endOn:item.deadlineOn??item.eventOn,window:item.expectedWindow,timeLocal:null,venue:null,followUp:'Independent next step: '+item.independentNextStep,followupSupplement:true})):[])];
  const sources=[...d.sources,...(extra?extra.record.sources:[])];
  st.textContent='Observed '+r.availableByDate+' · Halifax local calendar dates'+(ctx.cutoff>r.availableByDate?' · not refreshed for selected date':'')+'.';
  out.append(note('Public notice metadata only. Dates do not establish attendance, survey results, representative views, extensions or current availability. Confirm details with the publisher before participating.'));
  if(extra)out.append(note('Community outreach follow-up · Observed '+extra.availableByDate+' · announced dates and independent research questions, not live monitoring or adopted projects.'));
  if(follow.failed)out.append(note('Additional engagement notices unavailable or verification failed; no deadline inferred.'));
  if(school.value)out.append(link('Explore the school-travel engagement findings and response options','services?department=mobility'));
  if(school.failed)out.append(note('Separate school-travel engagement research unavailable or verification failed.'));
  const picker=select('engagement-calendar-filter',[['all','All notices'],['survey','Survey dates'],['open_house','Open houses'],['council_context','Council context'],['follow_up','Expected follow-up'],...(extra?[['past_event','Reported past events']]:[])]),rows=el('div');
  const kinds={survey:'Survey',open_house:'Open house',council_context:'Council context',follow_up:'Expected follow-up',past_event:'Reported past event'};
  const show=()=>{
   const visible=items.filter(x=>picker.value==='all'||x.kind===picker.value);
   const sorted=visible.slice().sort((a,b)=>(a.endOn??'9999').localeCompare(b.endOn??'9999')||a.id.localeCompare(b.id));
   rows.replaceChildren(...sorted.map(item=>{
    const row=el('div','','entry'),left=el('div'),src=sources.find(x=>x.id===item.sourceId),a=el('a','View municipal notice');
    a.href=src.url;a.target='_blank';a.rel='noopener noreferrer';
    const dates=item.window??(item.startOn&&item.startOn!==item.endOn?item.startOn+' to '+item.endOn:item.endOn??'Date unknown');
    append(left,el('strong',item.project+' · '+kinds[item.kind]),el('p',dates+(item.timeLocal?' · '+item.timeLocal+' local':'')),el('p',item.id==='school-travel-webinar'&&school.value?'Historical notice; separate aggregate engagement report reviewed '+school.value.availableByDate:item.followupSupplement?engagementFollowupStatus(item,ctx.cutoff):engagementNoticeStatus(item,ctx.cutoff)),item.followupSupplement?el('p','Notice observed '+extra.availableByDate):null,item.venue?el('p',item.venue):null,el('p',item.followUp),a);
    return append(row,left,link('Open related department',item.route));
   }));
  };
  picker.addEventListener('change',show);
  out.append(field('Filter engagement notices',picker),rows);show();
  const ranks=d.context.connectorStudyReportedRanking;
  out.append(el('h3','Reported emergency-access study context'),table(['Community','Reported relative vulnerability rank'],ranks.entries.map(x=>[x.area,num(x.rank)+' of '+num(ranks.denominator)])),note('Municipal project page reports the rankings; the underlying index methodology, geometry and measured emergency performance have not been independently validated. The separate emergency-only road expected in 2027 is not approval of the connector-road alternatives.'));
  const terms=el('a','Publisher terms of use');terms.href=d.termsURL;terms.rel='noopener noreferrer';terms.target='_blank';
  out.append(terms,disclose('Exact notice identity and limits',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,limitations:d.limitations,personalDataRetained:d.personalDataRetained,participantResponsesRetained:d.participantResponsesRetained,monitoringEstablished:r.monitoringEstablished,followupSupplement:extra?{projectionId:extra.projectionId,sourceGitBlob:extra.sourceGitBlob,sourceRecordSha256:extra.sourceRecordSha256,limitations:extra.record.limitations}:null}));
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Engagement calendar unavailable or verification failed. No outcomes inferred.';});

 return s;
}

function schoolTravelPanel(ctx){
 const s=section('Safer school journeys — evidence and options','Independent proposed response · no funded or adopted option');s.id='school-travel-decision';
 const st=status('Checking retained aggregate engagement research…'),out=el('div');s.append(st,out);
 loadSchoolTravelResearch(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='School-travel research unavailable at selected cutoff.';return;}
  const d=r.record,e=d.engagement,a=d.sources.award,q=d.proposedResponse;
  st.textContent='Research known '+r.availableByDate+' · April–August 2026 engagement · current traffic conditions unknown';
  out.append(el('h3','What residents reported'),table(['Measure','Reported value','Scope'],[['Engagements',num(e.engagementCount),'Activities / responses, not unique people'],['Survey responses',num(e.surveyResponseCount),'Convenience sample'],['Active main mode',e.mainMode.activePercent+'%',num(e.mainMode.validResponses)+' valid responses'],['Traffic and intersections felt unsafe',e.trafficSafety.unsafePercent+'%',num(e.trafficSafety.validResponses)+' valid responses'],['Support for additional resources',e.resourcingSupport.roundedPercent+'%','Question denominator not established']]),note('Reported perceptions and main-mode responses are not observed trip counts or representative estimates. No current crash, speed or exposure baseline is established.'));
  const report=el('a','Municipal engagement report · pages 4, 17, 50, 57, 70–71');report.href=d.sources.engagementReport.url;report.target='_blank';report.rel='noopener noreferrer';
  const award=el('a','Original procurement award · '+a.bidId);award.href=a.url;award.target='_blank';award.rel='noopener noreferrer';
  out.append(report,el('h3','What funding is established?'),el('p',money(a.awardSummaryCents)+' · study award summary, '+a.awardedOn),award,note('The generic vendor table conflicts with the award summary. The award is not paid expenditure or funding for an intervention. Current approved implementation budget, funding eligibility, cost and formal Council decision are unknown.'),el('h3','Options and next decision'),table(['Alternative','Implementation cost','Funding / selection'],q.options.map(x=>[x.id+' · '+x.description,'Unknown','Not established / not selected'])),el('p','Independent next step: Mobility and Public Works with school partners should establish a measured baseline and scope a reversible pilot before any funding recommendation. No official assignment or decision date established.'),append(el('ul'),...q.minimumEvidence.map(x=>el('li',x))),button('Export school-travel research',()=>{if(active(ctx)&&s.isConnected)downloadDossier(r,'halifax-school-travel-research.json');}));
  const procurement=el('details');procurement.id='school-travel-procurement';procurement.append(el('summary','Local procurement cost references — not estimates'));
  const refs=r.procurementReferences.record;
  const refRows=refs.references.map(x=>{const source=el('a',x.tenderId);source.href=x.portalUrl;source.target='_blank';source.rel='noopener noreferrer';return [append(el('div'),el('p',x.label),source),'$'+(x.portalAmountCents/100).toLocaleString('en-CA',{minimumFractionDigits:2,maximumFractionDigits:2}),x.portalAwardedOn,x.archiveAwardedOn,x.awardDateAgreement?'Dates agree':'Date conflict; both retained'];});
  procurement.append(table(['Existing package / source','Reported award ($ source units)','Portal award date','Retained archive date','Cross-check'],refRows),note('All four references already exist in the retained procurement archive; no duplicate award is added. Mixed street and sewer renewal cannot be allocated to traffic calming without quantities. The portal award summaries conflict with the generic vendor table. Currency, tax basis, unit cost, actual expenditure and implementation funding remain unverified. Do not sum these packages or use them as a school-intervention estimate.'),link('Inspect retained procurement archive',docPath('tenders')));
  out.append(procurement);
  out.append(el('h3','Evaluate an assumed pilot against a comparison'),note('Enter aggregate trip counts only. Use matched before/after school-day exposure, common mode definitions and one matching cost horizon. No actual data or costs are prefilled. Do not enter personal or school-identifying information.'));
  const form=el('form'),grid=el('div','','form-grid'),option=select('school-travel-option',q.options.slice(1).map(x=>[x.id,x.description])),cost=input('school-travel-cost','text',''),same=input('school-travel-matched','checkbox');
  cost.required=true;cost.inputMode='decimal';same.required=true;form.append(field('Assumed intervention',option),field('Incremental cost (CAD)',cost),field('I assume matched observation windows, common mode definitions and the same cost horizon',same));
  const cells=[['pilotBefore','Pilot before'],['pilotAfter','Pilot after'],['comparisonBefore','Comparison before'],['comparisonAfter','Comparison after']].map(([key,label])=>{const a=input('school-travel-'+key+'-active','text',''),t=input('school-travel-'+key+'-total','text','');a.required=t.required=true;a.inputMode=t.inputMode='numeric';grid.append(field(label+' active trips',a),field(label+' total trips',t));return {key,a,t};});
  form.append(grid,el('button','Evaluate assumed school-travel pilot','primary'));
  const result=el('div');result.id='school-travel-result';let saved=null;const save=button('Export conditional school-travel evaluation',()=>{if(saved&&active(ctx)&&s.isConnected)downloadDossier(saved,'halifax-school-travel-conditional.json');});save.disabled=true;
  const invalidate=()=>{saved=null;result.replaceChildren();save.disabled=true;};form.addEventListener('input',invalidate);form.addEventListener('change',invalidate);
  const count=x=>{if(!/^(0|[1-9][0-9]{0,8})$/.test(x.value))throw Error('Enter explicit nonnegative whole trip counts');return Number(x.value);};
  const amount=x=>{if(!/^-?(0|[1-9][0-9]{0,9})(\.[0-9]{1,2})?$/.test(x.value))throw Error('Enter explicit signed CAD cost to cents');return x.value.startsWith('-')?-cents(x.value.slice(1)):cents(x.value);};
  const fmt=(x,scale=1)=>(Number(x.numerator)/Number(x.denominator)/scale).toFixed(2);
  form.addEventListener('submit',ev=>{ev.preventDefault();invalidate();try{
   const inputs={classification:'conditional_aggregate_evaluation',matchedWindows:same.checked,commonModeDefinition:same.checked,costHorizonMatchesPost:same.checked,incrementalCostCents:amount(cost),...Object.fromEntries(cells.map(x=>[x.key,{activeTrips:count(x.a),totalTrips:count(x.t)}]))};
   const evaluation=evaluateMatchedSchoolTravel(inputs);saved={researchProjectionId:r.projectionId,option:option.value,inputs,evaluation};
   result.append(tag('Conditional arithmetic only','simulation'),table(['Measure','Assumed comparison'],[['Matched change in active-mode share',fmt(evaluation.activeShareChangePercentagePoints)+' percentage points'],['Standardized incremental active trip equivalents',fmt(evaluation.standardizedIncrementalActiveTripEquivalents)],['Incremental cost',money(evaluation.incrementalCostCents)],['Cost per positive incremental trip equivalent',evaluation.costPerPositiveIncrementalTripCents===null?'Not applicable':'CAD '+fmt(evaluation.costPerPositiveIncrementalTripCents,100)]]),note('This is not a measured causal effect, safety benefit, funded budget or selected option. Standardization uses the pilot post-period total; costs and effects can be negative. Values displayed to two decimals; export preserves exact fractions. Require pre-trends, spillover, access, safety and uncertainty review before drawing conclusions.'));save.disabled=false;
  }catch(e){result.append(note(e.message));}});
  out.append(form,result,save);
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='School-travel research unavailable or verification failed. No outcome inferred.';});
 return s;
}

function robieOptionsPanel(ctx,compact=false){
 const s=section('Robie Street — decision readiness','December 4 independent research follow-up · no adopted or costed option');s.id='robie-corridor-readiness';
 const st=status('Checking the retained corridor study…'),out=el('div');s.append(st,out);
 loadRobieCorridorReadiness(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Robie options research unavailable at selected cutoff.';return;}
  const d=r.record,q=d.readiness;
  st.textContent='Research follow-up '+r.availableByDate+' · '+q.qualifiedInputs+' of '+q.requiredInputs+' measured-comparison inputs qualified';
  out.append(el('p','Four options specified. No verified cost comparison, measured traffic effect, official follow-up date or selected option. The original December 3 brief remains unchanged.'),el('h3','What the reporting establishes'));
  for(const src of d.sources){const a=el('a',src.publisher+' · '+src.publishedOn);a.href=src.url;a.rel='noopener noreferrer';a.target='_blank';out.append(append(el('p'),a),append(el('ul'),...src.facts.map(x=>el('li',x))));}
  out.append(note('These are secondary reports and attributed projections, not authenticated property records, observed displacement, project estimates of verified scope, or representative public opinion. Reports may share interview sources. None of the figures is used in the comparison.'),el('h3','Options against the same reference'));
  for(const x of d.alternatives)out.append(el('h4',x.id+' · '+x.label),el('p',x.definition));
  const missing=el('details');missing.append(el('summary','Inspect 14 missing evidence inputs'),table(['Required evidence','Required unit or scope','Qualified value'],d.inputs.map(x=>[x.id.replaceAll('_',' '),x.unit,'Unknown'])));out.append(missing,el('p',d.evaluation.nextAction));
  out.append(disclose('Exact study identity and preserved source hold',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,predecessor:d.predecessor,hold:d.hold,readiness:q,evaluation:d.evaluation}),button('Export Robie research follow-up',()=>{if(active(ctx)&&s.isConnected)downloadDossier(r,'halifax-robie-readiness-2026-12-04.json');}));
  if(compact){out.append(link('Explore conditional corridor options','services?department=mobility'));return;}
  out.append(el('h3','Test conditional cost and travel-time effects'),note('Enter your own incremental present costs and already-discounted person-minutes saved relative to A0. Include adverse time effects on other modes and diverted trips as negative values. Use one price year, horizon, discount convention and matched reference exposure. No reported project estimate is prefilled.'));
  const form=el('form'),grid=el('div','','form-grid'),year=input('robie-base-year','text',ctx.cutoff.slice(0,4)),horizon=input('robie-horizon','text',''),discount=input('robie-discount','text',''),equal=input('robie-comparable','checkbox');
  for(const x of [year,horizon,discount])x.required=true;equal.required=true;year.inputMode=horizon.inputMode='numeric';discount.inputMode='decimal';
  grid.append(field('Real CAD price year',year),field('Common horizon (years)',horizon),field('Assumed real discount rate (%)',discount));form.append(grid,field('I assume all entries are already discounted on the same basis and matched to A0',equal),note('A0 is fixed at zero incremental cost and time change. Enter explicit zero only when you assume zero.'));
  const controls=d.alternatives.slice(1).map(x=>{
   const row=el('div','','form-grid'),cost=input('robie-'+x.id+'-cost','text',''),transit=input('robie-'+x.id+'-transit','text',''),other=input('robie-'+x.id+'-other','text','');
   for(const n of [cost,transit,other])n.required=true;
   cost.inputMode='decimal';transit.inputMode=other.inputMode='text';row.append(field('Incremental present cost (CAD)',cost),field('Transit person-minutes saved',transit),field('Other-mode person-minutes saved',other));form.append(el('h4',x.id+' · '+x.label),row);return {id:x.id,cost,transit,other};
  });
  const result=el('div');result.id='robie-conditional-result';let report=null;const save=button('Export conditional corridor comparison',()=>{if(report&&active(ctx)&&s.isConnected)downloadDossier({researchProjectionId:r.projectionId,...report},'halifax-robie-conditional-comparison.json');});save.disabled=true;
  const invalidate=()=>{report=null;result.replaceChildren();save.disabled=true;};form.addEventListener('input',invalidate);form.addEventListener('change',invalidate);
  const signedInt=x=>{if(!/^-?(0|[1-9][0-9]{0,11})$/.test(x.value))throw Error('Enter an explicit signed whole number');return Number(x.value);};
  const signedCost=x=>{if(!/^-?(0|[1-9][0-9]{0,9})(\.[0-9]{1,2})?$/.test(x.value))throw Error('Enter an explicit signed CAD amount to cents');return x.value.startsWith('-')?-cents(x.value.slice(1)):cents(x.value);};
  form.append(el('button','Compare assumed corridor options','primary'));out.append(form,result,save);
  form.addEventListener('submit',ev=>{
   ev.preventDefault();invalidate();try{
    const options=[{id:'A0',incrementalPresentCostCents:0,transitPersonMinutesSaved:0,otherModePersonMinutesSaved:0},...controls.map(x=>({id:x.id,incrementalPresentCostCents:signedCost(x.cost),transitPersonMinutesSaved:signedInt(x.transit),otherModePersonMinutesSaved:signedInt(x.other)}))];
    report=robieCostEffectiveness({baseYear:signedInt(year),horizonYears:signedInt(horizon),discountBp:cents(discount.value),assumeComparableBasis:equal.checked,options});
    result.append(tag('Assumed comparison only','simulation'),el('p',report.horizonYears+' years · constant '+report.baseYear+' CAD · '+(report.discountBp/100).toFixed(2)+'% assumed discount'),table(['Option','Incremental present cost','Transit minutes saved','Other-mode minutes saved','Net person-minutes saved','Cost change per net person-hour saved'],report.results.map(x=>[x.id,money(x.incrementalPresentCostCents),num(x.transitPersonMinutesSaved),num(x.otherModePersonMinutesSaved),num(x.netDiscountedPersonMinutesSaved),x.costChangePerNetPersonHourCents===null?'Not applicable':money(x.costChangePerNetPersonHourCents)])),note('No preferred option or validated project outcome. Negative minutes are adverse effects. No ratio for zero or negative net savings; a negative ratio means assumed cost savings. Unresolved safety, access, housing and heritage risks are not zero.'),disclose('Exact calculation limitations',report.limitations));save.disabled=false;
   }catch(e){result.append(note(e.message));}
  });
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Robie research unavailable or verification failed. No comparison inferred.';});
 return s;
}

function herringCoveDecisionPanel(ctx){
 const s=section('Herring Cove Road decision','Reported December 8 Council proposal · no authenticated vote');s.id='herring-cove-decision';
 const st=status('Checking retained procurement evidence…');s.append(st);
 loadHerringCoveDecision(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Unavailable at selected cutoff.';return;}
  st.textContent='Known on '+r.availableByDate+' · '+(ctx.cutoff<r.meetingOn?'Meeting is upcoming; outcome unknown.':'Meeting outcome unknown; not authenticated.');
  const a=r.archive,l=r.indexedResearchLead;
  s.append(el('p',r.proposal),el('p','Reported design-service tender '+a.row.tenderId+': '+num(Number(a.row.reportedAmount))+' (source monetary units; currency and tax basis unverified).'),note('Not construction cost, actual payment, available funding or savings. Construction authority and costs remain unknown.'),el('p','Next action: '+r.nextAction),link('Explore historical procurement','investigate?scope=tenders'));
  if(r.designHandoff){
   const h=r.designHandoff,p=h.priorAward.row,d=el('div');d.id='herring-cove-design-handoff';
   const source=el('a',h.source.label);source.href=h.source.url;source.rel='noopener noreferrer';source.target='_blank';
   d.append(el('h3','Existing design obligations'),el('p','Earlier reported service award '+p.tenderId+': '+num(Number(p.reportedAmount))+' ('+p.dateFields.awarded_date+'; source monetary units). '+h.scopeLead),el('p',h.currentScopeLead),note('Separate awards are not payments, combined project cost or savings. Deliverable acceptance, overlap, remaining design costs and funding are unknown.'),el('h4','Before recommending further funding'),append(el('ul'),...h.checks.map(x=>el('li',x))),append(el('p'),source));
   s.append(d);
  }
  const detail=el('details');detail.append(el('summary','Options, measurements and source evidence'),el('p','Indexed pre-tender estimate: $'+num(Number(l.preTenderEstimateDisplayed))+'; indexed award: $'+num(Number(l.reportedAwardDisplayed))+' (reported source dollars, not independently authenticated currency or savings). '+l.limitations+' Vendor summary/table discrepancy unresolved.'),table(['Alternative','Evidence gate'],r.alternatives.map(x=>[x.label,x.test])),el('h3','Required measurements'),append(el('ul'),...r.measurement.map(x=>el('li',x))));
  for(const src of r.sources){const a=el('a',src.label);a.href=src.url;a.rel='noopener noreferrer';a.target='_blank';detail.append(append(el('p'),a));}
  detail.append(el('p',a.attribution),disclose('Exact archive and decision provenance',{projectionId:r.projectionId,archive:r.archive,actualDecisionAuthenticated:r.actualDecisionAuthenticated,simulatedDecisionAdopted:r.simulatedDecisionAdopted}));
  s.append(detail,button('Export Herring Cove decision brief',()=>{if(active(ctx)&&s.isConnected)downloadDossier(r,'halifax-herring-cove-decision.json');}));
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Evidence verification failed. No decision or amount inferred.';});
 return s;
}

function councilDecisionBriefsPanel(ctx){
 const s=section('Independent council decision briefs','Dated research and proposed follow-up · no adopted policy');s.id='council-decision-briefs';
 const st=status('Checking the retained briefs…'),out=el('div');s.append(st,out);
 loadCouncilDecisionBriefs(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Decision briefs unavailable at selected cutoff.';return;}
  st.textContent='Research checkpoint '+r.availableByDate+' · no live monitoring or verified cash savings'+(ctx.cutoff>r.availableByDate?' · not refreshed for selected date':'')+'.';
  const d=r.record,selector=select('council-brief-select',d.briefs.map(b=>[b.id,b.id.startsWith('municipal-service')?'Municipal service review':'Robie Street transit and engagement'])),detail=el('div'),exportStatus=status();
  const labels={'opportunities':'Identified opportunities','proposal-priorities':'Priorities before amendment','adopted-priorities':'Priorities in reported work plan','in_progress_or_exploration':'Underway or being explored','future-evaluation':'Future implementation or evaluation','removed':'Removed from work plan','other-consideration':'Other opportunities under consideration','impact-low':'Potential combined annual financial impact (lower)','impact-high':'Potential combined annual financial impact (upper)','proposal-impact-upper':'Earlier proposal upper estimate'};
  const sourceNames=ids=>ids.map(id=>d.sources.find(x=>x.id===id).publisher).join(', ');
  const render=()=>{
   const b=d.briefs.find(x=>x.id===selector.value);
   detail.replaceChildren(el('h3',b.title),el('p','Revision '+b.revision+' · '+(b.eventOn?'Event '+b.eventOn:'Exact event date not established')+' · Known on '+b.knownOn),tag(b.id.startsWith('municipal-service')?'Reported work-plan approval, not implementation':'Single-source stakeholder and municipal statements','historical'),el('p',b.summary));
   if(b.facts.length)detail.append(table(['Reported measure','Value','Source'],b.facts.map(x=>[labels[x.id],x.unit==='count'?num(x.value):'$'+num(x.value)+' / year (source dollars)',sourceNames(x.sourceIds)])),note('The potential financial range is not verified recurring cash savings. Earlier proposal and revised work-plan figures are not additive.'));
   detail.append(el('h3','Considerations'),table(['Perspective','Consideration'],b.considerations.map(x=>[x.label,x.text])),el('h3','Options for evaluation'),table(['Option','Independent assessment'],b.options.map(x=>[x.label,x.assessment])),el('h3','Proposed next research action'),el('p',b.proposedNextAction),el('p',(b.followUp.window?'Reported follow-up window: '+b.followUp.window+' · not a completion date. ':'No official follow-up date established. ')+b.followUp.trigger),el('h3','Evidence still needed'),append(el('ul'),...b.requiredEvidence.map(x=>el('li',x))),note(b.limitations.join(' ')),link('Open related workspace',b.route));
   for(const id of b.sourceIds){const src=d.sources.find(x=>x.id===id),a=el('a',src.publisher+' · '+src.publishedOn);a.href=src.url;a.rel='noopener noreferrer';a.target='_blank';detail.append(append(el('p'),a));}
   if(b.id==='robie-transit-engagement-2026-12-03'&&ctx.cutoff>='2026-12-04')detail.append(robieOptionsPanel(ctx,true));
   detail.append(disclose('Exact brief provenance and research restrictions',{projectionId:r.projectionId,sourceRecordSha256:r.sourceRecordSha256,sourceGitBlob:r.sourceGitBlob,briefId:b.id,revision:b.revision,holds:d.holds,actualDecisionAuthenticated:b.actualDecisionAuthenticated,simulatedPolicyAdopted:b.simulatedPolicyAdopted}));
  };
  selector.addEventListener('change',render);
  const exp=button('Export source-linked decision briefs',()=>{if(!active(ctx))return;try{downloadDossier(r,'halifax-council-decision-briefs-2026-12-03.json');exportStatus.textContent='Research projection exported. No official endorsement or adoption.';}catch(e){exportStatus.textContent=e.message;}});
  out.append(field('Select research brief',selector),exp,exportStatus,detail);render();
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Decision briefs unavailable or verification failed. No outcomes inferred.';});
 return s;
}

async function executiveAgendaPanel(ctx){
 const host=section('Next decisions and reported dates','Independent research priorities · not an official municipal agenda');host.id='command-executive-agenda';root.append(scopePanel(host,'real'));
 const st=status('Checking retained decision and calendar evidence…');host.append(st);
 try{
  const q=await loadExecutiveAgenda(context(ctx));if(!active(ctx))return;
  const count=q.coverage.filter(x=>x.status==='verified_retained_context').length;
  st.textContent='Evidence cutoff '+q.cutoff+' · '+count+' of '+q.coverage.length+' selected contexts verified · not live monitoring.';
  host.append(note('Confirm dates with the publisher. Proposed review roles are HalifaxData research responsibilities, not actual municipal assignments. Cost and outcome unknown unless separately verified.'));
  const item=x=>{
   const d=el('div','','entry'),left=el('div');
   left.append(el('strong',x.title+' · '+x.dateLabel),el('p',x.status+' · '+x.dateBasis),el('p','Proposed review: '+x.proposedReviewRole+' — '+x.nextAction),el('p','Cost / outcome: unknown','muted'));
   const refs=el('p');for(const [i,src] of x.sourceLinks.entries()){if(i)refs.append(document.createTextNode(' · '));const a=el('a',src.publisher);a.href=src.url;a.target='_blank';a.rel='noopener noreferrer';refs.append(a);}left.append(refs);
   return append(d,left,link('Open related workspace',x.route));
  };
  host.append(el('h3','Next reported dates · 45-day view'));
  const dates=el('div');dates.id='executive-dates';dates.append(...q.dated.map(item));if(!q.dated.length)dates.append(el('p','No matching dated items in the verified retained subset; this is not a complete calendar.'));host.append(dates);
  if(q.additionalWithinHorizon||q.reportedWindowsAfterHorizon||q.reportedWindowsElapsed)host.append(el('p',num(q.additionalWithinHorizon)+' additional within horizon · '+num(q.reportedWindowsAfterHorizon)+' after horizon · '+num(q.reportedWindowsElapsed)+' elapsed reported windows; actual outcomes unverified. See full research and Treasury timetable.','muted'));
  host.append(el('h3','Open decision gates'));
  const decisions=el('div');decisions.id='executive-decisions';decisions.append(...q.decisionGates.map(item));if(!q.decisionGates.length)decisions.append(el('p','No verified decision briefs available at this cutoff.'));host.append(decisions);
  if(count>0)host.append(button('Export executive decision agenda',()=>{if(active(ctx)&&host.isConnected)downloadDossier(q,'halifax-executive-decision-agenda.json');}));
  const proof=el('details');proof.append(el('summary','Source coverage and review limits'),table(['Selected context','Status'],q.coverage.map(x=>[x.label,x.status.replaceAll('_',' ')])),disclose('Exact retained identities and limits',{coverage:q.coverage,limitations:q.limitations,priorityBasis:q.priorityBasis}));host.append(proof);
 }catch{if(active(ctx))st.textContent='Executive agenda unavailable or verification failed. No date, cost or outcome inferred.';}
}

async function briefing(ctx){
 root.append(head('Municipal intelligence / experimental government','City Command Centre','Understand Halifax through dated actual evidence, hypothetical government activity and explicit uncertainty.'));
 await commandOverview(ctx);if(!active(ctx))return;
 await executiveAgendaPanel(ctx);if(!active(ctx))return;
 if(ctx.cutoff>='2026-12-07')root.append(scopePanel(herringCoveDecisionPanel(ctx),'real'));
 await commandGovernmentExecution(ctx);if(!active(ctx))return;
 const research=append(el('details','','command-technical'),el('summary','Full source-linked research and notices'));research.id='command-research-details';root.append(scopePanel(research,'real'));
 research.append(councilIntelligencePanel(ctx),utilityTrafficNoticesPanel(ctx),municipalRoadAdvisoryPanel(ctx),engagementCalendarPanel(ctx),provincialBudgetEngagementPanel(ctx),councilDecisionBriefsPanel(ctx));
 root.append(scopePanel(planningReviewPanel(ctx),'ai'));
 const split=el('div','','split'),agenda=section('Retained historical indicators','Historical signals, not a live incident queue'),side=section('Evidence perimeter');
 split.append(agenda,side);root.append(scopePanel(split,'real'));
 const list=el('ul','','agenda');agenda.append(list);const pending=status('Checking the retained municipal signals…');agenda.append(pending);
 const jobs=[['facilities','Facility assessment history',d=>({value:num(d.bundle.groups.find(g=>g.id==='never-assessed').count),sub:'historical cohort',text:'Reported buildings never assessed. Current status and exact observation date unknown.'})],['transit','Transit reliability',d=>{const t=d.bundle.reliabilityContext.currentYearTarget;return {value:t.actualPercent+'% / '+t.percent+'%',sub:'2024/25 result / target',text:'Annual conventional-bus timepoint performance, not current service.'};}],['hrm-audits','Audit implementation',d=>({value:d.bundle.reportedSummary.completed+' / '+d.bundle.reportedSummary.recommendations,sub:'reported completed',text:'Three named audits, limited assurance and no exact current status.'})],['capital-sample','Capital workplan evidence',d=>({value:num(d.bundle.reportedTotal.projectsTested),sub:'tested projects',text:'Sample aggregate, not an identified inventory or current capital plan.'})]];
 const results=await Promise.allSettled(jobs.map(([id])=>loadEvidence(id,context(ctx))));if(!active(ctx))return;pending.remove();
 for(const [i,[id,title,read]] of jobs.entries()){const r=results[i];let item={value:'Unknown',sub:'unavailable',text:'Withheld at selected cutoff or evidence integrity check failed.'};if(r.status==='fulfilled'){try{item=read(r.value);}catch{}}const left=el('div');append(left,el('strong',title),el('p',item.text),link('Inspect evidence',docPath(id)));const val=el('div',item.value,'fact-value');val.append(el('small',item.sub));list.append(append(el('li'),left,val));}
 for(const [title,msg,path] of [['Current finances','No current audited balance, debt or reserve position admitted.','money'],['District geography','16 district design slots; official polygons and effective interval unqualified.','territory'],['Model decisions','Autonomous synthetic portfolio selection and simulated outcomes; no actual adoption or empirical forecast.','policy'],['Collection operations','Qualified population and national monetary history are available only after their acquisition dates. See the current-cutoff operating agenda and source status.','assurance']]){
  const d=el('div','','entry');d.append(append(el('div'),el('strong',title),el('p',msg)),link('Review',path));side.append(d);
 }
 side.append(note('Counts and percentages retain their source populations and dates. No estimated current values or fabricated activity.'));
 root.append(section('Work on an evidence-backed decision').appendChild(el('p','The policy desk evaluates an autonomous synthetic portfolio and offers optional scenario comparisons; observed evidence remains separate from simulated outcomes.')).parentElement,link('Open policy desk','policy'));
 const technical=append(el('details','','command-technical'),el('summary','Information still needed and system activity'));technical.id='command-technical';
 technical.append(el('p','Explore the evidence gaps, retained records and automated check-ins behind this city briefing. These are not current city emergencies or adopted government policies.','muted'),link('View audit and source status','assurance'));root.append(technical);
 await recentEvidenceDevelopments(ctx,technical);if(!active(ctx))return;
 const operation=section('Government operating agenda','Ranked evidence dependencies, not current crisis severity');technical.append(operation);
 try{
  const a=await loadOperatingAgenda(context(ctx));if(!active(ctx))return;
  operation.append(tag('Evidence agenda only','historical'),el('p','Retained checkpoint '+a.cutoff+' · '+num(a.entries.length)+' evidence tasks · no policy adoption'),
   table(['Historical evidence coverage','Selected records'],[['Base historical facts',num(a.evidenceCoverage.baseHistoricalFactCount)],['Supplemental historical facts',num(a.evidenceCoverage.supplementalHistoricalFactCount)],['Population estimates',num(a.evidenceCoverage.populationEstimateCount)],['National rate observations',num(a.evidenceCoverage.nationalRateObservationCount)],['Retained holds',num(a.evidenceCoverage.retainedHoldCount)]]));
  const labels={1:'Core evidence dependency',2:'Historical follow-up / context',3:'Source / financing context'};
  const picker=select('agenda-tier',[['all','All evidence tasks'],['1',labels[1]],['2',labels[2]],['3',labels[3]]]),rows=el('div');
  const renderTasks=()=>{const visible=a.entries.filter(x=>picker.value==='all'||String(x.tier)===picker.value);
   rows.replaceChildren(...visible.map(x=>{const d=el('div','','entry'),left=el('div');append(left,el('strong',x.title),el('p',labels[x.tier]+' · '+x.department),el('p',x.summary),el('p',x.nextAction),disclose('Exact evidence identifiers',{classification:x.classification,evidenceIds:x.evidenceIds,policyAdoption:x.policyAdoption}));return append(d,left,link('Open workspace',x.route));}));};
  picker.addEventListener('change',renderTasks);operation.append(field('Filter agenda',picker),rows,disclose('Frozen agenda and context identity',{agendaId:a.agendaId,snapshotId:a.snapshotId,contextIds:a.contextIds,projectionId:a.projectionId,decision:a.decision}),note('This read-only projection is not proof of a recurring government cycle or an implemented policy. Evidence task priority is not a severity score.'));renderTasks();
 }catch{if(active(ctx))operation.append(note('No verified government agenda available at selected cutoff. No current condition or adoption inferred.'));}
 if(!active(ctx))return;
}
async function commandGovernmentExecution(ctx){
 const execution=section('Government execution summary','Latest retained executed synthetic period, not a live municipal report');execution.id='command-execution';root.append(scopePanel(execution,'ai'));
 try{
  const {world:w,linked,paired,progression}=await commandHistory(ctx);if(!active(ctx))return;
  const p=w.periods.at(-1),c=p.closingState.core,denominator=w.registeredAssumptions.coreProfile.mobility.observations;
  if(linked){
   const latest=progression?{period:progression.result.period,...progression.result.worlds}:paired?{period:paired.result.period,...paired.result.worlds}:linked.result.periods.at(-1),proof=progression??paired??linked,q=latest.realistic,d=q.closingState.core;
   const summary=append(el('div'),el('h3','Latest verified linked government period '+latest.period),tag('Realistic authority · simulated','synthetic'),
    el('p',q.window.startInclusive+' to '+q.window.endExclusive+' (simulated dates)'),
    table(['Government measure','Latest linked simulated period'],[['Modeled allocations',money(q.budget.allocatedCents)],['Assumed annual funding envelope',money(q.budget.annualEnvelopeCents)],['Facility assessment cohort remaining',num(d.facilityRemaining)],['Modeled on-time equivalents',num(d.transitOnTime)+' of '+num(denominator)+' assumed observations'],['Modeled eligible housing units remaining',num(d.housingEligible)]]),
    note(progression?'Atomic matched seventh-period receipt; inspect detailed replay in Government. Not actual spending or elapsed real time.':paired?'Atomic matched sixth-period receipt; inspect detailed replay in Government. Not actual spending or elapsed real time.':'Linked summary only; no new detailed decision or program ledger inferred. Not actual spending or elapsed real time.'),
    link('Inspect latest matched government period','policy?matchedPeriod='+latest.period),
    disclose('Exact linked execution identity',{periodId:q.recordId,priorPeriodId:q.priorPeriodId,projectionId:proof.projectionId,resultId:proof.resultId,execution:proof.execution}));
   summary.id='command-linked-execution';execution.append(summary);
  }else execution.append(note('Linked continuation unavailable at selected cutoff or verification failed; showing original retained history only.'));
  execution.append(el('h3','Original three-period decision archive'));
  execution.append(tag('Executed hypothetical government','synthetic'),
   el('p','Retained simulated period '+p.period+' of '+w.periods.length+' · '+p.window.startInclusive+' to '+p.window.endExclusive+' (simulated dates)'),
   table(['Government measure','Latest retained simulated period'],[
    ['Decision disposition',p.decision.status],
    ['Assumed annual funding envelope',money(p.simulatedBudget.annualEnvelopeCents)],
    ['Modeled allocations',money(p.simulatedBudget.allocatedCents)],
    ['Facility assessment cohort remaining',num(c.facilityRemaining)],
    ['Modeled on-time equivalents',num(c.transitOnTime)+' of '+num(denominator)+' assumed observations'],
    ['Modeled eligible housing units remaining',num(c.housingEligible)],
    ['Next simulated reassessment',p.reassessAtSimulatedDate]]),
   el('p','Frozen actual-evidence cutoff: '+p.cutoff+' · actual experiment execution finished: '+w.execution.finishedAt+'.'),
   note('These are retained synthetic state transitions, not current municipal conditions, actual expenditure or elapsed real-world government cycles. Current actual service outcomes remain unknown.'),
   disclose('Frozen execution identity',{periodId:p.periodId,priorPeriodId:p.priorPeriodId,snapshotId:p.snapshotId,agendaId:p.agendaId,projectionId:w.projectionId,workflowRunId:w.execution.workflowRunId,archiveCommit:w.archiveCommit}),
   append(el('div','','toolbar'),link('Inspect policy decisions','policy'),link('Inspect departmental implementation','services'),link('Inspect experimental budgets','money'),link('Inspect actual operations evidence','assurance'),link('Track modeled implementation','delivery')));
 }catch{if(active(ctx))execution.append(note('Executed government history unavailable at selected evidence cutoff. No simulated or actual values inferred.'));}
}
function territoryWorldPanel(ctx){
 const s=section('Experimental city-state geography','Executed municipal-scale state; no district allocation');s.id='territory-ai-state';
 const st=status('Verifying retained city-state transitions…'),out=el('div');s.append(st,out);
 nativeHistory(ctx).then(r=>{
  if(!active(ctx))return;
  const picker=select('territory-ai-period',r.periods.map(p=>[String(p.period),'Period '+p.period+' · '+p.window.startInclusive+' to '+p.window.endExclusive]));
  picker.value=String(r.periods.at(-1).period);
  const detail=el('div');detail.id='territory-ai-detail';
  const show=()=>{
   const p=r.periods.find(x=>String(x.period)===picker.value),a=p.openingState.core,b=p.closingState.core;
   detail.replaceChildren(tag('Executed synthetic state','synthetic'),el('h3','Simulated period '+p.period),
    table(['Modeled municipal-scale workload','Opening','Closing'],[['Facility assessments remaining',num(a.facilityRemaining),num(b.facilityRemaining)],['Eligible housing workload',num(a.housingEligible),num(b.housingEligible)],['On-time observation equivalents',num(a.transitOnTime),num(b.transitOnTime)]]),
    note('No official district geometry, simulated district allocation, population forecast, actual workload or geographic policy effect is established. These are hypothetical program states, not measurements of Halifax.'),
    append(el('div','','toolbar'),link('Inspect this period’s decision','policy?period='+p.period),link('Inspect this period’s allocation','money?period='+p.period),link('Inspect this period’s implementation','delivery?period='+p.period)),
    disclose('Exact state and execution provenance',{periodId:p.periodId,priorPeriodId:p.priorPeriodId,snapshotId:p.snapshotId,agendaId:p.agendaId,proof:periodProof(r,p)}));
  };
  picker.addEventListener('change',show);st.textContent='Retained city-state history: '+r.periods.length+' linked simulated periods verified.';
  out.append(field('Simulated city-state period',picker),detail);show();
 }).catch(()=>{if(active(ctx)){st.textContent='Executed city-state history unavailable at selected cutoff.';out.replaceChildren(note('No modeled geographic state inferred.'));}});
 return scopePanel(s,'ai');
}

async function territory(ctx){
 root.append(head('Places / evidence boundaries','Territory','Investigate geographic scope before assigning outcomes, finances or infrastructure to districts.'),note('Official district geometry and legally effective boundaries are not yet independently qualified. No schematic polygons are presented as a map.'));
 const population=section('Municipal population history','Qualified Statistics Canada annual estimates');population.id='territory-population-history';root.append(scopePanel(population,'real'));
 const compare=section('Real and AI Halifax geographic scope','No qualified common spatial comparison');compare.id='territory-comparison';compare.append(note('Actual annual population estimates and historical entity counts do not share a measured population or spatial denominator with the experimental government workloads. No district-level difference or policy effect is calculated.'));root.append(scopePanel(compare,'compare'),territoryWorldPanel(ctx));
 try{const p=await loadPopulationHistory(context(ctx));if(!active(ctx))return;
  population.append(tag('Qualified historical evidence','historical'),el('p',num(p.latestEstimate.persons)+' persons · July 1, '+p.latestEstimate.referenceDate.slice(0,4)+' · 2021 census subdivision boundaries'),table(['Reference date','Estimated persons','Release time as reported'],p.observations.map(x=>[x.referenceDate,x.persons,x.releaseTimeAsReported])),
    el('p','Change across the observed series: '+num(p.changePersons)+' persons. Exact source capture: '+p.capturedAt+'.'),note('Current population and district population remain unknown. These are annual estimates, not census counts or a forecast.'),el('p',p.attribution,'muted'),disclose('Population evidence provenance and machine qualification',p));
  const model=section('Population model benchmark','Retrospective estimate validation and scenario sensitivity');root.append(scopePanel(model,'real'));
  try{const v=await loadPopulationBenchmark(context(ctx),p);if(!active(ctx))return;
   const labels={persistence:'Persistence',mean_increment:'Mean annual increment',latest_increment:'Latest annual increment',linear_least_squares:'Linear trend'};
   const h=v.retrospective.heldOut,f=v.latestForecast;
   model.append(tag('Historical benchmark only','historical'),note('Five common-vintage annual estimates: two tuning folds and one final held-out year. This does not establish predictive validity.'),
    table(['Method','Tuning absolute error total'],v.retrospective.methodOrder.map(k=>[labels[k],num(v.retrospective.scores[k].absoluteErrorSum)])),
    table(['Final held-out estimate','Observed estimate','Prediction','Absolute error'],[['Persistence',num(h.observedEstimatePersons),num(h.persistencePrediction),num(h.persistenceAbsoluteError)],[labels[v.retrospective.tunedMethod],num(h.observedEstimatePersons),num(h.challengerPrediction),num(h.challengerAbsoluteError)]]),
    el('p',v.retrospective.limitedHistoricalGatePassed?'Challenger passes the limited historical gate; empirical validity is unestablished.':'Challenger not promoted; persistence retained as benchmark.'),
    table(['Next annual estimate reference date','Benchmark','Challenger'],[[f.targetDate,num(f.benchmarkPersons),num(f.challengerPersons)]]),
    note('Next reported estimate benchmark, not current population. The reference date may precede the acquisition date. Later-source comparisons: '+num(v.laterSourceComparisonCount)+'. Independently verified prospective comparisons: '+num(v.independentlyVerifiedProspectiveCount)+'.'),
    table(['Sensitivity horizon','No change','Observed minimum increment','Observed mean increment','Observed maximum increment'],v.horizonScenarios.map(x=>[x.horizonYears+' years · '+x.targetDate,num(x.scenarios.no_change),num(x.scenarios.observed_min_increment),num(x.scenarios.observed_mean_increment),num(x.scenarios.observed_max_increment)])),
    note('Constant-increment sensitivity cases, not probability intervals or forecasts. No defensible 30-day population estimate from annual data.'),disclose('Exact model, capture identities and forecast comparison history',v));
  }catch{if(active(ctx))model.append(note('Population benchmark unavailable; no modeled population inferred.'));}
 }catch{if(active(ctx))population.append(note('Qualified population evidence unavailable at selected cutoff. No estimate inferred.'));}
 if(!active(ctx))return;root.append(scopePanel(reportedEntityPanel(ctx),'real'));
 const s=section('Council district index','16 unqualified administrative slots'),grid=el('div','','districts'),detail=el('div');
 for(let i=1;i<=16;i++){const b=button('District '+i,()=>{for(const n of grid.children)n.setAttribute('aria-pressed',String(n===b));detail.replaceChildren(el('h3','District '+i+' · evidence status'),tag('Geometry unavailable','unknown'),el('p','Official name, polygon, effective interval, population, district spending, asset locations and service capacity are not established in this snapshot. No municipality-wide value is allocated here.'));});b.setAttribute('aria-pressed','false');b.append(el('small','Unqualified'));grid.append(b);}
 s.append(grid,detail);root.append(scopePanel(s,'real'),section('Geographic evidence needed').appendChild(el('p','Acquire and independently review the original final order and revised digital maps, dated boundary versions, CRS, topology, official identifiers and geographic crosswalks. Current source restrictions remain in force.')).parentElement,link('Inspect source inventory',docPath('sources','references')));
 if(document.querySelector('meta[name="cityos-runtime"]')?.content==='static'){root.append(scopePanel(note('Unadmitted district source research is not published in this public release. Official district geometry remains unavailable.'),'real'));}else if(ctx.cutoff>='2026-12-02'){const research=section('Separate research docket · not admitted');root.append(scopePanel(research,'real'));try{const [p,g]=await Promise.all([loadResearch('government/research/20261201/population.json',context(ctx)),loadResearch('government/research/20261201/district-authority.json',context(ctx))]);if(!active(ctx))return;research.append(tag('Research only','unknown'),el('p','The earlier population transcriptions and district authority research remain unadmitted. Qualified population history is separately bound to the original Statistics Canada API capture; official district geometry is still unverified.'),table(['July 1 estimate date','Transcribed persons'],p.estimateRows.map(r=>[r.date,r.persons])),disclose('Unqualified legal research and limits',g));}catch{if(active(ctx))research.append(note('Research docket unavailable.'));}}else root.append(scopePanel(note('December 1 research transcriptions are withheld at this cutoff. They remain unadmitted even at a later cutoff.'),'real'));
}
function bars(rows){const c=el('div','','chart');for(const r of rows){const tr=el('div','','bar-row'),track=el('div','','track'),bar=el('div','','bar');bar.style.width=Math.max(0,Math.min(100,r.value))+'%';bar.setAttribute('aria-hidden','true');track.append(bar);tr.append(el('span',r.yearAsReported),track,el('span',r.value+'%'));c.append(tr);}return c;}
function libraryEvidenceNodes(r){
 return [tag('Historical reported service evidence','historical'),el('p','Halifax Public Libraries · April 1, 2024 to March 31, 2025'),
  table(['Reported service measure','Annual count','Unit'],r.facts.map(x=>[x.label,num(x.value),x.unit])),
  note('Five numerical facts agree across the annual infographic and library board minutes. These are service counts, not unique residents or current demand. Original source binaries were not retained; no model admission or district allocation.'),
  disclose('Exact historical library context and source locators',{projectionId:r.projectionId,snapshotId:r.snapshotId,transcriptionSha256:r.transcriptionSha256,sources:r.sources,periodMetadata:r.periodMetadata,accessObservation:r.accessObservation,limitations:r.limitations})];
}
function housingSpaNodes(r){
 const p=r.record.proposal;
 const value=f=>(f.qualifier==='strict_lower_bound'?'More than ':f.qualifier==='conservative_lower_bound'?'At least ':'')+num(f.value);
 return [tag('Historical provincial programme reporting','historical'),el('p','Halifax Regional Municipality · cumulative programme status as of June 30, 2026'),
  table(['Reported measure','Reported value','Unit'],p.facts.map(f=>[f.label,value(f),f.unit])),
  note('The detailed report lists 2,630 units underway or complete; the summary and news release say more than 2,630. The conservative lower bound preserves this difference. These overlapping programme stages are not actual housing stock or a count of completed units alone. No current housing need, spending or causal effect is inferred.'),
  disclose('Exact housing programme provenance',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,combinedStageReporting:p.combinedStageReporting,limitations:p.limitations})];
}
function communityEvidenceNodes(r,kind){
 const p=r.record.proposal,ratio=kind==='housing',rows=p.facts.filter(f=>ratio?f.measure==='average-rent-income-ratio':f.measure!=='average-rent-income-ratio');
 return [tag('Publisher-reported historical context','historical'),el('p','Halifax Partnership · 2026 Halifax Index'+(ratio?' · scorecard':' · City Matters Survey by MQO Research')),
  table(['Reported measure','Year','Reported result'],rows.map(f=>[f.label,String(f.year),(f.tenths/10).toFixed(1)+(f.unit==='score_out_of_ten'?' / 10':'%')])),
  note(ratio?'This is a ratio of average apartment rent to average after-tax household income, not the proportion of households in housing need or a before-tax affordability threshold. Current housing affordability and HRM-specific geography are not established.':'Percentages refer to survey respondents, not population-wide prevalence. Exact sample size, weighting and confidence intervals are not established. The reported life satisfaction scale is not a synthetic quality-of-life score. No policy effect inferred.'),
  el('p',p.geography),disclose('Exact community evidence and scope',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function provincialAffordabilityNodes(r){
 if(!r)return [note('Provincial affordability context unavailable at selected cutoff.')];
 const d=r.record,labels={'nonfood-cpi':'Consumer prices excluding food','food-cpi':'Food consumer prices','weekly-wage':'Average weekly wages across industries'},change={'above_reported_average_wage_growth':'Above reported average wage growth','reported_price_decline':'Reported decline'},relative={'below_national_average':'Below national average','more_than_10_percent_above_national_average':'More than 10% above national average'};
 const src=el('a','View provincial December 2 statistical release');src.href=d.source.url;src.target='_blank';src.rel='noopener noreferrer';
 return [tag('Provincial statistics, not HRM household affordability','historical'),el('p','October 2026 compared with October 2025; published December 2, retained December 4.'),table(['Nova Scotia annual change','Reported change'],d.facts.map(f=>[labels[f.id],(f.changeBp/100).toFixed(1)+'%'])),el('h4','Selected retail price comparisons'),table(['Item','Year-over-year change category','October 2026 price relative to Canada'],d.selectedProductComparisons.map(f=>[f.label,change[f.yearChange]??'Not retained',relative[f.relativeNational]])),note('These selected products do not represent a household basket. A price level relative to Canada is not an annual price change. Average wage growth is not disposable household income. No current Halifax household spending, purchasing power or municipal cost inflation is established.'),el('h4','Before proposing affordability measures'),el('p','Obtain income distributions, household expenditure weights, housing and utility costs, service access and geography-specific evidence. Evaluate the distribution of impacts rather than extrapolating average wage and price changes.'),src,link('Inspect budget options','money'),disclose('Exact provincial source and limits',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,source:d.source,limitations:d.limitations})];
}
function priceIndexNodes(r){
 const p=r.record.proposal,v=Object.fromEntries(p.facts.map(x=>[x.key,x.changeTenthsPercent])),pct=x=>(x>0?'+':'')+(x/10).toFixed(1)+'%';
 return [tag('Reported price indices','historical'),el('p','October 2026 · as reported in November 2026'),
 el('h4','All-items consumer prices'),table(['Geography','Year-over-year','Month-over-month'],[['Halifax as reported',pct(v['cpi-halifax-year']),pct(v['cpi-halifax-month'])],['Nova Scotia',pct(v['cpi-ns-year']),pct(v['cpi-ns-month'])],['Canada',pct(v['cpi-canada-year']),pct(v['cpi-canada-month'])]]),
 el('h4','New housing price index · Halifax CMA as reported'),table(['Comparison','Change'],[['October 2026 vs October 2025',pct(v['nhpi-halifax-year'])],['January–October 2026 vs same months in 2025',pct(v['nhpi-halifax-ytd'])]]),
 note('Consumer price changes are not seasonally adjusted. The new housing price index is a different measure, not rent, resale price or household spending. Neither index establishes household affordability or HRM costs; geographic crosswalk unverified.'),
 el('p',p.source.attribution,'muted'),disclose('Exact reported price-index provenance',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function developmentValueNodes(r){
 const p=r.record.proposal,fmt=x=>'$'+(x/10).toFixed(1)+'M',pct=x=>(x>0?'+':'')+(x/10).toFixed(1)+'%',labels={residential:'Residential',nonresidential:'Non-residential',total:'Total'};
 const rows=series=>p.facts.filter(x=>x.series===series).map(x=>[labels[x.sector],fmt(x.amountTenthsMillions),pct(x.monthlyChangeTenthsPercent)]);
 return [tag('Reported development values','historical'),el('p','September 2026 vs August 2026 · Halifax as reported · seasonally adjusted'),
 el('h4','Building permits — sector values'),table(['Sector','Reported value','Monthly change'],rows('permit_value')),
 el('h4','Building construction investment'),table(['Sector','Reported investment','Monthly change'],rows('construction_investment')),
 note('Permits represent construction intentions; investment is a different statistical measure. Do not add them or treat either as HRM spending, completed units or forecast outcomes. Exact municipal crosswalk is not established.'),
 el('p',p.source.attribution,'muted'),disclose('Exact reported development value provenance',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function utilityRateNodes(r){
 const p=r.record.proposal,v=Object.fromEntries(p.facts.map(x=>[x.key,x.displayedValue])),fmt=(x,n)=>'$'+(x/(10**n)).toFixed(n);
 return [tag('Reported utility charges','historical'),el('p','Halifax Water · metered services · reported effective dates in 2026'),
 table(['Effective from','Water / m³','Wastewater / m³'],[['January 1, 2026',fmt(v['jan-water'],3),fmt(v['jan-wastewater'],3)],['April 1, 2026',fmt(v['apr-water'],3),fmt(v['apr-wastewater'],3)]]),
 table(['15 mm daily base charge, from April 1','CAD per day'],[['Water',fmt(v['apr-water-base'],4)],['Wastewater',fmt(v['apr-wastewater-base'],4)]]),
 note('Separate Halifax Water accounting perimeter, not HRM revenue. Volume and daily base rates are different units. No complete legal tariff, actual bill, consumption, stormwater or other charges, audited position or current service capacity is established.'),
 el('p',p.source.attribution,'muted'),disclose('Exact reported utility charge provenance',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function novemberLabourNodes(r){
 if(!r)return [note('November labour release unavailable at selected cutoff or verification failed.')];
 const d=r.record,labels={survey_population_15plus:'Survey population aged 15+',labour_force:'Labour force',employment:'Employed persons',unemployment:'Unemployed persons',participation_rate:'Participation rate',unemployment_rate:'Unemployment rate',employment_rate:'Employment rate'};
 const fmt=(x,unit)=>unit==='persons'?num(x):(x/10).toFixed(1)+'%',diff=(x,unit)=>x===null?'Not applicable':(x>0?'+':'')+(unit==='persons'?num(x):(x/10).toFixed(1)+' pp');
 const src=el('a','View December 4 Statistics Canada table');src.href=d.source.url;src.target='_blank';src.rel='noopener noreferrer';
 const host=el('div');host.id='november-labour-release';
 host.append(el('h4','November 2026 labour force survey'),tag('Published CMA survey estimates','historical'),el('p','Halifax CMA as reported · seasonally adjusted three-month averages · released December 4, 2026'),table(['Measure','October','November','Monthly change','Annual change','Average error of monthly change'],d.facts.map(f=>[labels[f.id],fmt(f.october,f.unit),fmt(f.november,f.unit),diff(f.monthlyChange,f.unit),diff(f.annualChange,f.unit),f.averageChangeStandardError===null?'Not applicable':f.unit==='persons'?num(f.averageChangeStandardError):(f.averageChangeStandardError/10).toFixed(1)+' pp'])),note('Average error of monthly change means the published average standard error of consecutive-month changes, not an error bound on levels or annual changes. The unemployment rate changed by 0.1 percentage point compared with a published average change standard error of 0.3 points; no formal significance claim. Overlapping rolling survey estimates are not single-month job counts. The survey population aged 15+ is not an official population count. Halifax CMA is not HRM; no district, municipal revenue or causal policy effect inferred.'),el('p',d.source.attribution,'muted'),src,disclose('Exact November release provenance',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,source:d.source,limitations:d.limitations}));
 return [host];
}
function labourMarketNodes(r){
 const p=r.record.proposal,values=Object.fromEntries(p.facts.map(x=>[x.key,x.displayedValue])),fmt=(x,k)=>k==='rate'?(x/10).toFixed(1)+'%':num(x),diff=(x,k)=>(x>0?'+':'')+(k==='rate'?(x/10).toFixed(1)+' percentage points':num(x));
 const rows=[['Labour force','force'],['Employed persons','employed'],['Unemployed persons','unemployed'],['Unemployment rate','rate']];
 return [tag('Reported historical labour estimates','historical'),el('p','Halifax and East Hants CMA · seasonally adjusted three-month moving averages'),
 table(['Measure','September 2026','October 2026','Change in displayed estimate'],rows.map(([label,k])=>[label,fmt(values['sep-'+k],k),fmt(values['oct-'+k],k),diff(values['oct-'+k]-values['sep-'+k],k)])),
 note('These are overlapping three-month survey estimates, not single-month job counts or payroll records. Exact standard errors and statistical significance are not established. The unemployment rate is a share of the labour force. Halifax and East Hants CMA is not HRM; current municipal and district employment, revenue and causal policy effects remain unknown.'),
 el('p',p.source.attribution,'muted'),disclose('Exact labour release provenance',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function housingTransitAccessNodes(r){
 const p=r.record.proposal,labels={urban:'Urban completions',rural:'Rural completions',rental:'Rental completions',owner_occupied:'Owner-occupied completions'},fmt=x=>(x/10).toFixed(1);
 return [tag('Reported historical housing and transit','historical'),el('p','Halifax CMA as reported · 2024 completions within 500 m of public transit · published '+p.source.publishedOn),
 table(['Housing group','Reported share within 500 m'],p.facts.map(x=>[labels[x.category],fmt(x.displayedTenthsPercent)+'%'])),
 el('p','Urban versus rural: '+fmt(p.descriptiveGaps[0].displayedTenthsPercentagePoints)+' percentage points. Rental versus owner-occupied: '+fmt(p.descriptiveGaps[1].displayedTenthsPercentagePoints)+' percentage points. These are descriptive differences, not effects of government policies.'),
 note('Different groups have separate denominators, which are not reported here. Some unlocated and sampled small-area housing records are excluded. These shares are not the proportion of all homes or residents served by transit. Exact HRM boundary crosswalk, service frequency, spare capacity, accessibility and current conditions are not established.'),
 el('p',p.source.attribution,'muted'),disclose('Exact housing-transit provenance',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function housingConstructionNodes(r){
 const p=r.record.proposal,labels={housing_starts:'Housing starts',housing_completions:'Housing completions',units_under_construction:'Units under construction'};
 return [tag('Reported housing construction','historical'),el('p','Halifax as reported by the Province · September 2026 release · published '+p.source.publishedOn),
 table(['Measure','Month','Units','Basis'],p.facts.map(x=>[labels[x.measure],x.referencePeriod,num(x.units),x.measurementKind==='monthly_flow'?'Monthly flow':'Reported stock'])),
 note('Unadjusted, publication-vintage figures. Starts and completions are flows; units under construction are a stock, not the total housing inventory. No verified HRM boundary crosswalk, current housing need, cost or forecast. The archive does not update old releases for subsequent revisions.'),
 el('p',p.source.attribution,'muted'),disclose('Exact construction release provenance',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function buildingPermitNodes(r){
 const p=r.record.proposal,fmt=x=>(x.displayedTenths/10).toFixed(1),values=p.facts.filter(x=>x.measure==='permit_value'),changes=p.facts.filter(x=>x.measure==='reported_percent_change'),flags={not_flagged:'Not flagged in release',revised:'Revised',preliminary:'Preliminary'};
 return [tag('Reported construction intentions','historical'),el('p','Halifax CMA · September 2026 release · published '+p.source.publishedOn),
  table(['Selected month','Value, millions of current dollars','Release status'],values.map(x=>[x.referencePeriod,'$'+fmt(x),flags[x.revision]])),
  table(['Comparison','Reported change'],changes.map(x=>[x.comparisonPeriod+' to '+x.referencePeriod,fmt(x)+'%'])),
  note('Selected non-consecutive months; seasonally adjusted. Permit values are construction intentions, not housing starts, completions, actual expenditure or municipal revenues. Halifax CMA is not HRM; no municipal or district crosswalk is verified.'),
  el('p',p.source.attribution,'muted'),disclose('Exact permit release provenance',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function developmentPipelineNodes(r){
 const p=r.record.proposal,measure=x=>(x.qualifier==='approximate'?'Approximately ':x.qualifier==='upper_bound'?'Up to ':'')+(typeof x.value==='number'?num(x.value)+' '+x.unit:x.value);
 const stage={reported_designation:'Designation as reported',reported_area:'Reported area',developer_proposal:'Developer proposal',proposal_component:'Component already in proposal total',provincial_planning_request:'Planning request, two areas',reported_milestone:'Reported milestone',anticipated_milestone:'Expected, not guaranteed'};
 return [tag('Reported project context','historical'),el('p','Highway 102 West Corridor · '+p.regulationReference+' · known '+r.availableByDate),
  table(['Measure / milestone','Reported value','Stage','Scope'],p.facts.map(x=>[x.label,measure(x),stage[x.stage],x.geography])),
  el('h4','Servicing dependencies'),el('p',p.servicingDependencies.join(' · ')),
  note('Proposals are not approvals, housing starts or completions. Component rows are included in the Annapolis total. The provincial upper bound covers two planning areas; the servicing study covers three. No combined total, current capacity, project funding, actual expenditure or official geometry is established.'),
  disclose('Exact development project evidence and scope',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,facts:p.facts,limitations:p.limitations})];
}
function developmentPipelinePanel(ctx){
 const s=section('Reported Highway 102 development pipeline','Proposals and servicing dependencies, not completed housing');s.id='development-pipeline';
 loadDevelopmentPipelineContext(context(ctx)).then(r=>{if(active(ctx))s.append(...developmentPipelineNodes(r),link('Inspect Planning department','services?department=planning'));}).catch(()=>{if(active(ctx))s.append(note('Reported development pipeline unavailable at selected cutoff.'));});
 return s;
}
function planningRequirementsNodes(r){
 const p=r.record.proposal,required=p.facts.filter(f=>f.stage==='reported_requirement_deadline'),milestones=p.facts.filter(f=>f.stage!=='reported_requirement_deadline');
 const labels={reported_consultation_closed:'Consultation closed as reported',reported_implementation_initiated:'Implementation approach initiated as reported',reported_prior_amendments_in_effect:'Prior amendments in effect as reported'};
 return [tag('Reported regulatory requirements','historical'),el('p','October 28, 2026 amendments · '+p.amendmentReference+' · HRM planning'),
  el('h4','Implementation deadlines as reported'),table(['Topic','Deadline','Requirement','Clauses'],required.map(f=>[f.topic,f.date,f.description,f.clauses.join(', ')])),
  el('h4','Reported municipal milestones'),table(['Topic','Date','Status'],milestones.map(f=>[f.topic,f.date,labels[f.stage]+' — '+f.description])),
  note('Current compliance is unknown. Council initiation and consultation closure are not adoption or implementation. The 2025 package is separate. The source regulation consolidation is unofficial; original instrument bytes, precise spatial applicability and later orders are not independently verified. No housing completions or actual expenditure inferred.'),
  disclose('Exact planning evidence and scope',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function supportiveHousingNodes(r){
 const p=r.record.proposal;
 return [tag('Provincial announcement · reported and planned','historical'),el('p','Government of Nova Scotia · 2 December 2026 · '+p.geography),
  table(['Provider','Month','Stage as announced','Supportive housing units'],p.facts.map(f=>[f.provider,f.month,f.stage==='reported_opened'?'Reported opened':'Planned opening',num(f.units)])),
  note('11 reported opened in November; 5 planned for December. The announced total includes planned units. Opening is not occupancy, net stock growth, housing need or measured homelessness reduction. No municipal spending or district allocation is inferred.'),
  disclose('Exact supportive housing announcement evidence and scope',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function homelessnessEvidenceNodes(r){
 const p=r.record.proposal;
 return [tag('Reported historical enumeration','historical'),el('p','Affordable Housing Association of Nova Scotia · '+p.geography),
  table(['Count year','Enumeration date','Minimum people counted'],p.facts.map(f=>[String(f.year),f.countDate??'Exact date unknown',num(f.count)])),
  note('Minimum single-night counts, not a complete measure of homelessness. Hidden homelessness is incompletely measured, and enumeration coverage and methods may differ. Missing years are not zero; no total or change in prevalence, current housing need, district allocation or policy effect is inferred.'),
  disclose('Exact homelessness count evidence and scope',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function waterCloseoutNodes(r){
 const b=r.bundle,rows=b.records,groups=b.reconciliations;
 if(rows.length!==6||groups.length!==2||new Set(rows.map(x=>x.id)).size!==6||new Set(groups.flatMap(x=>x.projectRecordIds)).size!==6)throw Error('Unexpected closeout population');
 for(const g of groups){
  const cohort=rows.filter(x=>g.projectRecordIds.includes(x.id)&&x.serviceGroup===g.serviceGroup);
  const budget=cohort.reduce((s,x)=>s+x.projectBudget.value,0),spent=cohort.reduce((s,x)=>s+x.cumulativeAmountSpent.value,0);
  if(cohort.length!==g.projectRecordIds.length||!cohort.every(x=>Number.isSafeInteger(x.projectBudget.value)&&Number.isSafeInteger(x.cumulativeAmountSpent.value))||!Number.isSafeInteger(budget)||!Number.isSafeInteger(spent)||budget!==g.calculatedProjectBudgets||spent!==g.calculatedCumulativeSpent||spent!==g.narrativeCumulativeSpent||budget-spent!==g.calculatedBudgetLessSpent||budget-spent!==g.narrativeNetSurplus||g.equal!==true||g.isAdditionalMoney!==false)throw Error('Closeout reconciliation failed');
 }
 const sourceMoney=v=>'$'+num(v);
 return [tag('Historical utility reporting','historical'),el('p','Halifax Water · six selected regulatory-referenced project closeouts · cumulative expenditure through March 31, 2024'),
 table(['Service group','Projects','Reported project budget','Reported cumulative expenditure','Arithmetic budget less expenditure'],groups.map(g=>[g.serviceGroup==='water'?'Water':'Wastewater',g.projectRecordIds.length,sourceMoney(g.calculatedProjectBudgets),sourceMoney(g.calculatedCumulativeSpent),sourceMoney(g.calculatedBudgetLessSpent)])),
 el('p','Both service-group reconciliations match the retained staff report.'),
 table(['Reported project','Source project number','Reported project budget','Reported cumulative expenditure'],rows.map(x=>[x.projectNameAsReported,x.projectNumberAsReported,x.projectBudget.rawValue,x.cumulativeAmountSpent.rawValue])),
 note('Halifax Water is a separate accounting perimeter. These are selected historical staff-reported project costs, not annual cash payments, all utility spending, current utility balances, independently verified savings or service outcomes. Currency code, tax treatment and original versus revised budget basis are not verified. The report contains a staff filing recommendation; a board decision and regulatory orders are not established. Subtotals overlap the project rows.'),
 link('Inspect exact project records',docPath('water-projects')),disclose('Exact project scope and qualification',{artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,evidenceId:r.receipt.evidenceId,source:b.source,scope:b.scope,decisionContext:b.decisionContext,limitations:b.limitations})];
}
function budgetApprovalNodes(r){
 const p=r.record.proposal;
 const value=f=>['billion','million'].includes(f.unit)?p.sourceCurrencySymbol+f.displayedValue+' '+f.unit:f.unit==='percent'?f.displayedValue+'%':f.displayedValue+' '+f.unit;
 return [tag('Reported original budget approval','historical'),el('p','HRM '+p.fiscalLabel+' · approval reported on '+p.decisionDate),
  table(['Reported measure','Reported value'],p.facts.map(f=>[f.label,value(f)])),
  note('Original reported approval, not the current amended budget, actual expenditure, available cash or audited financial position. Rounded source dollar amounts are not exact authorized cent values; currency code and complete accounting perimeter remain unverified. The average municipal portion of the property-tax bill change is not an individual tax rate. No comparison with simulated programme allocations is inferred.'),
  disclose('Exact reported budget provenance',{recordId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source:p.source,limitations:p.limitations})];
}
function winterEvidenceNodes(r){
 const b=r.bundle,years=b.records.filter(x=>x.groupId==='costs'),reports=b.records.filter(x=>x.groupId==='reports');
 const readiness=winterReportReadiness(b);
 if(years.length!==2||reports.length!==5||years.some(x=>!Number.isSafeInteger(x.declaredWeatherEvents)||x.inHouseCostRaw!==null||x.currency!==null||x.accountingBasis!==null)||reports.some(x=>!Number.isSafeInteger(x.reportsObtained)||!Number.isSafeInteger(x.reportsExpected)||x.reportsExpected<=0||x.reportsObtained<0||x.reportsObtained>x.reportsExpected))throw Error('Historical winter evidence scope mismatch');
 return [tag('Historical municipal audit','historical'),el('p','HRM Auditor General · June 2025 · audit window November 2022 to April 2024'),
  el('h4','Reported weather events and contractor costs'),
  table(['Year as reported','Declared weather events','Contractor cost as reported','In-house cost'],years.map(x=>[x.yearAsReported,num(x.declaredWeatherEvents),'$'+x.contractorCostRaw+' million','Unknown'])),
  note('Contractor figures are rounded reported costs, not verified cash payments or complete winter-program costs. The explicit currency code and accounting basis are unknown. No cost per event, cross-year total or contractor/in-house efficiency comparison is inferred.'),
  el('h4','Contractor-report samples'),
  table(['Report','Applicable contracts','Frequency','Obtained','Expected'],reports.map(x=>[x.reportAsReported,x.applicableContractsAsReported,x.frequencyAsReported,num(x.reportsObtained),num(x.reportsExpected)])),
  el('p','The auditor sampled 30 dates (10 weather-event dates, 20 other dates), three contract zones per date; all nine contracts were covered across testing.'),
  note('Report categories have distinct denominators. Document receipt is not a measured snow-clearing outcome or current compliance; no combined rate or extrapolation is calculated. Current winter conditions, service quality and implementation of management responses remain unknown.'),
  el('h4','What needs verification before changing winter service'),
  el('p','In the historical sample, reports not obtained by category: '+readiness.categories.map(x=>x.label+' ('+x.contractScope+'): '+num(x.notObtained)+' of '+num(x.expected)).join('; ')+'.'),
  el('p','Even if every obtained report were valid, that would not establish clearing performance. Report quality was not established by these counts.'),
  ...readiness.recommendations.map(x=>el('p','Recommendation '+x.number+' — '+x.reportedPlan+' Current implementation: unknown. Source PDF page '+x.sourcePage+'.')),
  note('Proposed verification only: compare matched route and sidewalk obligations, weather exposure, time-stamped completion and independent physical inspections; establish current staffing, implementation costs and approved funding before selecting an intervention. No savings or service improvement credited.'),
  link('Inspect winter audit records',docPath('winter','records')),
  disclose('Exact winter audit evidence and limits',{sourceURL:b.sourceURL,sourceSha256:b.sourceSha256,artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,reviewedOn:r.entry.reviewedOn,auditPeriod:b.auditPeriod,sampleContext:b.sampleContext,limits:b.limits})];
}
function airportEvidenceNodes(r){
 const p=r.record.proposal,source=p.sources.find(x=>x.id==='airport-passengers-2023-25'),facts=p.facts.filter(x=>x.sourceId===source?.id);
 if(!source||facts.length!==12)throw Error('Airport series unavailable');
 const keys=['domestic','transborder_us','international','total'],years=['2023','2024','2025'];
 const rows=years.map(y=>keys.map(k=>facts.find(x=>x.validFrom===y+'-01-01'&&x.measure===k)?.value));
 if(rows.some(x=>x.some(v=>!Number.isSafeInteger(v))||x[0]+x[1]+x[2]!==x[3]))throw Error('Airport sector totals unavailable');
 const growth=(a,b)=>((b-a)*100/a).toFixed(1);
 return [tag('Historical reported airport traffic','historical'),el('p','Halifax Stanfield International Airport · calendar years 2023–2025 · authority separate from HRM'),
  table(['Year','Domestic','US transborder','International','Reported total'],rows.map((x,i)=>[years[i],...x.map(num)])),
  el('p','2025 reported total: '+num(rows[2][3])+'; '+growth(rows[1][3],rows[2][3])+'% calculated increase versus 2024. Publisher corrected its 2025 total by '+num(source.revision.revised2025Total-source.revision.previous2025Total)+' on February 11, 2026.'),
  note('The revised sector counts imply '+growth(rows[1][2],rows[2][2])+'% international growth; a later publisher release reports 19.8%. The discrepancy is unresolved. These counts are not unique residents, municipal trips, current traffic or HRM revenue. Original source bytes were not retained.'),
  disclose('Exact historical airport source and revision',{contextId:r.record.id,projectionId:r.projectionId,snapshotId:p.snapshotId,source})];
}
function reportedEntityPanel(ctx){
 const s=section('Historical entity evidence','Versioned facts with valid dates and known dates'),body=el('div');s.append(body);
 loadReportedEntities(context(ctx)).then(r=>{
  if(!active(ctx))return;const p=r.record.proposal,picker=select('reported-entity',p.entities.map(x=>[x.id,x.name])),detail=el('div');detail.id='reported-entity-detail';
  const show=()=>{const entity=p.entities.find(x=>x.id===picker.value),facts=p.facts.filter(x=>x.entityId===entity.id),source=p.sources.find(x=>x.id===entity.sourceId);
   detail.replaceChildren(el('h3',entity.name),tag('Historical reported entity','historical'),el('p','Authority perimeter: '+entity.authorityPerimeter.replaceAll('_',' ')+'. District and geometry unknown.'),
    table(['Measure','Reported count','Unit','Valid interval','Known on'],facts.map(x=>[x.label,num(x.value),x.unit,x.validFrom+' to '+x.validThrough,x.knownOn])),
    note('Reported totals are not additional components. Historical counts do not establish current capacity, resident population or district allocation.'),
    disclose('Exact entity evidence and state attachment',{entity,source,recordId:r.record.id,snapshotId:p.snapshotId,projectionId:r.projectionId}));
  };picker.addEventListener('change',show);body.replaceChildren(el('p',num(p.entityCount)+' retained entities · '+num(p.factCount)+' historical reported facts. Read-only public projection, not a hosted private database.'),field('Historical entity',picker),detail);show();
 }).catch(()=>{if(active(ctx))body.replaceChildren(note('Historical entity evidence unavailable at selected cutoff. No values inferred.'));});return s;
}
function ambulanceServiceNodes(r,pay){
 const b=r.bundle,s=b.responseStandards,results=b.responseResults,hospitals=b.offloadResults.filter(x=>x.role==='hospital'),aggregates=b.offloadResults.filter(x=>x.role==='aggregate'),total=aggregates.find(x=>x.id==='ambulance-offload-2022-r14'),average=aggregates.find(x=>x.id==='ambulance-offload-2022-r13');
 const expected=[['emergency','1',9],['emergency','2',15],['emergency','3',30],['urgent','1',15],['urgent','2',20],['urgent','3',40]];
 if(s.length!==6||s.some((x,i)=>x.priority!==expected[i][0]||x.communityCategoryAsReported!==expected[i][1]||x.withinMinutes!==expected[i][2]||x.targetPercent!==80||x.effectiveDatesEstablished!==false)||results.length!==2||results.some((x,i)=>x.priority!==['emergency','urgent'][i]||x.sourcePeriodLabel!=='July 2022'||x.targetPercent!==90||x.reportedOnTimePercent!==[69,64][i]||x.denominatorCount!==null)||hospitals.length!==12||aggregates.length!==2||hospitals.some(x=>x.sourcePeriodLabel!=='2022'||x.thresholdMinutes!==30||!Number.isSafeInteger(x.offloadCount)||x.offloadCount<=0||!Number.isInteger(x.withinThresholdPercent)||x.withinThresholdPercent<0||x.withinThresholdPercent>100)||total?.offloadCount!==73188||total.withinThresholdPercent!==null||average?.offloadCount!==null||average.withinThresholdPercent!==23||hospitals.reduce((n,x)=>n+x.offloadCount,0)!==total.offloadCount||b.offloadStandard.thresholdMinutes!==30||b.offloadStandard.iwkDirectiveApplicabilityIndependentlyEstablished!==false||b.offloadStandard.originalDirectiveAcquired!==false)throw Error('Ambulance historical evidence scope mismatch');
 const chosenIds=['ambulance-offload-2022-r3','ambulance-offload-2022-r10','ambulance-offload-2022-r11','ambulance-offload-2022-r12'],selected=chosenIds.map(id=>hospitals.find(x=>x.id===id));
 if(selected.some(x=>!x)||selected[0].populationNote!=='Patients aged 16 years and younger only')throw Error('Selected hospital scope mismatch');
 const rows=xs=>xs.map(x=>[x.institutionAsReported,num(x.offloadCount),x.withinThresholdPercent+'%',x.populationNote??'Reported hospital cohort']);
 const all=el('details');all.append(el('summary','All 12 hospitals in the reported table'),table(['Institution as reported','Reported offloads','Within 30 minutes','Population note'],rows(hospitals)),el('p','The twelve hospital counts reconcile exactly to the reported total of '+num(total.offloadCount)+'. The separately published aggregate within-threshold result is '+average.withinThresholdPercent+'%; not an unweighted mean.'));
 const volume=el('details');volume.append(el('summary','Historical offload volume and uncertainty'));
 try{
  const q=historicalOffloadBounds(r),range=x=>num(x[0])+'–'+num(x[1]);
  const p=q.planning,pp=x=>x.toFixed(2)+' pp';
  const planning=el('details');planning.append(el('summary','Historical service improvement benchmarks'),el('p','The three largest non-IWK delayed-offload volumes were '+p.ranked.slice(0,3).map(x=>x.institutionAsReported).join('; ')+'. They account for '+p.topShareOfAllTwelvePercent.map(x=>x.toFixed(2)).join('–')+'% of conditional delayed offloads across all 12 listed hospitals, including IWK.'),el('p','Illustrative improvement targets use '+num(p.targetOffloads)+' historical offloads at the 11 listed non-IWK hospitals. IWK is excluded from the target denominator because the source reports a pediatric cohort; the other rows are not established as adult-only.'),table(['Target gain','Extra timely offloads','Gain if concentrated at three hospitals'],p.scenarios.map(x=>[x.targetPoints+' pp',num(x.additionalTimelyOffloads),pp(x.concentratedRequiredGainPoints)])),note(p.limitations+' Costs, staffed capacity and clinical effects remain unknown.'));

  const allocations=p.allocationAlternatives,choices=el('details');choices.append(el('summary','Compare equal-opportunity allocation alternatives'),note('Illustrative fixed envelope: '+num(allocations.assumedOpportunityEnvelope)+' transfer opportunities. No-action leaves the envelope unused; the four intervention alternatives use the same number. The adverse case assumes 80% realization, not a measured effect.'),
   table(['Alternative','Hospitals covered','Largest nominal site gain','Adverse timely transfers','Hospitals meeting 1 pp in adverse case'],allocations.options.map(o=>[o.label,num(o.coveredSites),pp(o.maximumSiteGainPoints),num(o.adverseTimelyOffloads),num(o.adverseSitesMeetingFloor)+' / '+num(o.sites.length)])),
   el('p','A nominal one-point floor at every listed non-IWK hospital requires '+num(allocations.minimumAccessRequiredOpportunities)+' opportunities before allocating the remainder to the three largest delayed-volume hospitals.'),
   el('p','To maintain the illustrative one-point floor under the assumed 80% realization, reserve '+num(allocations.adverseMinimumAccessRequiredOpportunities)+' opportunities. This is a conditional arithmetic threshold, not an assured clinical outcome.'),
   note(allocations.limitations),disclose('Hospital-level assumed opportunities and adverse outcomes',allocations));
  const resources=el('details');resources.append(el('summary','Test hypothetical funding and staffed capacity'),note('Enter scenario assumptions in CAD and staff minutes, for the same 2022 historical reference cohort and intervention envelope. No real funding, current staffing or clinical feasibility is established. Blank or invalid required inputs remain unknown.'));
  const assumptions=el('div'),resourceResult=el('div'),feedback=status('No resource scenario evaluated.');
  const specs=[['budgetCAD','Scenario budget (CAD)'],['availableStaffMinutes','Available staff minutes'],['topCostCAD','Cost per opportunity (CAD) — top three'],['otherCostCAD','Cost per opportunity (CAD) — other eight'],['topStaffMinutes','Staff minutes per opportunity — top three'],['otherStaffMinutes','Staff minutes per opportunity — other eight']];
  const fieldsByKey=Object.fromEntries(specs.map(([key,label])=>{const x=input('offload-resource-'+key,'text');x.inputMode=key.includes('CAD')?'decimal':'numeric';assumptions.append(field(label,x));return [key,x];}));
  const caps=el('details');caps.append(el('summary','Assumed staffed opportunity capacity by hospital'));
  const capsById=Object.fromEntries(allocations.options[0].sites.map(s=>{const x=input('offload-resource-cap-'+s.id,'text');x.inputMode='numeric';caps.append(field(s.institutionAsReported+' — assumed opportunities',x));return [s.id,x];}));
  let lastScenario=null;
  const exportResource=button('Export hypothetical resource comparison',()=>{if(lastScenario)downloadDossier(lastScenario,'hypothetical-offload-resource-comparison.json');});exportResource.disabled=true;
  function invalidateResource(){lastScenario=null;exportResource.disabled=true;feedback.textContent='Inputs changed; evaluate again.';resourceResult.replaceChildren();}
  for(const x of [...Object.values(fieldsByKey),...Object.values(capsById)])x.addEventListener('input',invalidateResource);
  const evaluateResource=button('Evaluate hypothetical resources',()=>{
   try{const s=Object.fromEntries(Object.entries(fieldsByKey).map(([key,x])=>[key,x.value.trim()]));s.siteCapacity=Object.fromEntries(Object.entries(capsById).map(([id,x])=>[id,x.value.trim()]));
    lastScenario=offloadResourceFeasibility(p,s);const labels={no_incremental_intervention:'No incremental intervention',conditional_constraint_exceeded:'Conditional constraint exceeded',unknown:'Unknown',conditional_resource_fit:'Conditional resource fit'};
    const opt=lastScenario.optimizedAlternative,optimizedPanel=el('div');optimizedPanel.append(el('h4','Best achievable conditional intervention'),note('Assumes 80% realization and one percentage point at each included hospital; maximizes modeled timely transfers within the entered resources. No action remains a separate alternative. No clinical safety or real funding established.'));if(opt.status==='conditional_optimum'){optimizedPanel.append(table(['Modeled timely transfers','Opportunities','Assumed cost','Staff minutes'],[[num(opt.gain),num(opt.opportunities),money(opt.costCents),num(opt.staffMinutes)]]),table(['Hospital','Opportunities','Modeled timely transfers'],opt.allocations.map(x=>[allocations.options[0].sites.find(s=>s.id===x.id).institutionAsReported,num(x.opportunities),num(x.modeledGain)])));}else{optimizedPanel.append(el('p',opt.status==='unknown'?'Optimization unknown — enter all required resource assumptions.':'No allocation meets the illustrative minimum at every hospital within the entered resources. This does not rule out other interventions.'));}const resilience=el('details');resilience.append(el('summary','Compare resilience to lower effectiveness'),note('All alternatives maximize modeled gains at 80% realization using the same entered resources. Each protects the illustrative one-point floor at its stated design rate; outcomes are hypothetical, not measured effects or an equity or safety standard.'));
    for(const a of lastScenario.resilienceAlternatives){resilience.append(el('h4',a.floorPercent+'% floor design'));if(a.outcomes){resilience.append(el('p','Assumed cost '+money(a.plan.costCents)+'; staff minutes '+num(a.plan.staffMinutes)+'; opportunities '+num(a.plan.opportunities)),table(['Realization','Modeled timely transfers','Hospitals meeting floor'],a.outcomes.map(x=>[x.realizationPercent+'%',num(x.modeledGain),x.sitesMeetingFloor+'/11'])));}else resilience.append(el('p',a.plan.status==='unknown'?'Unknown — enter all required resource assumptions.':'No allocation meets this design floor within the entered resources.'));}
    resourceResult.replaceChildren(table(['Alternative','Assumed cost','Assumed staff minutes','Resource screen'],lastScenario.options.map(o=>[o.label,o.costCents===null?'Unknown':money(o.costCents),num(o.staffMinutes),labels[o.classification]])),optimizedPanel,resilience,note(lastScenario.limitations),disclose('Resource assumptions and individual site checks',lastScenario));feedback.textContent='Hypothetical resource comparison evaluated.';exportResource.disabled=false;
   }catch{lastScenario=null;exportResource.disabled=true;resourceResult.replaceChildren();feedback.textContent='Resource comparison unavailable; no feasibility inferred.';}
  });
  resources.append(assumptions,caps,evaluateResource,exportResource,feedback,resourceResult);choices.append(resources);
  planning.append(choices);
  volume.append(el('p','Conditional 2022 volume outside 30 minutes: '+range(q.all.outsideBounds)+' of '+num(q.all.offloadCount)+' recorded offloads across 12 listed hospitals.'),
   el('p','Halifax Infirmary, Dartmouth General and Cobequid: '+range(q.selected.outsideBounds)+' of '+num(q.selected.offloadCount)+' recorded offloads outside 30 minutes.'),
   note(q.limitations.join(' ')),planning,
   el('p','Next decision evidence: comparable recent hospital-level counts, exact offload timestamps and exclusions, available staffed transfer capacity, staffing costs, and patient access/safety measures. No funded intervention or savings are established.'),
   button('Export conditional offload volume bounds',()=>downloadDossier(q,'historical-offload-volume-bounds.json')),
   disclose('Source rows and exact conditional bounds',q));
 }catch{volume.append(note('Conditional volume bounds unavailable. No count inferred.'));}
 const standards=el('details');standards.append(el('summary','Historical community response thresholds'),table(['Priority','Community category as reported','Threshold (minutes)','Category target'],s.map(x=>[x.priority,x.communityTypeAsReported,x.withinMinutes,x.targetPercent+'%'])),note('Category targets are 80%; the consolidated July result uses a separate 90% target. Effective dates and current contract obligations are not established.'));
 const nodes=[tag('Historical provincial service evidence','historical'),el('p','Office of the Auditor General of Nova Scotia · September 2023 ground ambulance audit · provincial and hospital responsibilities, not HRM ambulance operations.'),
  el('h4','Provincial response compliance · July 2022'),table(['Priority','Reported on-time response','Consolidated target'],results.map(x=>[x.priority,x.reportedOnTimePercent+'%',x.targetPercent+'%'])),note('These are unaudited departmental compliance calculations reproduced in the audit, not average response minutes. Eligible-call denominators and exemption counts are unknown; current compliance is not established.'),
  standards,el('h4','Selected Halifax-area hospital offloads · 2022'),table(['Institution as reported','Reported offloads','Within 30 minutes','Population note'],rows(selected)),
  note('Hospital transfer of care differs from ambulance arrival on scene. The 30-minute hospital target is not an ambulance-provider standard or a legal deadline; directive applicability to IWK is unverified. The selected hospital rows are not a complete HRM population. Rounded percentages cannot establish exact successful offload counts, current service, or patient outcomes.'),volume,all,
  link('Inspect ambulance response and offload records',docPath('ambulance-service','offloadResults')),
  disclose('Exact historical service qualification',{source:b.source,artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,evidenceId:r.receipt.evidenceId,limitations:b.limitations})];
 if(pay){
  const p=pay.bundle,years=['2017-18','2018-19','2019-20','2020-21','2021-22','Total'],measures=['operational_stabilization_fund','management_fee_rate','management_fee','total_compensation'];
  if(b.institutionalLink.acceptedCompensationBundleSha256!==pay.artifactSha256||b.institutionalLink.acceptedCompensationId!==p.id||b.institutionalLink.causalSpendingRelationshipEstablished!==false||p.source.sha256!==b.source.sha256||p.facts.length!==24||years.some(y=>measures.some(m=>p.facts.filter(f=>f.measure===m&&f.sourceColumnLabel===y).length!==1)))throw Error('Ambulance compensation institutional binding mismatch');
  const by=(y,m)=>p.facts.find(f=>f.sourceColumnLabel===y&&f.measure===m),v=(y,m)=>by(y,m).rawValue||'Not reported';
  const q=el('details');q.append(el('summary','Historical provincial contract compensation (separate fiscal periods)'),table(['Fiscal label','Stabilization fund ($ millions)','Management fee rate','Management fee ($ millions)','Total compensation ($ millions)'],years.map(y=>[y,...measures.map(m=>v(y,m))])),note('Amounts are rounded source figures; CAD is contextual rather than an explicit source currency code. N/A and blank cells are not zero. This compensation is not the whole ambulance operating budget, municipal spending, or a transaction ledger. Different fiscal and calendar periods do not establish any compensation-to-service causal relationship or per-dollar outcome.'),link('Inspect historical compensation records',docPath('ambulance-pay','facts')),disclose('Exact institutional link and compensation qualification',{institutionalLink:b.institutionalLink,artifactSha256:pay.artifactSha256,receiptSha256:pay.receiptSha256,evidenceId:pay.receipt.evidenceId,limits:p.limitations}));const feeControl=el('details');feeControl.append(el('summary','Historical fee-control and audit decision'));
  try{
   const f=ambulanceFeeControl(pay),dollars=n=>'$'+num(n);
   feeControl.append(el('p','Audit recommendations 1.12 (fee exclusions) and 1.13 (risk-based audits) were reported incomplete as of October 10, 2025. The reported target for 1.13 was end of December 2026; no current completion finding or renewal terms are established.'),
    el('p','The 2021–22 reported management fee of '+dollars(f.reportedFee)+' at '+f.ratePercent+'% implies a conditional historical fee base of '+f.impliedFeeBaseBounds.map(dollars).join('–')+'. This is not total contract spending or an audited fee-base ledger.'),
    table(['Illustrative one-time audit cost','Fee base exclusion needed for first-year fee-only break-even'],f.scenarios.map(x=>[dollars(x.assumedOneTimeAuditCost),dollars(x.requiredLawfullyExcludedCostBase)])),
    note(f.limitations),
    el('p','Before comparing no new audit with a costed review, verify the original contract and renewals, eligible-cost definition, audited reconciliation and invoices, audit plan and cost, and service/safety constraints. These records are needed to determine whether any future fee difference is lawful or attainable.'),
    button('Export historical fee-control benchmark',()=>downloadDossier(f,'historical-ambulance-fee-control.json')),disclose('Exact fee-control source and limitations',f));
  }catch{feeControl.append(note('Historical fee-control benchmark unavailable. No amount inferred.'));}
  q.append(feeControl);nodes.push(q);
 }else nodes.push(note('Linked historical compensation evidence unavailable at selected cutoff; no amount inferred.'));
 return nodes;
}
function adaptiveSignalPanel(ctx,compact=false){
 const s=section('Macdonald Bridge corridor: adaptive signals','Actual announced project · outcomes unverified');s.id='adaptive-signal-context';
 const st=status('Checking attributed project context…'),out=el('div');s.append(st,out);
 loadAdaptiveSignalContext(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Signal project unavailable at selected cutoff.';return;}
  const d=r.record;
  st.textContent='Announced '+d.announcedOn+' · dated update '+d.latestDatedUpdateInspected+' · research '+d.knownOn+'.';
  out.append(table(['Reported funding scope','Source dollars'],d.funding.map(f=>[f.id==='corridor-contribution'?'Provincial contribution for this corridor':'Separate funding for other corridors','$'+num(f.amountSourceDollars)])),note('Neither amount establishes total cost or actual expenditure. Expected operation: '+d.expectedCommissioningWindow+'. Actual activation and measured delay reduction are unknown.'),
   table(['Area','Intersection'],d.sites.map(x=>[x.area,x.label])),
   el('h3','Concurrent changes complicate attribution'),el('p','Reported August update: turn restrictions near the Sportsplex and at North/Gottingen, plus planned Wyse Road lane changes. Compare exact intervention dates; do not attribute a combined change to adaptive signals alone.'),
   el('h3','Independent evaluation protocol'),el('p',d.evaluation.primaryMetric),el('p',d.evaluation.comparison),table(['Guardrails'],d.evaluation.guardrails.map(x=>[x])),table(['Missing inputs'],d.evaluation.requirements.map(x=>[x])),note(d.evaluation.decision));
  const src=el('div');for(const item of d.sources){const a=el('a',item.publisher+' · '+item.publishedOn);a.href=item.url;a.target='_blank';a.rel='noopener noreferrer';src.append(append(el('p'),a));}
  out.append(src,el('p',d.rights.attribution),disclose('Exact provenance and restrictions',{sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,projectionId:r.projectionId,accessObservation:d.accessObservation,limitations:d.limitations}));
  if(compact){out.append(link('Open project cost screen','delivery'));return;}
  out.append(el('h3','Conditional lifecycle cost screen'),note('Enter assumed full project costs, life, annual affected person journeys and value of time. The announced contribution is not automatically used as cost. Assumes constant annual values and zero real discount; results show a break-even threshold, not expected time savings. No costs or journeys are pre-filled.'));
  const form=el('form'),grid=el('div','','form-grid'),result=el('div');result.id='signal-break-even-result';
  const specs=[['capital','Assumed full capital cost (CAD)'],['operating','Annual operating cost (CAD)'],['years','Service life (years)'],['journeys','Annual affected person journeys'],['value','Value per person-hour (CAD)']];
  const inputs=Object.fromEntries(specs.map(([id,label])=>{const v=input('signal-'+id,'text','');v.inputMode=['years','journeys'].includes(id)?'numeric':'decimal';v.required=true;grid.append(field(label,v));return [id,v];}));
  const submit=el('button','Calculate break-even delay reduction','primary');form.append(grid,submit);out.append(form,result);
  form.addEventListener('submit',ev=>{ev.preventDefault();result.replaceChildren();try{
   if(!/^\d+$/.test(inputs.years.value)||!/^\d+$/.test(inputs.journeys.value))throw Error('Whole years and journeys required');
   const v=signalBreakEven({capitalCents:cents(inputs.capital.value),annualOperatingCents:cents(inputs.operating.value),years:Number(inputs.years.value),annualPersonJourneys:Number(inputs.journeys.value),valuePerPersonHourCents:cents(inputs.value.value)});
   result.append(table(['Conditional measure','Result'],[['Undiscounted lifecycle cost',money(v.lifeCostCents)],['Minimum whole seconds saved per affected person journey',num(v.minimumWholeSeconds)]]),note('This is an arithmetic threshold only, not a forecast, net societal benefit or project approval. Test discounting, replacement, time distribution, safety and equity before an expansion decision.'));
  }catch(e){result.append(note(e.message));}});
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Signal project unavailable or verification failed. No outcomes inferred.';});
 return s;
}
async function departmentOperations(ctx,map,host,actualServices,initialDepartment=null){
 const [a,w]=await Promise.allSettled([loadOperatingAgenda(context(ctx)),nativeHistory(ctx)]);if(!active(ctx))return;
 const agenda=a.status==='fulfilled'?a.value:null,world=w.status==='fulfilled'?w.value:null;
 const eighthExecution=ctx.cutoff>='2026-12-14'?(await commandHistory(ctx).catch(()=>({}))).eighthExecution:null;if(!active(ctx))return;
 const depts=Object.entries(map.departments),picker=select('department-operation',depts.map(([id,d])=>[id,d.name]));
 picker.value=depts.some(([id])=>id===initialDepartment)?initialDepartment:'planning';const periods=world?.periods??[],period=select('department-period',periods.length?periods.map(p=>[String(p.period),'Simulated period '+p.period+' · '+p.window.startInclusive]):[['','No qualified executed period']]);
 if(periods.length)period.value=String(periods.at(-1).period);else period.disabled=true;
 const body=el('div'),controls=el('div','','split');controls.append(field('Department or oversight function',picker),scopePanel(field('Executed synthetic period',period),'ai'));host.append(controls,body);
 const resourceLabels={shared_staff_hours:'Shared staff hours',shared_equipment_hours:'Shared equipment hours',shared_servicing_review_slots:'Shared servicing review slots'};
 const render=()=>{
  const id=picker.value,d=map.departments[id],p=periods.find(x=>String(x.period)===period.value),program=p?.programs[id];
  body.replaceChildren(el('h3',d.name),note('Actual current service capacity, budget and outcomes remain unestablished. The selected synthetic period is not elapsed real time.'));
  const refs=map.mapping.filter(x=>x.departments.includes(id)),records=map.collections.filter(x=>x.departments.includes(id));
  body.append(el('p',num(refs.length)+' original inventory references · '+num(records.length)+' routed historical collections'));
  const sim=scopePanel(el('div'),'ai'),real=scopePanel(el('div'),'real'),comp=scopePanel(el('div'),'compare');body.append(sim,real,comp);
  if(p&&program){
   sim.append(tag('Executed synthetic program','synthetic'),el('p',program.scope),
    table(['Program measure','Selected period'],[['Modeled workload',num(program.modeledNeed)],['Attempted work',num(program.attempts)],['Modeled completed work',num(program.completed)+' '+program.unit],['Within-program attainment',(program.attainmentBp/100).toFixed(2)+'%'],['Selected alternative',program.alternative],['Hypothetical reserved funding',money(program.reservedCents)],['Hypothetical allocation',money(program.allocatedCents)],['Next simulated reassessment',p.reassessAtSimulatedDate]]),
    table(['Shared capacity','Department demand','All program demand','Assumed capacity'],Object.entries(p.resources).map(([k,v])=>[resourceLabels[k]??k,num(program.resourceDemands[k]),num(v.demand),num(v.capacity)])),
    table(['Simulated period','Modeled need','Completed ('+program.unit+')','Allocated (CAD)'],periods.map(q=>[q.period,num(q.programs[id].modeledNeed),num(q.programs[id].completed),money(q.programs[id].allocatedCents)])));
  }else if(p){
   sim.append(tag('Executed synthetic oversight context','synthetic'));
   const oversight={
    treasury:[['Annual assumed envelope',money(p.simulatedBudget.annualEnvelopeCents)],['Reserved',money(p.simulatedBudget.reservedCents)],['Allocated',money(p.simulatedBudget.allocatedCents)],['Unassigned',money(p.simulatedBudget.unassignedCents)],['Reserved but unallocated',money(p.simulatedBudget.unallocatedReservedCents)]],
    governance:[['Simulated decision',p.decision.status],['Selection method',p.decision.method],['Actual policy eligible','No'],['District geometry','Unknown'],['Reassessment (simulated)',p.reassessAtSimulatedDate]],
    audit:[['Budget and resources conserved',p.audit.budgetAndResourceConservation?'Yes':'No'],['Stocks conserved',p.audit.stockConservation?'Yes':'No'],['Exact snapshot reproduced',p.audit.exactSnapshotReproduced?'Yes':'No'],['Frozen agenda reproduced',p.audit.frozenAgendaReproduced?'Yes':'No'],['External independent review','Not claimed']],
    science:[['Evidence cutoff',p.cutoff],['Empirical validation','Not established'],['Model versions',p.audit.modelVersions.join(', ')],['Portfolio evaluations (balanced)',num(p.alternatives.balanced.portfoliosEvaluated)],['Observed outcomes','Unknown']]
   };
   sim.append(table(['Oversight measure','Selected period'],oversight[id]??[['Status','No program recorded']]));
  }else sim.append(note('Executed synthetic department history unavailable at selected cutoff.'));
  // Retained historical evidence and the executed hypothetical world are displayed side by side, never subtracted.
  if(id==='mobility'||id==='works'){
   const mobility=id==='mobility',e=mobility?actualServices.transit:actualServices.facilities;
   const record=e&&(mobility?e.bundle.records.find(r=>r.id==='transit-on-time-2024-25'):e.bundle.groups.find(g=>g.id==='never-assessed'));
   const actual=record?(mobility?record.value+'% · '+record.yearAsReported+' annual reported on-time performance':num(record.count)+' buildings · historical never-assessed group; observation date unknown'):'Qualified historical observation unavailable at selected cutoff';
   const denominator=world?.registeredAssumptions.coreProfile.mobility.observations;
   const modeled=p?(mobility?num(p.openingState.core.transitOnTime)+' → '+num(p.closingState.core.transitOnTime)+' of '+num(denominator)+' assumed observations':num(p.openingState.core.facilityRemaining)+' → '+num(p.closingState.core.facilityRemaining)+' modeled buildings remaining'):'Executed synthetic period unavailable at selected cutoff';
   const actualOnly=scopePanel(el('div'),'real-only');actualOnly.append(el('h3','Retained actual service evidence'),el('p',actual),note('Current actual condition is unknown.'));if(record)actualOnly.append(link('Inspect historical source and qualification',docPath(mobility?'transit':'facilities')));real.append(actualOnly);
   comp.append(el('h3','Actual evidence versus experimental service state'),
    table(['Retained historical observation','Current actual condition','Selected simulated period'],[[actual,'Unknown',modeled]]),
    note(mobility?'Historical reported percentages and synthetic on-time equivalents do not share a verified denominator or evaluation period. No actual-versus-simulated improvement is calculated.':'A historical audit cohort and the modeled remaining cohort do not establish the current real backlog. No actual-versus-simulated improvement is calculated.'));
   if(record)comp.append(link('Inspect historical source and qualification',docPath(mobility?'transit':'facilities')),el('p','Evidence identity: '+e.artifactSha256,'mono'));
  }
  if(id==='mobility'){
   real.append(adaptiveSignalPanel(ctx,true));
   real.append(robieOptionsPanel(ctx));
   real.append(schoolTravelPanel(ctx));
   real.append(transitReliabilityBenchmarkPanel(actualServices.transit));
   real.append(transitDraftBudgetPanel(ctx,true));
   real.append(millCovePanel(ctx,true));
   const finance=el('div');finance.id='transit-department-finance';real.append(finance);finance.append(el('h3','Historical transit financial context'));
   try{if(!actualServices.transitFinance)throw Error('withheld');finance.append(...transitFinancialNodes(actualServices.transitFinance));}catch{finance.append(note('Historical transit financial context unavailable at selected cutoff. No amount inferred.'));}
  }
  if(id==='water'){
   const rates=el('div');rates.id='water-department-rates';real.append(rates);rates.append(el('h3','Reported Halifax Water metered charges'));
   if(actualServices.utilityRates)rates.append(...utilityRateNodes(actualServices.utilityRates),link('Inspect Treasury','money'));else rates.append(note('Reported utility charges unavailable at selected cutoff.'));
   const panel=el('div');panel.id='water-department-closeouts';real.append(panel);panel.append(el('h3','Historical Halifax Water project closeouts'));
   try{if(!actualServices.waterCloseouts)throw Error('withheld');panel.append(...waterCloseoutNodes(actualServices.waterCloseouts));}catch{panel.append(note('Historical utility closeouts unavailable at selected cutoff. No amount inferred.'));}
   const approvals=utilityPanel(ctx,context(ctx));approvals.id='water-department-approvals';real.append(approvals);
  }
  if(id==='works'){
   real.append(el('h3','Historical winter operations'));
   if(actualServices.winter)real.append(...winterEvidenceNodes(actualServices.winter));else real.append(note('Historical winter operations evidence unavailable at selected cutoff.'));
  }
  if(id==='economy'){
   const labour=el('div');labour.id='department-labour-market';labour.append(el('h3','Reported Halifax and East Hants labour market'));real.append(labour);
   if(ctx.cutoff>='2026-12-04')labour.append(...novemberLabourNodes(actualServices.novemberLabour));
   if(actualServices.labourMarket)labour.append(...labourMarketNodes(actualServices.labourMarket));else labour.append(note('Reported labour estimates unavailable at selected cutoff.'));
  }
  if(['planning','mobility'].includes(id)){
   const proximity=el('div');proximity.id='department-housing-transit-access';proximity.append(el('h3','Housing near public transit'));real.append(proximity);
   if(actualServices.housingTransitAccess)proximity.append(...housingTransitAccessNodes(actualServices.housingTransitAccess),link(id==='planning'?'Inspect Transportation department':'Inspect Planning department',id==='planning'?'services?department=mobility':'services?department=planning'));else proximity.append(note('Reported housing-transit context unavailable at selected cutoff.'));
  }
  if(['planning','economy'].includes(id)){
   const construction=el('div');construction.id='department-housing-construction';construction.append(el('h3','Reported Halifax housing construction'));real.append(construction);
   if(actualServices.housingConstruction)construction.append(...housingConstructionNodes(actualServices.housingConstruction));else construction.append(note('Reported construction context unavailable at selected cutoff.'));
   const permits=el('div');permits.id='department-building-permits';permits.append(el('h3','Reported Halifax CMA building permits'));real.append(permits);
   if(actualServices.buildingPermits)permits.append(...buildingPermitNodes(actualServices.buildingPermits));else permits.append(note('Reported permit context unavailable at selected cutoff.'));
   const development=el('div');development.id='department-development-values';development.append(el('h3','Reported building activity values'));real.append(development);
   if(actualServices.developmentValues)development.append(...developmentValueNodes(actualServices.developmentValues));else development.append(note('Reported development values unavailable at selected cutoff.'));
   const prices=el('div');prices.id='department-price-indices';prices.append(el('h3','Reported consumer and new housing prices'));real.append(prices);
   if(actualServices.priceIndices)prices.append(...priceIndexNodes(actualServices.priceIndices));else prices.append(note('Reported price indices unavailable at selected cutoff.'));
   const affordability=el('div');affordability.id='department-provincial-affordability';affordability.append(el('h3','Provincial food prices and wage context'),...provincialAffordabilityNodes(actualServices.provincialAffordability));real.append(affordability);
   const market=el('div');market.id='department-market-stock';market.append(el('h3','Business activity, new condo prices and housing stock'));real.append(market);
   if(actualServices.marketStock)market.append(...marketStockNodes(actualServices.marketStock));else market.append(note('Reported market and stock context unavailable at selected cutoff or verification failed.'));
  }
  if(['planning','works','mobility','water'].includes(id)){
   const project=el('div');project.id='department-development-pipeline';project.append(el('h3','Reported Highway 102 development pipeline'));real.append(project);
   if(actualServices.developmentPipeline)project.append(...developmentPipelineNodes(actualServices.developmentPipeline),link('Inspect project delivery','delivery'));else project.append(note('Reported development pipeline unavailable at selected cutoff.'));
  }
  if(id==='planning'){
   const audit=el('div');audit.id='housing-procurement-department';audit.append(el('h3','Historical provincial housing procurement audit'));real.append(audit);
   try{if(!actualServices.housingAudit)throw Error('withheld');audit.append(...housingProcurementAuditNodes(actualServices.housingAudit));}catch{audit.append(note('Historical provincial housing audit unavailable at selected cutoff.'));}
   real.append(el('h3','Reported planning requirements and milestones'));
   if(actualServices.planningRequirements)real.append(...planningRequirementsNodes(actualServices.planningRequirements));else real.append(note('Reported planning requirements unavailable at selected cutoff.'));
   real.append(el('h3','Historical special planning area progress'));
   if(actualServices.housingSpa)real.append(...housingSpaNodes(actualServices.housingSpa));else real.append(note('Historical provincial housing programme evidence unavailable at selected cutoff.'));
   real.append(el('h3','Reported rental affordability'));
   if(actualServices.community)real.append(...communityEvidenceNodes(actualServices.community,'housing'));else real.append(note('Reported rental affordability unavailable at selected cutoff.'));
  }
  if(id==='wellbeing'){
   real.append(el('h3','Reported community well-being'));
   if(actualServices.community)real.append(...communityEvidenceNodes(actualServices.community,'wellbeing'));else real.append(note('Reported community well-being unavailable at selected cutoff.'));
  }
  if(id==='planning'||id==='wellbeing'){
   real.append(el('h3','Historical homelessness counts'));
   if(actualServices.homelessness)real.append(...homelessnessEvidenceNodes(actualServices.homelessness));else real.append(note('Historical homelessness counts unavailable at selected cutoff.'));
   real.append(el('h3','Reported and planned supportive housing'));
   if(actualServices.supportiveHousing)real.append(...supportiveHousingNodes(actualServices.supportiveHousing));else real.append(note('Supportive housing announcement unavailable at selected cutoff.'));
  }
  if(id==='safety'||id==='wellbeing'){
   const panel=el('div');panel.id='ambulance-department-evidence';panel.append(el('h3','Historical ambulance and hospital transfer evidence'));real.append(panel);
   try{if(!actualServices.ambulanceService)throw Error('withheld');panel.append(...ambulanceServiceNodes(actualServices.ambulanceService,actualServices.ambulancePay));}catch{panel.append(note('Historical ambulance evidence unavailable at selected cutoff or qualification mismatch. No result inferred.'));}
  }
  if(id==='economy'){
   real.append(el('h3','Historical airport traffic'));
   if(actualServices.entities)real.append(...airportEvidenceNodes(actualServices.entities));else real.append(note('Historical airport evidence unavailable at selected cutoff.'));
  }
  if(id==='culture'){
   real.append(el('h3','Historical library service activity'));
   if(actualServices.libraries)real.append(...libraryEvidenceNodes(actualServices.libraries));else real.append(note('Historical library evidence unavailable at selected cutoff.'));
  }
  if(eighthExecution&&eighthExecution.worlds.realistic.programs[id]){const r=eighthExecution.worlds.realistic.programs[id];sim.append(el('h3','Executed eighth-period continuation'),el('p',num(r.completed)+' '+r.unit+' · '+money(r.allocatedCents)+' modeled allocation.'),note('Separate authenticated execution summary; not canonical public admission or actual outcome.'),link('Inspect full eighth-period execution','policy'));}
  if(p)sim.append(el('p','Frozen period: '+p.periodId,'mono'),link('Inspect full government decision and alternatives','policy?period='+p.period),disclose('Exact selected simulated period provenance',periodProof(world,p)));
  body.append(el('h3','Evidence-led work programme'));
  const tasks=agenda?.entries.filter(x=>x.department===id)??[];
  if(tasks.length){for(const t of tasks)body.append(append(el('div','','entry'),append(el('div'),el('strong',t.title),el('p',t.summary),el('p',t.nextAction)),link('Inspect evidence workspace',t.route)));}else body.append(el('p',agenda?'No direct agenda item assigned at this retained checkpoint; absence is not a completed task.':'Evidence agenda unavailable at selected cutoff.','muted'));
  body.append(el('h3','Outstanding evidence dependencies'));const gaps=el('ul');for(const gap of d.gaps)gaps.append(el('li',gap));body.append(gaps);
  body.append(el('h3','Retained source records'));for(const c of records){const e=CATALOG.find(x=>x.path===c.sourcePath);if(e)body.append(append(el('p'),available(e,ctx.cutoff)?link(e.title,docPath(e.id)):el('span',e.title+' · withheld at cutoff')));}
  body.append(link('Review complete source and authority register','assurance'));
 };
 picker.addEventListener('change',render);period.addEventListener('change',render);render();
}
async function services(ctx,params){
 root.append(head('Services / community conditions','Service intelligence','Historical service evidence, departmental responsibilities and explicit gaps.'));
 if(ctx.cutoff>='2026-12-07'&&params.get('department')==='mobility')root.append(scopePanel(herringCoveDecisionPanel(ctx),'real'));
 const split=el('div','','split'),t=section('Transit reliability','Reported annual timepoint percentages'),a=section('Facility assessment cohorts','No combined population inferred');split.append(t,a);root.append(scopePanel(split,'real'));
 const [tr,fa,lib,entities,housingSpa,winter,community,homelessness,transitFinance,waterCloseouts,supportiveHousing,housingAudit,ambulanceService,ambulancePay,planningRequirements,developmentPipeline,buildingPermits,housingConstruction,housingTransitAccess,labourMarket,utilityRates,developmentValues,priceIndices,marketStock,provincialAffordability,novemberLabour]=await Promise.allSettled([loadEvidence('transit',context(ctx)),loadEvidence('facilities',context(ctx)),loadLibraryEvidence(context(ctx)),loadReportedEntities(context(ctx)),loadHousingSpaContext(context(ctx)),loadEvidence('winter',context(ctx)),loadCommunityWellbeingContext(context(ctx)),loadHomelessnessCountContext(context(ctx)),loadEvidence('transit-finance',context(ctx)),loadEvidence('water-projects',context(ctx)),loadSupportiveHousingContext(context(ctx)),loadEvidence('housing-audit',context(ctx)),loadEvidence('ambulance-service',context(ctx)),loadEvidence('ambulance-pay',context(ctx)),loadPlanningRequirementsContext(context(ctx)),loadDevelopmentPipelineContext(context(ctx)),loadBuildingPermitContext(context(ctx)),loadHousingConstructionContext(context(ctx)),loadHousingTransitAccessContext(context(ctx)),loadLabourMarketContext(context(ctx)),loadUtilityRateContext(context(ctx)),loadDevelopmentValueContext(context(ctx)),loadPriceIndexContext(context(ctx)),loadMarketStockContext(context(ctx)),loadProvincialAffordability(context(ctx)),loadNovemberLabourRelease(context(ctx))]);if(!active(ctx))return;
 if(tr.status==='fulfilled'){const b=tr.value.bundle;t.append(bars(b.records.filter(r=>r.groupId==='reliability')),el('p','Annual reported percentages; exact denominators, current results and historical method comparability unestablished.','muted'),link('Explore transit records',docPath('transit')));}else t.append(note('Historical transit evidence unavailable at cutoff.'));
 if(fa.status==='fulfilled'){for(const g of fa.value.bundle.groups)a.append(append(el('div','','entry'),append(el('div'),el('strong',g.label),el('p','Historical source group; current status unknown.')),el('strong',num(g.count))));a.append(link('Explore facility records',docPath('facilities')),el('p','Never assessed and not reassessed for over ten years remain distinct source groups.','muted'));}else a.append(note('Historical facility evidence unavailable at cutoff.'));
 const operations=section('Department operations','Ten program domains and four oversight functions · retained government history');root.append(operations);
 const d=section('Responsibility boundaries');d.append(el('p','Municipal services, Halifax Water, health and provincial programs have distinct authorities. No operational control is implied. Department-specific current performance and capacity remain unqualified.'),link('Evidence and authority review','assurance'));root.append(d);const dirs=section('Departmental responsibility index','14 research workspaces, not a certified current organizational chart');dirs.id='department-responsibility-index';root.append(dirs);
 try{const {map}=await loadResponsibilityIndex(context(ctx));if(!active(ctx))return;await departmentOperations(ctx,map,operations,{transit:tr.status==='fulfilled'?tr.value:null,transitFinance:transitFinance.status==='fulfilled'?transitFinance.value:null,waterCloseouts:waterCloseouts.status==='fulfilled'?waterCloseouts.value:null,facilities:fa.status==='fulfilled'?fa.value:null,libraries:lib.status==='fulfilled'?lib.value:null,entities:entities.status==='fulfilled'?entities.value:null,housingSpa:housingSpa.status==='fulfilled'?housingSpa.value:null,winter:winter.status==='fulfilled'?winter.value:null,community:community.status==='fulfilled'?community.value:null,homelessness:homelessness.status==='fulfilled'?homelessness.value:null,supportiveHousing:supportiveHousing.status==='fulfilled'?supportiveHousing.value:null,housingAudit:housingAudit.status==='fulfilled'?housingAudit.value:null,ambulanceService:ambulanceService.status==='fulfilled'?ambulanceService.value:null,ambulancePay:ambulancePay.status==='fulfilled'?ambulancePay.value:null,planningRequirements:planningRequirements.status==='fulfilled'?planningRequirements.value:null,developmentPipeline:developmentPipeline.status==='fulfilled'?developmentPipeline.value:null,buildingPermits:buildingPermits.status==='fulfilled'?buildingPermits.value:null,housingConstruction:housingConstruction.status==='fulfilled'?housingConstruction.value:null,housingTransitAccess:housingTransitAccess.status==='fulfilled'?housingTransitAccess.value:null,labourMarket:labourMarket.status==='fulfilled'?labourMarket.value:null,utilityRates:utilityRates.status==='fulfilled'?utilityRates.value:null,developmentValues:developmentValues.status==='fulfilled'?developmentValues.value:null,priceIndices:priceIndices.status==='fulfilled'?priceIndices.value:null,marketStock:marketStock.status==='fulfilled'?marketStock.value:null,provincialAffordability:provincialAffordability.status==='fulfilled'?provincialAffordability.value:null,novemberLabour:novemberLabour.status==='fulfilled'?novemberLabour.value:null},params.get('department'));if(!active(ctx))return;for(const [id,dept] of Object.entries(map.departments)){const detail=el('details');detail.append(el('summary',dept.name+' · '+map.mapping.filter(r=>r.departments.includes(id)).length+' routed references'));const relevant=map.collections.filter(c=>c.departments.includes(id));for(const c of relevant){const match=CATALOG.find(e=>e.path===c.sourcePath);if(match)detail.append(append(el('p'),link(match.title,docPath(match.id))));}detail.append(el('h3','Outstanding evidence'));const ul=el('ul');for(const gap of dept.gaps)ul.append(el('li',gap));detail.append(ul);dirs.append(detail);}}catch{if(active(ctx))dirs.append(note('Exact responsibility map unavailable at cutoff.'));}if(active(ctx))root.append(directory(ctx,'services'));
}
// Preserve a single semantic table and exact values; narrow screens reflow the same rows.
function treasuryTable(headers,rows){
 const wrap=table(headers,rows);wrap.classList.add('treasury-responsive');
 const t=wrap.querySelector('table');t.setAttribute('role','table');
 t.querySelectorAll('thead,tbody').forEach(group=>group.setAttribute('role','rowgroup'));
 t.querySelectorAll('tr').forEach(row=>row.setAttribute('role','row'));
 t.querySelectorAll('th').forEach(th=>th.setAttribute('role','columnheader'));
 t.querySelectorAll('tbody tr').forEach(row=>Array.from(row.cells,(cell,i)=>{
  cell.setAttribute('role',i===0?'rowheader':'cell');cell.dataset.columnLabel=headers[i];
 }));return wrap;
}
function integratedEighthTreasury(periods,matched,linked,paired,progression,eighthExecution,coordinatedRecovery,correctiveRecovery){
 const keys=['annualEnvelopeCents','reservedCents','allocatedCents','unallocatedReservedCents','unassignedCents'];
 const total=values=>{if(values.some(v=>!Number.isSafeInteger(v)||v<0))throw Error('Integrated budget value out of bounds');const n=values.reduce((a,b)=>a+b,0);if(!Number.isSafeInteger(n))throw Error('Integrated budget total out of bounds');return n;};
 const verify=b=>{keys.forEach(k=>total([b[k]]));if(total([b.allocatedCents,b.unallocatedReservedCents])!==b.reservedCents||total([b.reservedCents,b.unassignedCents])!==b.annualEnvelopeCents)throw Error('Integrated budget conservation mismatch');return b;};
 const rows=[...matched.result.periods.map(p=>({period:p.period,window:p.window,budget:p.integratedSimulatedBudget})),...linked.result.periods.map(p=>({period:p.period,window:p.integrated.window,budget:p.integrated.budget})),...[paired,progression].map(p=>({period:p.result.period,window:p.result.worlds.integrated.window,budget:p.result.worlds.integrated.budget}))];
 if(rows.length!==7||periods.length!==7||rows.some((p,i)=>p.period!==i+1||periods[i].period!==p.period||p.window.startInclusive!==periods[i].window.startInclusive||p.window.endExclusive!==periods[i].window.endExclusive))throw Error('Integrated budget historical scope mismatch');
 const all=Object.fromEntries(keys.map(k=>[k,total(rows.map(p=>verify(p.budget)[k]))]));
 const prior=rows.at(-1).budget,w=coordinatedRecovery.summary.worlds.integrated,c=correctiveRecovery.worlds.integrated,b=verify(eighthExecution.worlds.integrated.budget);
 const service=w.alternatives.find(x=>x.policy===w.selectedPolicy).adverseAllocationCents,correction=c.cases.find(x=>x.case===c.realizedCase).allocationCents,added=total([service,correction]);
 if(added>prior.unallocatedReservedCents)throw Error('Integrated corrective allocation exceeds existing reserve');
 const combined=verify({annualEnvelopeCents:total([all.annualEnvelopeCents,b.annualEnvelopeCents]),reservedCents:total([all.reservedCents,b.reservedCents]),allocatedCents:total([all.allocatedCents,added,b.allocatedCents]),unallocatedReservedCents:total([all.unallocatedReservedCents-added,b.unallocatedReservedCents]),unassignedCents:total([all.unassignedCents,b.unassignedCents])});
 return {prior:prior.allocatedCents,service,correction,corrected:total([prior.allocatedCents,added]),eighth:b.allocatedCents,combined};
}
async function experimentalTreasury(ctx,initialPeriod=null){
 const host=section('Executed experimental budgets','Realistic-authority retained periods · separate from actual municipal accounts');host.id='experimental-treasury';root.append(scopePanel(host,'ai'));
 try{
  const [world,{map}]=await Promise.all([nativeHistory(ctx),loadResponsibilityIndex(context(ctx))]);if(!active(ctx))return;
  const periods=world.periods,domains=['works','mobility','planning','economy','safety','wellbeing','environment','water','culture','procurement'];
  const total=values=>{const n=values.reduce((a,b)=>a+b,0);if(!Number.isSafeInteger(n)||n<0)throw Error('Budget total out of bounds');return n;};
  const summarize=ps=>Object.fromEntries(['annualEnvelopeCents','reservedCents','allocatedCents','unallocatedReservedCents','unassignedCents'].map(k=>[k,total(ps.map(p=>p.simulatedBudget[k]))]));
  const all=summarize(periods);
  host.append(tag('Executed synthetic budgetary memos','historical'),
   note('These are allocations inside the registered hypothetical experiment, not an approved HRM budget, cash expenditure, debt, balance or actual affordability result. Each simulated year renews its assumed envelope; no carryover of unused capacity is inferred.'),
   treasuryTable(['Simulated period','Assumed envelope','Reserved','Allocated','Unallocated reserved','Unassigned'],
    [...periods.map(p=>[append(el('span','','treasury-period-range'),el('span',p.window.startInclusive,'treasury-period-date'),document.createTextNode(' '),el('span','to '+p.window.endExclusive,'treasury-period-date')),...['annualEnvelopeCents','reservedCents','allocatedCents','unallocatedReservedCents','unassignedCents'].map(k=>money(p.simulatedBudget[k]))]),
     ['All retained periods',...['annualEnvelopeCents','reservedCents','allocatedCents','unallocatedReservedCents','unassignedCents'].map(k=>money(all[k]))]]));
  const picker=select('treasury-sim-period',[['all','All retained periods'],...periods.map(p=>[String(p.period),'Simulated period '+p.period+' · '+p.window.startInclusive])]),detail=el('div');detail.id='treasury-sim-detail';if(periods.some(p=>String(p.period)===initialPeriod))picker.value=initialPeriod;
  const render=()=>{
   const selected=periods.filter(p=>picker.value==='all'||String(p.period)===picker.value),a=summarize(selected);
   const label=picker.value==='all'?'All retained simulated periods':'Simulated period '+selected[0].period;
   const rows=domains.map(d=>{const reserved=total(selected.map(p=>p.programs[d].reservedCents)),allocated=total(selected.map(p=>p.programs[d].allocatedCents));return {d,reserved,allocated,remaining:reserved-allocated};});
   if(total(rows.map(x=>x.reserved))!==a.reservedCents||total(rows.map(x=>x.allocated))!==a.allocatedCents||a.allocatedCents+a.unallocatedReservedCents+a.unassignedCents!==a.annualEnvelopeCents||total(rows.map(x=>x.remaining))!==a.unallocatedReservedCents)throw Error('Executed budget conservation mismatch');
   detail.replaceChildren(el('h3',label),el('p',money(a.allocatedCents)+' modeled allocations of '+money(a.annualEnvelopeCents)+' assumed capacity.'),
    treasuryTable(['Program','Reserved (CAD)','Allocated (CAD)','Unallocated reserved (CAD)'],rows.map(x=>[map.departments[x.d].name,money(x.reserved),money(x.allocated),money(x.remaining)])),
    el('p','Budget conservation verified: allocations + unallocated reservations + unassigned capacity = assumed envelope.'),
    note('Actual HRM budget comparison unavailable: no current comparable audited balance or appropriation baseline is admitted. No real-versus-simulated financial difference is calculated.'));
   if(selected.length===1){
    const p=selected[0],labels={balanced:'Balanced max-min',weighted:'Weighted attainment',no_program:'No additional program'};
    detail.append(el('h3','Policy budget alternatives on this period’s opening state'),
     treasuryTable(['Policy rule','Disposition','Reserved (CAD)','Allocated (CAD)','Modeled housing supports','Minimum attainment'],Object.entries(p.alternatives).map(([k,v])=>[labels[k],v.selected?'Adopted in simulation':'Comparator',v.reservedCents===null?'Unavailable':money(v.reservedCents),v.allocatedCents===null?'Unavailable':money(v.allocatedCents),num(v.housingCompletions),v.minimumPositiveNeedAttainmentBp===null?'Unknown':(v.minimumPositiveNeedAttainmentBp/100).toFixed(2)+'%'])),
     note('Comparators are evaluated from this exact opening state, not independent implemented trajectories. Do not add their alternative costs across periods.'),
     disclose('Exact simulated allocation ledger and period audit',{periodId:p.periodId,priorPeriodId:p.priorPeriodId,ledger:p.simulatedLedger,audit:p.audit,proof:periodProof(world,p)}));
   }else detail.append(note('Choose an individual period to inspect its alternative budget choices and exact allocation ledger.'));
   detail.append(disclose('Frozen budget evidence',{proofs:historyProof(world),periodIds:selected.map(p=>p.periodId),evidenceCutoffs:selected.map(p=>p.cutoff),actualLedgerPostings:world.actualLedgerPostings,limits:world.limitations}),link('Inspect executed policy decisions',selected.length===1?'policy?period='+selected[0].period:'policy'),el('span',' · '),link('Inspect departmental outcomes','services'));
  };
  picker.addEventListener('change',()=>{try{render();}catch{detail.replaceChildren(note('Selected simulated budget could not be reconciled. No partial totals inferred.'));}});host.append(field('Budget period',picker),detail);render();
  if(ctx.cutoff>='2026-12-14'){
   const {eighthExecution,coordinatedRecovery,correctiveRecovery,matched,linked,paired,progression}=await commandHistory(ctx);
   if(active(ctx)&&eighthExecution&&coordinatedRecovery&&correctiveRecovery){
    const continuation=eighthExecutionNodes(eighthExecution,'realistic');
    const earlier=periods.at(-1),w=coordinatedRecovery.summary.worlds.realistic,c=correctiveRecovery.worlds.realistic;
    const service=w.alternatives.find(x=>x.policy===w.selectedPolicy).adverseAllocationCents;
    const correction=c.cases.find(x=>x.case===c.realizedCase).allocationCents;
    const added=total([service,correction]),b=eighthExecution.worlds.realistic.budget;
    if(periods.length!==7||earlier.period!==7||added>earlier.simulatedBudget.unallocatedReservedCents)throw Error('Eighth budget predecessor mismatch');
    const corrected=total([earlier.simulatedBudget.allocatedCents,added]);
    const combined={annualEnvelopeCents:total([all.annualEnvelopeCents,b.annualEnvelopeCents]),allocatedCents:total([all.allocatedCents,added,b.allocatedCents]),unallocatedReservedCents:total([all.unallocatedReservedCents-added,b.unallocatedReservedCents]),unassignedCents:total([all.unassignedCents,b.unassignedCents])};
    if(combined.allocatedCents+combined.unallocatedReservedCents+combined.unassignedCents!==combined.annualEnvelopeCents)throw Error('Corrected cumulative budget mismatch');
    const bridge=el('div');bridge.id='eighth-treasury-bridge';
    bridge.append(el('h4','Realistic authority · corrected cumulative budget (separate from the retained historical tables)'),
     table(['Budget bridge','Modeled CAD'],[['Original period seven allocation',money(earlier.simulatedBudget.allocatedCents)],['Service recovery',money(service)],['Corrective housing recovery',money(correction)],['Corrected period seven allocation',money(corrected)],['Period eight allocation',money(b.allocatedCents)],['Eight-period cumulative allocations',money(combined.allocatedCents)],['Cumulative unallocated reserves',money(combined.unallocatedReservedCents)],['Cumulative unassigned capacity',money(combined.unassignedCents)],['Cumulative assumed envelope',money(combined.annualEnvelopeCents)]]),
     note('Recovery allocations use existing simulated reservations; no extra budget envelope is introduced. This is an exact derived bridge from separate retained records, not a rewritten historical ledger or actual financial account.'));
    continuation.append(bridge);
    if(matched&&linked&&paired&&progression){
     const detail=el('details');detail.id='eighth-integrated-treasury-bridge';detail.append(el('summary','Integrated authority · corrected cumulative budget'));
     try{const i=integratedEighthTreasury(periods,matched,linked,paired,progression,eighthExecution,coordinatedRecovery,correctiveRecovery),a=i.combined;
      detail.append(treasuryTable(['Budget bridge','Modeled CAD'],[['Original period seven allocation',money(i.prior)],['Service recovery',money(i.service)],['Corrective housing recovery',money(i.correction)],['Corrected period seven allocation',money(i.corrected)],['Period eight allocation',money(i.eighth)],['Eight-period cumulative allocations',money(a.allocatedCents)],['Cumulative unallocated reserves',money(a.unallocatedReservedCents)],['Cumulative unassigned capacity',money(a.unassignedCents)],['Cumulative assumed envelope',money(a.annualEnvelopeCents)]]),note('Separate integrated-authority hypothetical ledger; not additive to the realistic world or actual public accounts.'));
     }catch{detail.append(note('Integrated-authority cumulative budget unavailable: historical or reserve reconciliation failed.'));}
     continuation.append(detail);
    }
    root.append(scopePanel(continuation,'ai'));
   }
  }
 }catch{if(active(ctx))host.replaceChildren(el('h2','Executed experimental budgets'),note('Executed synthetic budgets unavailable at selected cutoff or archive verification failed. No actual amounts inferred.'));}
}
function transitReliabilityBenchmarkPanel(doc){
 const s=el('div');s.id='transit-reliability-benchmark';s.append(el('h3','Historical reliability forecast check'));
 try{
  if(!doc)throw Error('Qualified historical evidence unavailable');
  const r=transitReliabilityBenchmark(doc),pp=bp=>(bp/100).toFixed(2)+' pp';
  s.append(tag('Retrospective benchmark, not a current forecast','historical'),
   el('p','Three simple rules were compared using only earlier years to calculate each one-year prediction. The last reported year, 2024/25, is held out of the development comparison.'),
   table(['Simple rule','Mean absolute error · 3 development years','Absolute error · final year'],r.methods.map(m=>[m.label,pp(m.developmentAbsoluteErrorSumBp/m.developmentFoldCount),pp(m.finalHoldoutAbsoluteErrorBp)])));
  const best=r.methods.filter(m=>r.developmentLowestErrorMethodIds.includes(m.id)).map(m=>m.label).join(', ');
  s.append(el('p','Lowest development error: '+best+'. This small retrospective comparison does not establish a preferred predictive model.'),
   note('All seven annual values come from the same retained historical report; earlier publication vintages, observation counts, early-arrival treatment and year-to-year comparability are not verified. Differences are percentage points on rounded published results, not passenger delays, causal effects or statistical uncertainty. No current prediction or model admission.'),
   el('h4','Before committing to a reliability intervention'),
   el('p','Obtain consistent route/timepoint denominators and arrival definitions; freeze comparable before/after measurement windows, separate concurrent service changes, and test against a matched untreated comparator. Obtain full capital, operating and maintenance costs before recommending funding.'));
  const detail=el('details');detail.append(el('summary','Inspect every retrospective calculation'),table(['Rule','Predicted year','Training through','Predicted','Reported','Absolute error','Split'],r.methods.flatMap(m=>m.folds.map(f=>[m.label,f.targetYear,f.trainingThrough,(f.predictedBp/100).toFixed(2)+'%',(f.actualBp/100).toFixed(0)+'%',pp(f.absoluteErrorBp),f.split==='final_holdout'?'Final holdout':'Development']))),link('Inspect exact retained transit evidence',docPath('transit')),disclose('Benchmark source identity and boundaries',{artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,reviewId:r.reviewId,sourcePdfPage:r.sourcePdfPage,reviewedOn:r.reviewedOn,methodComparabilityEstablished:r.methodComparabilityEstablished,independentHistoricalVintagesEstablished:r.independentHistoricalVintagesEstablished,empiricalValidationEstablished:r.empiricalValidationEstablished}));s.append(detail);
 }catch{s.append(note('Historical reliability benchmark unavailable at selected cutoff or qualification failed. No forecast substituted.'));}
 return s;
}
function transitFinancialNodes(r){
 const b=r.bundle,rows=b.revenueRecords,overall=rows.filter(x=>x.isOverall),parts=rows.filter(x=>!x.isOverall),rec=b.reconciliation;
 if(b.schemaVersion!=='halifax-transit-financial-context-v1'||b.reportingYearAsReported!=='2024/25'||b.currentStatusVerified!==false||b.units.currencyCode!==null||b.units.amountScale!==1||rows.length!==4||overall.length!==1||new Set(rows.map(x=>x.id)).size!==4||rows.some(x=>x.yearAsReported!==b.reportingYearAsReported||![x.actual,x.planned,x.actualMinusPlanned].every(Number.isSafeInteger)||x.actual-x.planned!==x.actualMinusPlanned)||b.revenueContext.annualExpensesEstablished!==false||b.revenueContext.includesAllFundingEstablished!==false)throw Error('Transit financial scope mismatch');
 const total=overall[0],actual=parts.reduce((n,x)=>n+x.actual,0),plan=parts.reduce((n,x)=>n+x.planned,0);
 if(rec.totalId!==total.id||rec.actualComponentSum!==actual||rec.actualReportedTotal!==total.actual||rec.componentSumMinusReportedTotal!==actual-total.actual||rec.plannedComponentSum!==plan||rec.plannedReportedTotal!==total.planned||plan!==total.planned||JSON.stringify([...rec.componentIds].sort())!==JSON.stringify(parts.map(x=>x.id).sort()))throw Error('Transit revenue reconciliation mismatch');
 const costs=b.costRecords,maintenance=b.maintenance;
 if(costs.length!==4||new Set(costs.map(x=>x.id)).size!==4||b.costContext.passengerDenominatorEstablished!==false||b.costContext.unroundedInputsAvailable!==false||costs.some(x=>!['percent','source dollars per passenger'].includes(x.unit)||x.priorYearAsReported!=='23/24'||x.currentYearAsReported!=='24/25')||maintenance.yearAsReported!=='2024/25')throw Error('Transit KPI scope mismatch');
 const dollars=x=>'$'+num(x),value=(x,u)=>u==='percent'?x+'%':'$'+x;
 return [tag('Historical staff-reported transit financial context','historical'),el('p','2024/25 reported overall revenue '+dollars(total.actual)+' versus '+dollars(total.planned)+' planned; '+b.revenueContext.sourceReportedOverallAbovePlanPercent+'% above plan as reported.'),
 table(['Service','Reported revenue','Planned revenue','Difference'],rows.map(x=>[x.serviceAsReported,dollars(x.actual),dollars(x.planned),dollars(x.actualMinusPlanned)])),
 note('The three service actuals sum to '+dollars(actual)+' — '+num(rec.componentSumMinusReportedTotal)+' source dollar above the reported overall total. Preserve both; do not add overlapping service and overall rows. Currency code and accounting basis unverified. Revenue is not all funding, annual expenses, surplus or cash collected.'),
 el('h3','Reported cost and recovery measures'),table(['Measure','Scope','23/24','24/25','Reported relative change'],costs.map(x=>[x.measureAsReported,x.divisionAsReported,value(x.priorRaw,x.unit),value(x.currentRaw,x.unit),x.sourceReportedChangePercent+'%'])),
 el('p','Bus maintenance: $'+maintenance.actualRaw+' per kilometre versus $'+maintenance.budgetRaw+' budgeted; '+maintenance.sourceReportedBelowBudgetPercent+'% below budget as reported.'),
 note('Different and overlapping denominators; rounded inputs do not establish annual expenses, ridership, subsidy, savings or causes of reliability. Current actual performance and finances remain unknown. No comparison with simulated funding is calculated.'),
 link('Inspect historical transit financial source records',docPath('transit-finance')),disclose('Exact transit financial provenance',{sourceURL:b.sourceURL,sourceSha256:b.sourceSha256,artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,limits:b.limits})];
}
async function transitFinancialPanel(ctx,host){
 try{
  const r=await loadEvidence('transit-finance',context(ctx));if(!active(ctx))return;
  const historical=transitFinancialNodes(r);
  if(ctx.cutoff>='2026-12-04'){
   const decision=el('div');decision.id='transit-revenue-decision-slice';host.append(decision);
   try{
    const service=await loadEvidence('transit',context(ctx));if(!active(ctx)||!host.isConnected)return;
    const q=transitRevenueDecisionSlice(r,service,ctx.cutoff),d=q.bridge,t=q.serviceContext.reliability;
    decision.append(el('h3','Transit revenue decision gate'),tag('Reviewed historical revenue reconciliation','historical'),el('p','2024/25 reported overall revenue variance: $'+num(d.reportedOverallVariance)+' above plan. The sum of service variances is $'+num(d.componentVarianceSum)+'; the one-dollar residual is retained. This is not a verified recurring cash saving.'),
     table(['Revenue service','Variance (source dollars)','Relative to plan'],q.rows.map(x=>[x.service,'$'+num(x.varianceSourceDollars),(x.varianceBp/100).toFixed(2)+'%'])),
     el('p','Same historical staff report: conventional bus timepoint reliability '+t.actualPercent+'% against '+t.targetPercent+'% target; '+t.gapPercentagePoints+' percentage-point shortfall. This does not establish current performance or a causal link to revenue.'),
     note('Current budget reduction eligible for credit: unknown. Current approved/amended budget, actual expenses, complete funding and recurring savings are not authenticated. Retain current service commitments until the financial and service evidence is reconciled.'),el('h4','Evidence needed before a budget decision'),append(el('ul'),...q.decision.requirements.map(x=>el('li',x))),append(el('div','','toolbar'),link('Inspect service performance','services?department=mobility'),button('Export historical revenue decision slice',()=>{if(active(ctx)&&host.isConnected)downloadDossier(q,'halifax-transit-revenue-decision-slice-2024-25.json');})),disclose('Exact primary report and decision boundaries',{evidence:q.evidence,sourceURL:q.sourceURL,sourceSha256:q.sourceSha256,bridge:q.bridge,serviceContext:q.serviceContext,limitations:q.limitations}));
   }catch{if(active(ctx)&&host.isConnected)decision.append(note('Historical revenue decision slice unavailable or verification failed. No budget reduction inferred.'));}
  }
  if(active(ctx))host.append(...historical);
 }catch{if(active(ctx))host.append(note('Historical transit financial context unavailable at selected cutoff. No amount inferred.'));}
}
function capitalAssetNodes(r){
 const b=r.bundle,rows=b.records.filter(x=>x.sourceMunicipalityLabel==='Halifax Regional Municipality'&&x.municipalityType==='regional'&&x.rowRole==='municipality'&&x.fiscalYear==='2021-2022');
 if(rows.length!==1||b.coverage.fiscalYear!=='2021-2022'||b.coverage.currentCoverage!==false)throw Error('Historical capital scope mismatch');
 const row=rows[0],v=Object.fromEntries(row.values.map(x=>[x.measure,x]));
 const keys=['gross_cost_opening','additions','disposals_write_downs','gross_cost_closing','accumulated_amortization_opening','annual_amortization','amortization_adjustments_disposals','accumulated_amortization_second_column','net_book_value'];
 if(row.values.length!==keys.length||Object.keys(v).length!==keys.length||keys.some(k=>!v[k]||v[k].availability!=='reported'||v[k].currency!==null||v[k].unitMultiplier!==null||!/^[-]?\d+$/.test(v[k].value)||v[k].rawValue.replaceAll(',','')!==v[k].value))throw Error('Historical capital amount scope mismatch');
 const amount=k=>BigInt(v[k].value),checks=[
  ['Opening gross cost + additions + disposals/write-downs = closing gross cost',amount(keys[0])+amount(keys[1])+amount(keys[2])-amount(keys[3])],
  ['Opening accumulated amortization + annual amortization + adjustments = closing accumulated amortization',amount(keys[4])+amount(keys[5])+amount(keys[6])-amount(keys[7])],
  ['Closing gross cost − closing accumulated amortization = net book value',amount(keys[3])-amount(keys[7])-amount(keys[8])]
 ];
 return [tag('Historical consolidated asset records','historical'),el('p','Nova Scotia Department of Municipal Affairs and Housing · Municipal Statistics Annual Report 2021–2022 · source-labelled Halifax Regional Municipality row'),
  table(['Reported measure','Date or reporting period','Source number'],keys.map(k=>{const x=v[k];return [x.sourceLabel,x.asOf??(x.periodStart+' to '+x.periodEnd),x.rawValue];})),
  el('p',checks.filter(x=>x[1]===0n).length+' of 3 capital-accounting identities reconcile exactly in the retained row.'),
  table(['Arithmetic identity','Residual (source units)'],checks.map(([label,residual])=>[label,String(residual)])),
  note('Historical consolidated source numbers only. Currency and monetary multiplier are unknown; no dollar formatting is applied. Asset accounting balances are not current asset condition, replacement cost, delivered projects, cash payments or an audited current financial position. Stocks and period movements are not additive. No cross-source municipality identity join is asserted.'),
  link('Inspect exact capital asset records',docPath('capital-assets','records')),disclose('Exact asset record and qualification',{source:b.source,sourceLocator:row.sourceLocator,artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,evidenceId:r.receipt.evidenceId,limits:b.limitations})];
}
function capitalAuditNodes(r){
 const b=r.bundle,rows=b.records,total=b.reportedTotal,keys=['projectsTested','carryForwardBudget','capitalBudget','totalWorkplan'];
 if(rows.length!==3||b.amountUnit.scale!==1||b.amountUnit.currencyCode!==null||b.amountUnit.sourceSymbol!=='$'||rows.some(x=>keys.some(k=>!Number.isSafeInteger(x[k])||x[k]<0)||x.carryForwardBudget+x.capitalBudget!==x.totalWorkplan)||keys.some(k=>rows.reduce((n,x)=>n+x[k],0)!==total[k])||total.projectsTested!==12||b.documentationTests.length!==2||b.documentationTests.some(x=>![x.sufficientInformation,x.insufficientInformation,x.totalProjects].every(Number.isSafeInteger)||x.sufficientInformation+x.insufficientInformation!==x.totalProjects))throw Error('Capital audit sample identity mismatch');
 const dollars=v=>b.amountUnit.sourceSymbol+num(v),followup=capitalAuditFollowup(r);
 return [tag('Historical municipal performance audit','historical'),el('p','HRM Auditor General · June 2026 report · audit window April 2024 to March 2025 · 2025/26 capital-plan sample'),
  table(['Business-unit aggregate','Projects tested','Carry-forward budget','Capital budget','Total workplan'],[...rows.map(x=>[x.businessUnitAsReported,num(x.projectsTested),dollars(x.carryForwardBudget),dollars(x.capitalBudget),dollars(x.totalWorkplan)]),['Reported sample total',num(total.projectsTested),dollars(total.carryForwardBudget),dollars(total.capitalBudget),dollars(total.totalWorkplan)]]),
  el('p','Three business-unit aggregates and the reported total reconcile exactly. Total workplan includes both budget columns.'),
  el('h3','Workplan documentation tests'),table(['Test population','Sufficient','Insufficient','Tested','Reported insufficient share'],b.documentationTests.map(x=>[x.sourceColumn,num(x.sufficientInformation),num(x.insufficientInformation),num(x.totalProjects),num(x.reportedInsufficientPercent)+'%'])),
  note('The two documentation-test populations overlap; do not add insufficient counts or extrapolate to all projects. No individual project identities, actual spending, overruns, loss, or current project delivery outcomes are established. Currency code is unverified; dollar sign follows the source.'),
  el('h3','Reported management responses'),table(['Recommendation number','Reported response','Summary','Implementation verified'],b.managementResponses.map(x=>[num(x.recommendationNumber),x.responseAsReported,x.summary,x.implementationVerified?'Yes':'No'])),
  note('Management acceptance does not establish current implementation or completion.'),
  el('h3','Verify capital estimating improvements'),
  el('p',`${followup.minimumDistinct}–${followup.maximumDistinct} distinct sampled projects could have had at least one insufficient workplan: a mathematical bound, not an observed distinct count or current backlog.`),
  el('p','Proposed follow-up: verify the current estimating checklist and risk-based review, then inspect evidence of their use in a new comparable sample. Report current-year and carryover documentation results separately (with denominators and sampling dates); do not infer improvement from management acceptance.'),
  note('Current unresolved projects, remediation cost, available funding and implementation outcomes remain unknown. No funded decision or actual expenditure is established.'),link('Inspect exact capital-budget audit',docPath('capital-sample','records')),
  disclose('Exact capital audit sample and qualification',{sourceURL:b.sourceURL,sourceSha256:b.sourceSha256,artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,evidenceId:r.receipt.evidenceId,auditPeriod:b.auditPeriod,limits:b.limits})];
}
function historicalCapitalPanel(ctx,id,title,description,nodes){
 const s=section(title,description);s.id=id;const out=el('div');s.append(out);out.append(status('Checking exact retained historical evidence…'));
 const sourceId=id==='historical-capital-assets'?'capital-assets':'capital-sample';
 loadEvidence(sourceId,context(ctx)).then(r=>{if(active(ctx))out.replaceChildren(...nodes(r));}).catch(()=>{if(active(ctx))out.replaceChildren(note('Historical capital evidence unavailable at selected cutoff. No amount inferred.'));});
 return scopePanel(s,'real');
}
function serviceBenefitLedgerPanel(){
 const host=el('div');host.id='service-benefit-ledger';
 host.append(el('h3','Build a service-review benefit ledger'),note('Independent hypothetical portfolio. A reported potential financial impact is not cash. Enter only assumptions you can later check against funded budget lines, service baselines and implementation evidence. Avoided costs and staff hours do not close the cash gap.'));
 const form=el('form'),target=input('benefit-target','text','12000000');target.inputMode='decimal';target.required=true;
 form.append(field('Assumed recurring cash target (CAD)',target));
 const list=el('div'),result=el('div'),controls=el('div');result.id='service-benefit-result';
 const rows=[];let next=0,report=null;
 const exportButton=button('Export hypothetical benefit ledger',()=>{if(report)downloadDossier(report,'halifax-hypothetical-benefit-ledger.json');});exportButton.disabled=true;
 function invalidate(){report=null;result.replaceChildren();exportButton.disabled=true;}
 const add=button('Add initiative',()=>makeRow());
 function makeRow(){
  if(rows.length>=10)return;
  const n=++next,prefix='benefit-'+n+'-',box=el('div','','entry'),body=el('div'),grid=el('div','','form-grid');
  const id=input(prefix+'id','text',''),scope=input(prefix+'scope','text',''),kind=select(prefix+'kind',[['cash_reduction','Cash expenditure reduction'],['incremental_revenue','Incremental revenue'],['avoided_cost','Avoided future cost'],['staff_capacity','Released staff capacity (hours)']]),amount=input(prefix+'amount','text','0'),recurring=input(prefix+'recurring','text','0'),implementation=input(prefix+'implementation','text','0'),realization=input(prefix+'realization','text','100');
  for(const x of [id,scope,amount,recurring,implementation,realization])x.required=true;
  id.maxLength=100;scope.maxLength=100;
  for(const x of [amount,recurring,implementation,realization])x.inputMode='decimal';
  const amountField=field('Assumed annual benefit (CAD)',amount),amountLabel=amountField.querySelector('label');
  const refresh=()=>{amountLabel.textContent=kind.value==='staff_capacity'?'Assumed annual released hours (whole hours)':'Assumed annual benefit (CAD)';realization.disabled=kind.value==='staff_capacity'||kind.value==='avoided_cost';};
  kind.addEventListener('change',()=>{amount.value='0';refresh();invalidate();});refresh();
  grid.append(field('Initiative ID',id),field('Distinct budget line / benefit scope ID',scope),field('Benefit type',kind),amountField,field('Annual recurring cost (CAD)',recurring),field('One-time implementation cost (CAD)',implementation),field('First-year cash benefit realized (%)',realization));
  const row={box,id,scope,kind,amount,recurring,implementation,realization};
  const remove=button('Remove initiative '+n,()=>{if(rows.length<=1)return;rows.splice(rows.indexOf(row),1);box.remove();sync();invalidate();});
  row.remove=remove;body.append(el('h4','Initiative '+n),grid,remove);box.append(body);list.append(box);rows.push(row);sync();invalidate();
 }
 function sync(){add.disabled=rows.length>=10;for(const r of rows)r.remove.disabled=rows.length<=1;}
 form.append(list,controls);controls.append(add,el('button','Calculate benefit ledger','primary'));host.append(form,result,exportButton);
 form.addEventListener('input',invalidate);
 form.addEventListener('submit',ev=>{
  ev.preventDefault();invalidate();
  try{
   const data=rows.map(r=>{const capacity=r.kind.value==='staff_capacity';const amount=r.amount.value;const hours=capacity&&/^(0|[1-9][0-9]{0,7})$/.test(amount)?Number(amount):capacity?NaN:0;
    return {id:r.id.value,scope:r.scope.value,kind:r.kind.value,annualAmountCents:capacity?0:cents(amount),annualHours:hours,recurringCostCents:cents(r.recurring.value),implementationCostCents:cents(r.implementation.value),firstYearBenefitBp:r.realization.disabled?0:cents(r.realization.value)};
   });
   const v=serviceBenefitLedger(cents(target.value),data);report=v;
   const gap=x=>x>=0?'Remaining assumed gap':'Above assumed target';
   result.append(tag('Hypothetical arithmetic','simulation'),table(['Annual measure','Assumed value'],[['Gross expenditure reduction',money(v.annualCashReductionCents)],['Incremental revenue',money(v.annualRevenueCents)],['Avoided future cost (not cash)',money(v.annualAvoidedCostCents)],['Released staff capacity (not cash)',num(v.annualReleasedHours)+' hours'],['Recurring costs',money(v.annualRecurringCostCents)],['One-time implementation costs',money(v.oneTimeImplementationCostCents)],['Recurring net cash effect',money(v.conditionalRecurringNetCashCents)],['First-year net cash effect',money(v.conditionalFirstYearNetCashCents)],[gap(v.conditionalRecurringGapCents)+' (recurring)',money(Math.abs(v.conditionalRecurringGapCents))],[gap(v.conditionalFirstYearGapCents)+' (first year)',money(Math.abs(v.conditionalFirstYearGapCents))]]),el('h4','Initiative-level cash effects'),table(['Initiative / scope','Recurring net','First-year net'],v.rows.map(r=>[r.id+' / '+r.scope,money(r.conditionalRecurringNetCashCents),money(r.conditionalFirstYearNetCashCents)])),note('Not verified savings or an adopted budget. Costs are charged in full in year one; only cash benefits are phased. Unique identifiers do not prove non-overlap. Require actual budget-line reconciliation, independent evidence, service-level safeguards and measured outcomes before recognizing savings.'));
   exportButton.disabled=false;
  }catch(e){result.append(note(e.message));}
 });
 makeRow();return host;
}
function budgetDirectionPanel(ctx,compact=false){
 const s=section('2027/28 budget direction and options','Reported planning figures · independent conditional analysis');s.id='budget-direction-options';
 const st=status('Checking attributed budget direction…'),out=el('div');s.append(st,out);
 loadBudgetDirectionContext(context(ctx)).then(r=>{
  if(!active(ctx))return;
  if(!r){st.textContent='Budget direction unavailable at selected cutoff.';return;}
  st.textContent='Meeting '+r.record.meetingOn+' · retained research '+r.availableByDate+' · no final tax rate or current audited balance verified.';
  out.append(table(['Reported preliminary measure','Value'],[['Average municipal residential bill increase forecast','6.8%'],['Approximate target increase','5.4%'],['Additional net expenditure pressure','$46.2 million'],['Approximate savings requirement','$12 million'],['Community sessions reported','9'],['Survey responses reported','More than 875']]),
   note('A 20% relative reduction in the 6.8% increase gives 5.44% before rounding. The reported 5.4% target is not an adopted rate. Engagement was voluntary; counts do not establish a representative mandate. No verified savings or funding source.'),
   el('h3','Independent decision questions'),el('p','Compare maintaining existing services, recurring efficiencies after service safeguards, and deferring nonessential commitments. Establish actual line items, legal and contract obligations, service impacts and evidence of achievable reductions before recommending a funded alternative.'));
  const src=el('div');for(const item of r.record.sources){const a=el('a',item.publisher+' · '+item.publishedOn);a.href=item.url;a.target='_blank';a.rel='noopener noreferrer';src.append(el('p'),a);}out.append(disclose('Exact source identities and limits',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,limitations:r.record.limitations}),src);
  if(compact){out.append(link('Open Treasury options analysis','money'));return;}
  out.append(el('h3','Illustrative household effects'),note('Assumed previous annual municipal portion only (CAD); these are examples, not individual bills or assessments.'),table(['Assumed bill','At 6.8%','At 5.4%','Difference'],[200000,300000,400000].map(base=>{const a=illustrativeBill(base,680),b=illustrativeBill(base,540);return [money(base),money(a.illustrativeBillCents),money(b.illustrativeBillCents),money(a.illustrativeBillCents-b.illustrativeBillCents)];})));
  out.append(el('h3','Test an incremental savings package'),note('Enter explicit hypothetical CAD amounts. The 12 million reference is a reported approximate requirement, not a verified balance. Do not count temporary measures as recurring savings.'));
  const form=el('form'),grid=el('div','','form-grid'),result=el('div');result.id='budget-options-result';
  const specs=[['target','Assumed recurring target','12000000'],['gross','Assumed recurring gross savings','0'],['cost','Assumed recurring replacement cost','0'],['once','Assumed one-time savings','0'],['implementation','Assumed one-time implementation cost','0']];
  const inputs=Object.fromEntries(specs.map(([id,label,value])=>{const v=input('fiscal-'+id,'text',value);v.inputMode='decimal';v.required=true;grid.append(field(label+' (CAD)',v));return [id,v];}));
  const submit=el('button','Calculate conditional package','primary');form.append(grid,submit);out.append(form,result);
  form.addEventListener('submit',ev=>{ev.preventDefault();result.replaceChildren();try{const v=fiscalOptions({targetCents:cents(inputs.target.value),recurringSavingsCents:cents(inputs.gross.value),recurringCostsCents:cents(inputs.cost.value),oneTimeSavingsCents:cents(inputs.once.value),implementationCostsCents:cents(inputs.implementation.value)});const label=x=>x>=0?'Remaining gap':'Above assumed target';result.append(tag('Conditional arithmetic','simulation'),table(['Measure','Assumed CAD'],[['Recurring net savings',money(v.recurringNetCents)],['First-year net savings',money(v.firstYearNetCents)],[label(v.recurringGapCents)+' (recurring)',money(Math.abs(v.recurringGapCents))],[label(v.firstYearGapCents)+' (first year)',money(Math.abs(v.firstYearGapCents))]]),note('No new policy, verified savings, budget balance or individual tax rate inferred. Negative net savings represent additional cost.'));}catch(e){result.append(note(e.message));}});
  out.append(serviceBenefitLedgerPanel());
 }).catch(()=>{if(active(ctx))st.textContent='Budget direction unavailable or verification failed. No figures inferred.';});
 const calendar=el('div');calendar.id='budget-calendar-context';s.append(calendar);
 loadBudgetCalendarContext(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected||!r)return;
  const d=r.record;
  calendar.append(el('h3','Reported 2027/28 budget timetable'),note('Retained '+r.availableByDate+' · two media reports attributed to municipal information, not an authenticated official schedule. Confirm dates and participation details with the municipality. Cross-reporting may reflect a shared source.'));
  for(const e of d.events){
   const dates=e.startOn===e.endOn?e.startOn:e.startOn+' to '+e.endOn;
   const sourceNames=e.sourceIds.map(id=>d.sources.find(s=>s.id===id).publisher).join(' and ');
   const details=el('div','','entry'),body=el('div');
   body.append(el('strong',e.label),el('p',dates+(e.timeLocal?' · '+e.timeLocal+' local (The Coast only)':'')),el('p',(e.sourceIds.length===2?'Cross-reported dates: ':'Single-source dates: ')+sourceNames),el('p',budgetCalendarStatus(e,ctx.cutoff)),el('p','Independent decision prerequisite: '+e.decisionPrerequisite));
   details.append(body);calendar.append(details);
  }
  for(const source of d.sources){const a=el('a','Read '+source.publisher+' budget reporting');a.href=source.url;a.target='_blank';a.rel='noopener noreferrer';calendar.append(el('p'),a);}
  calendar.append(disclose('Exact timetable evidence and limitations',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,limitations:d.limitations,primaryScheduleVerified:false}));
 }).catch(()=>{if(active(ctx)&&s.isConnected)calendar.append(note('Budget calendar unavailable or verification failed. No events inferred.'));});
 return s;
}
function transitDraftBudgetPanel(ctx,compact=false){
 const s=section('2026/27 transit draft operating budget','February 2026 staff proposal · extracted text only');s.id='transit-draft-budget';
 const st=status('Checking retained draft-budget facts…'),out=el('div');s.append(st,out);
 loadTransitDraftBudget(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Draft transit budget unavailable at selected cutoff.';return;}
  const d=r.record,p=d.recommendedReductionPackage,v=r.derived,amt=x=>(x<0?'−':'')+'$'+num(Math.abs(x));
  st.textContent='Staff report '+d.reportOn+' · Budget Committee '+d.meetingOn+' · research retained '+d.knownOn;
  out.append(note('Selected figures from extracted primary-document text. Original PDF bytes and page images have not been verified. This is not the adopted or amended budget, audited accounts, or available cash. Amounts retain displayed source dollars; currency code is unverified.'));
  const labels=['2024/25 staff actual (not audited)','2025/26 prior budget','2025/26 staff projection','2026/27 staff draft'];
  out.append(table(['Fiscal stage','Expenditure','Revenue magnitude','Reported net'],d.totals.map((x,i)=>[labels[i],amt(x.expenditure),amt(x.revenueMagnitude),amt(x.reportedNet)])),
   el('p','Draft increase over prior budget: '+amt(v.draftNetIncrease)+' net = '+amt(v.draftGrossExpenditureIncrease)+' higher expenditure less '+amt(v.draftRevenueIncrease)+' higher projected revenue.'),
   note('Historical 2024/25 arithmetic differs from the reported net by one source dollar; the other three rows reconcile. Revenue signs are expressed as positive magnitudes.'),
   el('h3','Staff-recommended reductions'),
   table(['Reported recommendation','Magnitude'],[['Discretionary reductions',amt(p.discretionaryMagnitude)],['Operating cost of capital timing',amt(p.capitalTimingOperatingMagnitude)],['Combined package',amt(p.totalMagnitude)]]),
   note('Inclusion in the displayed draft and realized recurring savings are unknown. The package is not deducted again. Capital timing is not assumed to be permanent savings.'));
  const source=el('a','Read the original staff proposal');source.href=d.source.url;source.target='_blank';source.rel='noopener noreferrer';
  const details=el('details');details.append(el('summary','Inspect the 14 operating changes and source identity'),table(['Change','Net impact'],d.changes.map(x=>[x.description,amt(x.amount)])),el('p','Net change: '+amt(v.operatingChangesSum)),source,disclose('Exact retained transcription and limitations',{projectionId:r.projectionId,sourceRecordSha256:r.sourceRecordSha256,sourceGitBlob:r.sourceGitBlob,source:d.source,accessObservation:d.accessObservation,limitations:d.limitations}));out.append(details);
  if(compact){out.append(link('Explore draft budget options in Treasury','money'));return;}
  out.append(el('h3','Conditional net-budget alternatives'),note('Compare the staff draft with retaining the previous nominal net envelope. Illustrative revenue shortfalls of 1% and 5% are assumptions, not probabilities or estimated revenue losses. No automatic staff reduction or service effect.'));
  const cases=[['Draft with no new assumptions',0],['1% of draft revenue not realized',100],['5% of draft revenue not realized',500]];
  out.append(table(['Illustrative case','Net requirement','Increase over previous nominal net'],cases.map(([label,bp])=>{const q=transitDraftStress({revenueShortfallBp:bp,additionalRecurringReduction:0,additionalRecurringCost:0,oneTimeImplementationCost:0});return [label,amt(q.beforeOneTime),amt(q.beforeOneTimeGap)];})));
  const incrementRisk=transitDraftIncrementRisk(d),risk=el('details');risk.id='transit-draft-increment-risk';
  risk.append(el('summary','What if the projected tax, fare and fuel changes do not materialize?'),note('Separate conditional stress cases: only the stated increments or fuel reduction fail to materialize; all other draft assumptions are unchanged. The combined row includes the three changes once. Do not add these cases to the general revenue-shortfall calculator: revenue exposures may overlap. These are not forecasts, verified savings, current funding gaps or adopted budgets.'),table(['Case','Missing projected revenue','Missing fuel cost reduction','Net requirement','Gap to prior nominal net'],incrementRisk.cases.map(x=>[x.label,amt(x.missingRevenue),amt(x.missingFuelReduction),amt(x.net),amt(x.gap)])),note('Before considering a service alternative, verify adopted tax and fare schedules, actual revenue, fuel volume and contract pricing, current spending authority and service obligations. No automatic staff reduction is applied.'));out.append(risk);
  const form=el('form'),grid=el('div','','form-grid'),result=el('div');result.id='transit-draft-result';
  const specs=[['shortfall','Assumed revenue shortfall (basis points)'],['reduction','Additional recurring reduction (source dollars)'],['cost','Additional recurring cost (source dollars)'],['implementation','One-time implementation cost (source dollars)']];
  const controls=Object.fromEntries(specs.map(([id,label])=>{const n=input('transit-draft-'+id,'text','0');n.inputMode='numeric';n.required=true;grid.append(field(label,n));return [id,n];}));
  const submit=el('button','Calculate conditional net requirement','primary');form.append(grid,submit);out.append(note('100 basis points = 1%. Enter whole nonnegative amounts in the same displayed source-dollar unit. Additional reductions must be incremental to the draft and are not verified savings. Zero is an explicit scenario assumption.'),form,result);
  form.addEventListener('submit',ev=>{ev.preventDefault();result.replaceChildren();try{
   const parse=x=>{if(!/^\d{1,9}$/.test(x.value))throw Error('Whole nonnegative numbers required');return Number(x.value);};
   const q=transitDraftStress({revenueShortfallBp:parse(controls.shortfall),additionalRecurringReduction:parse(controls.reduction),additionalRecurringCost:parse(controls.cost),oneTimeImplementationCost:parse(controls.implementation)});
   result.append(tag('Conditional arithmetic only','simulation'),table(['Measure','Source dollars'],[['Assumed missing revenue',amt(q.revenueShortfall)],['Net requirement before one-time cost',amt(q.beforeOneTime)],['First-year net requirement',amt(q.firstYear)],[q.beforeOneTimeGap>=0?'Gap to prior nominal envelope':'Below prior nominal envelope',amt(Math.abs(q.beforeOneTimeGap))],[q.firstYearGap>=0?'First-year gap to prior nominal envelope':'First-year below prior nominal envelope',amt(Math.abs(q.firstYearGap))]]),note('No actual budget, funding allocation, verified savings or service improvement is inferred.'));
  }catch(e){result.append(note(e.message));}});
  out.append(el('h3','Evidence needed before recommending a change'),el('p','Obtain the adopted and amended business-unit budget, actual revenue and cost schedules, confirmed overlap of recommended reductions, service-hour and accessibility impacts, contract obligations, implementation costs and a validated reliability baseline.'));
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Draft transit budget unavailable or verification failed. No amounts inferred.';});
 return s;
}
function provincialFiscalStressDetails(ctx,doc){
 const d=el('details');d.id='provincial-fiscal-stress';d.append(el('summary','Nova Scotia budget sensitivity (historical amended estimates)'));
 const st=status('Open to calculate sensitivity using the reviewed historical budget.'),out=el('div');d.append(st,out);let started=false;
 d.addEventListener('toggle',async()=>{
  if(!d.open||started)return;started=true;st.textContent='Checking exact retained budget and review…';
  try{
   if(!active(ctx)||!d.isConnected)return;
   const baseline=provincialFiscalStress(doc,[0,0,0,0]);
   st.textContent='March 2026 addendum · FY2026/27 amended estimate · CAD · separate provincial accounting scope';
   out.append(note('Conditional one-year arithmetic, not an audited actual, current forecast, funded alternative or service prediction. Health and long-term care department expenses are not additional to health-authority expenses. Other lines, consolidation adjustments and contingency stay fixed.'));
   const levels=[[0,-100,-300],[0,-100,-300],[0,200,500],[0,500,1000]],grid=el('div','','form-grid'),result=el('div');result.id='provincial-stress-result';
   const controls=baseline.groups.map((g,i)=>{const input=select('provincial-stress-'+i,levels[i].map(bp=>[String(bp),bp===0?'Unchanged':(bp>0?'+':'')+bp/100+'%']));grid.append(field(g.label,input));return input;});
   let selected;const update=()=>{const q=provincialFiscalStress(doc,controls.map(x=>Number(x.value)));selected=q;result.replaceChildren(el('h3','Conditional annual deficit: '+money(-q.balanceCents)),el('p','Historical baseline deficit: '+money(-q.baseBalanceCents)+' · additional pressure: '+money(q.baseBalanceCents-q.balanceCents)),table(['Disjoint exposure','Historical amount','Conditional change'],q.groups.map(g=>[g.label,money(g.baseCents),money(g.changeCents)])),note('Revenue changes are signed; expense increases raise the deficit. No aggregate revenue or expense shock is added to these components.'));};
   const repeat=el('details');repeat.id='provincial-repeat-pressure';
   const persistence=select('provincial-pressure-persistence',[['one_year_only','One-year pressure only'],['repeat_nominal','Same nominal pressure for four years']]);
   const financing=select('provincial-pressure-financing',[[0,'0%'],[200,'2%'],[400,'4%'],[600,'6%']].map(([v,l])=>[String(v),l]));
   const projection=el('div');projection.id='provincial-repeat-pressure-result';let projectionExport=null;
   const project=()=>{projectionExport=null;projection.replaceChildren();try{
    const p=provincialRepeatedPressure(doc,controls.map(x=>Number(x.value)),persistence.value,Number(financing.value));projectionExport=p;
    projection.append(table(['Illustrative year','Additional primary pressure','Interest on opening amount','Cumulative additional financing'],p.rows.map(r=>[r.year,money(r.primaryPressureCents),money(r.illustrativeInterestCents),money(r.closingCents)])),note('Four-year incremental financing: '+money(p.rows.at(-1).closingCents)+'. No official later-year baseline, actual borrowing or net-debt forecast is implied.'));
   }catch{projection.append(note('Conditional financing calculation unavailable. No amount inferred.'));}};
   repeat.append(el('summary','How could additional annual pressure accumulate?'),note('Illustration only. Choose whether the selected one-year pressure ends or repeats unchanged in nominal dollars. Assume all additional pressure and interest are borrowed, no repayments, and interest on opening incremental financing only. This does not add interest again to the historical debt-servicing line. No later-year official baseline or service outcome is assumed.'),field('Pressure persistence',persistence),field('Illustrative incremental interest rate',financing),projection,button('Export incremental financing sensitivity',()=>{if(active(ctx)&&d.isConnected&&projectionExport)downloadDossier(projectionExport,'ns-incremental-financing-sensitivity.json');}));
   persistence.addEventListener('change',project);financing.addEventListener('change',project);
   for(const c of controls)c.addEventListener('change',()=>{update();project();});
   const preset=r=>{controls.forEach((c,i)=>c.value=String(r[i]));update();project();};
   out.append(grid,button('Historical baseline',()=>preset([0,0,0,0])),button('Moderate stress',()=>preset([-100,-100,200,500])),button('Severe tested stress',()=>preset([-300,-300,500,1000])),result,repeat,button('Export conditional provincial scenario',()=>{if(active(ctx)&&d.isConnected&&selected)downloadDossier(selected,'ns-conditional-fiscal-scenario.json');}),link('Inspect all retained provincial budget rows',docPath('province-budget')),disclose('Source rows and accounting basis',{sourceBundleSha256:baseline.sourceBundleSha256,reviewSha256:baseline.reviewSha256,groups:baseline.groups,summary:baseline.summary,limitations:doc.bundle.limitations}));update();project();
  }catch(e){if(active(ctx)&&d.isConnected)st.textContent='Provincial budget evidence unavailable at selected cutoff or verification failed. No amounts inferred.';}
 });return d;
}


function provincialBudgetProtectionDetails(ctx,doc){
 const d=el('details');d.id='ns-budget-protection';d.append(el('summary','Balance the historical budget while holding selected departmental budgets fixed'));
 const st=status('Open to calculate conditional budget trade-offs.'),out=el('div');d.append(st,out);let started=false;
 d.addEventListener('toggle',()=>{
  if(!d.open||started)return;started=true;
  const tier=select('ns-protection-tier',[['0','No additional departmental protection'],['1','Hold health and long-term care fixed'],['2','Also hold education fixed'],['3','Also hold social development fixed']]);
  const share=select('ns-protection-share',[0,25,50,75,100].map(x=>[String(x),x+'%']));
  share.value='50';
  const scenario=select('ns-protection-stress',[['baseline','Historical baseline'],['moderate','Moderate stress'],['severe','Severe tested stress']]);
  const rates={baseline:[0,0,0,0],moderate:[-100,-100,200,500],severe:[-300,-300,500,1000]};
  const result=el('div');result.id='ns-protection-result';let selected=null;
  const update=()=>{selected=null;result.replaceChildren();try{
   const q=scenario.value==='baseline'?provincialBudgetProtection(doc,Number(tier.value),Number(share.value)):provincialStressedBudgetProtection(doc,rates[scenario.value],Number(tier.value),Number(share.value));selected=q;
   st.textContent='FY2026/27 March amended estimate · conditional arithmetic · CAD';
   result.append(el('h3',(scenario.value==='baseline'?'Historical deficit to close: ':'Conditional stressed deficit to close: ')+money(q.baseDeficitCents)),el('p','Additional revenue: '+money(q.extraRevenueCents)+' · Expense reduction: '+money(q.expenseReductionCents)),el('p','Remaining departmental budget: '+money(q.remainingDepartmentBaseCents)+' · Required reduction: '+(q.expenseBurdenBpCeil/100).toFixed(2)+'% (rounded up)'),el('p','Additional revenue relative to three major tax receipts: '+(q.revenueBurdenBpCeil/100).toFixed(2)+'% (rounded up; not a tax rate).'),el('p','Conditional remaining balance: '+money(q.conditionalBalanceCents)),note('Remaining budgets are not discretionary spending. Holding departmental budgets fixed does not demonstrate protected services. No actual savings, implementation costs, staffing, economic or clinical outcomes are known.'),disclose('Exact source expense lines and accounting assumptions',q));
  }catch{st.textContent='Historical budget protection calculation unavailable. No amount inferred.';}};
  tier.addEventListener('change',update);share.addEventListener('change',update);scenario.addEventListener('change',update);
  out.append(note('Choose a separate historical stress preset before calculating the balancing response. Moderate: major taxes and transfers −1%, health and care +2%, debt servicing +5%; severe: −3%, −3%, +5%, +10%. The stressed health budget is held fixed if protected. The four nondepartmental lines, consolidation and contingency are not reduced by the balancing response. These are conditional arithmetic requirements, not a funded or feasible policy.'),field('Starting fiscal scenario',scenario),field('Departmental budgets held fixed',tier),field('Share of deficit addressed through additional revenue',share),result,button('Export conditional budget protection',()=>{if(active(ctx)&&d.isConnected&&selected)downloadDossier(selected,'ns-budget-protection.json');}));update();
  const ceilings=el('details');ceilings.id='ns-protection-limits';
  const options=[['','Unknown / not assumed'],...([0,100,300,500,1000,2000,3000].map(bp=>[String(bp),bp/100+'%']))];
  const revLimit=select('ns-protection-revenue-limit',options),cutLimit=select('ns-protection-reduction-limit',options);
  const limitsResult=el('div');limitsResult.id='ns-protection-limits-result';let limitsExport=null;
  const limitsUpdate=()=>{limitsExport=null;limitsResult.replaceChildren();try{
   const q=provincialBudgetResponseLimits(doc,rates[scenario.value],Number(tier.value),Number(share.value),revLimit.value===''?null:Number(revLimit.value),cutLimit.value===''?null:Number(cutLimit.value));limitsExport=q;
   if(q.status==='unknown'){limitsResult.append(note('Choose both assumed limits to calculate the remaining gap. Unknown limits are not zero.'));return;}
   limitsResult.append(el('p','Maximum assumed additional revenue: '+money(q.maxRevenueCents)+' · Maximum assumed expense reduction: '+money(q.maxReductionCents)));
   if(q.balancingRevenueRangeCents===null)limitsResult.append(el('h3','Unclosed conditional deficit: '+money(q.unclosedGapCents)),note('No balancing mix exists within these assumed ceilings.'));
   else limitsResult.append(el('h3','Balancing mix exists within assumed arithmetic ceilings'),el('p','Additional revenue range: '+money(q.balancingRevenueRangeCents[0])+' to '+money(q.balancingRevenueRangeCents[1])+'. The rest of the gap would require expense reductions.'),el('p',q.selectedMixWithinLimits?'Selected revenue / expense mix is within both ceilings.':'Selected revenue / expense mix exceeds at least one ceiling.'));
   if(q.nearestBalancingMix){const m=q.nearestBalancingMix;limitsResult.append(el('h3','Closest balancing mix to your selected revenue share'),el('p','Additional revenue: '+money(m.extraRevenueCents)+' · Expense reduction: '+money(m.expenseReductionCents)),note('This exact arithmetic example is within both assumed ceilings. It is not an optimal policy, verified savings or a change to your selected share. The export retains both the selection and the example.'));}
  }catch{limitsResult.append(note('Response limits unavailable. No amount inferred.'));}};
  ceilings.append(el('summary','Can the deficit be closed within assumed response limits?'),note('Choose explicit illustrative ceilings. These are not verified capacity, proposed tax rates or attainable savings; no service impacts or policy adoption are established.'),field('Maximum additional revenue relative to major tax receipts',revLimit),field('Maximum reduction relative to eligible departmental budget',cutLimit),limitsResult,button('Export conditional response limits',()=>{if(active(ctx)&&d.isConnected&&limitsExport)downloadDossier(limitsExport,'ns-budget-response-limits.json');}));
  for(const c of [tier,share,scenario,revLimit,cutLimit])c.addEventListener('change',limitsUpdate);
  const firstYear=el('details');firstYear.id='ns-protection-first-year';
  const realization=select('ns-protection-realization',[['','Unknown / not assumed'],...([0,2500,5000,7500,10000].map(bp=>[String(bp),bp/100+'%']))]);
  const implementation=select('ns-protection-implementation',[['','Unknown / not assumed'],...([0,25,50,100,250].map(m=>[String(m*100000000),'CAD '+m+'M']))]);
  const firstYearResult=el('div');firstYearResult.id='ns-protection-first-year-result';let firstYearExport=null;
  const firstYearUpdate=()=>{firstYearExport=null;firstYearResult.replaceChildren();try{
   const nullable=c=>c.value===''?null:Number(c.value);
   const q=provincialBudgetFirstYearResponse(doc,rates[scenario.value],Number(tier.value),Number(share.value),nullable(revLimit),nullable(cutLimit),nullable(realization),nullable(implementation));firstYearExport=q;
   if(q.status==='unknown'){firstYearResult.append(note('Choose both response ceilings, first-year realization and implementation expense. Unknown is not zero.'));return;}
   firstYearResult.append(el('p','First-year response required including assumed expense: '+money(q.requiredResponseCents)),el('p','Maximum first-year net response after assumed expense: '+money(q.maximumNetResponseCents)),el('h3',q.minimumRemainingDeficitCents===0?'First-year balance arithmetically possible':'Minimum first-year deficit: '+money(q.minimumRemainingDeficitCents)),el('p',q.minimumCommonRealizationBp===null?'Even full realization cannot close the gap at these ceilings and expense.':'Minimum common realization required: '+(q.minimumCommonRealizationBp/100).toFixed(2)+'%'),note('This is a conditional maximum, assuming both gross ceilings are independently and concurrently attainable. No actual funding, implementation cost or service outcome is verified.'));
  }catch{firstYearResult.append(note('First-year calculation unavailable. No amount inferred.'));}};
  firstYear.append(el('summary','Can the response work in year one?'),note('Model a common realization fraction for both gross contribution ceilings and a separate one-time implementation expense. No actual policy costs or realized contributions are inferred.'),field('First-year realization of assumed contribution ceilings',realization),field('Additional first-year implementation expense',implementation),firstYearResult,button('Export first-year response test',()=>{if(active(ctx)&&d.isConnected&&firstYearExport)downloadDossier(firstYearExport,'ns-budget-first-year-response.json');}));
  for(const c of [tier,share,scenario,revLimit,cutLimit,realization,implementation])c.addEventListener('change',firstYearUpdate);
  ceilings.append(firstYear);firstYearUpdate();
  out.append(ceilings);limitsUpdate();
 });return d;
}

function provincialDepartmentalBudgetPanel(ctx){
 const s=section('Nova Scotia departmental expenditure bridge','March 2026 budget addendum · historical budget stages');s.id='ns-departmental-budget-bridge';
 const st=status('Checking exact reviewed provincial budget cells…');s.append(st);
 loadEvidence('province-budget',context(ctx)).then(doc=>{
  if(!active(ctx)||!s.isConnected)return;
  const b=departmentalBudgetBridge(doc),fmt=v=>v.toLocaleString('en-CA');
  st.textContent='22 source expense lines (including restructuring) reconcile exactly across all three columns.';
  s.append(note('CAD thousands. These are source-native estimates and a historical forecast, not the current forecast, actual expenditure or payments. Departmental mandate changes may affect cross-year comparability.'),table(['Source fiscal stage','Departmental subtotal (CAD thousands)'],[['2025–26 estimate as presented',b.totals[0].value],['2025–26 forecast as presented',b.totals[1].value],['2026–27 amended estimate',b.totals[2].value]]),
   el('p','2025–26 forecast minus estimate: '+fmt(b.forecastChange)+' CAD thousands. Health and Wellness and Seniors and Long-term Care together account for '+fmt(b.combinedHealthCareChange)+'; other lines net to '+fmt(b.otherNetChange)+'.'),
   table(['Source expense line','2025–26 forecast minus estimate (CAD thousands)'],[['Health and Wellness',b.healthChange],['Seniors and Long-term Care',b.careChange],['All other included lines (net)',b.otherNetChange]]),
   note('Do not treat the forecast variance as a saving, overpayment, funded intervention or measured service outcome. The subtotal excludes debt servicing, refundable tax credits and pension valuation adjustments. Current audited accounts, the latest forecast and comparable service outcomes remain separate evidence needs.'));


  const college=el('details');college.id='ns-college-revenue-decision';college.append(el('summary','College funding — what changed and what still needs proof?'));
  const collegeStatus=status('Open to verify the reviewed institutional accounts.');college.append(collegeStatus);let collegeStarted=false;
  college.addEventListener('toggle',()=>{if(!college.open||collegeStarted||!active(ctx)||!s.isConnected)return;collegeStarted=true;collegeStatus.textContent='Checking the separate institutional statement…';
   loadEvidence('college',context(ctx)).then(doc=>{if(!active(ctx)||!s.isConnected)return;const x=collegeRevenueDecision(doc);
    collegeStatus.textContent='Both historical revenue totals reconcile to their six source components.';
    college.append(el('p',`Provincially labelled revenue rose from ${num(x.prior.provinciallyLabelled)} to ${num(x.current.provinciallyLabelled)} source dollars (${x.prior.provincialSharePercent.toFixed(2)}% to ${x.current.provincialSharePercent.toFixed(2)}% of recognized revenue).`),
     el('p','Other recognized revenue changed by '+num(x.otherChange)+'; total revenue changed by '+num(x.change)+' source dollars.'),
     note(x.limits.join(' ')),treasuryTable(['Revenue component','2024–25','2025–26','Change'],x.changes.map(y=>[y.label,y.prior,y.current,y.change])),
     el('h3','Evidence required before changing funding'),append(el('ul'),...x.nextEvidence.map(t=>el('li',t))),
     append(el('p'),link('Inspect institutional source cells',docPath('college','records'))),append(el('p'),link('Inspect separate cash/accrual evidence',docPath('cash-bridge'))),append(el('p'),link('Inspect departmental responsibility and budget presentation',docPath('governance'))),
     disclose('Exact source cell identities and reconciliation',x),button('Export college revenue decision evidence',()=>{if(active(ctx)&&s.isConnected)downloadDossier(x,'ns-college-revenue-decision.json');}));

    const liquidity=el('details');liquidity.id='ns-college-liquidity';liquidity.append(el('summary','Cash-flow break-even — what would have to change?'));
    const ls=status('Open to check the separate reviewed cash-flow evidence.');liquidity.append(ls);let started=false;
    liquidity.addEventListener('toggle',()=>{if(!liquidity.open||started||!active(ctx)||!s.isConnected)return;started=true;ls.textContent='Checking the cash-flow reconciliation…';
     loadEvidence('cash-bridge',context(ctx)).then(cash=>{if(!active(ctx)||!s.isConnected)return;const z=collegeLiquidityDecision(cash);const [operating,net,noInvesting]=z.scenarios;
      ls.textContent='Historical cash flows reconcile; conditional thresholds are not forecasts.';
      liquidity.append(el('p','Operating cash flow: '+num(z.prior.operating)+' in 2024–25; '+num(z.current.operating)+' in 2025–26 source dollars.'),
       el('p','Operating break-even requires a working-capital adjustment improvement of '+num(operating.requiredWorkingCapitalChange)+'. Overall cash break-even requires '+num(net.requiredWorkingCapitalChange)+', but operating cash would remain '+num(net.operating)+'.'),
       el('p','With zero net investing inflow instead of the historical inflow, overall break-even requires '+num(noInvesting.requiredWorkingCapitalChange)+'.'),
       note(z.limits),el('h3','Evidence needed before a funding decision'),append(el('ul'),...z.nextEvidence.map(t=>el('li',t))),
       append(el('p'),link('Inspect reviewed cash-flow source cells',docPath('cash-bridge','records'))),
       disclose('Exact cash-flow source identities and conditional calculations',z),button('Export college cash-flow decision evidence',()=>{if(active(ctx)&&s.isConnected)downloadDossier(z,'ns-college-liquidity.json');}));
     }).catch(()=>{if(active(ctx)&&s.isConnected)ls.textContent='Cash-flow evidence unavailable at selected cutoff. No threshold inferred.';});
    });college.append(liquidity);
   }).catch(()=>{if(active(ctx)&&s.isConnected)collegeStatus.textContent='College evidence unavailable at selected cutoff. No financial value inferred.';});
  });s.append(college);

  const care=el('details');care.id='ns-continuing-care-authority';care.append(el('summary','Continuing care — budget and authorization context'));
  const careStatus=status('Open this section to check the separate reviewed authorization.');care.append(careStatus);let careStarted=false;
  care.addEventListener('toggle',()=>{if(!care.open||careStarted||!active(ctx)||!s.isConnected)return;careStarted=true;careStatus.textContent='Checking the separate reviewed authorization…';
   loadEvidence('authorizations',context(ctx)).then(auth=>{if(!active(ctx)||!s.isConnected)return;const x=continuingCareAuthorityContext(doc,auth),fmtD=v=>BigInt(v).toLocaleString('en-CA');
    careStatus.textContent='Historical numeric correspondence verified; a budget-to-payment account link is not established.';
    care.append(treasuryTable(['Historical source stage','Reported amount (dollars)'],[['March 2026 amended estimate',fmtD(x.budget.amount)],['September 2026 order, Column I',fmtD(x.authorization.columnIAsReported)],['September 2026 supplemental authorization, Column II',fmtD(x.authorization.columnIIAsReported)]]),note(x.limitations.join(' ')),el('h3','What is needed before a funded care decision?'),append(el('ul'),...x.evidenceNeeded.map(t=>el('li',t))),append(el('p'),link('Open March continuing-care budget evidence',docPath('province-budget','records'))),append(el('p'),link('Open September continuing-care authorization evidence',docPath('authorizations','orders[].records'))),disclose('Exact source cells and decision limitations',x),button('Export continuing-care authority context',()=>{if(active(ctx)&&s.isConnected)downloadDossier(x,'ns-continuing-care-authority-context.json');}));

    const scenario=el('details');scenario.id='ns-care-queue-scenario';scenario.append(el('summary','Explore a hypothetical admission queue'),note('One hypothetical month. Enter a separate incremental funding envelope, staffed admission opportunities and compatible queue assumptions. No value is populated from the historical authorization.'));
    const inputs=el('div'),result=el('div'),feedback=status('No hypothetical queue scenario evaluated.');
    const specs=[['opening','Opening eligible queue'],['arrivals','New eligible entrants'],['baselineAdmissions','Baseline admissions'],['otherExits','Other exits (excluding admissions)'],['budgetCAD','Incremental budget (whole CAD)'],['costCAD','Incremental cost per admission (whole CAD)'],['staffHours','Incremental staff hours available'],['hoursPerAdmission','Staff hours per admission'],['opportunities','Feasible incremental admissions in month']];
    const controls=Object.fromEntries(specs.map(([key,label])=>{const x=input('ns-care-queue-'+key,'text');x.inputMode='numeric';inputs.append(field(label,x));return [key,x];}));
    let last=null;const exportScenario=button('Export hypothetical queue comparison',()=>{if(last&&active(ctx)&&s.isConnected)downloadDossier(last,'ns-hypothetical-care-queue.json');});exportScenario.disabled=true;
    for(const x of Object.values(controls))x.addEventListener('input',()=>{last=null;exportScenario.disabled=true;result.replaceChildren();feedback.textContent='Inputs changed; evaluate again.';});
    const evaluate=button('Evaluate hypothetical queue',()=>{try{last=continuingCareQueueScenario(Object.fromEntries(Object.entries(controls).map(([k,x])=>[k,x.value.trim()])));result.replaceChildren(treasuryTable(['Hypothetical alternative','Extra admissions','Closing queue','Assumed spend (CAD)','Staff hours used'],last.alternatives.map(a=>[a.label,a.extraAdmissions,a.closingQueue,a.assumedSpendCAD,a.staffHoursUsed])),note(last.limitations.join(' ')),disclose('Exact hypothetical assumptions and balances',last));feedback.textContent='Conditional queue accounting evaluated; no actual service outcome inferred.';exportScenario.disabled=false;}catch{last=null;exportScenario.disabled=true;result.replaceChildren();feedback.textContent='Enter all valid whole-number assumptions; baseline exits cannot exceed opening queue plus arrivals.';}});
    const targetPanel=el('details');targetPanel.id='ns-care-target';const targetInput=input('ns-care-target-closing','text');targetInput.inputMode='numeric';
    const targetResult=el('div'),targetFeedback=status('No hypothetical target evaluated.');let targetLast=null;
    const exportTarget=button('Export hypothetical target requirements',()=>{if(targetLast&&active(ctx)&&s.isConnected)downloadDossier(targetLast,'ns-hypothetical-care-target.json');});exportTarget.disabled=true;
    const invalidateTarget=()=>{targetLast=null;exportTarget.disabled=true;targetResult.replaceChildren();targetFeedback.textContent='Inputs changed; evaluate target again.';};
    for(const x of [...Object.values(controls),targetInput])x.addEventListener('input',invalidateTarget);
    const evaluateTarget=button('Evaluate target requirements',()=>{try{
      targetLast=continuingCareQueueTarget(Object.fromEntries(Object.entries(controls).map(([k,x])=>[k,x.value.trim()])),targetInput.value.trim());
      const fmt=n=>n.toLocaleString('en-CA');
      targetResult.replaceChildren(el('p','Additional admissions needed: '+fmt(targetLast.requiredExtraAdmissions)),...targetLast.alternatives.map(a=>append(el('div'),el('h4',a.label),append(el('ul'),el('li','Total incremental budget required (CAD): '+fmt(a.minimumIncrementalBudgetCAD)),el('li','Pre-stress staff hours required: '+fmt(a.minimumPreStressStaffHours)),el('li','Feasible admission opportunities required: '+fmt(a.minimumOpportunities)),el('li','Shortfalls versus entered resources — CAD '+fmt(a.budgetShortfallCAD)+'; staff hours '+fmt(a.staffShortfallHours)+'; opportunities '+fmt(a.opportunityShortfall)),el('li',a.meetsTarget?'Target met under entered assumptions.':'Target not met under entered assumptions.'),el('li',a.withinModelInputBounds?'Threshold within bounded model inputs; clinical feasibility unknown.':'Threshold outside bounded model inputs; no executable scenario established.')))),note(targetLast.limitations.join(' ')),disclose('Exact hypothetical target assumptions and thresholds',targetLast));
      targetFeedback.textContent='Conditional requirements evaluated; actual funding and feasibility remain unknown.';exportTarget.disabled=false;
    }catch{invalidateTarget();targetFeedback.textContent='Enter valid queue assumptions and a whole-number closing queue target from 0 to 2,000,000.';}});
    targetPanel.append(el('summary','What resources would a closing queue target require?'),note('Uses the same hypothetical month and admission assumptions entered above. No historical funding is assigned to the scenario.'),field('Target maximum closing eligible queue',targetInput),evaluateTarget,exportTarget,targetFeedback,targetResult);
    scenario.append(inputs,evaluate,exportScenario,feedback,result,targetPanel);care.append(scenario);
   }).catch(()=>{if(active(ctx)&&s.isConnected)careStatus.textContent='Authorization context unavailable at this cutoff or verification failed. No amount inferred.';});
  });
  s.append(care);

  // Reuse the same authenticated evidence response; variance failure does not hide the departmental subtotal.
  const variance=el('details');variance.id='ns-fiscal-balance-variance';variance.append(el('summary','Explain the historical provincial deficit change'));
  try{
   const v=provincialFiscalVariance(doc),c=v.comparisons[0],label=['2025–26 estimate','2025–26 forecast','2026–27 amended estimate'];
   variance.append(note('CAD thousands; signed changes in the provincial surplus or deficit. Negative amounts worsen the balance. Historical budget stages only, not audited spending, available cash or the current forecast.'),
    el('p','The 2025–26 forecast deficit increased by '+fmt(-c.after)+' CAD thousands after contingency (previously '+fmt(-v.stages[0].after)+' to '+fmt(-v.stages[1].after)+'). Before contingency the balance worsened by '+fmt(-c.before)+'.'),
    table(['Historical stage','Before contingency','After contingency'],v.stages.map((x,i)=>[label[i],x.before,x.after])),
    table(['2025–26 same-year balance movement','Effect (CAD thousands)'],[...c.effects.map(x=>[x.label,x.effect]),['Total before contingency',c.before],['Derived contingency effect difference',c.contingencyEffectDifference],['Total after contingency',c.after]]),
    note('The forecast contingency source dash remains unknown as a reported amount. The '+fmt(c.contingencyEffectDifference)+' change is derived from the before/after balance difference; it is not observed savings or remaining funding. The next-year amended estimate is a different year and stage, not a measured overrun.'),
    disclose('Exact reviewed variance cells and calculations',v),
    button('Export provincial fiscal balance variance',()=>{if(active(ctx)&&s.isConnected)downloadDossier(v,'ns-fiscal-balance-variance.json');}));
  }catch{variance.append(note('Fiscal balance variance could not be verified. No amount inferred.'));}
  const revenue=el('details');revenue.id='ns-provincial-revenue-bridge';revenue.append(el('summary','Where provincial revenue comes from'));
  try{
   const v=provincialRevenueBridge(doc),labels=['2025–26 estimate','2025–26 forecast','2026–27 amended estimate'];
   revenue.append(note('Historical March addendum budget presentation only; CAD thousands. Not cash received, audited revenue or the December forecast.'),el('p','Federal sources represent '+(v.stages[1].federalShareBasisPoints/100).toFixed(2)+'% of the historical 2025–26 forecast revenue. Provincial sources changed by '+fmt(v.groups[0].comparisons[0].reportedChange)+' and federal sources by '+fmt(v.groups[1].comparisons[0].reportedChange)+' CAD thousands compared with the same-year estimate.'),treasuryTable(['Historical stage','Provincial sources','Federal sources','Total revenue','Federal share'],v.stages.map((x,i)=>[labels[i],x.provincial,x.federal,x.total.value,(x.federalShareBasisPoints/100).toFixed(2)+'%'])));
   for(const g of v.groups){const c=g.comparisons[0];const d=el('details');d.append(el('summary',g.section+' — source lines'),treasuryTable(['Source line','Estimate','Forecast','Change'],c.changes.map(x=>[x.label,x.from.value===null?'Source dash':x.from.value,x.to.value===null?'Source dash':x.to.value,x.change===null?'Unknown':x.change])),note('Known numeric changes: '+fmt(c.knownChange)+'; reported subtotal change: '+fmt(c.reportedChange)+'; unattributed arithmetic difference: '+fmt(c.unattributedArithmeticDifference)+' CAD thousands. Unknown changes are not imputed.'));revenue.append(d);}
   revenue.append(note(v.limitations.join(' ')),disclose('Exact revenue source cells and calculations',v),button('Export provincial revenue source bridge',()=>{if(active(ctx)&&s.isConnected)downloadDossier(v,'ns-provincial-revenue-bridge.json');}));
  }catch{revenue.append(note('Revenue source bridge could not be verified. No amount inferred.'));}
  s.append(variance,revenue,provincialFiscalStressDetails(ctx,doc),provincialBudgetProtectionDetails(ctx,doc));
  const detail=el('details');detail.id='ns-departmental-budget-detail';detail.append(el('summary','Inspect all 22 source expense lines'),table(['Source expense line','2025–26 estimate','2025–26 forecast','Forecast minus estimate','2026–27 amended estimate'],b.rows.map(x=>[x.label,x.cells[0].value,x.cells[1].value,x.forecastChange,x.cells[2].value])));s.append(detail,link('Inspect exact reviewed budget table evidence',docPath('province-budget','records')),disclose('Exact source cells and reconciliation',b),button('Export provincial departmental budget bridge',()=>{if(active(ctx)&&s.isConnected)downloadDossier(b,'ns-departmental-budget-bridge.json');}));
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Provincial departmental budget evidence unavailable at selected cutoff or verification failed. No amounts inferred.';});
 return s;
}
async function treasury(ctx,params){
 root.append(head('Treasury / accounting scopes','Financial intelligence','Separate historical budget, actual, authorization, payment and asset observations.'));
 root.append(scopePanel(provincialDepartmentalBudgetPanel(ctx),'real'));
 root.append(scopePanel(budgetDirectionPanel(ctx),'real'));
 root.append(scopePanel(provincialBudgetEngagementPanel(ctx),'real'));
 root.append(scopePanel(transitDraftBudgetPanel(ctx),'real'));
 root.append(scopePanel(constructionPricePanel(ctx),'real'));
 root.append(scopePanel(capitalLifecyclePanel(ctx),'real'));
 const approval=section('Original 2026/27 municipal budget approval','Cross-reported historical context, not actual accounts');approval.id='hrm-budget-approval';root.append(scopePanel(approval,'real'));
 try{const r=await loadBudgetApprovalContext(context(ctx));if(!active(ctx))return;approval.append(...budgetApprovalNodes(r));}catch{if(!active(ctx))return;approval.append(note('Reported budget approval unavailable at selected cutoff. No actual amount inferred.'));}
 root.append(scopePanel(windsorExchangePanel(ctx,true),'real'));
 const s=section('Four financial perimeters');s.append(table(['Accounting perimeter','Current actual balance','Historical context'],[['HRM','Unknown','Municipal financial records'],['Halifax Water','Unknown','Utility project closeouts'],['Nova Scotia','Unknown','Provincial forecasts and authorizations'],['Canada','Unknown','Federal payment disclosures']]));root.append(scopePanel(s,'real'));
 await experimentalTreasury(ctx,params.get('period'));if(!active(ctx))return;
 const hrm=section('Municipal operating history','Exact source-local HRM rows; unknown monetary scale');hrm.id='municipal-operating-history';root.append(scopePanel(hrm,'real'));
 try{
  const d=await loadEvidence('municipal-finance',context(ctx));if(!active(ctx))return;const rows=d.bundle.records.filter(r=>r.municipalityLabel==='HRM'&&r.municipalityType==='Regional Municipality').sort((a,b)=>b.fiscalYearLabel.localeCompare(a.fiscalYearLabel)),checks=operatingChecks(rows);
  const history=operatingHistory(rows);
  const year=select('finance-year',rows.map(r=>[r.fiscalYearLabel,r.fiscalYearLabel])),output=el('div');const update=()=>{const r=rows.find(x=>x.fiscalYearLabel===year.value),expense=operatingExpenditureBridge(r),revenue=operatingRevenueBridge(r);const expenditureSummary=expense.status==='matches'?'All eight selected expenditure fields reconcile exactly to the reported total ('+num(expense.total)+' source monetary units).':expense.status==='not_testable'?'Expenditure categories cannot be reconciled because a source value is missing.':'Expenditure category sum differs from reported total by '+num(expense.residual)+' source monetary units (component sum less total).';const revenueSummary=revenue.status==='matches'?'All '+revenue.components.length+' selected revenue fields reconcile exactly to the reported total ('+num(revenue.total)+' source monetary units).':revenue.status==='not_testable'?'Revenue categories cannot be reconciled because a source value is missing.':'Revenue category sum differs from reported total by '+num(revenue.residual)+' source monetary units (component sum less total).';const stress=municipalTransferStress(r);const funding=el('details');funding.append(el('summary','Conditional transfer funding stress'));funding.append(note('Hypothetical reductions in explicitly identified conditional and unconditional transfers only. Other revenue, expenditure and financing remain fixed. Source monetary units, not verified CAD. No available reserve, discretionary financing, actual deficit forecast, service outcome or adopted decision is inferred.'));if(stress.status==='not_testable'){funding.append(el('p','Unavailable: selected historical row lacks exact reconciled integral inputs.'));}else{funding.append(treasuryTable(['Transfer reduction','Revenue loss','Resulting annual balance','Balancing requirement'],stress.scenarios.map(s=>[s.bps/100+'%',s.loss,s.balance,s.gap])),disclose('Scenario source identity and assumptions',stress));}const response=el('details');response.append(el('summary','Conditional financing response'));response.append(note('Compare the unchanged-financing case above with an assumed reduction in negative net financing, capped at its reported magnitude. This is a mathematical cap, not evidence of discretionary funding, available reserves, legal authority, feasible service protection or savings. Source monetary units, not verified CAD. Actual flexible financing and service effects are unknown; no decision adopted.'));const alt=stress.financingAlternative;if(!alt){response.append(el('p','Unavailable: no reconciled integral financing scenario.'));}else{response.append(el('p','Reported net financing: '+alt.netFinancingSourceUnits+'; assumed mathematical cap: '+alt.assumedCap+'; baseline balancing requirement before shock: '+alt.baselineGap+' source monetary units.'),treasuryTable(['Transfer reduction','Hypothetical adjustment','Alternative annual balance','Remaining balancing requirement'],alt.scenarios.map(s=>[s.bps/100+'%',s.adjustment,s.alternativeBalance,s.remainingGap])),el('p','Before treating an adjustment as feasible, obtain matched financing and transfer schedules, reserve restrictions, debt and capital obligations, cash timing, authority and service consequences.'));}output.replaceChildren(el('p',revenueSummary),el('p',expenditureSummary),funding,response,note('Revenue categories changed in 2016/17. The selected arithmetic grouping treats services provided to other governments as revenue, not expense; original period-specific accounting definitions are not yet authenticated. No available cash or comparable tax series is inferred.'),table(['Source measure','Raw displayed value','Presence'],Object.entries(r.measures).map(([k,v])=>[k.replace(/_/g,' '),v.rawValue,v.presence])),button('Inspect exact row',e=>inspect(ctx,{entryId:'municipal-finance',section:'records',index:d.bundle.records.indexOf(r),id:r.id,row:r},e.currentTarget)));};year.addEventListener('change',update);hrm.append(el('p',checks.matched+' zero residuals / '+checks.testable+' testable within-row identities; '+checks.untestable+' untestable because source values are missing.'),field('Fiscal label',year),output,note('Source currency and monetary multiplier remain unknown. Arithmetic consistency is not an audit opinion.'),link('All municipal operating records',docPath('municipal-finance')));update();
  const bridge=section('Historical operating-fund bridge','All eleven reported HRM fiscal-year rows');
  const label=v=>v==='matches'?'Matches exactly':v==='not_testable'?'Missing input':'Difference';
  const raw=v=>v===null?'Not reported':v;
  bridge.append(note('Source monetary numbers, not verified CAD amounts. Revenue less expenditure is arithmetic, not available cash. No cross-year category sums, budget forecast or transfer purpose inferred.'),
   table(['Fiscal year','Reported revenue','Reported expenditure','Revenue less expenditure','Reported before financing','Reported financing / transfers','Reported annual surplus or deficit','Before-financing check','Annual check'],
    history.series.map(x=>{const v=x.sourceValues;return [x.year,raw(v.total_revenues),raw(v.total_expenditures),raw(x.displayedRevenueLessExpense),raw(v.operating_surplus_deficit_before_financing_and_transfers),raw(v.total_financing_and_transfers),raw(v.annual_surplus_deficit_),label(x.operatingIdentity),label(x.annualIdentity)];})),
   el('p',history.matched+' of '+history.testable+' testable identities match exactly; '+history.untestable+' are untestable. A missing annual surplus is not zero.'),
   disclose('Exact source rows, accounting checks and limitations',{artifactSha256:d.artifactSha256,receiptSha256:d.receiptSha256,reviewId:d.receipt.evidenceId,history}));
  root.append(scopePanel(bridge,'real'));
 }catch{if(active(ctx))hrm.append(note('Historical municipal finance evidence unavailable.'));}
 if(!active(ctx))return;
 root.append(historicalCapitalPanel(ctx,'historical-capital-assets','Historical municipal capital assets','2021/22 consolidated accounting figures; currency and scale unknown',capitalAssetNodes),historicalCapitalPanel(ctx,'historical-capital-audit','Historical capital-budget audit','Separate tested project aggregates; not actual expenditures',capitalAuditNodes));
 const transitFinance=section('Historical transit financial context','2024/25 staff report; not audited accounts');transitFinance.id='transit-treasury-finance';root.append(scopePanel(transitFinance,'real'));await transitFinancialPanel(ctx,transitFinance);if(!active(ctx))return;
 const rates=section('Reported Halifax Water metered charges','Separate utility accounting perimeter');rates.id='water-treasury-rates';root.append(scopePanel(rates,'real'));
 try{const r=await loadUtilityRateContext(context(ctx));if(!active(ctx))return;rates.append(...utilityRateNodes(r),link('Inspect Utility coordination department','services?department=water'));}catch{if(active(ctx))rates.append(note('Reported utility charges unavailable at selected cutoff.'));}if(!active(ctx))return;
 const water=section('Historical Halifax Water project closeouts','Separate utility accounting perimeter');water.id='water-treasury-closeouts';root.append(scopePanel(water,'real'));
 try{const r=await loadEvidence('water-projects',context(ctx));if(!active(ctx))return;water.append(...waterCloseoutNodes(r));}catch{if(active(ctx))water.append(note('Historical utility closeouts unavailable at selected cutoff. No amount inferred.'));}if(!active(ctx))return;
 const approvals=utilityPanel(ctx,context(ctx));approvals.id='water-treasury-approvals';root.append(scopePanel(approvals,'real'));
 const macro=section('National monetary context','Qualified Bank of Canada policy-rate history · Canada, 2025');macro.id='boc-context';root.append(scopePanel(macro,'real'));
 try{const operations=await loadSourceOperations(context(ctx));if(!active(ctx))return;const m=operations.visibleQualifiedSources.find(x=>x.sourceId==='boc-overnight-2025');if(!m)throw Error('withheld');
  const month=select('boc-month',Array.from({length:12},(_,i)=>{const k=String(i+1).padStart(2,'0');return ['2025-'+k,'2025-'+k];}));month.value='2025-12';
  const out=el('div'),update=()=>out.replaceChildren(table(['Observation date','Rate, %'],m.observations.filter(x=>x.observationDate.startsWith(month.value)).map(x=>[x.observationDate,x.ratePercentAsReported])));month.addEventListener('change',update);
  const summary=el('p',num(m.observationsAdmitted)+' reported business-day observations · ');
  const observationPair=x=>{const pair=el('span',x.ratePercentAsReported+'% on ','boc-observation-pair'),date=el('time',x.observationDate);date.dateTime=x.observationDate;pair.append(date);return pair;};
  summary.append(observationPair(m.firstObservation),' · ',observationPair(m.lastObservation),'.');
  macro.append(tag('Qualified national historical evidence','historical'),summary,table(['First observed rate date','Rate, %'],m.observedRateTransitions.map(x=>[x.observationDate,x.ratePercentAsReported])),field('Observation month',month),out,note('Historical national policy rate only; current rate and HRM borrowing rate remain unknown. '+num(m.unreportedWeekdays.length)+' unreported weekdays are not filled.'),el('p',m.attribution,'muted'),disclose('Bank of Canada exact source provenance and limitations',m));update();
 }catch{if(active(ctx))macro.append(note('Qualified Bank of Canada history unavailable at selected cutoff. No rate inferred.'));}
 if(!active(ctx))return;
 const f=section('Intergovernmental funding','Separate program-year and accounting stages'),out=el('div'),st=status('Load retained federal/provincial context when needed.'),b=button('Verify funding evidence',async()=>{b.disabled=true;out.replaceChildren();st.textContent='Checking six exact retained files…';try{if(!available(entry('federal-transfers'),ctx.cutoff))throw Error('withheld');const r=await loadFunding({signal:ctx.signal,fetcher});if(!active(ctx))return;st.textContent=r.coverage.valueSlots+' source slots: '+r.coverage.numericSlots+' numeric; '+r.coverage.blankSourceSlots+' blank.';out.append(table(['Fiscal year','Program','Reported primary-column sum','Date coverage'],r.primary.map(x=>[x.fiscalYear,x.programCode,x.sourceReportedSum,x.fullFiscalYearDatesPresent?'Full-year dates present':'Partial-year dates'])),el('h3','Program mapping: federal disclosure vs provincial forecast'),table(['Program','Federal number','Provincial forecast','Accounting bridge'],r.links.map(x=>[x.programCode,x.federal.reportedNumber,x.provincial.reportedScaledForecast,'Not reconciled'])),note('No net transfer or HRM funding allocation inferred. Other adjustment columns remain separate.'),link('Inspect original adjustment records',docPath('federal-transfers')));}catch{if(active(ctx))st.textContent='Unavailable or withheld. No partial funding totals substituted.';}finally{b.disabled=false;}});f.append(b,st,out);root.append(...[f,matchedTransferPanel(ctx,context(ctx)),appropriationPanel(ctx,context(ctx)),directory(ctx,'money')].map(node=>scopePanel(node,'real')));
}
function implementationDeliveryPanel(ctx,initialPeriod=null){
 const s=section('AI government implementation','Retained executed programs · simulated dates and allocations');s.id='delivery-implementation';
 const st=status('Verifying the linked government decisions and modeled outcomes…'),out=el('div');s.append(st,out);
 nativeHistory(ctx).then(r=>{
  if(!active(ctx))return;
  const names={works:'Infrastructure and public works',mobility:'Transportation',planning:'Housing and planning',economy:'Economic development',safety:'Emergency preparedness',wellbeing:'Social well-being',environment:'Environment and climate',water:'Utility coordination',culture:'Culture and recreation',procurement:'Procurement and administration'};
  const picker=select('delivery-period',r.periods.map(p=>[String(p.period),'Period '+p.period+' · '+p.window.startInclusive+' to '+p.window.endExclusive]));
  picker.value=r.periods.some(p=>String(p.period)===initialPeriod)?initialPeriod:String(r.periods.at(-1).period);
  const detail=el('div');detail.id='delivery-period-detail';
  const show=()=>{
   const p=r.periods.find(x=>String(x.period)===picker.value),a=p.openingState.core,b=p.closingState.core;
   const metric=(label,value)=>append(el('div'),el('strong',value),el('small',label));
   detail.replaceChildren(tag('Simulated implementation','synthetic'),el('h3','Simulated period '+p.period),el('p','Decision implemented in the experimental city · reassess '+p.reassessAtSimulatedDate+' (simulated date).'),
    append(el('div','','metric-strip'),metric('Hypothetical allocation',money(p.simulatedBudget.allocatedCents)),metric('Program domains',num(Object.keys(p.programs).length)),metric('Actual project outcomes','Unknown')),
    table(['Program','Modeled output unit','Modeled workload','Attempted','Completed','Hypothetical allocation'],Object.entries(names).map(([id,name])=>{const q=p.programs[id];return [name,q.unit,num(q.modeledNeed),num(q.attempts),num(q.completed),money(q.allocatedCents)];})),
    el('h3','What changed inside the experimental city'),
    table(['Modeled state','Opening','Closing'],[['Facility assessment cohort remaining',num(a.facilityRemaining),num(b.facilityRemaining)],['Eligible housing workload',num(a.housingEligible),num(b.housingEligible)],['On-time observation equivalents',num(a.transitOnTime),num(b.transitOnTime)]]),
    note('These are executed modeled program outputs, not actual construction, contracts, awards, payments, completed municipal projects or measured service effects. Different program units must not be added.'),
    link('Inspect this government decision','policy?period='+encodeURIComponent(p.period)),
    disclose('Implementation and decision provenance',{periodId:p.periodId,priorPeriodId:p.priorPeriodId,snapshotId:p.snapshotId,agendaId:p.agendaId,proof:periodProof(r,p),audit:p.audit}));
  };
  picker.addEventListener('change',show);
  st.textContent='Retained implementation history: '+r.periods.length+' linked simulated periods verified.';
  out.append(field('Implementation period',picker),detail);show();
 }).catch(()=>{if(active(ctx)){st.textContent='Executed implementation history unavailable at selected cutoff or archive verification failed.';out.replaceChildren(note('No actual or simulated project outcomes inferred.'));}});
 return s;
}

function windsorExchangePanel(ctx,compact=false){
 const s=section('Windsor Street Exchange — linked funding and servicing','November 27 federal announcement and separate utility contribution disclosure');s.id='windsor-exchange-context';
 const st=status('Checking retained primary funding records…'),out=el('div');s.append(st,out);
 loadWindsorExchangeContext(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Windsor funding context unavailable at selected cutoff.';return;}
  const d=r.record,g=d.disclosure,amt=x=>'$'+num(x);
  st.textContent='Announcement '+d.announcedOn+' · evidence retained '+r.availableByDate;
  out.append(el('h3','Reported contributions by program'),table(['Funding program','Source dollars'],d.funding.map(x=>[x.program,amt(x.amount)])),note('The four reported amounts have an arithmetic sum of '+amt(r.displayedAnnouncementAmountSum)+'. They cover different packages and stages, not a verified total project cost or available funding. The new active transportation contribution is conditional on signing an agreement.'),el('h3','Separate utility contribution disclosure'),el('p',g.recipient+' · '+amt(g.amount)+' · '+g.agreementStart+' to '+g.agreementEnd+' · Reference '+g.reference),note('This disclosure matches the announced Build Communities Strong Fund program, project and amount. Do not count the $28,000,000 again. Unique transaction identity and actual payments are not verified.'),el('p','Expected utility servicing for approximately '+num(g.housingUnitsExpectedToBeServed)+' housing units; not completed homes or an observed housing outcome.'),note('Agreement dates do not establish physical construction dates. Current project cost, spend, funding balance, municipal contribution and completion remain unknown.'));
  if(!compact){
   out.append(el('h3','Coordinated infrastructure options'),el('p','The active transportation package includes a multi-use path and crossings; the utility package covers water, wastewater and stormwater capacity and renewal. Design and measured corridor effects are not verified.'));
   for(const x of d.alternatives)out.append(el('h4',x.label),el('p',x.question));
   out.append(el('h4','Evidence needed before selecting an option'));
   for(const x of d.requiredEvidence)out.append(el('p',x));
  }
  for(const x of d.sources){const a=el('a',x.id==='federal-announcement'?'View November 27 federal announcement':'View federal contribution disclosure');a.href=x.url;a.target='_blank';a.rel='noopener noreferrer';out.append(el('p'),a);}
  out.append(append(el('div','','toolbar'),link(compact?'Inspect coordinated project options':'Inspect separate accounting perimeters',compact?'delivery':'money'),link('Inspect transportation','services?department=mobility'),link('Inspect utility coordination','services?department=water')),disclose('Exact source identities and limitations',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,limitations:d.limitations}));
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Windsor funding context unavailable or verification failed. No figures inferred.';});
 return s;
}

function millCovePanel(ctx,compact=false){
 const s=section('Mill Cove ferry — funding and decision risks','2024 funding announcement · 2026 land-use engagement');s.id='mill-cove-funding';
 const st=status('Checking retained project context…'),out=el('div');s.append(st,out);
 loadMillCoveContext(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Mill Cove project context unavailable at selected cutoff.';return;}
  const d=r.record,amt=x=>'$'+num(x),labels=['Federal','Nova Scotia','HRM'];
  st.textContent='Announced March 4, 2024 · retained research '+d.knownOn;
  out.append(table(['Originally announced contributor','Source dollars'],d.funding.map((f,i)=>[labels[i],amt(f.amount)]).concat([['Combined announcement',amt(r.announcedContributionTotal)]])),
   note('These are historical announced contributions, not verified available funds or a current total project cost. Current spend, remaining funding, schedule and currency code are unverified. The original 2027/28 delivery expectation is historical; federal funding was conditional on environmental assessment and Indigenous consultation requirements.'),
   el('p','Original scope: five electric ferries, two terminals, a maintenance facility and the access connection.'),
   el('h3','Related land-use engagement'),el('p','The municipal project page reports that round 2 concluded on November 16, 2026, following November 4 sessions. This is not ferry construction completion or an adopted planning decision. No participation totals or representative preferences established.'));
  const src=el('div');for(const item of d.sources){const a=el('a',item.publisher+' · '+item.publishedOn);a.href=item.url;a.target='_blank';a.rel='noopener noreferrer';src.append(el('p'),a);}out.append(src,disclose('Exact retained research and source restrictions',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,accessObservation:d.accessObservation,limitations:d.limitations}));
  if(compact){out.append(link('Explore conditional project funding','delivery'));return;}
  out.append(el('h3','Conditional project funding exposure'),note('Assume all originally announced funds are still available for the same scope. This assumption is not verified. Illustrative capital needs equal to 100%, 110% and 125% of the original announcement are sensitivity cases, not project estimates or overrun forecasts.'));
  out.append(table(['Assumed total capital need','Uncovered funding gap','HRM contribution if it fills all gap'],[259661000,285627100,324576250].map(n=>{const q=millCoveFundingCase({assumedCapitalNeed:n,additionalExternalContribution:0});return [amt(n),amt(q.uncoveredGap),amt(q.municipalContributionIfItCoversAllGap)];})));
  const form=el('form'),grid=el('div','','form-grid'),result=el('div');result.id='mill-cove-funding-result';
  const need=input('mill-cove-capital-need','text','259661000'),external=input('mill-cove-additional-external','text','0');need.inputMode=external.inputMode='numeric';need.required=external.required=true;
  grid.append(field('Assumed total capital need (source dollars)',need),field('Assumed additional non-HRM funding (source dollars)',external));
  const submit=el('button','Calculate conditional funding gap','primary');form.append(grid,submit);out.append(form,result);
  form.addEventListener('submit',ev=>{ev.preventDefault();result.replaceChildren();try{const read=x=>{if(!/^\d{1,10}$/.test(x.value))throw Error('Whole nonnegative amounts required');return Number(x.value);};const q=millCoveFundingCase({assumedCapitalNeed:read(need),additionalExternalContribution:read(external)});result.append(table(['Conditional measure','Source dollars'],[['Uncovered gap',amt(q.uncoveredGap)],['Excess assumed funding',amt(q.excessAssumedFunding)],['HRM contribution if it fills all gap',amt(q.municipalContributionIfItCoversAllGap)]]),note('No actual liability, verified available funds, expenditure or adopted project option inferred.'));}catch(e){result.append(note(e.message));}});
  out.append(el('h3','Independent decision gates'),el('p','Compare continuing the announced scope, staged value-engineering options, and deferral with alternative transit service. Require current approved scope, independent capital estimate and contingency, land and permitting status, confirmed grant terms, operating and renewal costs, comparable ridership and travel-time evidence, and accessibility and community impacts. No option is selected or represented as fully costed.'));
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Mill Cove project context unavailable or verification failed. No figures inferred.';});
 return s;
}
function capitalLifecyclePanel(ctx){
 const host=section('Capital options over time','Independent conditional cost comparison · no project selected');host.id='capital-lifecycle-options';
 host.append(note('Compare maintaining current service, renewal and new capacity over 1, 5, 10 and 25 years. Enter prospective costs in the same base-year CAD. No actual project estimates are prefilled. Do not use this to rank options that deliver different services.'));
 const form=el('form'),shared=el('div','','form-grid'),scope=input('capital-life-scope','text',''),year=input('capital-life-base-year','text',ctx.cutoff.slice(0,4)),discount=input('capital-life-discount','text','0');
 scope.maxLength=120;scope.required=year.required=discount.required=true;year.inputMode='numeric';discount.inputMode='decimal';
 shared.append(field('Common service or asset scope',scope),field('Price base year',year),field('Assumed real discount rate (%)',discount));
 const equal=input('capital-life-equal','checkbox');equal.required=true;
 form.append(shared,field('I assume comparable service for this cost-only exercise',equal));
 const defs=[['maintain','Maintain current service'],['renew','Renew existing asset'],['new_capacity','New capacity']];
 const specs=[['capital','Initial capital (CAD)'],['contingency','Initial contingency (CAD)'],['operating','Annual operations and maintenance (CAD)'],['renewal','Renewal cost each time (CAD)'],['interval','Renewal interval (years; zero if none)']];
 const controls=defs.map(([id,label])=>{
  const grid=el('div','','form-grid'),box=el('div'),fields={};
  for(const [key,labelText] of specs){
   const n=input('capital-life-'+id+'-'+key,'text','');n.required=true;n.inputMode=key==='interval'?'numeric':'decimal';fields[key]=n;grid.append(field(labelText,n));
  }
  box.append(el('h3',label),grid);form.append(box);return {id,fields};
 });
 const result=el('div');result.id='capital-lifecycle-result';let report=null;
 const save=button('Export conditional lifecycle comparison',()=>{if(report)downloadDossier(report,'halifax-conditional-capital-lifecycle.json');});save.disabled=true;
 const invalidate=()=>{report=null;result.replaceChildren();save.disabled=true;};
 form.addEventListener('input',invalidate);form.addEventListener('change',invalidate);
 const sample=button('Load illustrative assumptions',()=>{
  scope.value='Illustrative equal-service asset options';discount.value='0';equal.checked=false;
  const example=[['0','0','500000','2000000','10'],['2000000','0','200000','1000000','10'],['5000000','0','100000','1000000','15']];
  controls.forEach((o,i)=>specs.forEach(([key],k)=>o.fields[key].value=example[i][k]));invalidate();
 });
 form.append(sample,el('button','Compare lifecycle costs','primary'));host.append(form,result,save);
 form.addEventListener('submit',ev=>{
  ev.preventDefault();invalidate();
  try{
   const whole=x=>{if(!/^(0|[1-9][0-9]{0,3})$/.test(x.value))throw Error('Enter a whole-number year or interval');return Number(x.value);};
   const options=controls.map(({id,fields:f})=>({id,initialCapitalCents:cents(f.capital.value),contingencyCents:cents(f.contingency.value),annualOperatingCents:cents(f.operating.value),renewalCents:cents(f.renewal.value),renewalIntervalYears:whole(f.interval)}));
   const q=capitalLifecycleOptions({scope:scope.value,baseYear:whole(year),discountBp:cents(discount.value),assumeEqualService:equal.checked,options});
   const labels=Object.fromEntries(defs);report=q;
   result.append(tag('Conditional arithmetic only','simulation'),el('p',q.scope+' · constant '+q.baseYear+' CAD · '+(q.discountBp/100).toFixed(2)+'% assumed real discount'),
    table(['Horizon','Option','Undiscounted cost','Present cost','Present cost difference vs maintain'],q.results.flatMap(h=>h.options.map(o=>[h.horizonYears+' years',labels[o.id],money(o.undiscountedTotalCents),money(o.presentCostCents),money(o.presentCostDifferenceVsMaintainCents)]))),
    el('h3','25-year cost components'),table(['Option','Upfront incl. contingency','Present operating cost','Present renewal cost','Renewal years'],q.results.at(-1).options.map(o=>[labels[o.id],money(o.initialCents),money(o.discountedOperatingCents),money(o.discountedRenewalCents),o.renewalYears.join(', ')||'None'])),
    note('A negative difference means lower assumed cost, not a recommended option. Equal service is not verified. Renewal at an interval end is included only if another service year remains; no residual value, grants, financing or benefit differences are modeled. Test service capacity, access, safety, costs, funding and risks before commitment.'),disclose('Calculation assumptions and exact scope',q.assumptions));
   save.disabled=false;
  }catch(e){result.append(note(e.message));}
 });
 return host;
}
function constructionPricePanel(ctx){
 const s=section('Building construction cost pressure','Reported Q3 2026 contractor-price changes · historical comparison');s.id='construction-price-context';
 const st=status('Checking retained construction-price evidence…'),out=el('div');s.append(st,out);
 loadConstructionPriceContext(context(ctx)).then(r=>{
  if(!active(ctx)||!s.isConnected)return;
  if(!r){st.textContent='Construction-price context unavailable at selected cutoff.';return;}
  const d=r.record,amt=x=>'$'+num(x),pct=x=>'+'+(x/100).toFixed(1)+'%';
  st.textContent='Published '+d.source.publishedOn+' · retained '+d.knownOn+' · Q3 2025 to Q3 2026';
  out.append(tag('Historical statistical context','historical'),el('p','Halifax residential construction prices rose 5.9%; non-residential construction prices rose 4.9%. The bus depot and repair facility category rose 6.1%.'),table(['Building type','Geography','Annual price change'],d.facts.map(x=>[x.buildingType,x.geography,pct(x.changeBp)])),note('Contractor-price indices are not total project budgets. They exclude land, design, land development, real estate fees and value-added taxes. Do not apply these figures to roads, vessels, unrelated infrastructure or whole projects.'));
  const source=el('a','View provincial statistical release');source.href=d.source.url;source.target='_blank';source.rel='noopener noreferrer';
  out.append(source,el('p','Statistics Canada table '+d.source.underlyingTable+' · not seasonally adjusted.'),el('h3','Conditional historical building-cost bridge'),note('Illustrative arithmetic only. Assume a comparable Q3 2025 contractor-cost component and unchanged excluded costs; apply the selected historical Halifax annual index change. This is not a forecast, engineering estimate or verified project cost.'));
  const form=el('form'),grid=el('div','','form-grid'),result=el('div');result.id='construction-cost-result';
  const eligible=input('construction-eligible-base','text','10000000'),excluded=input('construction-excluded-base','text','2000000'),category=select('construction-category',d.facts.filter(x=>x.illustrativeBridgeEligible).map(x=>[x.id,x.buildingType+' · '+pct(x.changeBp)]));eligible.inputMode=excluded.inputMode='numeric';eligible.required=excluded.required=true;category.value='bus-depot';
  grid.append(field('Assumed comparable 2025 contractor cost (whole CAD)',eligible),field('Assumed other costs held unchanged (whole CAD)',excluded),field('Historical Halifax building type',category));form.append(grid,el('button','Calculate historical cost bridge','primary'));out.append(form,result);
  form.addEventListener('submit',ev=>{ev.preventDefault();result.replaceChildren();try{
   const read=x=>{if(!/^\d{1,10}$/.test(x.value))throw Error('Whole nonnegative amounts required');return Number(x.value);};
   const fact=d.facts.find(x=>x.id===category.value&&x.illustrativeBridgeEligible);if(!fact)throw Error('Choose a retained Halifax building category');
   const q=constructionCostBridge({eligibleBase:read(eligible),excludedBase:read(excluded),changeBp:fact.changeBp});
   result.append(tag('Conditional arithmetic only','simulation'),table(['Illustrative measure','CAD'],[['Increase on comparable component',amt(q.change)],['Adjusted comparable component',amt(q.adjustedEligibleCost)],['Other costs unchanged',amt(q.excludedCost)],['Conditional total',amt(q.total)]]),note('No actual cost, allocation, expenditure or adopted project option inferred.'));
  }catch(e){result.append(note(e.message));}});
  const detail=el('details');detail.append(el('summary','Inspect evidence limitations and decision prerequisites'),...d.limitations.map(x=>el('p',x)),el('p','Before funding a project, establish current scope, quantities, comparable tender prices, contingency, excluded-cost changes, lifecycle costs and grant eligibility.'),el('p',d.source.attribution),disclose('Exact retained research',{projectionId:r.projectionId,sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,knownOn:r.availableByDate}));out.append(detail);
 }).catch(()=>{if(active(ctx)&&s.isConnected)st.textContent='Construction-price context unavailable or verification failed. No figures inferred.';});
 return s;
}
async function delivery(ctx,params){
 root.append(head('Projects / implementation','Project delivery and implementation','Investigate actual retained project and procurement evidence and the experimental government’s recorded implementation.'));
 if(ctx.cutoff>='2026-12-07')root.append(scopePanel(herringCoveDecisionPanel(ctx),'real'));
 if(ctx.cutoff>='2026-12-09')root.append(scopePanel(councilIntelligencePanel(ctx,{capitalOnly:true}),'real'));
 root.append(scopePanel(implementationDeliveryPanel(ctx,params.get('period')),'ai'));
 root.append(scopePanel(adaptiveSignalPanel(ctx),'real'));
 root.append(scopePanel(millCovePanel(ctx),'real'));
 root.append(scopePanel(windsorExchangePanel(ctx),'real'));
 root.append(scopePanel(constructionPricePanel(ctx),'real'));
 root.append(scopePanel(capitalLifecyclePanel(ctx),'real'));
 root.append(scopePanel(utilityTrafficNoticesPanel(ctx),'real'));
 root.append(scopePanel(municipalRoadAdvisoryPanel(ctx),'real'));
 root.append(scopePanel(developmentPipelinePanel(ctx),'real'));
 const comparison=section('Actual and experimental delivery','Different projects, scopes and outcome units');comparison.id='delivery-comparison';comparison.append(note('Historical procurement observations and utility expenditures do not match the simulated program population, time period or accounting stage. No actual-versus-simulated completion, spending or effectiveness difference is calculated.'));root.append(scopePanel(comparison,'compare'));
 root.append(historicalCapitalPanel(ctx,'historical-capital-audit','Historical capital-budget audit','2025/26 tested capital-plan sample',capitalAuditNodes));
 const s=section('Historical procurement population','Exact publisher labels remain separate'),out=el('div'),st=status('Load and verify all retained tender shards on demand.'),b=button('Analyze retained procurement',async()=>{b.disabled=true;out.replaceChildren();try{if(!available(entry('tenders'),ctx.cutoff))throw Error('withheld');const r=await loadProcurement({fetcher,signal:ctx.signal,onProgress:(n,m)=>{if(active(ctx))st.textContent='Checking partition '+n+' of '+m;}});if(!active(ctx))return;st.textContent=num(r.verifiedObservationCount)+' retained observations checked across '+r.verifiedShardCount+' shards.';out.append(table(['Exact publisher','Observations','Distinct strings','Repeated strings','Explicit zero amounts'],r.summaries.map(x=>[x.label,x.observationCount,x.distinctTenderStrings,x.repeatedTenderStrings,x.amountPresenceAndSign.reportedZero])),note('No total awarded amount, executed contract count or payment value is established. Date and identifier anomalies require review.'),link('Search tender archive','investigate?scope=tenders'));}catch{if(active(ctx))st.textContent='Complete retained procurement could not be verified or is withheld.';}finally{b.disabled=false;}});s.append(b,st,out);s.id='delivery-actual-procurement';root.append(scopePanel(s,'real'));
 const w=section('Utility projects','Cumulative expenditure to March 31, 2024');root.append(scopePanel(w,'real'));
 try{const d=await loadEvidence('water-projects',context(ctx));if(!active(ctx))return;w.append(table(['Project','Reported matters','Staff budget','Cumulative spent',''],d.bundle.records.map((r,i)=>{const b=button('Inspect',()=>inspect(ctx,{entryId:'water-projects',section:'records',index:i,id:r.id,row:r},b));return [r.projectNameAsReported,r.regulatoryMatterIdsAsReported.join(', '),r.projectBudget.value,r.cumulativeAmountSpent.value,b];})),note('Source dollars; budget, decision approval and cumulative expenditure are separate stages. No verified savings, available funding or actual delivery conclusion.'));}catch{if(active(ctx))w.append(note('Retained closeout evidence unavailable.'));}
 if(active(ctx))root.append(...[utilityPanel(ctx,context(ctx)),supplierPanel(ctx,context(ctx),(hit,opener)=>inspect(ctx,hit,opener)),directory(ctx,'delivery')].map(node=>scopePanel(node,'real')));
}
async function evidencePage(ctx,id,params){
 const e=entry(id);if(!e){root.append(head('Evidence','Unknown projection','Choose a retained evidence path.'),directory(ctx));return;}
 root.append(head(DOMAINS[e.domain]+' / retained projection',e.title,'Exact reviewed source fields, record sections and receipt provenance. No current-state or aggregation claim.'));
 if(id==='tenders'){root.append(note('Search the large retained archive by exact publisher label, reported award year or record text. No entire archive load on opening.'),link('Open tender investigation','investigate?scope=tenders'));return;}
 const load=status('Checking projection and exact acceptance receipt…');root.append(load);
 try{
  const doc=await loadEvidence(id,context(ctx));if(!active(ctx))return;load.textContent='Exact retained bytes verified · reviewed '+doc.receipt.reviewedOn+' · '+doc.receipt.evidenceId;
  const kind=select('record-section',e.sections.map(s=>[s,s==='@'?'Document context':s])),q=input('record-filter','search'),sort=select('record-sort',[['source','Source order'],['title','Record label']]),out=el('div'),tools=el('div','','toolbar');
  if(e.sections.includes(params.get('section')))kind.value=params.get('section');
  append(tools,field('Record section',kind),field('Filter retained fields',q),field('Sort',sort),button('Review receipt',()=>{inspect(ctx,{entryId:id,section:'receipt context',index:0,id:doc.receipt.evidenceId,row:{id:doc.receipt.evidenceId,status:doc.receipt.status,reviewedOn:doc.receipt.reviewedOn}},document.activeElement);}));
  const update=()=>{try{let rows=recordsFor(doc,kind.value).map((r,i)=>({entryId:id,section:kind.value,index:i,id:recordId(r,i),row:r})).filter(h=>matching(h.row,q.value));if(sort.value==='title')rows.sort((a,b)=>recordTitle(a.row,a.index).localeCompare(recordTitle(b.row,b.index)));resultRows(ctx,rows,out);}catch{out.replaceChildren(note('Record section unavailable.'));}};
  for(const n of [kind,sort])n.addEventListener('change',update);q.addEventListener('input',update);root.append(tools,out);
  const limits=doc.bundle.limitations??doc.bundle.limits??doc.receipt.limitations??doc.receipt.limits;
  if(limits)root.append(disclose('Scope and limitations',limits));update();
 }catch{if(active(ctx))load.textContent='Withheld at selected date or exact retained bytes could not be verified.';}
}
// Contextual questions use existing exact evidence loaders; no hosted generative inference or source transport.
function askHalifax(ctx){
 const s=section('Ask Halifax','Deterministic evidence answers · selected historical cutoff'),topics=[
  ['population','What population estimates are available?'],
  ['transit','What is known about transit reliability?'],
  ['facilities','What is known about building assessments?'],
  ['libraries','What historical library service counts are available?'],
  ['airport','What historical airport traffic counts are available?'],
  ['winter','What is known about winter operations?'],
  ['ambulance','What historical ambulance response and hospital transfer evidence is available?'],
  ['affordability','What is known about historical rental affordability?'],
  ['wellbeing','What have residents reported about life satisfaction?'],
  ['homelessness','What historical homelessness counts are available?'],
  ['supportive-housing','What supportive housing openings and plans were reported?'],
  ['planning-requirements','What planning requirements and milestones were reported?'],
  ['development-pipeline','What housing proposals and infrastructure dependencies were reported for Highway 102?'],
  ['labour-market','What were the reported employment and unemployment estimates in Halifax and East Hants?'],
  ['housing-transit-access','How close were newly completed homes to public transit in 2024?'],
  ['housing-construction','How many homes were started, completed or under construction in the reported September release?'],
  ['building-permits','What recent building permit values were reported for Halifax CMA?'],
  ['development-values','What building permit sector values and construction investment were reported in September 2026?'],
  ['price-indices','How did reported consumer prices and new housing prices change in October 2026?'],
  ['provincial-affordability','What do provincial food prices and wages tell us about affordability?'],
  ['market-stock','What do reported business growth, condo prices and housing stock tell us?'],
  ['finance','What do we know about municipal finances?'],
  ['transit-finance','What historical revenue and costs did Halifax Transit report?'],
  ['water-closeouts','What historical project costs did Halifax Water report?'],
  ['utility-rates','What metered water and wastewater charges were reported for 2026?'],
  ['water-approvals','What regulatory approval evidence exists for Halifax Water projects?'],
  ['capital','What historical capital asset and project-budget evidence is available?'],
  ['oversight','What has the municipal Auditor General reported about implementation?'],
  ['housing-procurement','What did the provincial auditor report about housing service contracts?'],
  ['housing','What housing outcomes has the experimental government modeled?'],
  ['decisions','What did the experimental government implement?'],
  ['operations','Have evidence operations actually run?']];
 const picker=select('ask-halifax-question',topics),out=el('div'),st=status('Choose a supported question. Answers are reconstructed from qualified retained records, not generated predictions.'),form=el('form'),submit=el('button','Show evidence answer','primary');submit.type='submit';out.id='ask-halifax-answer';
 let request=0;
 const provenance=(r)=>disclose('Exact source and qualification',{sourceId:r.entry.id,sourceURL:r.bundle.sourceURL??null,reviewedOn:r.entry.reviewedOn,artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,evidenceId:r.receipt.evidenceId});
 const render=async()=>{
  const ticket=++request,topic=picker.value;out.replaceChildren();st.textContent='Checking retained evidence…';submit.disabled=true;
  const nodes=[];let title='';
  try{
   if(topic==='population'){
    const r=await loadPopulationHistory(context(ctx));title='Qualified annual population estimates';
    nodes.push(tag('Historical estimate','historical'),el('p',num(r.latestEstimate.persons)+' estimated persons on '+r.latestEstimate.referenceDate+' · Halifax census subdivision, 2021 boundaries. Current population and district counts are unknown.'),table(['Reference date','Estimated persons'],r.observations.map(x=>[x.referenceDate,num(x.persons)])),el('p','Change between first and last retained estimates: '+num(r.changePersons)+' persons.'),note('Population change alone does not establish household formation, housing shortage or service demand.'),disclose('Exact estimate provenance',{table:r.table,geography:r.geography,projectionId:r.projectionId,journalHead:r.journalHead,capturedAt:r.capturedAt}),link('Inspect population history and benchmark','territory'));
   }else if(topic==='transit'){
    const r=await loadEvidence('transit',context(ctx)),t=r.bundle.reliabilityContext.currentYearTarget;
    if(!Number.isFinite(t.actualPercent)||!Number.isFinite(t.percent))throw Error('Target missing');
    title='Historical transit reliability';nodes.push(tag('Historical reported result','historical'),el('p',t.actualPercent+'% reported on-time performance versus '+t.percent+'% target in 2024/25.'),el('p',num(t.percent-t.actualPercent)+' percentage-point historical gap.'),note('Current performance, denominators and comparability of methods are not established.'),provenance(r),link('Inspect transit evidence',docPath('transit')));
   }else if(topic==='facilities'){
    const r=await loadEvidence('facilities',context(ctx)),a=r.bundle.groups.find(g=>g.id==='never-assessed'),b=r.bundle.groups.find(g=>g.id==='not-reassessed');
    if(!a||!b)throw Error('Cohort missing');title='Historical facility assessment evidence';
    nodes.push(tag('Historical audit cohorts','historical'),table(['Reported cohort','Buildings'],[['Never assessed',num(a.count)],['Not reassessed for over ten years',num(b.count)]]),note('Current backlog and observation date are unknown. These groups remain separate; no total or current service need is inferred.'),provenance(r),link('Inspect facility evidence',docPath('facilities')));
   }else if(topic==='affordability'||topic==='wellbeing'){
    const r=await loadCommunityWellbeingContext(context(ctx)),housing=topic==='affordability';title=housing?'Reported rental affordability':'Reported community well-being';nodes.push(...communityEvidenceNodes(r,housing?'housing':'wellbeing'),link('Inspect departmental intelligence','services?department='+(housing?'planning':'wellbeing')));
   }else if(topic==='labour-market'){
    const [prior,nov]=await Promise.allSettled([loadLabourMarketContext(context(ctx)),loadNovemberLabourRelease(context(ctx))]);title='Reported Halifax and East Hants labour market';
    if(ctx.cutoff>='2026-12-04')nodes.push(...novemberLabourNodes(nov.status==='fulfilled'?nov.value:null));
    nodes.push(...(prior.status==='fulfilled'?labourMarketNodes(prior.value):[note('Earlier labour release unavailable at selected cutoff.')]),link('Inspect Economic Development department','services?department=economy'));
   }else if(topic==='housing-transit-access'){
    const r=await loadHousingTransitAccessContext(context(ctx));title='Housing near public transit';nodes.push(...housingTransitAccessNodes(r),link('Inspect Planning department','services?department=planning'),link('Inspect Transportation department','services?department=mobility'));
   }else if(topic==='housing-construction'){
    const r=await loadHousingConstructionContext(context(ctx));title='Reported Halifax housing construction';nodes.push(...housingConstructionNodes(r),link('Inspect Planning department','services?department=planning'),link('Inspect Economic Development department','services?department=economy'));
   }else if(topic==='building-permits'){
    const r=await loadBuildingPermitContext(context(ctx));title='Reported Halifax CMA building permits';nodes.push(...buildingPermitNodes(r),link('Inspect Planning department','services?department=planning'),link('Inspect Economic Development department','services?department=economy'));
   }else if(topic==='development-pipeline'){
    const r=await loadDevelopmentPipelineContext(context(ctx));title='Reported Highway 102 development pipeline';nodes.push(...developmentPipelineNodes(r),link('Inspect project delivery','delivery'),link('Inspect Planning department','services?department=planning'));
   }else if(topic==='planning-requirements'){
    const r=await loadPlanningRequirementsContext(context(ctx));title='Reported planning requirements and milestones';nodes.push(...planningRequirementsNodes(r),link('Inspect Planning department','services?department=planning'));
   }else if(topic==='supportive-housing'){
    const r=await loadSupportiveHousingContext(context(ctx));title='Reported and planned supportive housing';nodes.push(...supportiveHousingNodes(r),link('Inspect Planning department','services?department=planning'));
   }else if(topic==='homelessness'){
    const r=await loadHomelessnessCountContext(context(ctx));title='Historical homelessness counts';nodes.push(...homelessnessEvidenceNodes(r),link('Inspect Planning department','services?department=planning'));
   }else if(topic==='ambulance'){
    const [r,p]=await Promise.allSettled([loadEvidence('ambulance-service',context(ctx)),loadEvidence('ambulance-pay',context(ctx))]);if(r.status!=='fulfilled')throw Error('Historical service evidence unavailable');title='Historical ambulance and hospital transfer evidence';nodes.push(...ambulanceServiceNodes(r.value,p.status==='fulfilled'?p.value:null),link('Inspect emergency preparedness department','services?department=safety'),el('span',' · '),link('Inspect social well-being department','services?department=wellbeing'));
   }else if(topic==='winter'){
    const r=await loadEvidence('winter',context(ctx));title='Historical winter operations';nodes.push(...winterEvidenceNodes(r),link('Inspect Public Works department','services?department=works'));
   }else if(topic==='transit-finance'){
    const r=await loadEvidence('transit-finance',context(ctx));title='Historical transit financial context';nodes.push(...transitFinancialNodes(r),link('Inspect Mobility department','services?department=mobility'),el('span',' · '),link('Inspect Treasury','money'));
   }else if(topic==='water-closeouts'){
    const r=await loadEvidence('water-projects',context(ctx));title='Historical Halifax Water project closeouts';nodes.push(...waterCloseoutNodes(r),link('Inspect Utility coordination department','services?department=water'),el('span',' · '),link('Inspect project delivery','delivery'));
   }else if(topic==='market-stock'){
    title='Reported business, condo and housing stock context';nodes.push(...marketStockNodes(await loadMarketStockContext(context(ctx))),link('Inspect Planning department','services?department=planning'),link('Inspect Economic Development department','services?department=economy'));
   }else if(topic==='provincial-affordability'){
    title='Provincial food prices and wage context';nodes.push(...provincialAffordabilityNodes(await loadProvincialAffordability(context(ctx))),link('Inspect Planning department','services?department=planning'),link('Inspect Economic Development department','services?department=economy'));
   }else if(topic==='price-indices'){
    const r=await loadPriceIndexContext(context(ctx));title='Reported consumer and new housing prices';nodes.push(...priceIndexNodes(r),link('Inspect Planning department','services?department=planning'),link('Inspect Economic Development department','services?department=economy'));
   }else if(topic==='development-values'){
    const r=await loadDevelopmentValueContext(context(ctx));title='Reported building activity values';nodes.push(...developmentValueNodes(r),link('Inspect Planning department','services?department=planning'),link('Inspect Economic Development department','services?department=economy'));
   }else if(topic==='utility-rates'){
    const r=await loadUtilityRateContext(context(ctx));title='Reported Halifax Water metered charges';nodes.push(...utilityRateNodes(r),link('Inspect Utility coordination department','services?department=water'),link('Inspect Treasury','money'));
   }else if(topic==='water-approvals'){
    const d=await utilityDossier(context(ctx)),trace=el('div');renderUtilityTrace(trace,d);title='Historical Halifax Water regulatory approvals';nodes.push(tag('Historical utility decision context','historical'),trace,link('Inspect Utility coordination department','services?department=water'),el('span',' · '),link('Inspect Treasury','money'),el('span',' · '),link('Inspect project delivery','delivery'));
   }else if(topic==='capital'){
    title='Historical municipal capital intelligence';const [assets,audit]=await Promise.allSettled([loadEvidence('capital-assets',context(ctx)),loadEvidence('capital-sample',context(ctx))]);
    nodes.push(el('h3','Historical municipal capital assets'),...(assets.status==='fulfilled'?capitalAssetNodes(assets.value):[note('Historical capital asset evidence unavailable at selected cutoff.')]),el('h3','Historical capital-budget audit'),...(audit.status==='fulfilled'?capitalAuditNodes(audit.value):[note('Historical capital-budget audit unavailable at selected cutoff.')]),link('Inspect Treasury','money'),el('span',' · '),link('Inspect project delivery','delivery'));
   }else if(topic==='housing-procurement'){
    const r=await loadEvidence('housing-audit',context(ctx));title='Historical provincial housing procurement audit';nodes.push(...housingProcurementAuditNodes(r),link('Inspect Planning department','services?department=planning'),link('Inspect Assurance','assurance'));
   }else if(topic==='oversight'){
    title='Historical municipal audit implementation';nodes.push(...await municipalOversightNodes(ctx),link('Inspect Assurance','assurance'));
   }else if(topic==='finance'){
    const r=await loadEvidence('municipal-finance',context(ctx)),rows=r.bundle.records.filter(x=>x.municipalityLabel==='HRM'&&x.municipalityType==='Regional Municipality').sort((a,b)=>b.fiscalYearLabel.localeCompare(a.fiscalYearLabel));
    if(!rows.length)throw Error('No retained HRM rows');const latest=rows[0];
    title='Current actual municipal financial position is unknown';
    nodes.push(tag('Historical financial records','historical'),el('p',num(rows.length)+' retained HRM operating rows. Most recent retained fiscal label: '+latest.fiscalYearLabel+'.'),table(['Source measure','Raw displayed value','Presence'],['total_revenues','total_expenditures','annual_surplus_deficit_'].map(k=>[k.replaceAll('_',' '),latest.measures[k]?.rawValue??'Not reported',latest.measures[k]?.presence??'Unknown'])),note('Currency and multiplier are unverified for these historical rows. Current audited balances, approved funding and available cash are not established. No actual-versus-simulated monetary difference is inferred.'),provenance(r),link('Inspect Treasury and retained financial records','money'));
    try{const b=await loadBudgetApprovalContext(context(ctx));nodes.push(el('h3','Original 2026/27 municipal budget approval'),...budgetApprovalNodes(b));}catch{nodes.push(note('Reported budget approval unavailable at selected cutoff. No actual amount inferred.'));}
   }else if(topic==='housing'||topic==='decisions'){
    const r=await nativeHistory(ctx),p=r.periods.at(-1);title=topic==='housing'?'Executed hypothetical housing programme':'Latest retained experimental government decision';
    nodes.push(tag('Executed synthetic history','synthetic'),el('p','Simulated period '+p.period+' · '+p.window.startInclusive+' to '+p.window.endExclusive+' (simulated dates).'),topic==='housing'?table(['Modeled housing measure','Units'],[['Opening eligible workload',num(p.openingState.core.housingEligible)],['Supported completions',num(p.programs.planning.completed)],['Remaining eligible workload',num(p.closingState.core.housingEligible)]]):table(['Decision measure','Retained value'],[['Disposition',p.decision.status],['Selection rule',p.objectives.rule],['Allocated modeled capacity',money(p.simulatedBudget.allocatedCents)],['Next simulated reassessment',p.reassessAtSimulatedDate]]),note('No current actual housing need, actual government expenditure or empirically validated policy effect is inferred. This is a bounded simulated experiment.'),disclose('Exact decision provenance',{proof:periodProof(r,p),periodId:p.periodId,priorPeriodId:p.priorPeriodId,agendaId:p.agendaId,snapshotId:p.snapshotId,evidenceCutoff:p.cutoff}),link('Inspect executed decisions and alternatives','policy?period='+p.period));
    if(topic==='housing'){try{const historical=await loadHousingSpaContext(context(ctx));nodes.push(el('h3','Historical special planning area progress'),...housingSpaNodes(historical));}catch{nodes.push(note('Historical provincial housing programme evidence unavailable at selected cutoff.'));}}
   }else if(topic==='airport'){
    const r=await loadReportedEntities(context(ctx));title='Historical airport passenger traffic';nodes.push(...airportEvidenceNodes(r),link('Inspect reported entity evidence','territory'));
   }else if(topic==='libraries'){
    const r=await loadLibraryEvidence(context(ctx));title='Historical library service counts';nodes.push(...libraryEvidenceNodes(r),link('Inspect departmental services','services'));
   }else if(topic==='operations'){
    const r=await loadEvidenceCheckins(context(ctx));title='Retained evidence operations';
    if(!r.visibleCount){nodes.push(note('No archived execution receipt is visible at the selected cutoff. This does not prove that no operation occurred.'));}
    else{const q=r.records.at(-1),b=q.body;nodes.push(tag('Observed archived check-in','historical'),el('p',num(r.visibleCount)+' retained execution receipt(s) visible at this cutoff; '+num(r.scheduledCount)+' recorded schedule-triggered check-in(s).'),table(['Latest retained check-in','Recorded result'],[['Observed at',b.observedAt],['Trigger',b.workflowEvent],['Status',b.status],['New source observations',num(b.observationsAdmittedDuringCheck)]]),disclose('Exact execution provenance',{receiptId:q.receiptId,sourceCommit:b.sourceCommit,workflowRunId:b.workflowRunId,archiveHead:r.archiveHead,projectionId:r.projectionId}));}
    nodes.push(note('An offline evidence check-in is not a live source monitor, new acquisition or implemented government policy.'),link('Inspect evidence operations','assurance'));
   }else throw Error('Unsupported question');
   if(!active(ctx)||ticket!==request)return;
   out.replaceChildren(el('h3',title),...nodes);st.textContent='Evidence answer · cutoff '+ctx.cutoff;
  }catch{if(active(ctx)&&ticket===request){out.replaceChildren(note('Qualified evidence for this question is unavailable at the selected cutoff. No answer inferred.'));st.textContent='Evidence unavailable';}}
  finally{if(active(ctx)&&ticket===request)submit.disabled=false;}
 };
 picker.addEventListener('change',()=>{++request;submit.disabled=false;out.replaceChildren();st.textContent='Choose Show evidence answer to inspect the selected question.';});
 form.addEventListener('submit',ev=>{ev.preventDefault();render();});form.append(append(el('div','','toolbar'),field('Question',picker),submit),st,out);s.append(form);return s;
}
function investigate(ctx,params){
 root.append(head('Investigation / retained records','Search municipal evidence','Search actual source fields across the retained projections. Every matching source-order result is accessible in bounded, reverified blocks.'),askHalifax(ctx));
 const form=el('form'),toolbar=el('div','','toolbar'),q=input('investigation-query','search',params.get('q')??''),scope=select('investigation-scope',[['all','All retained record sections'],...Object.entries(DOMAINS).map(([v,l])=>['domain:'+v,l]),...CATALOG.map(e=>[e.id,e.title])]),pub=select('investigation-publisher',[['','All publisher labels'],['Halifax Regional Municipality (HRM)','Halifax Regional Municipality (HRM)'],['Halifax Regional Municipality','Halifax Regional Municipality'],['Halifax Water','Halifax Water'],['@other','Other exact publisher label']]),other=input('investigation-other-publisher','text'),year=input('investigation-year','text'),submit=el('button','Search retained records','primary'),cancel=button('Cancel',()=>job?.abort()),st=status('Choose the scope and search. Tender scans are explicit, bounded and do not contact publishers.'),out=el('div'),blocks=el('div','','toolbar');
 let job=null,executed=null;const wanted=params.get('scope');if([...scope.options].some(o=>o.value===wanted))scope.value=wanted;year.maxLength=4;q.maxLength=160;other.maxLength=250;cancel.disabled=true;
 const otherField=field('Other exact publisher label',other);otherField.hidden=true;pub.addEventListener('change',()=>{otherField.hidden=pub.value!=='@other';});
 append(toolbar,field('Record search',q),field('Evidence scope',scope),field('Tender publisher filter',pub),otherField,field('Tender award year (optional)',year));
 const filters=el('details');filters.append(el('summary','Advanced tender filters'));
 const from=input('investigation-from','date'),to=input('investigation-to','date'),category=select('investigation-category',[['','All category flags'],['construction','Construction'],['goods','Goods'],['service','Service']]),amount=select('investigation-amount',[['','Any reported amount state'],['unreported','Unreported'],['zero','Explicit zero'],['negative','Reported negative'],['positive','Reported positive']]);
 filters.append(append(el('div','','form-grid'),field('Reported award from (inclusive)',from),field('Reported award to (inclusive)',to),field('Category flag',category),field('Raw amount state',amount)),el('p','These filters apply only to tender observations. Dates and amounts retain source meaning; flags may overlap.','muted'));
 form.append(toolbar,filters,append(el('div','','toolbar'),submit,cancel),st,blocks,out);root.append(form);
 function selectedIds(){return (scope.value==='all'?CATALOG:scope.value.startsWith('domain:')?CATALOG.filter(e=>e.domain===scope.value.slice(7)):CATALOG.filter(e=>e.id===scope.value)).map(e=>e.id);}
 async function execute(request,offset=0){
  job?.abort();const local=new AbortController();job=local;const abort=()=>local.abort();ctx.signal.addEventListener('abort',abort,{once:true});
  submit.disabled=true;cancel.disabled=false;blocks.replaceChildren();out.replaceChildren();st.textContent='Verifying selected result block in source order…';
  try{
   const r=await searchEvidence({...request,cutoff:ctx.cutoff,signal:local.signal,fetcher,limit:250,offset,onProgress:t=>{if(active(ctx)&&job===local)st.textContent=t;}});
   if(!active(ctx)||job!==local)return;
   const range=r.hits.length?' Showing '+num(r.offset+1)+'–'+num(r.offset+r.hits.length)+'.':' No matches in this block.';
   st.textContent=num(r.total)+' matching record-section occurrences across '+num(r.scanned)+' verified rows/section entries.'+range+(r.errors.length?' Unavailable projections: '+r.errors.map(e=>e.id).join(', ')+'.':'')+(r.withheld.length?' Withheld at cutoff: '+r.withheld.join(', ')+'.':'');
   executed=request;
   resultRows(ctx,r.hits,out,{label:'matching occurrences',total:r.total,offset:r.offset});
   const prev=button('Previous result block',()=>execute(executed,r.previousOffset)),next=button('Next result block',()=>execute(executed,r.nextOffset));
   prev.disabled=r.previousOffset===null;next.disabled=r.nextOffset===null;
   blocks.append(prev,next,el('span','Verified source order · up to 250 retained matches per block','muted'));
  }catch{if(active(ctx)&&job===local)st.textContent=local.signal.aborted?'Investigation cancelled; no partial result committed.':'Investigation failed; check date, scope and input.';}
  finally{ctx.signal.removeEventListener('abort',abort);if(job===local){submit.disabled=false;cancel.disabled=true;}}
 }
 form.addEventListener('submit',ev=>{
  ev.preventDefault();const ids=selectedIds(),publisher=pub.value==='@other'?other.value.trim():pub.value;
  if(pub.value==='@other'&&!publisher){st.textContent='Enter the exact other publisher label.';return;}
  if(!q.value.trim()&&scope.value==='all'){st.textContent='Enter a search term for a cross-projection investigation.';return;}
  if(!ids.includes('tenders')&&(publisher||year.value||from.value||to.value||category.value||amount.value)){st.textContent='Tender-specific filters require a scope that includes the tender archive.';return;}
  execute(Object.freeze({query:q.value,ids,publisher,year:year.value.trim(),from:from.value,to:to.value,category:category.value,amountState:amount.value}));
 });
 if(params.get('q')?.trim()){queueMicrotask(()=>{if(active(ctx))form.requestSubmit();});}
}
function autonomousPanel(ctx){
 const s=section('Autonomous simulated government','Versioned experiment · no routine human review'),st=status('Checking the autonomous experiment and its exact historical evidence…'),out=el('div');
 s.append(el('p','The model evaluates its own portfolio alternatives and adopts only a feasible simulated decision under its declared assumptions. This is not actual government authority, actual funding or a forecast.'),st,out);
 loadAutonomousExperiment(context(ctx)).then(r=>{
  if(!active(ctx))return;
  const adopted=r.decision.simulatedDecisionAdopted,b=r.budget,o=r.outcomes,c=r.comparatorOutcomes;
  const dept={'hrm-facilities':'Facilities','hrm-transit':'Transportation','hrm-planning':'Housing'};
  const alt=x=>({'no_additional_work':'No additional work','no_additional_program':'No additional program','half_envelope':'Half envelope','full_envelope':'Full envelope'}[x]??x);
  st.textContent=adopted?'Autonomous experiment: simulated portfolio adopted':'Autonomous experiment: adoption deferred';
  out.append(note('Synthetic experiment only. Model window '+r.profile.window.startInclusive+' to '+r.profile.window.endExclusive+' (exclusive). Historical evidence cutoff '+r.cutoff+'. No private history was opened or written.'),
    table(['Automatic decision check','Result'],[['Portfolios evaluated',r.checks.portfoliosEvaluated],['Eligible portfolios',r.checks.eligiblePortfolios],['Exact retained evidence references',r.evidence.length],['Existing budget/resource arithmetic matched',r.checks.existingBudgetArithmeticMatched&&r.checks.existingResourceArithmeticMatched?'Yes':'No'],['Routine human review required','No'],['Empirical predictive validation','Not established']]),
    table(['Simulated financial allocation','Assumed CAD'],[['Shared envelope',money(b.assumedEnvelopeCents)],['Reserved envelopes',money(b.reservedCents)],['Allocated capacity',money(b.allocatedCents)],['Unassigned capacity',money(b.unassignedCents)],['Unallocated reserved capacity',money(b.unallocatedReservedCents)]]));
  if(adopted){
   out.append(table(['Department','Selected simulated alternative'],Object.entries(r.selection).map(([d,x])=>[dept[d],alt(x)])),
    table(['Modeled outcome','Selected experiment','No additional program','Actual Halifax'],[['Facility assessments completed',o.assessmentsCompleted,c.assessmentsCompleted,'Unknown'],['Transit attempts',o.transitAttempts,c.transitAttempts,'Unknown'],['Corrected timepoint observations',o.transitCorrectedObservations,c.transitCorrectedObservations,'Unknown'],['Supported housing completions',o.supportedHousingCompletions,c.supportedHousingCompletions,'Unknown']]));
  }else out.append(note('No simulated outcome or expenditure is inferred from an ineligible portfolio.'));
  out.append(table(['Shared resource','Assumed capacity','Modeled demand','Check'],Object.entries(r.selectedResources).map(([pool,v])=>[pool,v.capacity,v.demand,v.status])),
    disclose('All 27 considered portfolios and exact scores',r.portfolios),disclose('Synthetic assumptions and objective weights',r.profile),
    disclose('Canonical decision and evidence identities',{recordId:r.recordId,snapshotId:r.snapshotId,evidence:r.evidence,limits:r.limitations}));
  const citywide=section('City-wide policy experiment','Ten program domains and four automatic oversight functions'),cs=status('Checking city-wide policy portfolios…'),co=el('div');citywide.append(cs,co);s.append(citywide);
  loadCitywideExperiment(context(ctx),r).then(v=>{
   if(!active(ctx))return;
   const labels={works:'Public works',mobility:'Mobility',planning:'Housing and planning',economy:'Economic development',safety:'Safety preparedness',wellbeing:'Social well-being',environment:'Environment',water:'Utility coordination',culture:'Culture and recreation',procurement:'Procurement and administration'};
   const modes={realistic:'Municipal constraints',integrated:'Integrated experimental capacity'};
   cs.textContent='City-wide experiment: 59,049 portfolios per mode verified';
   co.append(note('Additional one-year synthetic experiment, not a second budget commitment or actual government decision. The seven new program workloads, costs and capacities are explicit assumptions. The original three-program and five-year experiments remain unchanged.'),
    table(['Government mode','Eligible portfolios','Normalized modeled attainment','Reserved capacity','Allocated capacity'],Object.entries(modes).map(([k,label])=>{const w=v.worlds[k];return [label,num(w.eligiblePortfolios),w.status==='simulated_implemented'?(100*w.objective.weightedAttainment/w.objective.denominator).toFixed(2)+'%':'Deferred',money(w.budget.reservedCents),money(w.budget.allocatedCents)];})));
   for(const [k,label] of Object.entries(modes)){
    const w=v.worlds[k],detail=el('details');detail.append(el('summary',label+' · selected program portfolio'));
    if(k==='realistic')detail.open=true;
    if(w.selected)detail.append(table(['Program','Selected modeled output','Assumed target','Allocated capacity','Attainment'],w.selected.map(x=>[labels[x.domain],num(x.completed)+' '+x.unit,num(x.modeledNeed),money(x.allocatedCents),(x.attainmentBp/100).toFixed(2)+'%'])));
    else detail.append(note('No feasible portfolio under the declared constraints. No modeled allocation.')); 
    detail.append(table(['Shared pool','Assumed capacity','Modeled demand'],Object.entries(w.resources).map(([name,x])=>[name,x.capacity??'Unknown',x.demand])),
     table(['Oversight function','Automatic check'],Object.entries(w.oversight)),disclose('Program scope, constraints and synthetic assumptions',{world:w,profile:v.profile}));co.append(detail);
   }
   co.append(note('These are within-program completion proxies, not a measured quality-of-life index. Integrated mode changes modeled planning capacity only; it confers no real authority.'),disclose('City-wide receipt and exact evidence identities',{citywideId:v.citywideId,baselineDecisionId:v.baselineDecisionId,snapshotId:v.snapshotId,limitations:v.limitations}));
   const frontier=section('Balanced program priorities','Compare the weighted optimum, worst-served program and housing commitments'),fs=status('Checking exact policy trade-offs…'),fo=el('div');frontier.append(fs,fo);citywide.append(frontier);
   loadCitywideFrontier(context(ctx),v).then(f=>{
    if(!active(ctx))return;
    fs.textContent='Balanced policy comparison: exact portfolio trade-offs verified';
    const pct=(value,denom)=>value===null?'Unknown':(100*value/denom).toFixed(2)+'%';
    fo.append(note('Separate synthetic comparison only. Max-min serves the worst-served positive-need program first, then maximizes the existing weighted score. It is not measured resident or geographic equity.'));
    for(const [k,label] of Object.entries(modes)){
     const w=f.worlds[k],d=el('details');d.append(el('summary',label+' · balance and housing floors'));if(k==='realistic')d.open=true;
     if(w.weightedOptimum&&w.balancedOptimum){
      d.append(table(['Policy rule','Housing completions','Lowest program attainment','Weighted attainment','Allocated capacity'],[['Original weighted optimum',w.weightedOptimum],['Balanced max-min',w.balancedOptimum]].map(([name,x])=>[name,num(x.housingCompletions),pct(x.minimumPositiveNeedAttainmentBp,10000),pct(x.weightedAttainment,w.objectiveDenominator),money(x.allocatedCents)])),
       table(['Minimum housing completions','Eligible portfolios','Best weighted attainment','Allocation'],w.housingFloors.map(x=>[num(x.minimumHousingCompletions),num(x.eligiblePortfolios),x.best?pct(x.best.weightedAttainment,w.objectiveDenominator):'Infeasible',x.best?money(x.best.allocatedCents):'Unknown'])),
       table(['Balanced program','Modeled output','Target attainment'],w.balancedOptimum.selected.map(x=>[labels[x.domain],num(x.completed)+' '+x.unit,pct(x.attainmentBp,10000)])));
     }else d.append(note('No feasible portfolio under these exact constraints.'));
     fo.append(d);
    }
    fo.append(disclose('Exact frontier identity and comparison limitations',{frontierId:f.frontierId,citywideId:f.citywideId,limitations:f.limitations}));
    const multi=section('Ten-program multi-year experiment','Separate weighted, balanced and no-program modeled worlds'),ms=status('Checking city-wide annual state and budget chains…'),mo=el('div');multi.append(ms,mo);citywide.append(multi);
    loadCitywideTrajectory(context(ctx),v,f).then(t=>{
     if(!active(ctx))return;
     const count=t.transitionParameters.periods;
     const worldLabels={realistic_weighted:'Municipal constraints · weighted',realistic_balanced:'Municipal constraints · balanced',integrated_weighted:'Integrated capacity · weighted',integrated_balanced:'Integrated capacity · balanced',no_additional_program:'No additional program'};
     ms.textContent='Ten-program trajectories: '+count+' annual periods verified';
     mo.append(note('Each active world reoptimizes its own synthetic opening state. Annual workloads and budgets renew only according to the declared assumptions. No actual outcome, current finances or measured geographic equity is inferred.'),
      table(['Scenario','Supported housing completions','Housing workload remaining','Final modeled on-time equivalents','Facility cohort remaining','Allocated synthetic capacity'],Object.entries(worldLabels).map(([k,name])=>{const x=t.worlds[k].horizonSummaries.at(-1);return [name,num(x.completed.planning),num(x.closingState.core.housingEligible),num(x.closingState.core.transitOnTime)+' / '+num(t.baseline.coreProfile.mobility.observations),num(x.closingState.core.facilityRemaining),money(x.allocatedCents)];})));
     for(const [k,label] of Object.entries(worldLabels)){
      const w=t.worlds[k],x=w.horizonSummaries.at(-1),detail=el('details');detail.append(el('summary',label+' · program outcomes'));
      detail.append(table(['Program','Cumulative modeled output','Remaining modeled need / stock'],v.programDomains.map(d=>[labels[d],num(x.completed[d])+' '+(v.worlds.realistic.selected?.find(row=>row.domain===d)?.unit??'modeled units'),d==='works'?num(x.closingState.core.facilityRemaining):d==='mobility'?num(Math.max(0,Math.ceil(v.coreProfile.mobility.targetBasisPoints*v.coreProfile.mobility.observations/10000)-x.closingState.core.transitOnTime)):d==='planning'?num(x.closingState.core.housingEligible):num(x.closingState.supplemental[d])])),
       table(['Modeled period','Housing completions','Housing workload remaining','On-time equivalents','Allocated capacity'],w.periods.map(p=>[p.startInclusive+' to '+p.endExclusive,num(p.programs.planning.completed),num(p.closingState.core.housingEligible),num(p.closingState.core.transitOnTime),money(p.budget.allocatedCents)])),
       disclose('Period hashes and exact program/resource assumptions',{head:w.head,periods:w.periods}));mo.append(detail);
     }
     mo.append(disclose('Exact city-wide trajectory identity and transition assumptions',{trajectoryId:t.trajectoryId,frontierId:t.frontierId,parameters:t.transitionParameters,limitations:t.limitations}));
    }).catch(()=>{if(active(ctx)){ms.textContent='Ten-program trajectories unavailable.';mo.append(note('No future modeled outcomes inferred.'));}});
   }).catch(()=>{if(active(ctx)){fs.textContent='Balanced policy comparison unavailable.';fo.append(note('No new policy trade-off is inferred.'));}});
  }).catch(()=>{if(active(ctx)){cs.textContent='City-wide experiment unavailable.';co.append(note('No city-wide outcome is inferred when verification fails.'));}});
  const trajectory=section('Multi-year simulated city','Adaptive policy, fixed policy and no-program comparator'),ts=status('Checking exact longitudinal trajectories…'),to=el('div');trajectory.append(ts,to);s.append(trajectory);
  loadLongitudinalExperiment(context(ctx),r).then(v=>{
   if(!active(ctx))return;
   const n=v.transitionParameters.periods,labels={adaptive:'Adaptive priorities',fixed:'Fixed priorities',no_additional_program:'No additional program'};
   ts.textContent='Longitudinal experiment: '+n+' modeled periods verified';
   to.append(note('All future periods are synthetic. Annual funding renews without carryover; the historical facility cohort is never reset. Adaptive priorities respond only to modeled unmet need, not measured real-world outcomes.'),
    table(['Policy comparator','Total modeled assessments','Supported completions','Final on-time equivalent','Remaining eligible housing','Allocated simulated capacity'],Object.entries(labels).map(([k,label])=>{const x=v.worlds[k].summary;return [label,x.facilityAssessments,x.supportedHousingCompletions,x.finalTransitOnTime+' / '+x.transitObservationDenominator,x.housingEligibleRemaining,money(x.totalAllocatedCents)];})),
    table(['Adaptive period','Remaining facility cohort','Modeled on-time equivalent','Eligible housing remaining','Allocated capacity'],v.worlds.adaptive.periods.map(x=>[x.startInclusive+' to '+x.endExclusive,x.closingState.facilityRemaining,x.closingState.transitOnTime+' / '+v.profile.mobility.observations,x.closingState.housingEligible,money(x.budget.allocatedCents)])),
    disclose('Transition assumptions, comparison and exact period identities',v));
  }).catch(()=>{if(active(ctx)){ts.textContent='Longitudinal experiment unavailable.';to.append(note('No future modeled results are inferred.'));}});
 }).catch(()=>{if(active(ctx)){st.textContent='Autonomous experiment unavailable at this evidence cutoff.';out.append(note('No simulated decision or outcome is shown when the evidence or model check fails.'));}});
 return s;
}
function recoveryNodes(p,mode){
 const w=p.worlds[mode],a=w.alternatives;
 const labels={culture:'Culture and recreation',economy:'Economic development',environment:'Environment',planning:'Housing and planning',procurement:'Procurement',safety:'Safety planning',water:'Utility coordination',wellbeing:'Community wellbeing'};
 const source=el('a','Inspect executed departmental recovery experiment');source.href='https://github.com/JeremyHennessy/HalifaxData/actions/runs/48643631148';
 return [el('p','Targeted recovery was selected in the isolated synthetic alternative, not in canonical government history. Under the declared 50% realization assumption and sufficient abstract time, it leaves '+money(a.full_retry.additionalAllocationCents-a.targeted.additionalAllocationCents)+' more reserved funding unallocated than full recovery.'),
 table(['Recovery option','Additional allocation','Cross-department transfer'],[['No retry',a.no_retry],['Targeted',a.targeted],['Full retry',a.full_retry]].map(([n,v])=>[n,money(v.additionalAllocationCents),money(v.transferCents)])),
 disclose('Service-specific modeled results — targeted versus full',w.rows.map(r=>({program:labels[r.program],unit:r.unit,unfinished:r.failedCohort,targetedAttempts:r.targetedAttempts,targetedCompleted:r.targetedCompleted,fullAttempts:r.fullAttempts,fullCompleted:r.fullCompleted,targetedAllocation:money(r.targetedAllocationCents),fullAllocation:money(r.fullAllocationCents)}))),
 el('p','Full retry recovers more modeled housing and wellbeing work. At zero realization, targeted recovery still allocates '+money(w.zeroEffectTargetedAllocationCents)+' but completes nothing. Single-unit cohorts cannot reach the one-unit objective at the declared floor.'),
 note('All retry eligibility, cost, time and effectiveness assumptions are synthetic. Units are not comparable across services. No real expenditure, empirical improvement or canonical adoption.'),
 disclose('Budget, shared resources and reassessment',a),source];
}
function coordinatedRecoveryNodes(p,mode){
 const w=p.summary.worlds[mode],labels={none:'No additional work',fixed:'Fixed schedule',isolate:'Scoped cancellation'},domains={culture:'Culture and recreation',economy:'Economic development',environment:'Environment',planning:'Housing and planning',wellbeing:'Community wellbeing'};
 const chosen=w.alternatives.find(a=>a.policy===w.selectedPolicy),planning=w.programs.find(r=>r.program==='planning'),culture=w.programs.find(r=>r.program==='culture');
 const out=el('div');out.id='coordinated-recovery';
 const source=el('a','Inspect executed synthetic fixture and receipt');source.href='https://github.com/JeremyHennessy/HalifaxData/actions/runs/48829938135/job/150141284073';
 const detail=el('details');detail.append(el('summary','Per-service modeled completions and outstanding work'),
  table(['Service','Declared: none / fixed / scoped','Adverse: none / fixed / scoped','Selected pending at deadline','Selected completed after reassessment','Still pending'],w.programs.map(r=>[domains[r.program],r.declared.join(' / '),r.adverse.join(' / '),r.adversePending,r.reassessed,r.reassessedPending])));
 out.append(el('h4','Coordinated recovery and reassessment'),tag('Executed synthetic test · not canonical adoption','simulation'),
  el('p','Under the declared all-success case, '+labels[w.selectedPolicy].toLowerCase()+' met the minimum one-completion objective in each eligible service with '+money(chosen.declaredAllocationCents)+' in additional modeled allocation. Under delayed culture work it allocated '+money(chosen.adverseAllocationCents)+'. The housing and planning dependency remained unmet ('+planning.reassessed+' completions).'),
  el('p','Between abstract ticks '+w.settlement.fromTick+' and '+w.settlement.throughTick+', delayed culture work reached '+culture.reassessed+' completion with '+money(w.settlement.newAllocationCents)+' in new allocation and '+w.settlement.newLaunches+' new launches. No pending work remained; settlement did not start new planning work.'),
  table(['Scheduling alternative','Declared allocation','Adverse allocation','In-flight capacity verified at deadline (adverse)'],w.alternatives.map(a=>[labels[a.policy],money(a.declaredAllocationCents),money(a.adverseAllocationCents),a.adverseCapacityVerified?'Yes':'Not established'])),
  detail,note('Fixed synthetic timing and dependency assumptions; different service units are not summed. Actual funding, service outcomes, equity, and empirical efficacy are unknown. The individual test passed; its enclosing application run was cancelled before full qualification. No canonical government adoption or real action.'),source);
 return out;
}
function correctiveRecoveryNodes(p,mode){
 const w=p.worlds[mode],r=w.cases.find(c=>c.case===w.realizedCase);
 const labels={no_action:'No intervention',first_success:'First attempt succeeds',second_success:'Second attempt succeeds',both_fail:'Both attempts fail',delayed_success:'Delayed first success'};
 const out=el('div');out.id='corrective-recovery';
 const source=el('a','Inspect the qualified native corrective test');source.href='https://github.com/JeremyHennessy/HalifaxData/actions/runs/49201173339/job/151358855521';
 const detail=el('details');detail.append(el('summary','Compare modeled alternatives and reassessment'),
  table(['Synthetic case','Allocation','Completed at deadline','Pending at deadline','Completed after reassessment','Planning reserve left'],w.cases.map(c=>[labels[c.case],money(c.allocationCents),c.completed,c.pending,c.completedAfterReassessment===null?'Not required':c.completedAfterReassessment,money(c.reserveAfterCents)])));
 out.append(el('h4','Corrective housing-support decision'),tag('Executed synthetic test · not canonical adoption','simulation'),
  el('p','After the blocked dependency settled, the selected two-attempt test allocated '+money(r.allocationCents)+' from the existing '+money(w.reserveBeforeCents)+' planning reserve. It produced '+r.completed+' modeled housing-support completion and left '+money(r.reserveAfterCents)+' reserved. No new funding or actual expenditure.'),
  el('p','Both attempts can fail with the same allocation and zero completions. Delayed success settles without another allocation.'),detail,
  note('Fixed synthetic response tapes; no empirical probability or efficacy, actual housing construction, new canonical period, or equity finding. The two jurisdictions have matching relevant inputs, not independent evidence of robustness.'),source);
 return out;
}
function eighthExecutionNodes(p,mode){
 const w=p.worlds[mode],b=w.budget,h=w.housing, out=el('div');out.id='eighth-execution-summary';
 const src=el('a','Inspect registered eighth-period execution');src.href='https://github.com/JeremyHennessy/HalifaxData/actions/runs/49326074730';
 const detail=el('details');detail.append(el('summary','Inspect ten modeled programs'),treasuryTable(['Program outcome unit','Modeled completions','Allocated CAD'],Object.values(w.programs).map(r=>[r.unit,num(r.completed),money(r.allocatedCents)])));
 out.append(el('h3','Executed eighth-period continuation'),tag('Authenticated synthetic execution · separate from canonical public history','simulation'),
  el('p',p.window.startInclusive+' to '+p.window.endExclusive+' (simulated dates). '+money(b.allocatedCents)+' allocated within '+money(b.annualEnvelopeCents)+' assumed capacity. Housing: '+num(h.priorClosing)+' prior eligible cases, '+num(h.opening)+' opening, '+num(w.programs.planning.completed)+' modeled completions and '+num(h.closing)+' remaining.'),
  treasuryTable(['Budget component','Modeled CAD'],[['Allocated',money(b.allocatedCents)],['Reserved but unallocated',money(b.unallocatedReservedCents)],['Unassigned',money(b.unassignedCents)],['Assumed envelope',money(b.annualEnvelopeCents)]]),
  note('This is the independently authenticated bounded execution summary, not another policy, actual expenditure, completed homes or durable hosted private state. The earlier seven-period tables and separate corrective allocations remain unchanged; do not add the summary to their totals without reconciling corrections. Service units are not summed.'),detail,src);
 return out;
}
function recoveryHistoryNodes(ctx){
 const out=el('div');out.id='service-recovery';
 if(ctx.cutoff<'2026-12-10')return out;
 commandHistory(ctx).then(({serviceRecovery:p,coordinatedRecovery,correctiveRecovery,eighthExecution})=>{
  if(!active(ctx)||!p)return;
  const pick=select('service-recovery-world',[['realistic','Realistic AI'],['integrated','Integrated AI']]),detail=el('div');
  const render=()=>detail.replaceChildren(...recoveryNodes(p,pick.value),...(coordinatedRecovery?[coordinatedRecoveryNodes(coordinatedRecovery,pick.value)]:[]),...(correctiveRecovery?[correctiveRecoveryNodes(correctiveRecovery,pick.value)]:[]),...(eighthExecution?[eighthExecutionNodes(eighthExecution,pick.value)]:[]));
  pick.addEventListener('change',render);
  out.append(el('h3','Departmental recovery decision'),field('Experimental jurisdiction',pick),detail);render();
 }).catch(()=>{if(active(ctx))out.replaceChildren(note('Authenticated departmental recovery unavailable.'));});
 return out;
}
function executedWorldPanel(ctx,initialPeriod=null){
 const s=section('Executed government history','Realistic-authority retained experiment · read-only'),st=status('Checking the executed archive and predecessor states…'),out=el('div');s.id='government-ai-decision';s.append(st,out);
 nativeHistory(ctx).then(r=>{
  if(!active(ctx))return;
  st.textContent='Executed government history: '+r.periods.length+' linked periods verified';
  const picker=select('operating-period',r.periods.map(p=>[String(p.period),'Period '+p.period+' · '+p.window.startInclusive+' to '+p.window.endExclusive]));picker.value=r.periods.some(p=>String(p.period)===initialPeriod)?initialPeriod:String(r.periods.at(-1).period);
  const detail=el('div');detail.id='operating-period-detail';
  const names={works:'Infrastructure',mobility:'Mobility',planning:'Housing',economy:'Economy',safety:'Preparedness',wellbeing:'Wellbeing',environment:'Environment',water:'Utility coordination',culture:'Culture',procurement:'Procurement'};
  const renderPeriod=()=>{
   const p=r.periods.find(x=>String(x.period)===picker.value),a=p.openingState.core,b=p.closingState.core,k=p.programs;
   detail.replaceChildren(el('h3','Simulated period '+p.period),tag('Retained synthetic decision','simulation'),
    el('p','Decision: '+p.decision.status.replaceAll('_',' ')+' · balanced max-min · reassess '+p.reassessAtSimulatedDate),
    el('h4','Why this policy was selected'),el('p',p.decision.method),el('p','The registered balanced rule prioritizes the worst-served positive-need program before the weighted objective. The model uses program attainment proxies, not observed welfare or geographic fairness.'),
    table(['Alternative','Recorded rationale'],[['Balanced max-min',p.alternatives.balanced.rationale],['Weighted attainment',p.alternatives.weighted.rationale],['No additional program',p.alternatives.no_program.rationale]]),
    table(['Decision assurance','Recorded check'],[['Budget and resource conservation',p.audit.budgetAndResourceConservation?'Passed':'Failed'],['Stock conservation',p.audit.stockConservation?'Passed':'Failed'],['Exact snapshot replay',p.audit.exactSnapshotReproduced?'Passed':'Failed'],['Frozen agenda replay',p.audit.frozenAgendaReproduced?'Passed':'Failed'],['Independent external review',p.audit.externalIndependentReviewClaimed?'Claimed':'Not claimed'],['Empirical predictive validation','Not established']]),
    append(el('div','','toolbar'),link('Inspect this period’s budget','money?period='+p.period),link('Inspect this period’s implementation','delivery?period='+p.period)),
    table(['Modeled state','Prior closing','Opening','Closing'],[['Assessment cohort remaining',p.priorClosingState.core.facilityRemaining,a.facilityRemaining,b.facilityRemaining],['Eligible housing workload',p.priorClosingState.core.housingEligible,a.housingEligible,b.housingEligible],['On-time equivalent observations',p.priorClosingState.core.transitOnTime,a.transitOnTime,b.transitOnTime]]),
    table(['Synthetic allocation','CAD'],[['Annual envelope',money(p.simulatedBudget.annualEnvelopeCents)],['Reserved',money(p.simulatedBudget.reservedCents)],['Allocated',money(p.simulatedBudget.allocatedCents)],['Reserved but unallocated',money(p.simulatedBudget.unallocatedReservedCents)],['Unassigned',money(p.simulatedBudget.unassignedCents)]]),
    table(['Program','Synthetic output','Modeled completion','Allocated CAD'],Object.entries(names).map(([d,n])=>[n,k[d].unit,num(k[d].completed),money(k[d].allocatedCents)])),
    table(['Rule','Selected','Housing support completions','Minimum program attainment','Allocated CAD'],[['balanced','Balanced max-min'],['weighted','Weighted attainment'],['no_program','No additional program']].map(([id,n])=>{const v=p.alternatives[id];return [n,v.selected?'Yes':'No',num(v.housingCompletions),v.minimumPositiveNeedAttainmentBp===null?'Not applicable':num(v.minimumPositiveNeedAttainmentBp/100)+'%',money(v.allocatedCents)];})),
    table(['Shared resource','Demand','Capacity'],Object.entries(p.resources).map(([id,v])=>[id.replaceAll('_',' '),num(v.demand),num(v.capacity)])),
    note('Actual housing need, financial position and district geometry remain unknown. The recorded allocations and completion counts are hypothetical only; program units must not be combined into a total.'),
    disclose('Exact decision, predecessor and evidence identifiers',{periodId:p.periodId,priorPeriodId:p.priorPeriodId,snapshotId:p.snapshotId,agendaId:p.agendaId,contextIds:p.contextIds,censusHoldJournalHead:p.censusHoldJournalHead,evidenceCoverage:p.evidenceCoverage,audit:p.audit}),
    disclose('Assumptions, alternative evidence and simulated ledger',{configuration:p.registeredAssumptions??r.registeredAssumptions,proof:periodProof(r,p),exogenousChanges:p.exogenousChanges,alternatives:p.alternatives,ledger:p.simulatedLedger,limitations:p.limitations}));
  };
  picker.addEventListener('change',renderPeriod);
  out.append(note('The original three periods were executed on '+r.availableByDate+' using temporary private SQLite history. '+(r.linkedProof?'Periods four and five were executed on '+r.linkedProof.availableByDate+' and exactly semantically replayed. ':'Later linked execution unavailable at this cutoff. ')+(r.pairedProof?'Period six was atomically executed for both authority modes and exactly replayed. ':'')+(r.progressionProof?'Period seven extends both exact period-six records and was atomically executed and replayed. ':'')+'Annual periods are simulated dates, not elapsed years. No recurring scheduler or hosted private database is established.'),
   table(['Period','Allocated CAD','Housing support completions','Remaining housing workload'],r.periods.map(p=>[num(p.period),money(p.simulatedBudget.allocatedCents),num(p.programs.planning.completed),num(p.closingState.core.housingEligible)])),
   field('Inspect executed period',picker),detail,recoveryHistoryNodes(ctx),disclose('Execution receipt and verification boundary',{proofs:historyProof(r),limitations:r.limitations}));
  renderPeriod();
 }).catch(()=>{if(active(ctx)){st.textContent='Executed government history unavailable at selected cutoff or archive verification failed.';out.replaceChildren(note('No executed results inferred.'));}});
 return s;
}
function actualDecisionPanel(ctx){
 const s=section('Reported actual government decision','Historical council approval context, not a certified complete decision register');s.id='government-real-decision';
 const out=el('div'),planning=el('div');s.append(out,planning);
 loadPlanningRequirementsContext(context(ctx)).then(r=>{if(active(ctx))planning.append(el('h3','Reported planning requirements and milestones'),...planningRequirementsNodes(r),link('Inspect Planning department','services?department=planning'));}).catch(()=>{if(active(ctx))planning.replaceChildren(note('Reported planning requirements unavailable at selected cutoff.'));});
 const switchMode=button('Explore AI Halifax decisions',()=>{const picker=$('command-perspective');picker.value='ai';picker.dispatchEvent(new Event('change'));});
 s.append(scopePanel(switchMode,'real-only'));
 loadBudgetApprovalContext(context(ctx)).then(r=>{
  if(!active(ctx))return;
  out.append(el('h3','Original 2026/27 municipal budget approval'),...budgetApprovalNodes(r),
   note('A full current council motion register, exact legal resolution and individual votes are not established. No real government action is taken here.'),link('Inspect Treasury','money'));
 }).catch(()=>{if(active(ctx))out.replaceChildren(note('Reported budget approval unavailable at selected cutoff. No actual decision or amount inferred.'));});
 return s;
}
function matchedAuthorityPanel(ctx,initialPeriod=null){
 const s=section('Alternative government authority','Matched synthetic government histories'),st=status('Checking retained matched execution…'),out=el('div');s.id='matched-authority';s.append(st,out);
 (async()=>{const {matched:p,linked,paired,progression}=await commandHistory(ctx);if(!active(ctx))return;if(!p)throw Error('Matched authority unavailable');
  const r=p.result,periods=[...r.periods];
  if(linked)for(const x of [...linked.result.periods,...(paired?[{period:paired.result.period,...paired.result.worlds}]:[]),...(progression?[{period:progression.result.period,...progression.result.worlds}]:[])])periods.push({period:x.period,window:x.realistic.window,realisticPeriodId:x.realistic.recordId,integratedPeriodId:x.integrated.recordId,realisticClosingState:x.realistic.closingState,integratedClosingState:x.integrated.closingState,realisticSimulatedBudget:x.realistic.budget,integratedSimulatedBudget:x.integrated.budget});
  const picker=select('matched-authority-period',periods.map(x=>[String(x.period),'Period '+x.period+' · '+x.window.startInclusive]));picker.value=periods.some(x=>String(x.period)===initialPeriod)?initialPeriod:String(periods.at(-1).period);
  const detail=el('div');detail.id='matched-authority-detail';
  const show=()=>{const x=periods.find(v=>String(v.period)===picker.value),a=x.realisticClosingState,b=x.integratedClosingState,proof=x.period===7?progression:x.period===6?paired:x.period>3?linked:p;
   detail.replaceChildren(el('h3','Matched simulated period '+x.period),table(['Simulated allocation (CAD)','Realistic AI','Integrated AI'],[['Annual envelope',money(x.realisticSimulatedBudget.annualEnvelopeCents),money(x.integratedSimulatedBudget.annualEnvelopeCents)],['Allocated',money(x.realisticSimulatedBudget.allocatedCents),money(x.integratedSimulatedBudget.allocatedCents)]]),
    table(['Modeled closing state','Realistic AI','Integrated AI'],[['Facility workload remaining',num(a.core.facilityRemaining),num(b.core.facilityRemaining)],['Eligible housing workload',num(a.core.housingEligible),num(b.core.housingEligible)],['On-time observation equivalents',num(a.core.transitOnTime),num(b.core.transitOnTime)],...Object.keys(a.supplemental).map(k=>[k+' workload remaining',num(a.supplemental[k]),num(b.supplemental[k])])]),
    note('Both columns are simulated, not Real Halifax. Program workloads have different units and must not be summed. No empirical benefit or actual policy effect is established.'),
    disclose('Exact matched execution provenance',{resultId:proof.resultId,projectionId:proof.projectionId,receiptSha256:proof.receiptSha256,execution:proof.execution,realisticPeriodId:x.realisticPeriodId,integratedPeriodId:x.integratedPeriodId}));
  };picker.addEventListener('change',show);st.textContent=progression?'Seven matched simulated periods verified; period seven is an atomic continuation of both exact period-six records. No empirical outcomes or elapsed real time.':paired?'Six matched simulated periods verified; period six is an atomic continuation of both exact period-five records. No empirical outcomes or elapsed real time.':linked?'Five matched simulated periods verified; periods four and five continue the exact earlier closing states. No empirical outcomes or elapsed real time.':'Three matched simulated periods verified; later linked execution unavailable at selected cutoff. No later outcome inferred.';out.append(field('Matched simulated period',picker),detail);show();
 })().catch(()=>{if(active(ctx)){st.textContent='Matched authority execution unavailable at selected cutoff.';out.replaceChildren(note('No alternative outcome inferred.'));}});
 return s;
}
function transitContingency(w){
 const {retained:r,targeted:t}=w.alternatives, floor=2000, capacity=r.attempts-t.attempts;
 if(!Number.isSafeInteger(capacity)||capacity<=0)throw Error('Invalid contingency capacity');
 const deltas=[r.allocatedCents-t.allocatedCents,r.resourceDemands.shared_staff_hours-t.resourceDemands.shared_staff_hours,r.resourceDemands.shared_equipment_hours-t.resourceDemands.shared_equipment_hours];
 if(deltas.some(n=>!Number.isSafeInteger(n)||n<0||n%capacity!==0))throw Error('Nonintegral contingency resource cost');
 const unit=deltas.map(n=>n/capacity);
 return [0,2000,4000].map(bp=>{
  const initial=w.sensitivity.find(x=>x.realizationBp===bp);
  if(!initial||!Number.isSafeInteger(initial.onTime)||initial.onTime<0||initial.onTime>w.denominator)throw Error('Missing sensitivity case');
  const gap=Math.max(0,w.targetOnTime-initial.onTime);
  const attempts=Math.min(capacity,Math.ceil(gap*10000/floor));
  const onTime=initial.onTime+Math.floor(attempts*floor/10000);
  return {bp,attempts,onTime,met:onTime>=w.targetOnTime,cents:attempts*unit[0],staff:attempts*unit[1],equipment:attempts*unit[2]};
 });
}
function transitFeedbackNodes(f,mode,w){
 if(!f)return [el('p','Authenticated temporal feedback readback unavailable; no corrective outcome inferred.')];
 const a=f.worlds[mode],q=a.primary,o=q.observation,d=q.decision,r=q.result,c=a.challengeCounts,e=a.adverseExample,rate=n=>(100*n/w.denominator).toFixed(2)+'%';
 const source=el('a','Inspect the executed feedback experiment');source.href='https://github.com/JeremyHennessy/HalifaxData/actions/runs/48528765994';
 return [el('h4','Executed corrective decision after feedback'),
 el('p','In a separate executed synthetic alternative, initial 20% realization and immediate feedback left '+d.remainingAttemptCapacity+' additional attempts available. The government used '+d.additionalAttempts+' and reached the target without knowing the subsequent realization. Nine other programs remained fixed.'),
 table(['Observed feedback','Corrective allocation','Closing reliability'],[[rate(o.onTime),money(r.extraTransitAllocationCents),rate(r.closingOnTime)]]),
 el('p','Total modeled program allocations: '+money(r.totalAllocatedCents)+'. This is a separate period-seven alternative, not a new canonical period or actual funding.'),
 el('h4','When the corrective policy fails'),
 el('p',c.avoidableFailures+' of '+num(c.scenarios)+' equally spaced challenge scenarios missed the target when maximum remaining capacity would have reached it. These counts are not probabilities.'),
 table(['Initial / later realization','Adaptive attempts','Adaptive reliability','Maximum-capacity reliability'],[[(e[0]/100)+'% / '+(e[1]/100)+'%',e[5],rate(e[6]),rate(e[7])]]),
 note('Abstract time slots and effectiveness are synthetic assumptions, not calibrated operating times or measured transit performance. No actual expenditure, safety, geographic equity or empirical policy effectiveness is established.'),
 source,disclose('Feedback execution provenance',{projectionId:f.projectionId,resultId:f.resultId,feedbackRecordId:f.feedbackRecordId,receiptSha256:f.receiptSha256,execution:f.execution,challengeCounts:c,gridStepBp:a.challengeGridStepBp})];
}
function transitMarginNodes(p,mode,w){
 if(!p)return [el('p','Authenticated service-margin alternatives unavailable at this cutoff.')];
 const rows=p.worlds[mode].rows,rate=n=>(100*n/w.denominator).toFixed(2)+'%';
 const source=el('a','Inspect the executed service-margin experiment');source.href='https://github.com/JeremyHennessy/HalifaxData/actions/runs/48571823112';
 return [el('h4','Resilient service-margin alternatives'),
  el('p','Five unselected synthetic strategies preserve the reliability target whenever the maximum available intervention could reach it in the registered fixtures. Three of six fixtures missed the target even at maximum capacity; these are not probabilities.'),
  el('p','Illustrative executed fixture: initial 85.00% reliability, immediate feedback, fully effective subsequent intervention.'),
  table(['Maximum service loss (pp)','Extra allocation','Closing reliability','Target met (fixtures)'],rows.map(r=>[(r.marginBp/100).toFixed(2),money(r.exampleExtraAllocationCents),rate(r.exampleClosingOnTime),r.targetMetCount+' / '+r.fixtureCount])),
  note('No margin selected, no policy adopted, no new canonical period. Nine other programs remain fixed. Unused resources are not actual savings or transferable funds. Geographic equity, safety and actual effectiveness are unknown.'),source];
}
function transitCounterfactualPanel(ctx){
 const s=section('Transit reliability: a lower-resource AI decision','Executed synthetic alternative · period seven, not a new period'),st=status('Checking exact executed alternative…'),out=el('div');s.id='transit-counterfactual';s.append(st,out);
 (async()=>{const {transitAlternative:p,transitFeedback:feedback,transitMargin:margin}=await commandHistory(ctx);if(!active(ctx))return;
  if(!p){st.textContent='Executed alternative unavailable at the selected cutoff.';return;}
  const rate=(v,d)=>(100*v/d).toFixed(1)+'%',labels={realistic:'Realistic AI',integrated:'Integrated AI'},options={no_additional_transit:'No additional transit work',retained:'Retained allocation',targeted:'Selected lower-resource alternative'};
  const pick=select('transit-counterfactual-world',Object.entries(labels)),detail=el('div');
  const show=()=>{const w=p.worlds[pick.value],a=w.alternatives,t=a.targeted,r=a.retained;
   detail.replaceChildren(el('h3',labels[pick.value]+' — simulated decision'),el('p','The selected alternative allocates '+money(r.allocatedCents-t.allocatedCents)+' less to transit and meets the '+rate(w.targetOnTime,w.denominator)+' reliability target at the declared 40% correction-realization floor. It has less nominal reliability than the retained allocation.'),
    table(['Alternative','Transit allocation','Nominal on-time','At 40% realization'],Object.entries(options).map(([k,label])=>[label,money(a[k].allocatedCents),rate(a[k].onTimeNominal,w.denominator),rate(a[k].onTimeAtStress,w.denominator)])),
    table(['Shared modeled resources','Retained','Selected'],[['All program allocations',money(r.totalAllocatedCents),money(t.totalAllocatedCents)],['Staff hours',r.resourceDemands.shared_staff_hours,t.resourceDemands.shared_staff_hours],['Equipment hours',r.resourceDemands.shared_equipment_hours,t.resourceDemands.shared_equipment_hours]]),
    el('p','At 20% realization, the selected alternative reaches '+rate(w.sensitivity.find(x=>x.realizationBp===2000).onTime,w.denominator)+' and fails the target. Reassess at simulated date '+w.reassessAtSimulatedDate+'.'),
    el('h4','Conditional reserve if initial reliability disappoints'),
    el('p','Illustrative static sensitivity only: if an additional batch were feasible in the same simulated period at 20% realization, keep at most the difference between the retained and selected allocations available. This is not a second executed intervention or a time-staged model.'),
    table(['Initial realization','Extra attempts (bounded)','Extra allocation','Extra staff / equipment hours','Result if feasible'],transitContingency(w).map(x=>[(x.bp/100)+'%',x.attempts,money(x.cents),x.staff+' / '+x.equipment,rate(x.onTime,w.denominator)+(x.met?' — target met':' — target missed at limit')])),
    note('Do not treat the reserve as available cash, staffed capacity or an adopted policy. Same per-attempt costs and resource demands are assumed; the model does not establish feedback timing, operational feasibility, route equity or safety.'),
    ...transitFeedbackNodes(feedback,pick.value,w),
    ...transitMarginNodes(margin,pick.value,w),
    note('Both AI jurisdictions are separate simulations. The 40% stress floor is an assumption, not measured Halifax Transit effectiveness. Actual funds, staffing, route equity, safety and policy effects remain unknown; unassigned resources are not savings or carryover. No actual policy or spending.'),
    disclose('Sensitivity, budget and exact execution identity',{sensitivity:w.sensitivity,budget:w.simulatedBudget,resources:w.resources,evidenceCutoff:p.evidenceCutoff,availableByDate:p.availableByDate,recordId:p.alternativeRecordId,resultId:p.resultId,receiptSha256:p.receiptSha256,execution:p.execution,limitations:w.limitations,independentExternalReview:p.externalIndependentReviewClaimed}));};
  const source=el('a','Inspect the successful synthetic experiment');source.href='https://github.com/JeremyHennessy/HalifaxData/actions/runs/48451695877';
  pick.addEventListener('change',show);st.textContent='Executed and semantically replayed alternative; original seven-period history preserved.';out.append(field('Experimental jurisdiction',pick),detail,source);show();
 })().catch(()=>{if(active(ctx))st.textContent='Executed alternative could not be verified; no outcome inferred.';});
 return s;
}
async function policy(ctx,params){
 root.append(head('Government / decisions and policy','Government decisions and policy','Inspect reported actual decisions, the experimental government’s implemented policies and alternative strategies. All AI authority and allocations are hypothetical.'));
 if(ctx.cutoff>='2026-12-10')root.append(scopePanel(transitCounterfactualPanel(ctx),'ai'));
 root.append(scopePanel(actualDecisionPanel(ctx),'real'));
 root.append(scopePanel(budgetDirectionPanel(ctx,true),'real'));
 root.append(scopePanel(councilIntelligencePanel(ctx),'real'));
 root.append(scopePanel(engagementCalendarPanel(ctx),'real'));
 root.append(scopePanel(provincialBudgetEngagementPanel(ctx),'real'));
 root.append(scopePanel(councilDecisionBriefsPanel(ctx),'real'));
 root.append(scopePanel(operatingReassessmentPanel(ctx),'ai'));
 root.append(scopePanel(planningReviewPanel(ctx),'ai'));
 const comparison=section('Actual and AI decisions','Distinct decision populations, mandates and financial scopes');comparison.id='government-comparison';comparison.append(note('The reported council budget approval is not comparable to a simulated program portfolio. No actual-versus-simulated voting, financial or policy-effect difference is calculated.'));root.append(scopePanel(comparison,'compare'));
 root.append(scopePanel(executedWorldPanel(ctx,params.get('period')),'ai'),scopePanel(matchedAuthorityPanel(ctx,params.get('matchedPeriod')),'ai'),scopePanel(autonomousPanel(ctx),'ai'));
 const s=section('Facility assessment capacity','Existing bounded deterministic arithmetic'),st=status('Checking historical assessment evidence…'),form=el('form'),grid=el('div','','form-grid'),budget=input('scenario-budget','text'),cost=input('scenario-cost','text'),cap=input('scenario-capacity','number'),out=el('div'),run=el('button','Compare alternatives','primary');budget.inputMode=cost.inputMode='decimal';cap.min='0';cap.max='1000000';cap.step='1';for(const x of [budget,cost,cap])x.required=true;run.disabled=true;
 const example=button('Load synthetic example',()=>{budget.value='250000';cost.value='5000';cap.value='60';out.replaceChildren();});append(grid,field('Assumed budget (CAD)',budget),field('Assumed cost per assessment (CAD)',cost),field('Assumed staff capacity',cap));form.append(grid,append(el('div','','toolbar'),example,run));s.append(st,form,out);root.append(scopePanel(s,'ai'));
 let n=null;
 try{const d=await loadEvidence('facilities',context(ctx));if(!active(ctx))return;n=d.bundle.groups.find(g=>g.id==='never-assessed').count;st.textContent=num(n)+' in the historical never-assessed group. Current backlog and actual cost/capacity unknown.';run.disabled=false;}catch{if(active(ctx))st.textContent='Required historical cohort evidence unavailable.';}
 // An aborted evidence request can resume after a newer render cleared the root.
 if(!active(ctx))return;
 form.addEventListener('submit',ev=>{ev.preventDefault();out.replaceChildren();try{if(n===null||!/^\d+$/.test(cap.value))throw Error('Explicit integer capacity required');const v=compareAssessmentAlternatives({historicalCount:n,budgetCents:cents(budget.value),unitCostCents:cents(cost.value),staffCapacity:Number(cap.value)});out.append(tag('Conditional scenario','simulation'),table(['Alternative','Assumed envelope','Completed','Historical cohort remaining','Conditional allocation'],v.map(x=>[x.label,money(x.assumptions.budgetCents),x.result.completed,x.result.remaining,money(x.result.spendCents)])),note('No-additional-work is an exercise comparator, not a forecast of Real Halifax. Actual budgets, staff, demand and legal authority are unverified. No action or adoption.'),disclose('Explicit assumptions and result records',v));}catch(e){out.append(note(e.message));}});
 const review=section('Decision review boundary');review.append(table(['Review function','Status'],[['Finance','Independent review not completed'],['Legal','Action authority not established'],['Science','Predictive validation not established'],['Audit','Independent review not completed']]),el('p','The full persistent council, mobility, housing and prospective evaluation engines remain available through the existing offline government package. This browser calculation is not a stored or adopted decision.'));root.append(scopePanel(review,'ai'),scopePanel(cyclePanel(ctx,context(ctx)),'ai'));
}
function housingProcurementAuditNodes(r){
 const b=r.bundle,f=b.followUpSource,rec=b.recommendations,m=b.moneyFacts;
 if(b.schemaVersion!=='housing-contract-audit-progression-v1'||b.source.historicalInstitution!=='Metropolitan Regional Housing Authority'||b.source.reportMonth!=='2023-01'||f.statusAsOf!=='2025-10-10'||f.reportedTotal!==4||f.reportedCompleted!==4||f.currentComplianceVerified!==false||rec.length!==4||rec.some((x,i)=>x.sourceRecommendationId!=='1.'+(i+1)||x.followUp.status!=='reported_completed'||x.followUp.statusAsOf!==f.statusAsOf||x.followUp.currentComplianceVerified!==false||x.followUp.targetRecordId!==f.recordId||x.followUp.targetBundleSha256!==f.acceptedBundleSha256)||m.length!==5||m.some(x=>x.paymentEvidence!==false||x.supplierIdentityResolved!==false)||b.coverage.directPaymentRecords!==0||b.coverage.procurementContractIdLinks!==0)throw Error('Historical housing procurement scope mismatch');
 const stages={audit_reported_contract_award:'Contract award',audit_reported_pilot_cost:'Separate pilot cost',audit_reported_contract_award_component:'Overlapping award component'};
 if(m.filter(x=>x.stage==='audit_reported_contract_award').length!==3||m.filter(x=>x.stage==='audit_reported_pilot_cost').length!==1||m.filter(x=>x.stage==='audit_reported_contract_award_component').length!==1)throw Error('Housing award stage mismatch');
 return [tag('Provincial historical oversight','historical'),el('p','Four of four recommendations reported completed as of October 10, 2025. Original January 2023 audit examined the Metropolitan Regional Housing Authority, not the HRM municipal budget.'),
 table(['Recommendation','Historical reported status'],rec.map(x=>[x.sourceRecommendationId+' · '+x.summary,'Completed (2025-10-10)'])),
 el('h4','Amounts reported by the original auditor'),table(['Source alias','Accounting stage','Reported amount'],m.map(x=>[x.sourceSupplierAlias??'Separate pilot',stages[x.stage],x.rawValue])),
 note('The award component overlaps other awards; amounts are not summed. No actual payment, supplier identity, current compliance or municipal liability is established. Currency code is context-inferred.'),
 link('Inspect original audit progression',docPath('housing-audit')),disclose('Exact provincial housing audit provenance',{source:b.source,followUpSource:f,artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,limitations:b.limitations})];
}
function auditCohortTables(rows){
 const wide=table(['Audit','Recommendations','Reported completed','Reported incomplete','Completion share'],rows);
 wide.classList.add('audit-cohort-wide');
 const compact=table(['Audit','Reported completed / total','Reported incomplete'],rows.map(([title,total,completed,incomplete,share])=>[title,completed+' / '+total+' ('+share+')',incomplete]));
 compact.classList.add('audit-cohort-compact');
 return [wide,compact];
}
function municipalAuditFollowupNodes(r){
 const b=r.bundle,s=b.reportedSummary;
 if(b.schemaVersion!=='hrm-audit-followup-status-v1'||b.reportMonth!=='2026-10'||b.statusObservationAsOf!==null||b.assurance.level!=='limited assurance'||b.audits.length!==3||b.records.length!==32||new Set(b.records.map(x=>x.id)).size!==32||b.records.some(x=>!['Completed','Incomplete'].includes(x.statusAsReported)||x.currentStatusVerified!==false||!b.audits.some(a=>a.id===x.auditId)))throw Error('Historical audit scope mismatch');
 const rows=b.audits.map(a=>{
  const cohort=b.records.filter(x=>x.auditId===a.id),completed=cohort.filter(x=>x.statusAsReported==='Completed').map(x=>x.recommendationNumber).sort((x,y)=>x-y);
  if(cohort.length!==a.reportedTotal||new Set(cohort.map(x=>x.recommendationNumber)).size!==cohort.length||completed.length!==a.reportedCompleted||JSON.stringify(completed)!==JSON.stringify(a.completedRecommendationNumbers)||Math.round(100*completed.length/cohort.length)!==a.reportedCompletionPercent)throw Error('Audit cohort mismatch');
  return [a.auditTitle,num(cohort.length),num(completed.length),num(cohort.length-completed.length),num(a.reportedCompletionPercent)+'%'];
 });
 const count=b.records.filter(x=>x.statusAsReported==='Completed').length;
 if(s.recommendations!==b.records.length||s.completed!==count||Math.round(100*count/b.records.length)!==s.completionPercent)throw Error('Audit summary mismatch');
 return [tag('Historical municipal oversight','historical'),el('p','October 2026 follow-up of three 2024 HRM audits: '+num(count)+' of '+num(s.recommendations)+' recommendations reported completed ('+num(s.completionPercent)+'%).'),
 ...auditCohortTables(rows),note('The report provides limited assurance and no exact status observation date. These are three selected audits, not all municipal recommendations. No current completion, financial loss or wrongdoing is inferred.'),link('Inspect retained recommendation statuses',docPath('hrm-audits','records')),disclose('Exact municipal follow-up provenance',{sourceURL:b.sourceURL,sourceSha256:b.sourceSha256,artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,limits:b.limits})];
}
function municipalAnnualAuditNodes(r){
 const b=r.bundle,m=b.measure;
 if(b.schemaVersion!=='hrm-annual-audit-context-v1'||m.periodAsReported!=='2025-26'||m.recommendationDenominator!==null||m.statusObservationAsOf!==null||m.currentStatusVerified!==false||![m.resultPercent,m.targetPercent].every(x=>Number.isInteger(x)&&x>=0&&x<=100))throw Error('Annual audit measure scope mismatch');
 return [el('h3','Separate annual implementation measure'),el('p',m.periodAsReported+': '+num(m.resultPercent)+'% implemented after 18 months; reported target '+num(m.targetPercent)+'%.'),note('The denominator and exact status observation date were not reported. This is a different cohort from the October follow-up: no trend or combined completion rate is calculated.'),link('Inspect annual-report context',docPath('hrm-audit-context')),disclose('Exact annual measure provenance',{source:b.source,artifactSha256:r.artifactSha256,receiptSha256:r.receiptSha256,limits:b.limits})];
}

function auditRemediationPanel(ctx,doc){
 const host=el('div');host.id='audit-remediation-planner';
 host.append(el('h3','Proposed audit verification work packages'),note('18 recommendations were reported incomplete in the October 2026 follow-up. Their status today is unknown. First reconfirm each item; this independent planning sequence is not an approved municipal work plan.'));
 try{
  const ids=doc.bundle.records.filter(x=>x.statusAsReported==='Incomplete').map(x=>x.id);
  const all=auditRemediationPlan(doc,ctx.cutoff,ids),items=all.stages.flatMap(s=>s.items);
  const form=el('form'),details=el('details'),grid=el('div','','form-grid'),result=el('div');result.id='audit-remediation-result';
  details.append(el('summary','Choose historical recommendations to investigate'));
  const choices=items.map(x=>{
   const control=input('audit-plan-'+x.id,'checkbox');control.checked=false;
   grid.append(field(x.auditTitle+' #'+x.sourceRecommendationNumber+' — '+x.proposedWork,control));return {id:x.id,control};
  });
  details.append(grid);
  let report=null;const save=button('Export proposed verification plan',()=>{if(report&&active(ctx)&&host.isConnected)downloadDossier(report,'halifax-proposed-audit-verification.json');});save.disabled=true;
  const invalidate=()=>{report=null;result.replaceChildren();save.disabled=true;};
  form.addEventListener('change',invalidate);form.addEventListener('input',invalidate);
  form.append(details,append(el('div','','toolbar'),button('Select all 18 historical items',()=>{for(const x of choices)x.control.checked=true;details.open=true;invalidate();}),button('Clear selection',()=>{for(const x of choices)x.control.checked=false;invalidate();})),el('button','Build proposed verification sequence','primary'));
  form.addEventListener('submit',ev=>{
   ev.preventDefault();invalidate();
   try{
    report=auditRemediationPlan(doc,ctx.cutoff,choices.filter(x=>x.control.checked).map(x=>x.id));
    const rows=report.stages.flatMap(s=>s.items);
    result.append(tag('Independent proposal only','simulation'),el('p',num(report.selectedIds.length)+' selected · '+num(report.prerequisiteIds.length)+' additional proposed prerequisites · '+num(rows.length)+' total historical items in the sequence.'),note('Current status, costs and staff effort are unknown. Stages express proposed dependency order only, not a severity ranking, timeline or allocation.'));
    for(const s of report.stages){
     result.append(el('h4','Sequence stage '+s.stage));
     for(const x of s.items){
      const row=el('div','','entry'),left=el('div'),a=el('a','Inspect original recommendation · PDF page '+x.sourcePdfPage);
      a.href=report.source.sourceURL+'#page='+x.sourcePdfPage;a.rel='noopener noreferrer';a.target='_blank';
      left.append(el('strong',x.auditTitle+' #'+x.sourceRecommendationNumber+' — '+x.proposedWork),el('p',x.sourceBusinessUnit+' · '+(x.explicitlySelected?'Selected':'Proposed prerequisite')),el('p',x.proposedVerificationEvidence),el('p','Historical status: '+x.sourceStatusAsReported+' · Current status: unknown'),a);
      row.append(left);result.append(row);
     }
    }
    result.append(disclose('Exact source identity, proposed dependencies and limitations',{source:report.source,stages:report.stages,limitations:report.limitations}));
    save.disabled=false;
   }catch(e){result.append(note(e.message));}
  });
  host.append(form,result,save);
 }catch{host.append(note('Exact historical audit planning evidence unavailable. No work packages inferred.'));}
 return host;
}

async function municipalOversightNodes(ctx,{includePlanning=false}={}){
 const [followup,annual]=await Promise.allSettled([loadEvidence('hrm-audits',context(ctx)),loadEvidence('hrm-audit-context',context(ctx))]);
 const safe=(r,fn,fallback)=>{try{return r.status==='fulfilled'?fn(r.value):[note(fallback)];}catch{return [note(fallback)];}};
 const nodes=[...safe(followup,municipalAuditFollowupNodes,'Historical municipal audit follow-up unavailable at selected cutoff. No completion inferred.'),...safe(annual,municipalAnnualAuditNodes,'Annual implementation measure unavailable at selected cutoff.')];
 if(includePlanning&&ctx.cutoff>='2026-12-04'&&followup.status==='fulfilled')nodes.push(auditRemediationPanel(ctx,followup.value));
 return nodes;
}
async function assurance(ctx){
 root.append(head('Assurance / evidence governance','Evidence and operational readiness','Trace what has been reviewed, what is unavailable, and why real operations remain blocked.'));
 const municipal=section('Municipal audit follow-up','Actual historical oversight, separate from experimental government audits');municipal.id='municipal-audit-followup';root.append(municipal);const oversight=await municipalOversightNodes(ctx,{includePlanning:true});if(!active(ctx))return;municipal.append(...oversight);
 const housing=section('Provincial housing procurement oversight','Historical provincial institutional audit, separate from HRM oversight');housing.id='provincial-housing-audit';root.append(housing);
 try{const r=await loadEvidence('housing-audit',context(ctx));if(!active(ctx))return;housing.append(...housingProcurementAuditNodes(r));}catch{if(!active(ctx))return;housing.append(note('Historical provincial housing audit unavailable at selected cutoff.'));}
 const s=section('Retained evidence register'),out=el('div'),st=status(CATALOG.length+' projection/receipt pairs in the exact baseline registry. Verification is available on demand.'),b=button('Verify all projection receipts',async()=>{b.disabled=true;out.replaceChildren();const rows=[];for(const e of CATALOG){if(!active(ctx))return;let v='Withheld at cutoff';if(available(e,ctx.cutoff)){try{await loadEvidence(e.id,context(ctx));v='Exact bytes and receipt binding checked';}catch{v='Unavailable or mismatch';}}rows.push([e.title,e.reviewedOn,v]);st.textContent='Checked '+rows.length+' of '+CATALOG.length+' projection entries';}if(active(ctx)){out.append(table(['Projection','Reviewed','Result'],rows));st.textContent=rows.filter(r=>r[2].startsWith('Exact')).length+' exact projection/receipt pairs checked. Tender shard coverage requires a separate archive scan.';b.disabled=false;}});s.append(b,st,out);root.append(s);
 const src=section('Source inventory and operations');root.append(src);
 try{const d=await loadEvidence('sources',context(ctx));if(!active(ctx))return;src.append(el('p',num(d.bundle.references.length)+' frozen original references; '+num(d.bundle.references.filter(r=>r.availabilityNote).length)+' original reference pause notes. This is not the complete operational history.'),link('Inspect source records and retained restrictions',docPath('sources','references')));}catch{if(active(ctx))src.append(note('Source inventory unavailable at cutoff.'));}
 if(!active(ctx))return;
 let populationStatus='Qualified population evidence unavailable at selected cutoff.';
 try{const p=await loadPopulationHistory(context(ctx));if(!active(ctx))return;populationStatus='Qualified Statistics Canada capture: '+p.observations.length+' annual estimates; captured '+p.capturedAt+'.';}catch{if(!active(ctx))return;}
 let labourStatus='Retained labour source status unavailable at selected cutoff.',climateStatus='Retained ECCC station source status unavailable at selected cutoff.',macroStatus='Qualified Bank of Canada history unavailable at selected cutoff.',censusStatus='Retained 2021 Census housing source status unavailable at selected cutoff.',grantStatus='Retained federal HRM grant source status unavailable at selected cutoff.',sourceOperations=null,climateHold=null,macroSource=null,censusHold=null,grantHold=null,allocationHold=null,allocationStatus='Retained provincial allocation source status unavailable at selected cutoff.';
 try{sourceOperations=await loadSourceOperations(context(ctx));if(!active(ctx))return;const h=sourceOperations.heldSources[0];labourStatus='Held after '+h.sourceRequests+' request; '+h.observationsAdmitted+' admitted observations. Exact cause unknown. No automatic retry.';climateHold=sourceOperations.visibleHeldSources.find(x=>x.sourceId==='eccc-halifax-stanfield-2025')??null;if(climateHold)climateStatus='Held after HTTP 200; '+num(climateHold.rawResponseBytesAsRecorded)+' response bytes; 0 admitted observations. Exact validation cause unknown; original response not retained. No automatic retry.';censusHold=sourceOperations.visibleHeldSources.find(x=>x.sourceId==='statcan-census-2021-ns-csd-housing')??null;if(censusHold)censusStatus='Held after HTTP 403 on the Census Profile landing page; archive not requested; 0 admitted housing observations. No automatic retry.';grantHold=sourceOperations.visibleHeldSources.find(x=>x.sourceId==='federal-hrm-rental-grant-00058')??null;if(grantHold)grantStatus='Held after a transport error; no HTTP status recorded; 0 admitted grant records. No automatic retry.';allocationHold=sourceOperations.visibleHeldSources.find(x=>x.sourceId==='ns-bcsf-community-allocation-2026-27')??null;if(allocationHold)allocationStatus='Held after HTTP 200 with unexpected representation on December 2; source hold reconciled December 5. No qualified funding amount, original response not retained, no automatic retry.';macroSource=sourceOperations.visibleQualifiedSources.find(x=>x.sourceId==='boc-overnight-2025')??null;if(macroSource)macroStatus='Qualified Bank of Canada capture: '+num(macroSource.observationsAdmitted)+' national historical rate observations; captured '+macroSource.finishedAt+'.';}catch{if(!active(ctx))return;}
 src.append(table(['Operational requirement','Evidence status'],[['Current actual financial and district baseline','Not established'],['Canonical private collection history','Incomplete; no reset or inferred clearance'],['Population acquisition',populationStatus],['Bank of Canada national monetary history',macroStatus],['Halifax CMA labour acquisition',labourStatus],['ECCC Halifax Stanfield historical station acquisition',climateStatus],['2021 Census Profile housing acquisition',censusStatus],['Federal HRM rental programme grant acquisition',grantStatus],['Provincial Build Communities Strong Fund municipal allocations',allocationStatus],['Other source acquisition','Restricted to individually qualified source scopes; legacy holds preserved'],['Experimental automation','Simulation and bounded population refresh workflows configured; this snapshot is not a live job monitor'],['Independent model validation','Outstanding'],['Workbench release',document.querySelector('meta[name="cityos-runtime"]')?.content==='static'?'Public static workbench; check release manifest for exact deployed identity':'Isolated local workbench']]),note('Historical qualification binds exact retained evidence. It does not confer municipal authority, authorize unrestricted acquisition, establish current conditions or certify predictive validity.'));
 if(sourceOperations){const later=sourceOperations.laterResearchRestrictions.filter(x=>x.observedOn<=ctx.cutoff);if(later.length)src.append(el('h3','Later retained research access restrictions'),el('p',num(later.length)+' recorded exact URLs; no retries authorized. Not additional executed acquisition attempts.'),table(['Research scope','Reported outcome'],later.map(x=>[x.id.replaceAll('-',' '),x.result.replaceAll('_',' ')])),disclose('Later research record identity and exact restrictions',{sha256:sourceOperations.laterResearchRecordSha256,records:later}));src.append(table(['Source inventory measure','Retained count'],[['Original references',num(sourceOperations.inventory.originalReferences)],['Distinct original URLs',num(sourceOperations.inventory.originalDistinctURLs)],['Legacy inventory URLs requiring restriction reconciliation',num(sourceOperations.inventory.retainedRestrictionURLCount)],['Qualified source-specific checkpoints',num(sourceOperations.visibleQualifiedSources.length)],['Held source-specific checkpoints',num(sourceOperations.visibleHeldSources.length)]]),disclose('Exact held labour attempt and provenance',sourceOperations.heldSources[0]),...(climateHold?[disclose('Exact held ECCC station attempt and provenance',climateHold)]:[]),...(censusHold?[disclose('Exact held Census housing attempt and provenance',censusHold)]:[]),...(grantHold?[disclose('Exact held federal HRM grant attempt and provenance',grantHold)]:[]),...(allocationHold?[disclose('Exact held provincial allocation attempt and provenance',allocationHold)]:[]),...(macroSource?[disclose('Qualified Bank of Canada attempt and provenance',macroSource)]:[]),disclose('Ordered source dependency backlog and limits',sourceOperations.dependencyBacklog));}
 const checkins=section('Observed evidence check-ins','Archived operational execution, not live scheduler status');root.append(checkins);
 try{
  const h=await loadEvidenceCheckins(context(ctx));if(!active(ctx))return;
  if(!h.visibleCount)checkins.append(note('No archived evidence check-ins available at selected cutoff.'));
  else{
   const labels={initial_retained_evidence_checkpoint:'Initial retained evidence checkpoint',retained_evidence_changed:'Retained evidence changed',source_or_agenda_changed:'Source status or agenda changed',no_change_in_retained_evidence_or_source_status:'No retained evidence or source status change'};
   checkins.append(el('p',num(h.visibleCount)+' archived evidence check-in(s) · '+num(h.scheduledCount)+' schedule-triggered check-in(s) at selected cutoff.'));
   const picker=select('evidence-checkin',h.records.map(x=>[String(x.body.sequence),'#'+x.body.sequence+' · '+x.body.observedAt.slice(0,10)+' · '+x.body.workflowEvent])),detail=el('div');detail.id='evidence-checkin-detail';picker.value=String(h.records.at(-1).body.sequence);
   const show=()=>{const row=h.records.find(x=>String(x.body.sequence)===picker.value),b=row.body,c=b.checkpoint;detail.replaceChildren(el('h3',labels[b.status]),
    table(['Execution detail','Recorded value'],[['Observed UTC',b.observedAt],['Trigger',b.workflowEvent],['Retained evidence components',num(c.evidenceComponentCount)],['Agenda components',num(c.agendaComponentCount)],['Qualified source checkpoints',num(c.qualifiedSourceCount)],['Held source checkpoints',num(c.heldSourceCount)],['New source requests',num(b.sourceRequestsDuringCheck)],['New observations admitted',num(b.observationsAdmittedDuringCheck)],['Policy adoption','None']]),
    table(['Source scope','Status','Previously admitted observations'],c.sourceStatus.scopes.map(x=>[x.sourceId,x.status,num(x.observationsAdmitted)])),
    disclose('Exact archived execution receipt',row));};
   picker.addEventListener('change',show);checkins.append(field('Select observed check-in',picker),detail);show();
   if(h.archiveHead)checkins.append(disclose('Archived journal identity',{head:h.archiveHead,projectionId:h.projectionId}));
   checkins.append(note('Archived prefix only. An offline check-in neither acquires source data nor adopts government policy; it does not prove recurring source collection or policy implementation.'));
  }
 }catch{if(active(ctx))checkins.append(note('Archived evidence check-ins unavailable or verification failed.'));}
 if(!active(ctx))return;
 root.append(operatingReassessmentPanel(ctx));
 const ar=section('Hypothetical institutional authority');root.append(ar);try{const {authority}=await loadResponsibilityIndex(context(ctx));if(!active(ctx))return;ar.append(table(['Role','Responsibility','Execution'],authority.roles.map(r=>[r.id,r.responsibility,'Blocked'])),table(['Domain','Authorizer as researched','Operator','Review state'],authority.register.map(r=>[r.domain,r.authorizer,r.operator,r.status])),note('Preliminary research only. Verify action-specific legislation and authority; no real execution.'));}catch{if(active(ctx))ar.append(note('Exact authority research unavailable.'));}if(active(ctx))root.append(directory(ctx,'assurance'));
}
async function render(){
 if(location.hash==='#workspace')return;
 controller?.abort();controller=new AbortController();clearInspector();const ctx={version:++version,cutoff:$('cutoff').value,signal:controller.signal};
 const hash=location.hash.replace(/^#\/?/,'')||'briefing',[path,query='']=hash.split('?'),parts=path.split('/'),params=new URLSearchParams(query),key=parts[0];const known=nav.find(x=>x[0]===key);$('crumb').textContent='Municipality / '+(known?known[1]:'Evidence');
 updatePerspective(key);
 for(const a of $('navigation').children){if(a.dataset.key===key)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');}
 root.replaceChildren();try{
  if(key==='evidence')await evidencePage(ctx,decodeURIComponent(parts[1]??''),params);
  else if(key==='briefing')await briefing(ctx);else if(key==='territory')await territory(ctx);else if(key==='services')await services(ctx,params);else if(key==='money')await treasury(ctx,params);else if(key==='delivery')await delivery(ctx,params);else if(key==='investigate')investigate(ctx,params);else if(key==='policy')await policy(ctx,params);else if(key==='assurance')await assurance(ctx);else root.append(head('Navigation','Unknown workspace','Choose a supported workspace.'),link('Return to city brief','briefing'));
 }catch{if(active(ctx))root.append(note('The workspace could not be rendered; no unavailable data substituted.'));}
 if(active(ctx))$('workspace').dataset.route=key;
}
for(const [key,title] of nav){const a=link(title,key);a.dataset.key=key;$('navigation').append(a);}
$('global-search').addEventListener('submit',e=>{e.preventDefault();const q=$('global-query').value.trim();if(q)go('investigate?q='+encodeURIComponent(q));});
const sharedPerspective=select('command-perspective',[['real','Real Halifax'],['ai','AI Halifax'],['compare','Compare']]);
try{const stored=sessionStorage.getItem('cityos-perspective-v1');if(['real','ai','compare'].includes(stored))sharedPerspective.value=stored;}catch{}
const scopeNote=el('span','','context-note');scopeNote.id='perspective-scope';scopeNote.setAttribute('role','status');
const perspectiveLabel=el('label','City perspective');perspectiveLabel.htmlFor=sharedPerspective.id;
const perspectiveGroup=append(el('span','','context-perspective'),perspectiveLabel,sharedPerspective);
$('cutoff').closest('.context-date').before(perspectiveGroup,scopeNote);
function updatePerspective(key){
 root.dataset.perspective=sharedPerspective.value;
 scopeNote.textContent=['briefing','territory','services','money','delivery','policy'].includes(key)?'Perspective filters city summaries and labelled evidence / experimental panels.':'Perspective retained; this workspace keeps its own labelled evidence or experimental scope.';
}
sharedPerspective.addEventListener('change',()=>{try{sessionStorage.setItem('cityos-perspective-v1',sharedPerspective.value);}catch{}updatePerspective((location.hash.replace(/^#\/?/,'')||'briefing').split(/[/?]/)[0]);});
$('cutoff').addEventListener('change',render);
document.querySelector('.skip').addEventListener('click',e=>{e.preventDefault();$('workspace').focus();});
window.addEventListener('hashchange',()=>{render();$('workspace').focus();window.scrollTo(0,0);});
render();

function marketStockNodes(r){
 if(!r)return [note('Reported market and housing stock evidence unavailable at selected cutoff.')];
 const d=r.record,labels={'business-cma-year':'Active businesses','business-ns-year':'Active businesses','business-canada-year':'Active businesses','business-ns-count':'Active business count','business-ns-month':'Active businesses','condo-halifax-year':'New condo selling-price index','condo-halifax-2017':'New condo selling-price index','stock-ns-count':'Housing stock','stock-ns-quarter':'Housing stock','stock-ns-year':'Housing stock','stock-ns-per1000':'Housing stock per 1,000 residents'};
 const format=f=>f.unit==='hundredths_percent'?(f.value>0?'+':'')+(f.value/100).toFixed(2)+'%':f.unit==='tenths_units_per_1000_residents'?(f.value/10).toFixed(1):num(f.value);
 const groups=[['business','Business activity · August 2026'],['condo','New condominium prices · Q3 2026'],['stock','Provincial housing stock · Q3 2026']];
 const nodes=[tag('Dated reported statistics, not current HRM conditions','historical'),el('p','These three series measure different things and cover different geographies. They cannot be combined to estimate current municipal tax revenue or housing availability.')];
 for(const [id,title] of groups){const s=d.sources.find(x=>x.id===id);nodes.push(el('h4',title),table(['Measure','Reported geography','Compared with','Reported value'],d.facts.filter(f=>f.sourceId===id).map(f=>[labels[f.id],f.geography,f.comparisonPeriod??'Level in reference period',format(f)])),el('p','Published '+s.publishedOn+' · Statistics Canada table '+s.tables.join(', ')),disclose('Exact source and statistical scope',s));}
 const detail=el('details');detail.append(el('summary','How to use this evidence'),...d.limitations.map(s=>el('p',s)),el('p','Before making budget or housing decisions, qualify current HRM assessment, tax, vacancy, completions, affordability and household data. No intervention benefit or current municipal amount is inferred.'),el('p',d.attribution),disclose('Evidence identity',{sourceGitBlob:r.sourceGitBlob,sourceRecordSha256:r.sourceRecordSha256,projectionId:r.projectionId,knownOn:r.availableByDate}));nodes.push(detail);
 return nodes;
}
