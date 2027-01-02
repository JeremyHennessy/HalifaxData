import {loadEvidence,available} from './evidence.js';
import {compareAssessmentAlternatives} from '../government/model.js';

// Independent browser arithmetic adapter. Python remains the canonical replay
// engine; browser records cannot be imported as accepted proposal records.
const MAX_CENTS=99999999999, MAX_UNITS=1000000, MAX_OBSERVATIONS=10000000, MAX_POOL=100000000;
const ROLES=['legal','finance','science','audit'],VOTES=['yes','no','abstain','absent'];
const POOLS={shared_staff_hours:'staff_hours',shared_equipment_hours:'equipment_hours',shared_servicing_review_slots:'review_slots'};
const DEPTS=['hrm-facilities','hrm-transit','hrm-planning'];
const need=(ok,m)=>{if(!ok)throw Error(m);};
function fields(obj,keys,label){need(obj&&typeof obj==='object'&&!Array.isArray(obj)&&Object.keys(obj).length===keys.length&&keys.every(k=>Object.hasOwn(obj,k)),'Unexpected or missing '+label+' fields');}
function integer(v,min,max){need(Number.isSafeInteger(v)&&v>=min&&v<=max,'Explicit bounded integer required');return v;}
const cents=v=>integer(v,0,MAX_CENTS),cost=v=>integer(v,1,MAX_CENTS),units=v=>integer(v,0,MAX_UNITS);
const date=v=>{need(typeof v==='string'&&/^\d{4}-\d\d-\d\d$/.test(v)&&Number.isFinite(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v,'Canonical date required');return Date.parse(v);};
const picks=(budget,baseline)=>[[baseline,0],['half_envelope',Math.floor(budget/2)],['full_envelope',budget]];
function journal(envelope,allocation,account){
 const entries=[];
 if(envelope)entries.push({stage:'assumed_budget_capacity',debit:'available_capacity',credit:'assumed_capacity_offset',cents:envelope});
 if(allocation)entries.push({stage:'hypothetical_allocation',debit:account,credit:'available_capacity',cents:allocation});
 return {world:'alternative',perimeter:'hrm',currency:'CAD',kind:'hypothetical_budgetary_memo',entries};
}
function validate(config){
 fields(config,['schemaVersion','cutoff','mode','assessment','mobility','housing','sharedEnvelopeCents','opinions','votes','window','resourceCapacities','resourceDemands'],'cycle');
 need(config.schemaVersion==='offline-government-cycle-v1'&&['realistic','integrated'].includes(config.mode),'Unsupported cycle or authority mode');
 const cutoff=date(config.cutoff),a=config.assessment,m=config.mobility,h=config.housing;
 fields(a,['budgetCents','unitCostCents','staffCapacity','alternativeId'],'assessment');cents(a.budgetCents);cost(a.unitCostCents);units(a.staffCapacity);
 fields(m,['observations','onTime','targetBasisPoints','budgetCents','costPerAttemptCents','attemptCapacity','alternativeId'],'mobility');
 integer(m.observations,1,MAX_OBSERVATIONS);integer(m.onTime,0,m.observations);integer(m.targetBasisPoints,0,10000);integer(m.attemptCapacity,0,MAX_OBSERVATIONS);cents(m.budgetCents);cost(m.costPerAttemptCents);
 fields(h,['eligibleUnits','planningCapacity','servicingCapacity','constructionCapacity','budgetCents','supportPerUnitCents','alternativeId'],'housing');
 for(const k of ['eligibleUnits','planningCapacity','servicingCapacity','constructionCapacity'])units(h[k]);cents(h.budgetCents);cost(h.supportPerUnitCents);
 for(const [row,baseline] of [[a,'no_additional_work'],[m,'no_additional_work'],[h,'no_additional_program']])need([baseline,'half_envelope','full_envelope'].includes(row.alternativeId),'Unknown alternative');
 cents(config.sharedEnvelopeCents);
 fields(config.opinions,ROLES,'fictional review');need(ROLES.every(k=>['not_reviewed','no_concern_assumed','concern_assumed'].includes(config.opinions[k])),'Unknown fictional opinion');
 need(config.votes===null||Array.isArray(config.votes)&&config.votes.length>=3&&config.votes.length<=25&&config.votes.every(v=>VOTES.includes(v)),'Invalid fictional ballot');
 fields(config.window,['startInclusive','endExclusive'],'window');const first=date(config.window.startInclusive),last=date(config.window.endExclusive),days=(last-first)/86400000;need(first>cutoff&&days>=365&&days<=366,'Use one-year window after cutoff');
 const poolKeys=Object.keys(POOLS);fields(config.resourceCapacities,poolKeys,'shared capacities');fields(config.resourceDemands,DEPTS,'shared demands');
 for(const d of DEPTS)fields(config.resourceDemands[d],poolKeys,'department resources');
 for(const p of poolKeys)for(const v of [config.resourceCapacities[p],...DEPTS.map(d=>config.resourceDemands[d][p])])if(v!==null)integer(v,0,MAX_POOL);
}
export async function browserEvidence(opts){
 const [f,t]=await Promise.all(['facilities','transit'].map(id=>loadEvidence(id,opts)));
 const cohort=f.bundle.groups.filter(g=>g.id==='never-assessed'),historical=t.bundle.reliabilityContext.currentYearTarget;
 need(cohort.length===1,'Exact facility cohort required');units(cohort[0].count);
 need(historical&&historical.actualPercent===71&&historical.percent===85,'Exact retained transit context required');
 return {n:cohort[0].count,transit:{reportedActualPercent:historical.actualPercent,reportedTargetPercent:historical.percent},
  evidence:[f,t].map(d=>({projectionId:d.entry.id,artifactSha256:d.artifactSha256,receiptSha256:d.receiptSha256,reviewId:d.receipt.evidenceId,reviewedOn:d.receipt.reviewedOn}))};
}
export async function evaluateBrowserCycle(config,opts){
 validate(config);need(opts.cutoff===config.cutoff,'Exact selected cutoff required');
 const e=await browserEvidence(opts);
 const a=config.assessment,m=config.mobility,h=config.housing;
 const assessment=compareAssessmentAlternatives({historicalCount:e.n,budgetCents:a.budgetCents,unitCostCents:a.unitCostCents,staffCapacity:a.staffCapacity}).map(x=>{
  const envelope=x.assumptions.budgetCents,allocation=x.result.spendCents;
  return {id:x.id,ledger:journal(envelope,allocation,'planned_assessment_allocation'),assumedEnvelopeCents:envelope,assumedStaffCapacity:x.assumptions.staffCapacity,
   completed:x.result.completed,remainingHistoricalCohort:x.result.remaining,allocationCents:allocation,unallocatedCents:envelope-allocation,currentServiceOutcome:null};
 });
 const required=Math.floor((m.targetBasisPoints*m.observations+9999)/10000),shortfall=Math.max(0,required-m.onTime);
 const mobility=picks(m.budgetCents,'no_additional_work').map(([id,envelope])=>{
  const cap=id==='no_additional_work'?0:m.attemptCapacity,attempted=Math.min(m.observations-m.onTime,cap,Math.floor(envelope/m.costPerAttemptCents)),allocated=attempted*m.costPerAttemptCents,best=m.onTime+attempted;
  return {id,assumedEnvelopeCents:envelope,assumedAttemptCapacity:cap,attemptOpportunities:attempted,hypotheticalAllocationCents:allocated,unallocatedCents:envelope-allocated,
   conditionalOnTimeCountLower:m.onTime,conditionalOnTimeCountUpper:best,conditionalShareLower:{numerator:m.onTime,denominator:m.observations},conditionalShareUpper:{numerator:best,denominator:m.observations},
   remainingTargetShortfallBestCase:Math.max(0,required-best),remainingTargetShortfallZeroEffect:shortfall,targetWithinConditionalBounds:best>=required,targetMetAtAssumedBaseline:m.onTime>=required,predictedEffect:null,realServiceOutcome:null};
 });
 const housing=picks(h.budgetCents,'no_additional_program').map(([id,envelope])=>{
  const limits={eligible_cohort:h.eligibleUnits,planning:h.planningCapacity,servicing:h.servicingCapacity,construction:h.constructionCapacity,municipal_support_envelope:Math.floor(envelope/h.supportPerUnitCents)},upper=Math.min(...Object.values(limits)),allocated=upper*h.supportPerUnitCents;
  return {id,limitsUnits:limits,bindingConstraints:Object.keys(limits).filter(k=>limits[k]===upper).sort(),conditionalSupportedCompletionLower:0,conditionalSupportedCompletionUpper:upper,assumedEnvelopeCents:envelope,
   hypotheticalReservationCents:allocated,unallocatedCents:envelope-allocated,predictedCompletions:null,actualNetNewUnits:null,actualAffordableUnits:null,ledger:journal(envelope,allocated,'planned_support_allocation')};
 });
 const groups=[['assessment-proposal-v1','hrm-facilities',a,assessment,'allocationCents'],['mobility-feasibility-v1','hrm-transit',m,mobility,'hypotheticalAllocationCents'],['housing-capacity-v1','hrm-planning',h,housing,'hypotheticalReservationCents']];
 const selected=groups.map(([version,department,c,alternatives,allocationKey])=>({version,department,alternative:alternatives.find(x=>x.id===c.alternativeId),baseline:alternatives[0],allocationKey}));
 const requested=selected.reduce((n,x)=>n+x.alternative.assumedEnvelopeCents,0),allocated=selected.reduce((n,x)=>n+x.alternative[x.allocationKey],0),cap=config.sharedEnvelopeCents,fits=requested<=cap;
 const budgetCheck={assumedSharedEnvelopeCents:cap,requestedDepartmentEnvelopesCents:requested,conditionalAllocationCents:allocated,remainingUnassignedCents:Math.max(0,cap-requested),envelopeShortfallCents:Math.max(0,requested-cap),fitsAssumedEnvelope:fits,actualFundingVerified:false};
 const clear=fits&&ROLES.every(k=>config.opinions[k]==='no_concern_assumed');
 const fictionalReview={fitsAssumedEnvelope:fits,fictionalReviewClear:clear,status:clear?'eligible_for_fictional_recommendation':'fictional_review_blocked',reviewerIdentityVerified:false};
 let fictionalBallot=null;
 if(config.votes!==null){
  const seats=config.votes.length,required=Math.floor(seats/2)+1,counts=Object.fromEntries(VOTES.map(v=>[v,config.votes.filter(x=>x===v).length])),present=seats-counts.absent,quorum=present>=required,majority=counts.yes>=required,recommended=clear&&quorum&&majority;
  fictionalBallot={seats,counts,present,required,quorum,majority,fictionalReviewClear:clear,recommendedForSimulationOnly:recommended,status:recommended?'fictional_recommendation':'fictional_recommendation_blocked',isActualCouncilVote:false};
 }
 const metrics={
  'assessment-proposal-v1':['historical_cohort_assessments_completed','completed','completed','facility_assessments','exact historical cohort identity and completed assessment records'],
  'mobility-feasibility-v1':['on_time_timepoint_observations','conditionalOnTimeCountLower','conditionalOnTimeCountUpper','timepoint_observations','same timepoint definition, denominator, service period and observation method'],
  'housing-capacity-v1':['supported_cohort_completions','conditionalSupportedCompletionLower','conditionalSupportedCompletionUpper','housing_units','same eligible supported cohort and verified completions, not permits or net additions']
 };
 const prospectiveMetrics=selected.slice().sort((a,b)=>a.version.localeCompare(b.version)).map(x=>{
  const [metric,lo,hi,unit,scope]=metrics[x.version];
  return {metricId:metric,unit,department:x.department,requiredScope:scope,direction:'higher',aiHalifaxConditional:{lower:x.alternative[lo],upper:x.alternative[hi]},noAdditionalProgramConditional:{lower:x.baseline[lo],upper:x.baseline[hi]},realHalifaxObserved:null,comparisonResult:null,
   denominatorAssumption:x.version==='mobility-feasibility-v1'?m.observations:null,periodCompatibilityVerified:false,requiredEvidence:['qualified_source_and_receipt','valid_period_and_known_at','matching_scope_and_unit','independent_measurement_review']};
 });
 const departments=DEPTS.slice().sort(),resources=Object.keys(POOLS).sort().map(pool=>{
  const cap=config.resourceCapacities[pool],unknown=departments.filter(d=>config.resourceDemands[d][pool]===null),lower=departments.reduce((n,d)=>n+(config.resourceDemands[d][pool]??0),0),exact=unknown.length?null:lower;
  return {poolId:pool,unit:POOLS[pool],assumedCapacity:cap,knownAssumedDemandLowerBound:lower,exactAssumedDemand:exact,unknownDemandDepartments:unknown,minimumAssumedShortfall:cap===null?null:Math.max(0,lower-cap),exactAssumedSpareCapacity:cap===null||exact===null?null:Math.max(0,cap-exact),
   status:cap!==null&&lower>cap?'assumed_shortfall':cap===null||unknown.length?'unknown':'fits_assumed_pool'};
 });
 const resourceCheck=resources.some(r=>r.status==='assumed_shortfall')?'assumed_shortfall':resources.some(r=>r.status==='unknown')?'unknown':'fits_assumed_pools';
 return {summary:{schemaVersion:'browser-cycle-arithmetic-v1',classification:'browser_arithmetic_not_canonical_history_or_operational_government',cycleId:null,recordIds:null,snapshotId:null,budgetCheck,fictionalReview,fictionalBallot,resourceCheck,prospectiveMetrics,commonModelHorizonVerified:false,actualDecisionAdopted:false,realWorldActionAllowed:false,actualLedgerPostings:[],independentReviewCompleted:false},
  departments:groups.map(([schemaVersion,authorityId,c,alternatives])=>({schemaVersion,authorityId,assumptions:{...c},alternatives,decision:{status:'blocked_pending_review'},independentReview:Object.fromEntries(ROLES.map(k=>[k,'not_completed']))})),
  resources,retainedEvidence:e.evidence,historicalContext:{facilityCohortCount:e.n,transit:e.transit,currentServiceOutcomes:null},
  persisted:false,externallyAnchored:false,operationalSchedulingAuthorized:false,canonicalPythonReplayPerformed:false,
  limitations:['Browser arithmetic uses the same conditional numerical contracts; it is not a canonical Python snapshot or history record.','Export and replay the explicit configuration with the original offline engine to obtain canonical proposal IDs and history checks.','No predictive validation, actual finance, common service horizon, independent review, or legal adoption established.']};
}
