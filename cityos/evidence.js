import {CATALOG,entry} from './catalog.js';
import {verifiedJSON,validateTenderIndex,validateTenderShard} from '../app/tenders.js';
const check=(ok,msg)=>{if(!ok)throw Error(msg);};
const hex=bytes=>Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('');
export function available(e,cutoff){check(typeof cutoff==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(cutoff)&&!Number.isNaN(Date.parse(cutoff))&&new Date(cutoff).toISOString().slice(0,10)===cutoff,'Valid evidence date required');return e.reviewedOn<cutoff;}
async function exact(path,blob,size,{signal,fetcher=fetch}){
 check(Number.isSafeInteger(size)&&size>0&&size<=2000000,'Retained file size outside bound');
 const r=await fetcher(path,{signal,cache:'no-cache',redirect:'error'});
 check(r.ok,'Retained file unavailable');
 const reader=r.body?.getReader();check(reader,'Retained file stream unavailable');
 const bytes=new Uint8Array(size);let offset=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;check(offset+value.length<=size,'Retained file size mismatch');bytes.set(value,offset);offset+=value.length;}}
 catch(e){await reader.cancel().catch(()=>{});throw e;}finally{reader.releaseLock();}
 check(offset===size,'Retained file size mismatch');
 const prefix=new TextEncoder().encode('blob '+size+'\0'),git=new Uint8Array(prefix.length+size);git.set(prefix);git.set(bytes,prefix.length);
 check(hex(await crypto.subtle.digest('SHA-1',git))===blob,'Retained Git blob mismatch');
 return {json:JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes)),sha256:hex(await crypto.subtle.digest('SHA-256',bytes))};
}
const cache=new Map();
export async function loadEvidence(id,{cutoff='2026-11-30',signal,fetcher=fetch}={}){
 const e=entry(id);check(e&&available(e,cutoff),'Evidence unavailable at selected cutoff');
 if(signal?.aborted)throw new DOMException('Cancelled','AbortError');
 if(fetcher===fetch&&cache.has(id))return cache.get(id);
 const r=await exact(e.reviewPath,e.receiptGitBlob,e.receiptBytes,{signal,fetcher}),receipt=r.json;
 check(receipt.status==='accepted'&&receipt.reviewedOn===e.reviewedOn&&typeof receipt.evidenceId==='string','Receipt identity mismatch');
 const b=await exact(e.path,e.artifactGitBlob,e.artifactBytes,{signal,fetcher});
 check((id==='tenders'?receipt.indexSha256:receipt.bundleSha256)===b.sha256,'Receipt artifact binding mismatch');
 if(id==='tenders')validateTenderIndex(b.json);
 const out={entry:e,receipt,bundle:b.json,receiptSha256:r.sha256,artifactSha256:b.sha256};
 if(fetcher===fetch){cache.set(id,out);if(cache.size>8)cache.delete(cache.keys().next().value);}
 return out;
}
export function recordsFor(doc,section){
 check(doc.entry.id!=='tenders'&&doc.entry.sections.includes(section),'Invalid retained record section');
 if(section==='@')return [doc.bundle];
 if(section==='orders[].records')return doc.bundle.orders.flatMap(o=>o.records.map(r=>({...r,retainedParentOrderId:o.id})));
 const rows=doc.bundle[section];check(Array.isArray(rows),'Missing retained record section');return rows;
}
export const normalize=x=>String(x??'').normalize('NFKD').replace(/\p{Diacritic}/gu,'').toLowerCase();
export function matching(row,q){const s=normalize(JSON.stringify(row));return normalize(q).trim().split(/\s+/).filter(Boolean).every(w=>s.includes(w));}
export function recordTitle(r,i=0){
 if(r===null||typeof r!=='object')return String(r??'Not reported');
 const k=['title','titleAsInventory','projectNameAsReported','institutionAsReported','supplierLabel','label','sourceLabel','municipalityLabel','sourceMunicipalityLabel','measureAsReported','appropriatedEntityAsReported','tenderId','auditTitle','programLabel','id','observationId'].find(k=>typeof r[k]==='string'&&r[k]);
 const period=r.fiscalYearLabel??r.yearAsReported??r.fiscalYear??r.sourcePeriodLabel??r.periodLabel;
 return (k?r[k]:'Source record '+(i+1))+(period?' · '+period:'');
}
export const recordId=(r,i)=>String(r?.id??r?.observationId??r?.sourceRowId??('section-row-'+(i+1)));
export function preview(r){if(r===null||typeof r!=='object')return String(r??'Not reported');const keys=['stage','financialBasis','statusAsReported','availability','presence','unit','currency','rawValue','reportedAmount','value','count','facilityCount','offloadCount','withinThresholdPercent','publisherEntityLabel','fiscalYearLabel','sourceRowId','projectNumberAsReported'];return keys.filter(k=>Object.hasOwn(r,k)&&(r[k]===null||typeof r[k]!=='object')).slice(0,5).map(k=>k+': '+(r[k]??'Unknown')).join(' · ')||Object.entries(r).filter(([k,v])=>!['id','title'].includes(k)&&typeof v==='string').slice(0,3).map(([k,v])=>k+': '+v.slice(0,100)).join(' · ')||'Inspect original fields';}
export async function tenderScan(doc,{signal,fetcher=fetch,onProgress=()=>{},visit}={}){
 check(doc.entry.id==='tenders','Exact tender index required');const index=validateTenderIndex(doc.bundle);let count=0;const ids=new Set(),sources=new Set();
 for(const [i,s] of index.shards.entries()){
  if(signal?.aborted)throw new DOMException('Cancelled','AbortError');
  const body=await verifiedJSON('data/tenders/'+s.path,s.sha256,s.bytes,signal,fetcher);
  for(const [rowIndex,r] of validateTenderShard(body,s.records).entries()){check(!ids.has(r.id)&&!sources.has(r.sourceRowId),'Duplicate retained source row');ids.add(r.id);sources.add(r.sourceRowId);visit(r,count++,{path:'data/tenders/'+s.path,sha256:s.sha256,rowIndex});}
  onProgress(i+1,index.shards.length);
 }
 check(count===index.recordCount,'Incomplete tender snapshot');return count;
}
const dateString=v=>typeof v==='string'&&/^\d{4}-\d\d-\d\d$/.test(v)&&!Number.isNaN(Date.parse(v))&&new Date(v).toISOString().slice(0,10)===v;
export function amountStateOf(row){
 const a=row.reportedAmount;
 if(a===null)return 'unreported';
 check(typeof a==='string'&&/^-?\d+(?:\.\d+)?$/.test(a),'Invalid source amount');
 if(!/[1-9]/.test(a))return 'zero';
 return a.startsWith('-')?'negative':'positive';
}
export async function searchEvidence({query,ids,cutoff,signal,fetcher=fetch,onProgress=()=>{},limit=250,offset=0,publisher='',year='',from='',to='',category='',amountState=''}){
 check(typeof query==='string'&&query.length<=160&&Array.isArray(ids)&&ids.length>0&&ids.length<=CATALOG.length&&new Set(ids).size===ids.length,'Invalid search scope');
 check(Number.isInteger(limit)&&limit>=1&&limit<=500&&Number.isSafeInteger(offset)&&offset>=0&&offset<=10000000&&(!year||/^\d{4}$/.test(year)),'Invalid result bound, offset or year');
 check(typeof publisher==='string'&&publisher.length<=250&&(!from||dateString(from))&&(!to||dateString(to))&&(!from||!to||from<=to)&&['','construction','goods','service'].includes(category)&&['','unreported','zero','negative','positive'].includes(amountState),'Invalid tender filter');
 const hits=[],errors=[],withheld=[];let total=0,scanned=0;
 for(const id of ids){
  if(signal?.aborted)throw new DOMException('Cancelled','AbortError');
  const e=entry(id);check(e,'Unknown projection');
  if(!available(e,cutoff)){withheld.push(id);continue;}
  try{
   const doc=await loadEvidence(id,{cutoff,signal,fetcher}),local=[];let n=0,seen=0;
   const visit=(row,section,i)=>{
    seen++;
    if(id==='tenders'){
     const date=row.dateFields.awarded_date;
     if((publisher&&row.publisherEntityLabel!==publisher)||(year&&!date?.startsWith(year+'-'))||(from&&(!date||date<from))||(to&&(!date||date>to))||(category&&row.categories[category]!=='Y')||(amountState&&amountStateOf(row)!==amountState))return;
    }
    if(!matching(row,query))return;
    const position=total+n++;
    if(position>=offset&&position<offset+limit)local.push({entryId:id,section,index:i,id:recordId(row,i),row});
   };
   if(id==='tenders')await tenderScan(doc,{signal,fetcher,visit:(r,i)=>visit(r,'records',i),onProgress:(n,m)=>onProgress(e.title+' · shard '+n+' / '+m)});
   else for(const section of e.sections)recordsFor(doc,section).forEach((r,i)=>visit(r,section,i));
   // Commit a projection only after its entire verified scan succeeds. Failed
   // projections contribute neither matches nor offsets, even on a late shard.
   total+=n;scanned+=seen;hits.push(...local);
  }catch(error){if(signal?.aborted)throw error;errors.push({id,message:'Exact retained evidence unavailable or integrity check failed'});}
  onProgress('Checked '+e.title);
 }
 return {hits,total,scanned,errors,withheld,offset,limit,limited:total>offset+hits.length,complete:errors.length===0&&withheld.length===0,
  nextOffset:offset+hits.length<total&&hits.length>0?offset+limit:null,previousOffset:offset>0?Math.max(0,offset-limit):null};
}
export async function linkedTender(row,options){check(typeof row.observationId==='string'&&typeof row.sourceRowId==='string','Exact association IDs required');const doc=await loadEvidence('tenders',options);let match=null;await tenderScan(doc,{...options,visit:r=>{if(r.id===row.observationId&&r.sourceRowId===row.sourceRowId){check(!match,'Duplicate association');match=r;}}});return match;}

const RESEARCH_FILES=Object.freeze({"government/source-map.json":{"blob":"a51a338929182a2222e269aa972b88829c0d1b9a","size":108054},"government/authority.json":{"blob":"5ebd5112789b9320f8660e0ab59dfe56eb6028bb","size":5688},"government/research/20261201/access-observations.json":{"blob":"23a91e5cf001951aa62c88755acd48bffc923986","size":5221},"government/research/20261201/district-authority.json":{"blob":"1134c3b9f2f8f07fe630aaa645ce94e3c9cb8db9","size":4277},"government/research/20261201/population.json":{"blob":"596f43c58e46b45c1337005a8245741661221626","size":4856},"government/research/20261201/provincial-profile.json":{"blob":"87ad89d0296b7b809880991c99a2d262c5522825","size":31378}});
export const isStatic=()=>typeof document!=='undefined'&&document.querySelector('meta[name="cityos-runtime"]')?.content==='static';
async function publishedContext(){check(isStatic(),'Public context is available only in the built workbench');const c=(await import('./public-context.js')).default;check(c.schemaVersion==='cityos-public-context-v1'&&c.collectionAuthorized===false&&c.realWorldActionAllowed===false,'Public context boundary mismatch');return c;}
export async function loadPopulationHistory(opts){
 const r=isStatic()?(await publishedContext()).populationHistory:
   await fetch(new URL('api/population-history',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Population evidence unavailable');return x.json();});
 check(r?.schemaVersion==='qualified-statcan-population-history-v1'&&r.classification==='qualified_historical_population_estimates_not_current_city_state'&&r.status==='qualified_historical_context'&&r.availableByDate<=opts.cutoff,'Population evidence unavailable at selected cutoff');
 check(r.table==='17-10-0155-01'&&r.geography.sgc2021==='1209034'&&r.geography.boundaryVintage===2021&&r.currentPopulation===null&&r.districtPopulation===null&&r.predictiveModelAdmissionAllowed===false&&r.realWorldActionAllowed===false&&r.checks.journalReplayPassed===true&&r.checks.independentExtractionMatched===true&&r.checks.originalBytesVerified===true,'Population scope or qualification mismatch');
 check(Array.isArray(r.observations)&&r.observations.length===5&&r.observations.every((x,i)=>/^\d{4}-07-01$/.test(x.referenceDate)&&Number.isSafeInteger(x.persons)&&x.persons>0&&x.statusCode===0&&x.symbolCode===0&&(!i||Number(x.referenceDate.slice(0,4))===Number(r.observations[i-1].referenceDate.slice(0,4))+1)),'Population observation mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r;const encoded=canonical(body);check(/^[\x00-\x7f]*$/.test(encoded)&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded)))===projectionId,'Population projection hash mismatch');
 check(canonical(r.latestEstimate)===canonical(r.observations.at(-1))&&r.changePersons===r.latestEstimate.persons-r.observations[0].persons,'Population summary mismatch');
 return r;
}
export async function loadPopulationBenchmark(opts,population){
 const r=isStatic()?(await publishedContext()).populationBenchmark:
   await fetch(new URL('api/population-benchmark',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Population benchmark unavailable');return x.json();});
 check(r?.schemaVersion==='public-population-benchmark-v1'&&r.classification==='population_estimate_benchmark_not_current_population_or_validated_forecast'&&r.sourceProjectionId===population.projectionId&&r.journalHead===population.journalHead&&r.availableByDate===population.availableByDate&&r.availableByDate<=opts.cutoff,'Population benchmark source mismatch');
 check(r.currentPopulation===null&&r.districtPopulation===null&&r.empiricalModelValidated===false&&r.realWorldActionAllowed===false&&r.independentlyVerifiedProspectiveCount===0&&r.thirtyDayScenario===null,'Population benchmark boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {benchmarkId,...body}=r,encoded=canonical(body);
 check(/^[\x00-\x7f]*$/.test(encoded)&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded)))===benchmarkId,'Population benchmark hash mismatch');
 check(canonical(r.captures.at(-1).observations)===canonical(population.observations.map(x=>({referenceDate:x.referenceDate,persons:x.persons,releaseTimeAsReported:x.releaseTimeAsReported})))&&r.horizonScenarios.map(x=>x.horizonYears).join(',')==='1,5,10,25','Population benchmark series mismatch');
 const t=r.retrospective,h=t.heldOut;
 check(t.tuningFoldCount===2&&h.observedEstimatePersons===population.latestEstimate.persons&&h.persistenceAbsoluteError===Math.abs(h.persistencePrediction-h.observedEstimatePersons)&&h.challengerAbsoluteError===Math.abs(h.challengerPrediction-h.observedEstimatePersons)&&t.selectedBenchmark===(h.challengerStrictlyBeatsPersistence?t.tunedMethod:'persistence'),'Population benchmark holdout mismatch');
 return r;
}
export async function loadOperatingAgenda(opts){
 const r=isStatic()?(await publishedContext()).operatingAgenda:
   await fetch(new URL('api/operating-agenda',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Evidence agenda unavailable');return x.json();});
 check(r?.schemaVersion==='public-evidence-agenda-timeline-v1'&&r.classification==='evidence_dependency_agenda_not_current_conditions_or_policy'&&r.realWorldActionAllowed===false&&r.collectionAuthorized===false&&r.privateHistoryPublished===false&&r.persisted===false&&r.scheduledCycleExecutionEstablished===false&&r.actualLedgerPostings.length===0,'Agenda boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,encoded=canonical(body).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded)))===projectionId,'Agenda projection hash mismatch');
 const ids=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
 check(Array.isArray(r.checkpoints)&&r.checkpoints.length>0&&r.checkpoints.length<=128&&r.checkpoints.every((a,i)=>/^\d{4}-\d{2}-\d{2}$/.test(a.cutoff)&&(!i||a.cutoff>r.checkpoints[i-1].cutoff)&&ids(a.agendaId)&&ids(a.snapshotId)&&Object.values(a.contextIds).every(ids)&&a.decision.status==='evidence_agenda_only'&&a.decision.simulatedDecisionAdopted===false&&a.decision.actualDecisionAdopted===false&&new Set(a.entries.map(x=>x.id)).size===a.entries.length&&a.entries.every((x,j)=>[1,2,3].includes(x.tier)&&(!j||x.tier>=a.entries[j-1].tier)&&x.realWorldActionAllowed===false&&x.currentSeverity===null&&x.actualAffectedPersons===null&&x.estimatedPolicyEffect===null&&x.policyAdoption==='not_evaluated'&&['money','territory','assurance','evidence/transit','evidence/facilities','evidence/capital-sample'].includes(x.route))),'Agenda checkpoint mismatch');
 const a=r.checkpoints.filter(x=>x.cutoff<=opts.cutoff).at(-1);
 check(a,'No retained agenda checkpoint at selected cutoff');
 return {...a,projectionId};
}
export async function loadOperatingWorld(opts){
 const r=isStatic()?(await publishedContext()).operatingWorld:
   await fetch(new URL('api/operating-world',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Executed government history unavailable');return x.json();});
 check(r?.schemaVersion==='public-executed-government-history-v1'&&r.classification==='executed_bounded_synthetic_history_not_actual_city_or_recurring_cycle'&&dateString(r.availableByDate)&&r.availableByDate<=opts.cutoff&&r.evidenceCutoff<=r.availableByDate,'Executed history unavailable at selected cutoff');
 check(r.archiveRetained===true&&r.periodSemanticReplayPassed===true&&r.actualOutcomes===null&&r.actualLedgerPostings.length===0&&r.realWorldActionAllowed===false&&r.empiricalModelValidated===false&&r.collectionAuthorized===false&&r.privateHistoryPublished===false&&r.scheduledCycleExecutionEstablished===false,'Executed history boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,encoded=canonical(body).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded)))===projectionId,'Executed history projection hash mismatch');
 const e=r.execution,ids=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x),gitId=x=>typeof x==='string'&&/^[a-f0-9]{40}$/.test(x),nn=x=>Number.isSafeInteger(x)&&x>=0;
 check(ids(r.campaignId)&&ids(r.manifestSha256)&&ids(e.recordedLocalHistoryHead)&&gitId(e.sourceCommit)&&gitId(r.archiveCommit)&&e.event==='push'&&e.workflowRunId==='46889277925'&&Date.parse(e.startedAt)<=Date.parse(e.finishedAt)&&e.finishedAt.slice(0,10)===r.availableByDate&&e.localHistoryRecordCount===5&&e.localReplayPassed===true&&e.databaseReopenedBetweenPeriods===true&&e.idempotentDuplicateVerified===true&&e.privateDatabaseExported===false,'Execution receipt mismatch');
 const cfg=r.registeredAssumptions,domains=['works','mobility','planning','economy','safety','wellbeing','environment','water','culture','procurement'],extra=domains.slice(3),same=(a,b)=>canonical(a)===canonical(b);
 check(cfg.mode==='realistic'&&cfg.rule==='balanced'&&cfg.transitionProfile.periods===3&&r.periods.length===3,'Registered experiment mismatch');
 let previous=null;
 for(const [i,p] of r.periods.entries()){
  check(p.period===i+1&&ids(p.periodId)&&ids(p.snapshotId)&&ids(p.agendaId)&&gitId(p.censusHoldJournalHead)&&Object.values(p.contextIds).every(ids)&&p.priorPeriodId===(previous?.periodId??null)&&p.cutoff===r.evidenceCutoff&&p.mode===cfg.mode&&p.window.calendar==='simulated_not_elapsed_real_time'&&dateString(p.window.startInclusive)&&dateString(p.window.endExclusive)&&p.window.startInclusive===(previous?.window.endExclusive??cfg.coreProfile.window.startInclusive)&&p.reassessAtSimulatedDate===p.window.endExclusive&&p.window.startInclusive>p.cutoff,'Broken executed period identity or chronology');
  if(previous)check(same(p.priorClosingState,previous.closingState),'Broken retained state chain');
  check(p.actualEvidenceGates.actualPolicyEligible===false&&p.actualEvidenceGates.currentFinancialPosition===null&&p.actualEvidenceGates.currentDistrictGeometry===null&&p.actualEvidenceGates.currentHousingNeed===null&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===true&&p.decision.status==='simulated_implemented','Actual or simulated adoption boundary mismatch');
  const a=p.openingState,b=p.closingState,prior=p.priorClosingState,z=p.exogenousChanges,k=p.programs,t=cfg.transitionProfile,budget=p.simulatedBudget;
  check(z.housingEntrants===(i?t.annualHousingEntrants:0)&&z.transitOnTimeLoss===(i?Math.min(prior.core.transitOnTime,t.annualTransitOnTimeLoss):0)&&extra.every(d=>z.supplementalEntrants[d]===(i?t.annualSupplementalEntrants[d]:0)),'Executed exogenous change mismatch');
  check(a.core.facilityRemaining===prior.core.facilityRemaining&&a.core.housingEligible===prior.core.housingEligible+z.housingEntrants&&a.core.transitOnTime===prior.core.transitOnTime-z.transitOnTimeLoss&&extra.every(d=>a.supplemental[d]===prior.supplemental[d]+z.supplementalEntrants[d]),'Executed opening state mismatch');
  check(Object.keys(k).sort().join(',')===domains.slice().sort().join(',')&&domains.every(d=>k[d].domain===d&&k[d].eligible===true&&['modeledNeed','attempts','completed','attainmentBp','reservedCents','allocatedCents'].every(f=>nn(k[d][f]))&&k[d].completed<=k[d].attempts&&k[d].allocatedCents<=k[d].reservedCents&&k[d].attainmentBp===(k[d].modeledNeed?Math.floor(Math.min(k[d].completed,k[d].modeledNeed)*10000/k[d].modeledNeed):0)),'Executed program arithmetic mismatch');
  check(b.core.facilityRemaining===a.core.facilityRemaining-k.works.completed&&b.core.housingEligible===a.core.housingEligible-k.planning.completed&&b.core.transitOnTime===a.core.transitOnTime+k.mobility.completed&&b.core.transitOnTime<=cfg.coreProfile.mobility.observations&&extra.every(d=>b.supplemental[d]===a.supplemental[d]-k[d].completed)&&Object.values(b.core).concat(Object.values(b.supplemental)).every(nn),'Executed closing state mismatch');
  check(Object.values(budget).every(nn)&&budget.annualEnvelopeCents===cfg.citywideProfile.budgetCents&&budget.allocatedCents+budget.unallocatedReservedCents===budget.reservedCents&&budget.reservedCents+budget.unassignedCents===budget.annualEnvelopeCents&&domains.reduce((n,d)=>n+k[d].allocatedCents,0)===budget.allocatedCents&&domains.reduce((n,d)=>n+k[d].reservedCents,0)===budget.reservedCents&&p.simulatedLedger.reduce((n,x)=>n+x.cents,0)===budget.allocatedCents&&p.simulatedLedger.every(x=>x.world==='simulation'&&x.currency==='CAD'&&x.stage==='modeled_allocation'&&nn(x.cents)&&k[x.domain].allocatedCents===x.cents),'Executed allocation mismatch');
  for(const [pool,v] of Object.entries(p.resources))check(nn(v.capacity)&&nn(v.demand)&&v.capacity===cfg.citywideProfile.resourceCapacities[pool]&&v.demand===domains.reduce((n,d)=>n+k[d].resourceDemands[pool],0)&&v.demand<=v.capacity,'Executed resource mismatch');
  const alt=p.alternatives;check(Object.keys(alt).sort().join(',')==='balanced,no_program,weighted'&&alt.balanced.selected===true&&alt.weighted.selected===false&&alt.no_program.selected===false&&alt.balanced.portfoliosEvaluated===59049&&alt.weighted.portfoliosEvaluated===59049&&alt.no_program.portfoliosEvaluated===0&&alt.no_program.allocatedCents===0&&alt.balanced.allocatedCents===budget.allocatedCents&&alt.balanced.housingCompletions===k.planning.completed&&alt.balanced.minimumPositiveNeedAttainmentBp>=alt.weighted.minimumPositiveNeedAttainmentBp,'Executed policy comparison mismatch');
  previous=p;
 }
 return r;
}
async function publishedEvidenceCheckins(){
 const ref=(await publishedContext()).evidenceCheckins;
 check(ref?.schemaVersion==='public-evidence-checkins-partition-v1'&&Object.keys(ref).length===2&&/^[a-f0-9]{64}$/.test(ref.projectionId),'Evidence check-in partition reference mismatch');
 // The relative import is bound to this exact content-addressed workbench, never the latest release.
 const history=(await import('./public-evidence-checkins.js')).default;
 check(history?.projectionId===ref.projectionId,'Evidence check-in partition identity mismatch');
 return history;
}
export async function loadEvidenceCheckins(opts){
 const r=isStatic()?await publishedEvidenceCheckins():
   await fetch(new URL('api/evidence-checkins',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Evidence check-ins unavailable');return x.json();});
 const ids=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x),gitId=x=>typeof x==='string'&&/^[a-f0-9]{40}$/.test(x),nn=x=>Number.isSafeInteger(x)&&x>=0;
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 check(['public-evidence-checkpoint-history-v1','public-evidence-checkpoint-history-v2'].includes(r?.schemaVersion)&&r.classification==='archived_evidence_checkins_not_live_monitor_or_policy'&&r.chainReplayPassed===true&&r.originalBytesVerified===true&&gitId(r.archivedJournalHead)&&r.recurringSourceAcquisitionEstablished===false&&r.recurringGovernmentCycleEstablished===false&&r.actualLedgerPostings.length===0&&r.realWorldActionAllowed===false&&r.collectionAuthorized===false&&r.privateHistoryPublished===false,'Evidence check-in boundary mismatch');
 const {projectionId,...body}=r;check(await hash(body)===projectionId,'Evidence check-in projection identity mismatch');
 let rows;
 if(r.schemaVersion==='public-evidence-checkpoint-history-v1'){
  check(Array.isArray(r.records)&&r.records.length<=4096&&encoded(r.records).length<=32000,'Evidence check-in v1 bound mismatch');rows=r.records;
 }else{
  check(!Object.hasOwn(r,'records')&&r.pageRecordLimit===10&&r.pageByteLimit===32000&&r.maximumPages===8&&Array.isArray(r.pages)&&r.pages.length>0&&r.pages.length<=8,'Evidence check-in v2 paging mismatch');
  rows=[];for(const [index,page] of r.pages.entries()){
   check(Object.keys(page).length===3&&Array.isArray(page.records)&&page.records.length>0&&page.records.length<=10&&(index===r.pages.length-1||page.records.length===10)&&encoded(page.records).length+1<=32000&&page.firstSequence===rows.length+1&&page.lastSequence===rows.length+page.records.length,'Evidence check-in page coverage mismatch');rows.push(...page.records);
  }
 }
 check(rows.length===r.recordCount&&r.recordCount>0&&Object.keys(r.archivePins).length===r.recordCount+1,'Evidence check-in coverage mismatch');
 const scope=r.archivePins['scope.json'];check(scope?.gitBlob===r.scopeGitBlob&&gitId(scope.gitBlob)&&nn(scope.bytes),'Journal scope mismatch');
 const seen=new Set();let previous=null;
 for(const [i,row] of rows.entries()){
  const b=row.body,c=b.checkpoint,s=c.sourceStatus;
  const pin=r.archivePins['receipts/'+String(i+1).padStart(6,'0')+'.json'];
  check(pin&&gitId(pin.gitBlob)&&pin.bytes===encoded(row).length+1&&ids(row.receiptId)&&await hash(b)===row.receiptId&&['retained-evidence-checkpoint-execution-v1','retained-evidence-checkpoint-execution-v2'].includes(b.schemaVersion)&&b.classification==='offline_evidence_operations_no_policy_or_acquisition'&&b.sequence===i+1&&b.previousReceiptId===(previous?.receiptId??null)&&gitId(b.sourceCommit)&&/^[1-9]\d{0,19}$/.test(b.workflowRunId)&&!seen.has(b.workflowRunId)&&['push','schedule','workflow_dispatch'].includes(b.workflowEvent)&&dateString(b.cutoff)&&b.observedAt.slice(0,10)===b.cutoff&&Number.isFinite(Date.parse(b.observedAt))&&(!previous||Date.parse(b.observedAt)>=Date.parse(previous.body.observedAt)),'Execution receipt identity mismatch');
  seen.add(b.workflowRunId);
  check(b.sourceRequestsDuringCheck===0&&b.observationsAdmittedDuringCheck===0&&b.actualDecisionAdopted===false&&b.simulatedDecisionAdopted===false&&b.actualLedgerPostings.length===0&&b.privateHistoryPublished===false&&b.realWorldActionAllowed===false,'Unsafe evidence check-in');
  check([c.snapshotId,c.agendaId,c.evidenceIdentity,c.agendaIdentity,c.sourceStatusIdentity].every(ids)&&[c.evidenceComponentCount,c.agendaComponentCount,c.qualifiedSourceCount,c.heldSourceCount,s.legacyRestrictionURLCount].every(nn)&&await hash(s)===c.sourceStatusIdentity&&Array.isArray(s.scopes)&&s.scopes.length<=256,'Checkpoint identity mismatch');
  check(s.scopes.every((q,j)=>/^[a-z0-9][a-z0-9-]{0,100}$/.test(q.sourceId)&&(!j||q.sourceId>s.scopes[j-1].sourceId)&&gitId(q.journalHead)&&/^\d{6}$/.test(q.attemptId)&&dateString(q.availableByDate)&&q.availableByDate<=b.cutoff&&nn(q.observationsAdmitted)&&['held','qualified_historical_context'].includes(q.status)&&(q.status!=='held'||q.observationsAdmitted===0))&&c.qualifiedSourceCount===s.scopes.filter(q=>q.status==='qualified_historical_context').length&&c.heldSourceCount===s.scopes.filter(q=>q.status==='held').length,'Checkpoint source scope mismatch');
  const v2=b.schemaVersion==='retained-evidence-checkpoint-execution-v2';
  check(previous?.body.schemaVersion!=='retained-evidence-checkpoint-execution-v2'||v2,'Checkpoint schema downgrade');
  if(v2)check(ids(c.reportedContextIdentity)&&nn(c.reportedEntityCount)&&nn(c.reportedFactCount)&&c.reportedEntityCount<=c.reportedFactCount&&c.reportedFactCount<=c.evidenceComponentCount&&nn(s.laterResearchRestrictionCount)&&s.laterResearchRestrictionCount<=256&&ids(s.laterResearchRestrictionsIdentity),'Reported entity/research checkpoint mismatch');
  else check(!Object.hasOwn(c,'reportedContextIdentity')&&!Object.hasOwn(s,'laterResearchRestrictionsIdentity'),'Legacy checkpoint shape mismatch');
  const old=previous?.body.checkpoint,changes=old?{retainedEvidence:c.evidenceIdentity!==old.evidenceIdentity,agenda:c.agendaIdentity!==old.agendaIdentity,sourceStatus:c.sourceStatusIdentity!==old.sourceStatusIdentity}:null;
  const status=!changes?'initial_retained_evidence_checkpoint':changes.retainedEvidence?'retained_evidence_changed':Object.values(changes).some(Boolean)?'source_or_agenda_changed':'no_change_in_retained_evidence_or_source_status';
  check(b.status===status&&canonical(b.changes)===canonical(changes),'Checkpoint change classification mismatch');
  previous=row;
 }
 check(rows[0].receiptId==='f94c8b818162794212f22e580d824f98a573b81f02cb4d5ab5e8351d417a82db'&&r.latestArchivedObservedAt===previous.body.observedAt&&r.scheduledEvidenceCheckinCount===rows.filter(x=>x.body.workflowEvent==='schedule').length,'Archived receipt summary mismatch');
 const visible=rows.filter(x=>x.body.cutoff<=opts.cutoff);
 return {records:visible,visibleCount:visible.length,scheduledCount:visible.filter(x=>x.body.workflowEvent==='schedule').length,archiveHead:visible.length===r.recordCount?r.archivedJournalHead:null,projectionId:visible.length===r.recordCount?r.projectionId:null};
}
export async function loadSourceOperations(opts){
 const r=isStatic()?(await publishedContext()).sourceOperations:
   await fetch(new URL('api/source-operations',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Source operations unavailable');return x.json();});
 check(r?.schemaVersion==='public-source-operations-v3'&&r.classification==='retained_source_operation_evidence_not_live_monitor'&&r.availableByDate<=opts.cutoff&&r.inventory.originalReferences===139&&r.inventory.originalDistinctURLs===121&&r.inventory.canonicalHistoryComplete===false&&r.sourceRequestsDuringReport===0&&r.unrestrictedCollectionAuthorized===false&&r.realWorldActionAllowed===false&&r.currentFinancialPosition===null&&r.currentDistrictGeometry===null&&r.actualLedgerPostings.length===0,'Source operations scope mismatch');
 check(Array.isArray(r.laterResearchRestrictions)&&r.laterResearchRestrictions.length<=256&&r.laterResearchRestrictions.every(x=>dateString(x.observedOn)&&x.retryAllowed===false&&x.collectionAuthorized===false&&x.sourceBytesRetained===false&&x.httpStatus===null),'Later research restriction mismatch');
 const heldIds=['statcan-halifax-cma-labour','eccc-halifax-stanfield-2025','statcan-census-2021-ns-csd-housing','federal-hrm-rental-grant-00058','ns-bcsf-community-allocation-2026-27'],qualifiedIds=['statcan-halifax-population','boc-overnight-2025'];
 const matches=(rows,ids)=>Array.isArray(rows)&&new Set(rows.map(x=>x.sourceId)).size===rows.length&&rows.every(x=>ids.includes(x.sourceId))&&ids.every(id=>rows.some(x=>x.sourceId===id));
 check(matches(r.heldSources,heldIds)&&matches(r.qualifiedSources,qualifiedIds),'Source scope registry mismatch');
 const h=r.heldSources.find(x=>x.sourceId===heldIds[0]),p=r.qualifiedSources.find(x=>x.sourceId===qualifiedIds[0]),m=r.qualifiedSources.find(x=>x.sourceId===qualifiedIds[1]);
 check(h.table==='14-10-0459-01'&&h.status==='held'&&h.sourceRequests===1&&h.observationsAdmitted===0&&h.retryAllowed===false&&h.rawResponseRetained===false&&h.preciseCauseEstablished===false&&h.httpStatus===null&&h.actualPublisherDenialEstablished===false&&h.modelAdmissionAllowed===false&&h.journalReplayPassed===true&&h.originalBytesVerified===true&&p.table==='17-10-0155-01'&&p.status==='qualified_historical_context'&&p.currentPopulation===null&&p.observationsAdmitted===5,'Source receipt boundary mismatch');
 const c=r.heldSources.find(x=>x.sourceId===heldIds[1]);
 check(c.sourceId==='eccc-halifax-stanfield-2025'&&c.stationClimateId==='8202251'&&c.status==='held'&&c.sourceRequests===1&&c.observationsAdmitted===0&&c.httpStatus===200&&c.rawResponseBytesAsRecorded===351878&&c.rawResponseSha256AsRecorded==='f53984a03b13cc89448cdc65d28f860a9e4a7385cea45f669579950496d2134d'&&c.rawResponseRetained===false&&c.rawResponseDigestIndependentlyVerified===false&&c.preciseCauseEstablished===false&&c.actualPublisherDenialEstablished===false&&c.retryAllowed===false&&c.modelAdmissionAllowed===false&&c.applicationPublicationAllowed===false&&c.journalBytesVerified===true&&c.journalReplayPassed===true&&c.availableByDate==='2026-12-02','ECCC held receipt boundary mismatch');
 const ch=r.heldSources.find(x=>x.sourceId===heldIds[2]);
 check(ch.catalogue==='98-401-X2021018'&&ch.dguid==='2021A00051209034'&&ch.status==='held'&&ch.sourceRequests===1&&ch.observationsAdmitted===0&&ch.httpStatus===403&&ch.http403Observed===true&&ch.downloadAttempted===false&&ch.rawResponseRetained===false&&ch.preciseCauseEstablished===false&&ch.actualPublisherDenialEstablished===false&&ch.retryAllowed===false&&ch.modelAdmissionAllowed===false&&ch.applicationPublicationAllowed===false&&ch.journalReplayPassed===true&&ch.journalBytesVerified===true&&ch.availableByDate==='2026-12-02'&&ch.journalHead==='191b501d9ea4982580992ddeba14f0ac2d35f767'&&r.latestCheckpointAvailableByDate===[...r.heldSources,...r.qualifiedSources].map(x=>x.availableByDate).sort().at(-1),'Census held receipt boundary mismatch');
 const allocation=r.heldSources.find(x=>x.sourceId===heldIds[4]);
 check(allocation.status==='held'&&allocation.journalHead==='93f6bf46a72d6058fe0ee96f0b6f4654ea8cb6ce'&&allocation.sourceRequests===1&&allocation.observationsAdmitted===0&&allocation.httpStatus===200&&allocation.failureCode==='unexpected_representation'&&allocation.rawResponseRetained===false&&allocation.actualPublisherDenialEstablished===false&&allocation.preciseCauseEstablished===false&&allocation.retryAllowed===false&&allocation.modelAdmissionAllowed===false&&allocation.applicationPublicationAllowed===false&&allocation.journalReplayPassed===true&&allocation.journalBytesVerified===true&&allocation.currentFunding===null&&allocation.availableByDate==='2026-12-05'&&allocation.registrationNotBefore==='2026-12-05T20:49:25+00:00','Provincial allocation held receipt boundary mismatch');
 const grant=r.heldSources.find(x=>x.sourceId===heldIds[3]);
 check(grant.referenceNumber==='278-2024-2025-Q4-00058'&&grant.inventoryReference==='SI034'&&grant.status==='held'&&grant.journalHead==='409d7904f80416b661db8ecf1de90ef8639b9a7c'&&grant.sourceRequests===1&&grant.observationsAdmitted===0&&grant.httpStatus===null&&grant.failureCode==='transport_error'&&grant.rawResponseRetained===false&&grant.preciseCauseEstablished===false&&grant.actualPublisherDenialEstablished===false&&grant.retryAllowed===false&&grant.modelAdmissionAllowed===false&&grant.applicationPublicationAllowed===false&&grant.journalReplayPassed===true&&grant.journalBytesVerified===true&&grant.availableByDate==='2026-12-02','Grant held receipt boundary mismatch');
 check(m?.schemaVersion==='qualified-boc-overnight-history-v1'&&m.classification==='qualified_historical_national_monetary_context_not_municipal_borrowing'&&m.sourceId==='boc-overnight-2025'&&m.publisher==='Bank of Canada'&&m.series==='V39079'&&m.measure==='target_for_overnight_rate'&&m.geography==='Canada'&&m.unit==='percent'&&m.frequency==='business_daily'&&m.status==='qualified_historical_context'&&m.validStart==='2025-01-01'&&m.validEnd==='2025-12-31'&&m.availableByDate==='2026-12-02'&&m.sourceRequests===1&&m.rawSha256==='88259545ffc1011a20680d98ce294e9b63783c280cc736ca9ea4ab94ba3196ab'&&m.rawBytes===31118&&m.originalBytesVerified===true&&m.checks.journalReplayPassed===true&&m.checks.independentExtractionMatched===true&&m.checks.sourceRequestsDuringQualification===0&&m.currentRate===null&&m.municipalBorrowingRate===null&&m.currentFinancialPosition===null&&m.actualLedgerPostings.length===0&&m.predictiveModelAdmissionAllowed===false&&m.recurringCollectionAuthorized===false&&m.realWorldActionAllowed===false&&m.currentAccessibility===null,'BoC historical receipt boundary mismatch');
 check(m.observationsAdmitted===258&&m.observations.length===258&&m.observations.every((x,i)=>/^2025-\d{2}-\d{2}$/.test(x.observationDate)&&/^\d{1,2}(?:\.\d+)?$/.test(x.ratePercentAsReported)&&Number(x.ratePercentAsReported)>=0&&Number(x.ratePercentAsReported)<=25&&(!i||x.observationDate>m.observations[i-1].observationDate)),'BoC series identity mismatch');
 const sameRow=(a,b)=>a.observationDate===b.observationDate&&a.ratePercentAsReported===b.ratePercentAsReported;
 const changes=m.observations.filter((x,i)=>!i||Number(x.ratePercentAsReported)!==Number(m.observations[i-1].ratePercentAsReported));
 check(sameRow(m.firstObservation,m.observations[0])&&sameRow(m.lastObservation,m.observations.at(-1))&&m.observedRateTransitions.length===5&&changes.length===5&&changes.every((x,i)=>sameRow(x,m.observedRateTransitions[i]))&&m.unreportedWeekdays.join(',')==='2025-10-13,2025-12-25,2025-12-26','BoC reported coverage mismatch');
 check(r.dependencyBacklog.every((g,i)=>g.rank===i+1&&g.references.every(x=>x.currentSourceAdmissionEstablished===false&&x.sourceRequestsAuthorized===false&&x.currentAccessibility===null)),'Source backlog authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 // Python's canonical representation is UTF-8 with ensure_ascii=True; escape
 // non-ASCII string code units equivalently before verifying the identity.
 const {reportId,...body}=r,encoded=canonical(body).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded)))===reportId,'Source operations hash mismatch');
 const {projectionId,...macroBody}=m,macroEncoded=canonical(macroBody).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(macroEncoded)))===projectionId,'BoC projection hash mismatch');
 return {...r,visibleHeldSources:r.heldSources.filter(x=>x.availableByDate<=opts.cutoff),visibleQualifiedSources:r.qualifiedSources.filter(x=>x.availableByDate<=opts.cutoff)};
}
export async function loadAutonomousExperiment(opts){
 const r=isStatic()?(await publishedContext()).autonomousExperiment:
   await fetch(new URL('api/autonomous-experiment',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Local autonomous experiment unavailable');return x.json();});
 check(r?.schemaVersion==='public-autonomous-experiment-v1'&&r.classification==='autonomous_experiment_not_actual_municipal_government'&&r.profile?.classification==='explicit_synthetic_experiment_parameters','Autonomous experiment identity mismatch');
 check(r.actualOutcomes===null&&Array.isArray(r.actualLedgerPostings)&&r.actualLedgerPostings.length===0&&r.realWorldActionAllowed===false&&r.empiricalModelValidated===false&&r.privateHistoryPublished===false&&r.persisted===false&&r.decision.actualDecisionAdopted===false&&r.decision.routineHumanReviewRequired===false&&r.collectionAuthorized===false&&r.operationalSchedulingAuthorized===false,'Autonomous experiment authority boundary mismatch');
 check(/^[a-f0-9]{64}$/.test(r.recordId)&&/^[a-f0-9]{64}$/.test(r.snapshotId)&&r.cutoff<=opts.cutoff&&r.profile.cutoff===r.cutoff,'Experiment unavailable at selected cutoff');
 check(r.checks.portfoliosEvaluated===27&&r.portfolios.length===27&&r.checks.eligiblePortfolios===r.portfolios.filter(x=>x.eligible).length,'Incomplete autonomous portfolio enumeration');
 check(Array.isArray(r.evidence)&&r.evidence.length===7&&new Set(r.evidence.map(x=>x.artifactPath)).size===7,'Incomplete experiment evidence references');
 for(const pin of r.evidence){
  const e=CATALOG.find(x=>x.path===pin.artifactPath);check(e,'Experiment evidence not in public registry');
  const d=await loadEvidence(e.id,opts);
  check(pin.artifactSha256===d.artifactSha256&&pin.receiptSha256===d.receiptSha256&&pin.reviewId===d.receipt.evidenceId,'Autonomous experiment evidence mismatch');
 }
 check(r.decision.simulatedDecisionAdopted?(r.decision.status==='simulated_implemented'&&r.selection!==null&&r.outcomes!==null):(r.decision.status==='simulated_deferred'&&r.selection===null&&r.outcomes===null),'Simulation status mismatch');
 return r;
}
export async function loadCitywideExperiment(opts,first){
 const r=isStatic()?(await publishedContext()).citywideExperiment:
   await fetch(new URL('api/citywide-experiment',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Citywide experiment unavailable');return x.json();});
 check(r?.schemaVersion==='public-citywide-experiment-v1'&&r.classification==='synthetic_citywide_portfolio_not_actual_government'&&r.baselineDecisionId===first.recordId&&r.snapshotId===first.snapshotId&&r.cutoff===first.cutoff&&r.cutoff<=opts.cutoff,'Citywide model identity mismatch');
 check(r.actualOutcomes===null&&r.actualLedgerPostings.length===0&&r.realWorldActionAllowed===false&&r.empiricalModelValidated===false&&r.collectionAuthorized===false&&r.privateHistoryPublished===false&&r.persisted===false,'Citywide authority boundary mismatch');
 const domains=['works','mobility','planning','economy','safety','wellbeing','environment','water','culture','procurement'];
 check(r.programDomains.join(',')===domains.join(',')&&r.oversightDomains.join(',')==='treasury,governance,audit,science'&&Object.keys(r.worlds).sort().join(',')==='integrated,realistic','Citywide domain scope mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {citywideId,...body}=r;const raw=canonical(body);
 check(/^[\x00-\x7f]*$/.test(raw)&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===citywideId,'Citywide projection hash mismatch');
 for(const [mode,w] of Object.entries(r.worlds)){
  check(w.mode===mode&&w.portfoliosEvaluated===59049&&Number.isInteger(w.eligiblePortfolios)&&w.eligiblePortfolios>=0&&w.eligiblePortfolios<=59049&&w.actualDecisionAdopted===false&&w.routineHumanReviewRequired===false,'Invalid citywide world');
  const b=w.budget;check(b.assumedEnvelopeCents===r.profile.budgetCents&&b.allocatedCents+b.unallocatedReservedCents===b.reservedCents&&b.reservedCents+b.unassignedCents===b.assumedEnvelopeCents&&Object.values(b).every(x=>Number.isSafeInteger(x)&&x>=0),'Citywide budget mismatch');
  if(w.status==='simulated_deferred'){check(w.selected===null&&w.simulatedLedger.length===0&&w.eligiblePortfolios===0&&b.allocatedCents===0,'Invalid deferred portfolio');continue;}
  check(w.status==='simulated_implemented'&&w.eligiblePortfolios>0&&w.selected.map(x=>x.domain).join(',')===domains.join(',')&&w.selected.every(x=>x.eligible===true&&Number.isSafeInteger(x.completed)&&Number.isSafeInteger(x.attempts)&&x.completed>=0&&x.completed<=x.attempts&&Number.isSafeInteger(x.attainmentBp)&&x.attainmentBp>=0&&x.attainmentBp<=10000&&x.attainmentBp===(x.modeledNeed?Math.floor(Math.min(x.completed,x.modeledNeed)*10000/x.modeledNeed):0)),'Citywide program mismatch');
  const sum=(rows,k)=>rows.reduce((n,x)=>n+x[k],0);
  check(sum(w.selected,'reservedCents')===b.reservedCents&&sum(w.selected,'allocatedCents')===b.allocatedCents&&sum(w.simulatedLedger,'allocatedCents')===b.allocatedCents&&w.simulatedLedger.every(x=>x.world==='simulation'&&x.currency==='CAD'),'Citywide allocation mismatch');
  for(const [pool,v] of Object.entries(w.resources))check(v.capacity===r.profile.resourceCapacities[pool]&&Number.isSafeInteger(v.capacity)&&v.demand===w.selected.reduce((n,x)=>n+x.resourceDemands[pool],0)&&v.demand<=v.capacity,'Citywide resource mismatch');
  check(w.objective.weightedAttainment===w.selected.reduce((n,x)=>n+x.attainmentBp*r.profile.weights[x.domain],0)&&w.objective.denominator===10000*Object.values(r.profile.weights).reduce((a,b)=>a+b,0),'Citywide objective mismatch');
 }
 return r;
}
export async function loadCitywideFrontier(opts,citywide){
 const r=isStatic()?(await publishedContext()).citywideFrontier:
   await fetch(new URL('api/citywide-frontier',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Citywide frontier unavailable');return x.json();});
 check(r?.schemaVersion==='public-citywide-frontier-v1'&&r.classification==='synthetic_program_balance_not_actual_policy_or_geographic_equity'&&r.citywideId===citywide.citywideId&&r.baselineDecisionId===citywide.baselineDecisionId&&r.snapshotId===citywide.snapshotId&&r.cutoff===citywide.cutoff&&r.cutoff<=opts.cutoff,'Frontier identity mismatch');
 check(r.routineHumanReviewRequired===false&&r.actualOutcomes===null&&r.actualLedgerPostings.length===0&&r.realWorldActionAllowed===false&&r.empiricalModelValidated===false&&r.geographicFairnessMeasured===false&&r.persisted===false,'Frontier scope mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {frontierId,...body}=r,encoded=canonical(body);
 check(/^[\x00-\x7f]*$/.test(encoded)&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded)))===frontierId&&canonical(r.baseline)===canonical(citywide),'Frontier baseline or hash mismatch');
 check(Object.keys(r.worlds).sort().join(',')==='integrated,realistic','Frontier world scope mismatch');
 const p=citywide.profile;
 const sums=(a,k)=>a.reduce((n,x)=>n+x[k],0);
 function selection(v){
  check(v.selected.map(x=>x.domain).join(',')===citywide.programDomains.join(',')&&v.selected.every(x=>x.eligible===true),'Frontier program scope mismatch');
  const a=v.selected,bp=a.filter(x=>x.modeledNeed>0).map(x=>x.attainmentBp);
  check(a.every(x=>x.attainmentBp===(x.modeledNeed?Math.floor(Math.min(x.completed,x.modeledNeed)*10000/x.modeledNeed):0)&&Number.isSafeInteger(x.completed)&&x.completed>=0&&x.completed<=x.attempts),'Frontier outcome mismatch');
  check(v.minimumPositiveNeedAttainmentBp===(bp.length?Math.min(...bp):null)&&v.unservedPositiveNeedDomains===bp.filter(x=>x===0).length&&v.positiveNeedDomains===bp.length&&v.housingCompletions===a.find(x=>x.domain==='planning').completed,'Frontier balance mismatch');
  check(v.weightedAttainment===a.reduce((n,x)=>n+x.attainmentBp*p.weights[x.domain],0)&&v.reservedCents===sums(a,'reservedCents')&&v.allocatedCents===sums(a,'allocatedCents')&&v.allocatedCents<=v.reservedCents&&v.reservedCents<=p.budgetCents,'Frontier objective or budget mismatch');
  for(const [pool,cap] of Object.entries(p.resourceCapacities))check(Number.isSafeInteger(cap)&&v.resources[pool]===a.reduce((n,x)=>n+x.resourceDemands[pool],0)&&v.resources[pool]<=cap,'Frontier resource mismatch');
 }
 for(const [mode,w] of Object.entries(r.worlds)){
  const baseline=citywide.worlds[mode];check(w.mode===mode&&w.portfoliosEvaluated===59049&&w.eligiblePortfolios===baseline.eligiblePortfolios&&w.objectiveDenominator===baseline.objective.denominator,'Frontier search identity mismatch');
  if(!w.eligiblePortfolios){check(w.weightedOptimum===null&&w.balancedOptimum===null&&w.housingFloors.every(x=>x.best===null&&x.eligiblePortfolios===0),'Deferred frontier mismatch');continue;}
  selection(w.weightedOptimum);selection(w.balancedOptimum);
  check(canonical(w.weightedOptimum.selected)===canonical(baseline.selected)&&w.weightedOptimum.weightedAttainment===baseline.objective.weightedAttainment&&w.balancedOptimum.weightedAttainment<=w.weightedOptimum.weightedAttainment&&w.weightedAttainmentLossForBalance===w.weightedOptimum.weightedAttainment-w.balancedOptimum.weightedAttainment,'Frontier weighted optimum mismatch');
  check(w.balancedOptimum.minimumPositiveNeedAttainmentBp>=w.weightedOptimum.minimumPositiveNeedAttainmentBp,'Balanced minimum mismatch');
  let previous=-1,priorCount=w.eligiblePortfolios;
  for(const f of w.housingFloors){check(Number.isSafeInteger(f.minimumHousingCompletions)&&f.minimumHousingCompletions>previous&&f.eligiblePortfolios<=priorCount&&f.eligiblePortfolios>=0,'Housing floor sequence mismatch');
   if(f.best){selection(f.best);check(f.eligiblePortfolios>0&&f.best.housingCompletions>=f.minimumHousingCompletions&&f.weightedAttainmentLoss===w.weightedOptimum.weightedAttainment-f.best.weightedAttainment&&f.weightedAttainmentLoss>=0,'Housing floor optimum mismatch');}
   else check(f.eligiblePortfolios===0&&f.weightedAttainmentLoss===null,'Infeasible housing floor mismatch');
   previous=f.minimumHousingCompletions;priorCount=f.eligiblePortfolios;
  }
  check(w.housingFloors[0].minimumHousingCompletions===0&&w.housingFloors[0].eligiblePortfolios===w.eligiblePortfolios&&canonical(w.housingFloors[0].best)===canonical(w.weightedOptimum),'Zero-floor parity mismatch');
 }
 return r;
}
export async function loadCitywideTrajectory(opts,citywide,frontier){
 const r=isStatic()?(await publishedContext()).citywideTrajectory:
   await fetch(new URL('api/citywide-trajectory',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Citywide trajectories unavailable');return x.json();});
 check(r?.schemaVersion==='public-citywide-trajectory-v1'&&r.classification==='synthetic_citywide_trajectories_not_actual_government'&&r.citywideId===citywide.citywideId&&r.frontierId===frontier.frontierId&&r.snapshotId===citywide.snapshotId&&r.baselineDecisionId===citywide.baselineDecisionId&&r.cutoff===citywide.cutoff&&r.cutoff<=opts.cutoff,'Citywide trajectory identity mismatch');
 check(r.actualOutcomes===null&&r.actualLedgerPostings.length===0&&r.realWorldActionAllowed===false&&r.empiricalModelValidated===false&&r.geographicFairnessMeasured===false&&r.persisted===false&&r.routineHumanReviewRequired===false,'Citywide trajectory boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const identity=async v=>{const s=canonical(v);check(/^[\x00-\x7f]*$/.test(s),'Non-ASCII trajectory identity');return hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)));};
 const {trajectoryId,...body}=r;check(await identity(body)===trajectoryId&&canonical(r.baseline)===canonical(citywide),'Citywide trajectory hash or baseline mismatch');
 const t=r.transitionParameters,n=t.periods,domains=citywide.programDomains,extra=domains.slice(3),names=['realistic_weighted','realistic_balanced','integrated_weighted','integrated_balanced','no_additional_program'];
 check(Number.isInteger(n)&&n>=1&&n<=25&&Object.keys(r.worlds).sort().join(',')===names.slice().sort().join(',')&&r.checks.portfoliosEvaluated===4*n*59049,'Incomplete citywide trajectory worlds');
 check(canonical(r.initialState.core)===canonical(citywide.initialCoreState)&&extra.every(d=>r.initialState.supplemental[d]===citywide.profile.programs[d].need),'Initial stock mismatch');
 for(const name of names){
  const w=r.worlds[name],comparator=name==='no_additional_program',mode=name.startsWith('integrated')?'integrated':'realistic',rule=comparator?'no_program':name.split('_')[1];
  check(w.mode===mode&&w.rule===rule&&w.periods.length===n,'Trajectory policy rule mismatch');
  let prior=r.initialState,previous=null,spent=0,envelope=0,housing=0;const totals=Object.fromEntries(domains.map(d=>[d,0])),entrants=Object.fromEntries(extra.map(d=>[d,0]));
  for(const [i,x] of w.periods.entries()){
   const {periodId,...period}=x;check(x.world===name&&x.period===i+1&&x.previousPeriodId===(previous?.periodId??null)&&x.startInclusive===(previous?.endExclusive??citywide.window.startInclusive)&&await identity(period)===periodId,'Broken citywide period chain');
   const a=x.openingState,b=x.closingState,z=x.exogenous,k=x.programs,budget=x.budget;
   check(z.housingEntrants===(i?t.annualHousingEntrants:0)&&z.transitOnTimeLoss===(i?Math.min(prior.core.transitOnTime,t.annualTransitOnTimeLoss):0)&&extra.every(d=>z.supplementalEntrants[d]===(i?t.annualSupplementalEntrants[d]:0)),'Exogenous trajectory mismatch');
   check(a.core.facilityRemaining===prior.core.facilityRemaining&&a.core.housingEligible===prior.core.housingEligible+z.housingEntrants&&a.core.transitOnTime===prior.core.transitOnTime-z.transitOnTimeLoss&&extra.every(d=>a.supplemental[d]===prior.supplemental[d]+z.supplementalEntrants[d]),'Opening modeled state mismatch');
   check(Object.keys(k).sort().join(',')===domains.slice().sort().join(',')&&Object.values(k).every(v=>['no_additional_work','no_additional_program','half_envelope','full_envelope'].includes(v.alternative)&&['modeledNeed','attempts','completed','attainmentBp','reservedCents','allocatedCents'].every(field=>Number.isSafeInteger(v[field])&&v[field]>=0)&&v.completed<=v.attempts&&v.allocatedCents<=v.reservedCents&&v.attainmentBp===(v.modeledNeed?Math.floor(Math.min(v.completed,v.modeledNeed)*10000/v.modeledNeed):0)),'Modeled program arithmetic mismatch');
   const target=Math.ceil(citywide.coreProfile.mobility.targetBasisPoints*citywide.coreProfile.mobility.observations/10000);
   check(k.works.modeledNeed===a.core.facilityRemaining&&k.mobility.modeledNeed===Math.max(0,target-a.core.transitOnTime)&&k.planning.modeledNeed===a.core.housingEligible&&extra.every(d=>k[d].modeledNeed===a.supplemental[d]),'Program need mismatch');
   check(b.core.facilityRemaining===a.core.facilityRemaining-k.works.completed&&b.core.housingEligible===a.core.housingEligible-k.planning.completed&&b.core.transitOnTime===a.core.transitOnTime+k.mobility.completed&&b.core.transitOnTime<=citywide.coreProfile.mobility.observations&&extra.every(d=>b.supplemental[d]===a.supplemental[d]-k[d].completed)&&Object.values(b.core).concat(Object.values(b.supplemental)).every(v=>Number.isSafeInteger(v)&&v>=0),'Closing modeled stock mismatch');
   check(budget.annualEnvelopeCents===citywide.profile.budgetCents&&budget.allocatedCents===Object.values(k).reduce((sum,v)=>sum+v.allocatedCents,0)&&budget.reservedCents===Object.values(k).reduce((sum,v)=>sum+v.reservedCents,0)&&budget.allocatedCents+budget.unallocatedReservedCents===budget.reservedCents&&budget.reservedCents+budget.unassignedCents===budget.annualEnvelopeCents&&Object.values(budget).every(v=>Number.isSafeInteger(v)&&v>=0),'Annual citywide budget mismatch');
   for(const [pool,cap] of Object.entries(citywide.profile.resourceCapacities))check(x.resources[pool]===Object.values(k).reduce((sum,v)=>sum+v.resourceDemands[pool],0)&&(x.status==='simulated_implemented'?Number.isSafeInteger(cap)&&x.resources[pool]<=cap:x.resources[pool]===0),'Annual resource mismatch');
   const positive=Object.values(k).filter(v=>v.modeledNeed>0);
   check(x.weightedAttainment===domains.reduce((sum,d)=>sum+k[d].attainmentBp*citywide.profile.weights[d],0)&&x.minimumPositiveNeedAttainmentBp===(positive.length?Math.min(...positive.map(v=>v.attainmentBp)):null)&&x.unservedPositiveNeedDomains===positive.filter(v=>v.attainmentBp===0).length,'Annual objective mismatch');
   check(comparator?x.evaluated===0&&x.eligible===null&&x.status==='no_program_comparator':x.evaluated===59049&&Number.isInteger(x.eligible)&&x.eligible>=0&&x.eligible<=59049&&x.status===(x.eligible?'simulated_implemented':'simulated_deferred'),'Annual adoption mismatch');
   if(x.status!=='simulated_implemented')check(budget.allocatedCents===0&&budget.reservedCents===0&&Object.values(k).every(v=>v.completed===0),'Deferred action prohibited');
   if(!i&&!comparator){const first=frontier.worlds[mode][rule+'Optimum'];if(first){for(const row of first.selected)check(Object.keys(k[row.domain]).every(key=>canonical(k[row.domain][key])===canonical(row[key])),'First-year policy parity mismatch');}else check(x.status==='simulated_deferred','First-year deferral mismatch');}
   for(const d of domains)totals[d]+=k[d].completed;
   for(const d of extra)entrants[d]+=z.supplementalEntrants[d];
   housing+=z.housingEntrants;spent+=budget.allocatedCents;envelope+=budget.annualEnvelopeCents;
   check(canonical(x.cumulativeCompleted)===canonical(totals)&&canonical(x.cumulativeEntrants)===canonical({housing,supplemental:entrants}),'Cumulative modeled state mismatch');
   const summary=w.horizonSummaries.find(s=>s.periods===i+1);
   if(summary)check(summary.endExclusive===x.endExclusive&&canonical(summary.closingState)===canonical(b)&&canonical(summary.completed)===canonical(totals)&&canonical(summary.entrants)===canonical(x.cumulativeEntrants)&&summary.allocatedCents===spent&&summary.envelopeCents===envelope,'Horizon summary mismatch');
   prior=b;previous=x;
  }
  const expected=[...new Set([1,5,10,25].filter(x=>x<=n).concat(n))].sort((a,b)=>a-b);
  check(w.head===previous.periodId&&canonical(w.horizonSummaries.map(x=>x.periods))===canonical(expected),'Citywide horizon coverage mismatch');
 }
 return r;
}
export async function loadLongitudinalExperiment(opts,first){
 const r=isStatic()?(await publishedContext()).longitudinalExperiment:
   await fetch(new URL('api/longitudinal-experiment',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Local longitudinal experiment unavailable');return x.json();});
 check(r?.schemaVersion==='public-longitudinal-experiment-v1'&&r.classification==='synthetic_longitudinal_experiment_not_actual_government','Longitudinal identity mismatch');
 check(r.baselineDecisionId===first.recordId&&r.snapshotId===first.snapshotId&&r.cutoff===first.cutoff&&r.cutoff<=opts.cutoff&&r.actualOutcomes===null&&r.actualLedgerPostings.length===0&&r.realWorldActionAllowed===false&&r.empiricalModelValidated===false&&r.collectionAuthorized===false&&r.privateHistoryPublished===false&&r.persisted===false,'Longitudinal evidence or authority boundary mismatch');
 const n=r.transitionParameters.periods;check(Number.isInteger(n)&&n>=1&&n<=20&&Object.keys(r.worlds).sort().join(',')==='adaptive,fixed,no_additional_program'&&r.checks.firstPeriodAll27Matched===true&&r.checks.portfoliosEvaluated===81*n,'Incomplete trajectory population');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const identity=async v=>{const s=canonical(v);check(/^[\x00-\x7f]*$/.test(s),'Non-ASCII synthetic canonical projection');return hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)));};
 const {trajectoryId,...body}=r;check(await identity(body)===trajectoryId,'Trajectory hash mismatch');
 for(const [name,w] of Object.entries(r.worlds)){
  check(w.periods.length===n,'Trajectory period count mismatch');
  let previous=null;
  for(const [i,x] of w.periods.entries()){
   const {periodId,...period}=x;
   check(period.world===name&&period.period===i+1&&period.previousPeriodId===(previous?.periodId??null)&&(!previous||previous.endExclusive===period.startInclusive)&&await identity(period)===periodId,'Broken trajectory chain');
   previous=x;
  }
  check(w.head===previous.periodId,'Trajectory head mismatch');
 }
 return r;
}
export async function loadPublishedTransfer(opts){
 check(isStatic(),'Public transfer report requires built workbench');
 const c=await publishedContext(),r=c.transferReport;
 check(opts.cutoff>='2026-10-29'&&r.status==='historical_context_replayed'&&r.realWorldActionAllowed===false&&r.currentHrmAllocation===null&&r.actualLedgerPostings.length===0,'Historical report unavailable at cutoff');
 for(const id of ['federal-transfers','transfer-links','province-budget']){
  const d=await loadEvidence(id,opts),p=r.evidence[d.entry.path];
  check(p&&p.sha256===d.artifactSha256&&p.receiptSha256===d.receiptSha256&&p.reviewId===d.receipt.evidenceId,'Public transfer report evidence mismatch');
 }
 return {...r,selectedEvidenceCutoff:opts.cutoff,execution:'build_time_replay_of_retained_evidence'};
}
export async function loadResearch(path,opts={}){
 if(isStatic()){
  const c=await publishedContext();
  if(path==='government/source-map.json')return c.map;
  if(path==='government/authority.json')return c.authority;
  throw Error('Unadmitted research is not a public asset');
 }
 const p=RESEARCH_FILES[path];check(p,'Unknown research artifact');
 const v=await exact(path,p.blob,p.size,opts);return v.json;
}
export async function loadResponsibilityIndex(opts={}){
 const [map,sources,authority]=await Promise.all([loadResearch('government/source-map.json',opts),loadEvidence('sources',opts),loadResearch('government/authority.json',opts)]);
 const refs=sources.bundle.references;
 check(refs.length===139&&map.mapping.length===139&&Object.keys(map.departments).length===14&&map.collections.length===26&&map.mapping.every((r,i)=>r.id===refs[i].id&&r.originalURL===refs[i].officialURL&&r.title===refs[i].titleAsInventory),'Retained responsibility mapping mismatch');
 check(authority.realWorldActionAllowed===false&&authority.automaticDecisionApproval===false&&authority.roles.every(r=>r.canExecute===false),'Authority gate mismatch');
 return {map,authority};
}

export async function loadLibraryEvidence(opts){
 const r=isStatic()?(await publishedContext()).libraryServiceEvidence:
   await fetch(new URL('api/library-service-evidence',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Library evidence unavailable');return x.json();});
 check(r?.schemaVersion==='public-library-service-context-v1'&&r.classification==='cross_reported_historical_service_counts_not_raw_capture'&&r.departmentId==='culture'&&r.entityId==='halifax-public-libraries-system'&&dateString(r.availableByDate)&&r.availableByDate<=opts.cutoff,'Library context unavailable at selected cutoff');
 check(r.factCount===5&&r.facts.length===5&&new Set(r.facts.map(x=>x.id)).size===5&&r.facts.every(x=>Number.isSafeInteger(x.value)&&x.value>0&&x.knownOn===r.availableByDate&&x.currentStatusVerified===false&&x.period.start==='2024-04-01'&&x.period.endInclusive==='2025-03-31')&&r.sourceReportsAgree===true&&r.independentMeasurementCorroboration===false&&r.originalSourceBytesRetained===false&&r.originalSourceSha256===null&&r.currentServiceDemand===null&&r.currentCapacity===null&&r.districtAllocation===null&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false&&r.accessObservation.retryAllowed===false,'Library evidence boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...b}=r;check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(b))))===projectionId,'Library evidence projection mismatch');
 return r;
}

export async function loadReportedEntities(opts){
 const r=isStatic()?(await publishedContext()).reportedEntityContext:
   await fetch(new URL('api/reported-entities',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Reported entity context unavailable');return x.json();});
 check(r?.schemaVersion==='public-reported-entity-context-v1'&&r.classification==='historical_reported_entity_context_not_current_conditions'&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.realWorldActionAllowed===false&&r.collectionAuthorized===false,'Reported entity context boundary mismatch');
 const p=r.record.proposal;
 check(p.schemaVersion==='reported-entity-context-v1'&&dateString(p.cutoff)&&p.cutoff<=opts.cutoff&&p.currentCityConditions===null&&p.currentFinancialPosition===null&&p.currentServiceDemand===null&&p.modelAdmissionAllowed===false&&p.realWorldActionAllowed===false&&p.collectionAuthorized===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false,'Reported entity context unavailable at selected cutoff');
 const canon=v=>Array.isArray(v)?'['+v.map(canon).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canon(v[k])).join(',')+'}':JSON.stringify(v);
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canon(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0')))));
 const {projectionId,...b}=r;
 check(await hash(b)===projectionId&&await hash(p)===r.record.id,'Reported entity identity mismatch');
 check(p.entities.length===p.entityCount&&p.facts.length===p.factCount&&p.sources.length===p.sourceCount&&new Set(p.entities.map(x=>x.id)).size===p.entityCount&&new Set(p.facts.map(x=>x.id)).size===p.factCount&&new Set(p.sources.map(x=>x.id)).size===p.sourceCount&&p.entities.every(x=>x.districtId===null&&x.geometry===null&&x.currentStatusVerified===false&&p.sources.some(s=>s.id===x.sourceId&&s.entityId===x.id))&&p.sources.every(s=>s.originalSourceBytesRetained===false&&s.modelAdmissionAllowed===false&&s.knownOn<=p.cutoff&&s.knownOn<=opts.cutoff)&&p.facts.every(f=>p.entities.some(x=>x.id===f.entityId&&x.sourceId===f.sourceId)&&p.sources.some(s=>s.id===f.sourceId&&s.knownOn===f.knownOn)&&Number.isSafeInteger(f.value)&&f.value>0&&dateString(f.validFrom)&&dateString(f.validThrough)&&dateString(f.knownOn)&&f.validFrom<=f.validThrough&&f.validThrough<f.knownOn&&f.knownOn<=opts.cutoff&&typeof f.isReportedTotal==='boolean'&&f.currentStatusVerified===false),'Reported entity fact bindings invalid');
 return r;
}

export async function loadHousingSpaContext(opts){
 const r=isStatic()?(await publishedContext()).housingSpaContext:
   await fetch(new URL('api/housing-spa-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Housing programme evidence unavailable');return x.json();});
 check(r?.schemaVersion==='public-housing-spa-context-v1'&&dateString(r.availableByDate)&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Housing programme evidence unavailable at selected cutoff');
 const p=r.record.proposal;
 check(p.schemaVersion==='reported-housing-spa-context-v1'&&p.cutoff===r.availableByDate&&p.authorityPerimeter==='nova-scotia'&&p.currentHousingStock===null&&p.currentHousingNeed===null&&p.completedUnitsAlone===null&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false&&p.source.originalSourceBytesRetained===false&&p.source.independentMeasurementCorroboration===false,'Housing programme context boundary mismatch');
 check(p.factCount===6&&p.facts.length===6&&new Set(p.facts.map(f=>f.id)).size===6&&p.facts.every(f=>Number.isSafeInteger(f.value)&&f.value>0&&f.referenceDate==='2026-06-30'&&f.knownOn===r.availableByDate&&['exact_as_reported','strict_lower_bound','conservative_lower_bound'].includes(f.qualifier))&&p.combinedStageReporting.resolved===false,'Housing programme factual boundary mismatch');
 const canon=v=>Array.isArray(v)?'['+v.map(canon).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canon(v[k])).join(',')+'}':JSON.stringify(v);
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canon(v))));
 const {projectionId,...body}=r;
 check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Housing programme context identity mismatch');
 return r;
}

export async function loadBudgetApprovalContext(opts){
 const r=isStatic()?(await publishedContext()).budgetApprovalContext:
   await fetch(new URL('api/budget-approval-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Reported budget approval unavailable');return x.json();});
 check(r?.schemaVersion==='public-hrm-budget-approval-context-v1'&&dateString(r.availableByDate)&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Reported budget approval unavailable at selected cutoff');
 const p=r.record.proposal;
 check(p.schemaVersion==='reported-hrm-budget-approval-context-v1'&&p.classification==='reported_original_budget_approval_not_actual_expenditure'&&p.cutoff===r.availableByDate&&p.authorityPerimeter==='hrm'&&p.stage==='original_approval_as_reported'&&p.fiscalLabel==='2026/27'&&p.decisionDate==='2026-03-31'&&p.currencyCode===null&&p.sourceCurrencySymbol==='$'&&p.exactLegalResolutionVerified===false&&p.currentAmendedBudget===null&&p.actualExpenditure===null&&p.currentFinancialPosition===null&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false&&p.source.originalSourceBytesRetained===false&&p.source.broadReuseLicenceEstablished===false,'Reported budget approval boundary mismatch');
 const expected=[['operating-budget','1.45','billion','rounded_as_reported'],['capital-budget','316.7','million','rounded_as_reported'],['municipal-average-tax-bill-change','9.5','percent','reported_average_not_individual'],['votes-for','14','votes','as_reported'],['votes-against','3','votes','as_reported']];
 const sources=p.source.sources;
 check(p.factCount===5&&p.facts.length===5&&sources.length===3&&new Set(sources.map(x=>x.id)).size===3&&new Set(p.facts.map(f=>f.id)).size===5&&p.facts.every((f,i)=>[f.measure,f.displayedValue,f.unit,f.qualifier].join('|')===expected[i].join('|')&&f.knownOn===r.availableByDate&&f.sourceIds.length===2&&new Set(f.sourceIds).size===2&&f.sourceIds.every(id=>sources.some(s=>s.id===id))),'Reported budget fact identity mismatch');
 const canon=v=>Array.isArray(v)?'['+v.map(canon).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canon(v[k])).join(',')+'}':JSON.stringify(v);
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canon(v))));
 const {projectionId,...body}=r;
 check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Reported budget approval context identity mismatch');
 return r;
}

export async function loadCommunityWellbeingContext(opts){
 const r=isStatic()?(await publishedContext()).communityWellbeingContext:
   await fetch(new URL('api/community-wellbeing-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Reported community evidence unavailable');return x.json();});
 check(r?.schemaVersion==='public-community-wellbeing-context-v1'&&dateString(r.availableByDate)&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Reported community evidence unavailable at selected cutoff');
 const p=r.record.proposal;
 check(p.schemaVersion==='reported-community-wellbeing-context-v1'&&p.classification==='reported_survey_and_affordability_context_not_current_population'&&p.cutoff===r.availableByDate&&p.publisher==='Halifax Partnership'&&p.surveyProvider==='MQO Research'&&p.officialGeographicBoundaryVerified===false&&p.currentPopulationWellbeing===null&&p.currentHousingNeed===null&&p.currentHousingAffordability===null&&p.sampleSizeVerified===false&&p.confidenceIntervalsVerified===false&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false&&p.source.originalSourceBytesRetained===false&&p.source.broadReuseLicenceEstablished===false&&p.source.independentMeasurementCorroboration===false,'Community evidence boundary mismatch');
 const expected=[['low-life-satisfaction',2022,144],['low-life-satisfaction',2023,128],['low-life-satisfaction',2024,221],['low-life-satisfaction',2025,191],['low-life-satisfaction',2026,199],['high-life-satisfaction',2025,628],['high-life-satisfaction',2026,589],['mean-life-satisfaction',2025,66],['mean-life-satisfaction',2026,64],['average-rent-income-ratio',2024,306],['average-rent-income-ratio',2025,314]];
 const units={'low-life-satisfaction':'percent_of_survey_respondents','high-life-satisfaction':'percent_of_survey_respondents','mean-life-satisfaction':'score_out_of_ten','average-rent-income-ratio':'percent_of_average_after_tax_household_income'};
 check(p.factCount===11&&p.facts.length===11&&new Set(p.facts.map(f=>f.id)).size===11&&p.source.sources.length===3&&p.facts.every((f,i)=>[f.measure,f.year,f.tenths].join('|')===expected[i].join('|')&&f.unit===units[f.measure]&&f.knownOn===r.availableByDate&&f.sourceIds.length>0&&new Set(f.sourceIds).size===f.sourceIds.length&&f.sourceIds.every(id=>p.source.sources.some(x=>x.id===id))),'Community fact identity mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;
 check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Community context identity mismatch');
 return r;
}

export async function loadHomelessnessCountContext(opts){
 const r=isStatic()?(await publishedContext()).homelessnessCountContext:
   await fetch(new URL('api/homelessness-count-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Historical homelessness counts unavailable');return x.json();});
 check(r?.schemaVersion==='public-homelessness-count-context-v1'&&dateString(r.availableByDate)&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Historical homelessness counts unavailable at selected cutoff');
 const p=r.record.proposal;
 check(p.schemaVersion==='reported-homelessness-count-context-v1'&&p.classification==='reported_minimum_single_night_homelessness_enumeration'&&p.cutoff===r.availableByDate&&p.publisher==='Affordable Housing Association of Nova Scotia'&&p.geography==='Halifax Regional Municipality as reported'&&p.officialGeographicBoundaryVerified===false&&p.currentHomelessnessPopulation===null&&p.currentHousingNeed===null&&p.enumerationCompletenessVerified===false&&p.methodComparabilityVerified===false&&p.districtAllocationVerified===false&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false&&p.source.originalSourceBytesRetained===false&&p.source.broadReuseLicenceEstablished===false&&p.source.independentMeasurementCorroboration===false,'Historical count scope mismatch');
 const expected=[[2022,null,586],[2024,'2024-11-25',1132],[2025,'2025-10-15',1150],[2026,'2026-10-14',1078]];
 const sources=[['ahans-2024'],['ahans-2024'],['ahans-2025','ahans-2026','citynews-2025'],['ahans-2026']];
 check(p.factCount===4&&p.facts.length===4&&new Set(p.facts.map(f=>f.id)).size===4&&p.source.sources.length===4&&new Set(p.source.sources.map(s=>s.id)).size===4&&p.facts.every((f,i)=>f.year===expected[i][0]&&f.countDate===expected[i][1]&&f.count===expected[i][2]&&f.unit==='people_counted'&&f.measure==='minimum_people_enumerated'&&f.knownOn===r.availableByDate&&JSON.stringify(f.sourceIds)===JSON.stringify(sources[i])&&f.sourceIds.every(id=>p.source.sources.some(s=>s.id===id))),'Historical count fact identity mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;
 check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Homelessness count identity mismatch');
 return r;
}

export async function loadSupportiveHousingContext(opts){
 const r=isStatic()?(await publishedContext()).supportiveHousingContext:
   await fetch(new URL('api/supportive-housing-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Supportive housing announcement unavailable');return x.json();});
 check(r?.schemaVersion==='public-supportive-housing-context-v1'&&r.availableByDate==='2026-12-02'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Supportive housing announcement unavailable at cutoff');
 const p=r.record.proposal;
 check(p.schemaVersion==='reported-supportive-housing-context-v1'&&p.classification==='reported_supportive_housing_opening_and_plan'&&p.cutoff===r.availableByDate&&p.publisher==='Government of Nova Scotia'&&p.geography==='Halifax as named in provincial announcement; HRM boundary unverified'&&p.officialGeographicBoundaryVerified===false&&p.currentStock===null&&p.currentOccupancy===null&&p.netStockIncrease===null&&p.currentHousingNeed===null&&p.localExpenditure===null&&p.districtAllocationVerified===false&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false&&p.source.originalSourceBytesRetained===false&&p.source.broadReuseLicenceEstablished===false&&p.source.independentMeasurementCorroboration===false,'Supportive housing scope mismatch');
 const expected=[['Adsum for Women and Children','2026-11','reported_opened',11],['YWCA Halifax','2026-12','planned_opening',5]];
 check(p.factCount===2&&p.facts.length===2&&new Set(p.facts.map(f=>f.id)).size===2&&p.source.sources.length===1&&p.source.sources[0].url==='https://news.novascotia.ca/en/2026/12/02/new-supportive-housing-units-opening-across-nova-scotia'&&p.source.sources[0].id==='ns-2026-12-02'&&p.source.sources[0].publishedOn===r.availableByDate&&p.facts.every((f,i)=>f.provider===expected[i][0]&&f.month===expected[i][1]&&f.stage===expected[i][2]&&f.units===expected[i][3]&&f.unit==='supportive_housing_units'&&f.measure===f.stage&&f.knownOn===r.availableByDate&&JSON.stringify(f.sourceIds)==='["ns-2026-12-02"]'),'Supportive housing fact identity mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;
 check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Supportive housing context identity mismatch');
 return r;
}

export async function loadMatchedAuthority(opts,real){
 const p=isStatic()?(await publishedContext()).matchedAuthority:await fetch(new URL('api/matched-authority',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Matched authority unavailable');return x.json();});
 const r=p?.result,canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(p?.schemaVersion==='public-matched-authority-v1'&&dateString(p.availableByDate)&&p.availableByDate<=opts.cutoff&&p.periodSemanticReplayPassed===true&&r?.sourceProjectionId===real.projectionId&&r.realisticCampaignId===real.campaignId&&r.integratedCampaignId!==r.realisticCampaignId,'Matched authority scope or cutoff mismatch');
 check(r.actualOutcomes===null&&r.actualLedgerPostings.length===0&&r.realWorldActionAllowed===false&&r.empiricalModelValidated===false&&r.scheduledCycleExecutionEstablished===false&&r.collectionAuthorized===false&&r.privateDatabaseExported===false&&r.privateRecordCount===8&&r.periods.length===3,'Matched authority boundary mismatch');
 const {projectionId,...body}=p,hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(v))));
 check(await hash(body)===projectionId&&await hash(r)===p.resultId,'Matched receipt hash mismatch');
 check(r.periods.every((x,i)=>x.period===i+1&&x.realisticPeriodId===real.periods[i].periodId&&canonical(x.window)===canonical(real.periods[i].window)&&canonical(x.realisticClosingState)===canonical(real.periods[i].closingState)&&canonical(x.realisticSimulatedBudget)===canonical(real.periods[i].simulatedBudget)),'Matched realistic history mismatch');
 return p;
}

export async function loadLinkedGovernment(opts,matched){
 const p=isStatic()?(await publishedContext()).linkedGovernment:await fetch(new URL('api/linked-government',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Linked government unavailable');return x.json();});
 const r=p?.result,canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0')))));
 check(p?.schemaVersion==='public-linked-government-v2'&&dateString(p.availableByDate)&&p.availableByDate<=opts.cutoff&&p.periodSemanticReplayPassed===true&&r?.matchedResultId===matched.resultId&&r.evidenceCutoff===p.availableByDate,'Linked scope or cutoff mismatch');
 check(r.actualOutcomes===null&&r.actualLedgerPostings.length===0&&r.realWorldActionAllowed===false&&r.empiricalModelValidated===false&&r.scheduledCycleExecutionEstablished===false&&r.collectionAuthorized===false&&r.privateDatabaseExported===false&&r.privateRecordCount===14&&r.periods.length===2,'Linked boundary mismatch');
 const {projectionId,...body}=p;check(await hash(body)===projectionId&&await hash(r)===p.resultId,'Linked receipt hash mismatch');
 const terminal=matched.result.periods[2];let prior={realistic:{recordId:terminal.realisticPeriodId,closingState:terminal.realisticClosingState,window:terminal.window},integrated:{recordId:terminal.integratedPeriodId,closingState:terminal.integratedClosingState,window:terminal.window}};
 for(const [i,row] of r.periods.entries()){check(row.period===i+4&&canonical(row.realistic.window)===canonical(row.integrated.window),'Linked period mismatch');for(const mode of ['realistic','integrated']){const x=row[mode],q=prior[mode];check(x.priorPeriodId===q.recordId&&canonical(x.openingState)===canonical(q.closingState)&&x.window.startInclusive===q.window.endExclusive,'Linked continuity mismatch');prior[mode]=x;}}
 const domains=['works','mobility','planning','economy','safety','wellbeing','environment','water','culture','procurement'],extra=domains.slice(3),nn=v=>Number.isSafeInteger(v)&&v>=0,same=(a,b)=>canonical(a)===canonical(b),id=v=>typeof v==='string'&&/^[a-f0-9]{64}$/.test(v);
 check(Array.isArray(p.periodDetails)&&p.periodDetails.length===r.periods.length,'Linked detailed coverage mismatch');
 for(const [i,row] of p.periodDetails.entries()){
  check(row.period===r.periods[i].period,'Linked detailed period mismatch');
  for(const mode of ['realistic','integrated']){
   const x=row[mode],summary=r.periods[i][mode],cfg=x.registeredAssumptions,a=x.openingState,b=x.closingState,prev=x.priorClosingState,z=x.exogenousChanges,k=x.programs,budget=x.simulatedBudget;
   check(x.period===row.period&&x.mode===mode&&x.periodId===summary.recordId&&x.priorPeriodId===summary.priorPeriodId&&id(x.snapshotId)&&id(x.agendaId)&&x.cutoff===r.evidenceCutoff&&same(x.window,summary.window)&&same(prev,summary.openingState)&&same(b,summary.closingState)&&same(budget,summary.budget)&&cfg.mode===mode&&cfg.transitionProfile.periods===5&&x.reassessAtSimulatedDate===x.window.endExclusive,'Linked detailed identity mismatch');
   check(x.actualEvidenceGates.actualPolicyEligible===false&&x.actualEvidenceGates.currentFinancialPosition===null&&x.actualEvidenceGates.currentHousingNeed===null&&x.actualEvidenceGates.currentDistrictGeometry===null&&x.decision.actualDecisionAdopted===false&&x.decision.simulatedDecisionAdopted===true&&x.decision.status==='simulated_implemented','Linked detailed authority mismatch');
   check(z.housingEntrants===cfg.transitionProfile.annualHousingEntrants&&z.transitOnTimeLoss===Math.min(prev.core.transitOnTime,cfg.transitionProfile.annualTransitOnTimeLoss)&&extra.every(d=>z.supplementalEntrants[d]===cfg.transitionProfile.annualSupplementalEntrants[d])&&a.core.facilityRemaining===prev.core.facilityRemaining&&a.core.housingEligible===prev.core.housingEligible+z.housingEntrants&&a.core.transitOnTime===prev.core.transitOnTime-z.transitOnTimeLoss&&extra.every(d=>a.supplemental[d]===prev.supplemental[d]+z.supplementalEntrants[d]),'Linked exogenous opening mismatch');
   check(Object.keys(k).sort().join(',')===domains.slice().sort().join(',')&&domains.every(d=>k[d].domain===d&&k[d].eligible===true&&['modeledNeed','attempts','completed','attainmentBp','reservedCents','allocatedCents'].every(f=>nn(k[d][f]))&&k[d].completed<=k[d].attempts&&k[d].allocatedCents<=k[d].reservedCents&&k[d].attainmentBp===(k[d].modeledNeed?Math.floor(Math.min(k[d].completed,k[d].modeledNeed)*10000/k[d].modeledNeed):0)),'Linked program mismatch');
   check(b.core.facilityRemaining===a.core.facilityRemaining-k.works.completed&&b.core.housingEligible===a.core.housingEligible-k.planning.completed&&b.core.transitOnTime===a.core.transitOnTime+k.mobility.completed&&b.core.transitOnTime<=cfg.coreProfile.mobility.observations&&extra.every(d=>b.supplemental[d]===a.supplemental[d]-k[d].completed)&&Object.values(b.core).concat(Object.values(b.supplemental)).every(nn),'Linked detailed stock mismatch');
   check(Object.values(budget).every(nn)&&budget.annualEnvelopeCents===cfg.citywideProfile.budgetCents&&budget.allocatedCents+budget.unallocatedReservedCents===budget.reservedCents&&budget.reservedCents+budget.unassignedCents===budget.annualEnvelopeCents&&domains.reduce((n,d)=>n+k[d].allocatedCents,0)===budget.allocatedCents&&domains.reduce((n,d)=>n+k[d].reservedCents,0)===budget.reservedCents&&x.simulatedLedger.reduce((n,q)=>n+q.cents,0)===budget.allocatedCents&&x.simulatedLedger.every(q=>q.world==='simulation'&&q.currency==='CAD'&&q.stage==='modeled_allocation'&&nn(q.cents)&&k[q.domain].allocatedCents===q.cents),'Linked detailed budget mismatch');
   for(const [pool,v] of Object.entries(x.resources))check(nn(v.capacity)&&nn(v.demand)&&v.capacity===cfg.citywideProfile.resourceCapacities[pool]&&v.demand===domains.reduce((n,d)=>n+k[d].resourceDemands[pool],0)&&v.demand<=v.capacity,'Linked resource mismatch');
   check(x.audit.budgetAndResourceConservation===true&&x.audit.stockConservation===true&&x.audit.exactSnapshotReproduced===true&&x.audit.frozenAgendaReproduced===true&&x.audit.externalIndependentReviewClaimed===false&&x.alternatives.balanced.selected===true&&x.alternatives.balanced.allocatedCents===budget.allocatedCents&&x.alternatives.weighted.selected===false&&x.alternatives.no_program.selected===false,'Linked detailed audit mismatch');
  }
 }
 return p;
}

export async function loadPlanningRequirementsContext(opts){
 const r=isStatic()?(await publishedContext()).planningRequirementsContext:
   await fetch(new URL('api/planning-requirements-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Reported planning requirements unavailable');return x.json();});
 check(r?.schemaVersion==='public-planning-requirements-context-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Reported planning requirements unavailable at cutoff');
 const p=r.record.proposal;
 check(p.schemaVersion==='reported-planning-requirements-context-v1'&&p.classification==='reported_planning_requirements_and_implementation_milestones'&&p.cutoff===r.availableByDate&&p.amendmentReference==='N.S. Reg. 256/2026'&&p.amendmentEffectiveAsReported==='2026-10-28'&&p.currentCompliance===null&&p.currentHousingStock===null&&p.currentHousingNeed===null&&p.currentMunicipalExpenditure===null&&p.officialGeographicBoundaryVerified===false&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false&&p.source.originalSourceBytesRetained===false&&p.source.broadReuseLicenceEstablished===false&&p.source.officialInstrumentBytesVerified===false,'Planning scope mismatch');
 const expected=[['residential-permissions','reported_requirement_deadline','2027-01-15'],['mass-timber','reported_requirement_deadline','2027-01-15'],['conservation-design','reported_requirement_deadline','2027-06-30'],['subdivision-connectivity','reported_requirement_deadline','2027-06-30'],['consultation','reported_consultation_closed','2026-11-30'],['council-approach','reported_implementation_initiated','2026-12-01'],['prior-requirements','reported_prior_amendments_in_effect','2026-02-02']];
 check(p.factCount===7&&p.facts.length===7&&new Set(p.facts.map(f=>f.id)).size===7&&p.source.sources.length===3&&p.facts.every((f,i)=>[f.key,f.stage,f.date].join('|')===expected[i].join('|')&&f.knownOn===r.availableByDate&&f.sourceIds.length>0&&f.sourceIds.every(id=>p.source.sources.some(s=>s.id===id))),'Planning facts mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;
 check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Planning context identity mismatch');
 return r;
}

export async function loadDevelopmentPipelineContext(opts){
 const r=isStatic()?(await publishedContext()).developmentPipelineContext:await fetch(new URL('api/development-pipeline-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Development pipeline unavailable');return x.json();});
 check(r?.schemaVersion==='public-development-pipeline-context-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Development pipeline unavailable at cutoff');
 const p=r.record.proposal;
 check(p.schemaVersion==='reported-development-pipeline-context-v1'&&p.classification==='reported_development_proposals_and_servicing_milestones'&&p.cutoff===r.availableByDate&&p.entityId==='hrm-spa-highway-102-west-corridor'&&p.regulationReference==='N.S. Reg. 101/2025'&&['approvedUnits','housingStarts','completedUnits','currentHousingStock','currentHousingNeed','currentInfrastructureCapacity','currentMunicipalExpenditure','projectFundingCommitted'].every(k=>p[k]===null)&&p.officialGeographicBoundaryVerified===false&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false&&p.source.originalSourceBytesRetained===false&&p.source.broadReuseLicenceEstablished===false&&p.source.officialInstrumentBytesVerified===false&&p.source.transcriptionGitBlob==='0732c3072cfafa2c3df440ae192090478c7aab1e','Development pipeline scope mismatch');
 const expected=[["designation","reported_designation","2025-05-16","date","as_reported","Highway 102 West Corridor SPA"],["area","reported_area",255,"hectares","approximate","Highway 102 West Corridor SPA"],["annapolis-total","developer_proposal",9972,"dwellings","as_reported","Highway 102 West Corridor SPA"],["annapolis-multi","proposal_component",9172,"dwellings","as_reported","Highway 102 West Corridor SPA"],["annapolis-low","proposal_component",800,"dwellings","as_reported","Highway 102 West Corridor SPA"],["stevens-total","developer_proposal",8800,"dwellings","approximate","Highway 102 West Corridor SPA"],["two-area-request","provincial_planning_request",19500,"dwellings","upper_bound","Highway 102 West Corridor and Sandy Lake SPAs"],["consultation","reported_milestone","2026-06-16","date","as_reported","Highway 102 West Corridor SPA"],["servicing-review","reported_milestone","2026-09-22","update_date","as_reported","Highway 102 West Corridor, Sandy Lake and Bedford West 12 & 1 SPAs"],["servicing-plan-target","anticipated_milestone","Early 2027","publisher_time_window","anticipated","Highway 102 West Corridor, Sandy Lake and Bedford West 12 & 1 SPAs"]];
 check(p.factCount===10&&p.facts.length===10&&new Set(p.facts.map(x=>x.id)).size===10&&JSON.stringify(p.source.sources.map(s=>s.url))===JSON.stringify(["https://engagehalifax.ca/highway-102-special-planning-area","https://news.novascotia.ca/en/2025/05/16/minister-designates-new-special-planning-area-two-major-studies-complete","https://novascotia.ca/just/regulations/regs/spahighway102wc.htm"])&&p.facts.every((x,i)=>JSON.stringify(['key','stage','value','unit','qualifier','geography'].map(k=>x[k]))===JSON.stringify(expected[i])&&x.id===p.entityId+':'+x.key&&x.knownOn===r.availableByDate&&x.sourceIds.length>0&&x.sourceIds.every(id=>p.source.sources.some(s=>s.id===id))),'Development pipeline identity mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Development pipeline hash mismatch');return r;
}

export function planningCalendarStatus(deadline,cutoff,windowDays=30){
 check(dateString(cutoff)&&windowDays===30,'Invalid planning review date');
 if(deadline===null)return 'expected_window_no_exact_deadline';
 check(dateString(deadline),'Invalid reported deadline');
 const days=(Date.parse(deadline+'T00:00:00Z')-Date.parse(cutoff+'T00:00:00Z'))/86400000;
 return days<0?'reported_deadline_elapsed_compliance_unknown':days===0?'reported_deadline_on_selected_date':days<=windowDays?'within_review_window':'upcoming';
}
export async function loadPlanningDecisionReview(opts){
 const [r,requirements,projects]=await Promise.all([isStatic()?publishedContext().then(c=>c.planningDecisionReview):fetch(new URL('api/planning-decision-review',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Planning review unavailable');return x.json();}),loadPlanningRequirementsContext(opts),loadDevelopmentPipelineContext(opts)]);
 check(r?.schemaVersion==='public-planning-decision-readiness-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.persisted===false&&r.privateHistoryPublished===false&&r.realWorldActionAllowed===false&&r.collectionAuthorized===false,'Planning review unavailable at cutoff');
 const p=r.record.proposal,a=requirements.record.proposal,b=projects.record.proposal;
 check(p.schemaVersion==='planning-decision-readiness-v1'&&p.classification==='experimental_planning_readiness_review_not_policy_adoption'&&p.cutoff===r.availableByDate&&p.knownOn===r.availableByDate&&p.mode===null&&p.reviewWindowDays===30&&p.assumptions.reviewWindowDays===30&&p.snapshotId===a.snapshotId&&p.snapshotId===b.snapshotId&&p.taskCount===5&&p.tasks.length===5&&p.selectedNextTask==='evidence_reconciliation'&&p.newCapitalCommitmentAllowed===false&&p.decision.status==='evidence_followup_only'&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false&&p.decision.routineHumanReviewRequired===false&&p.actualLedgerPostings.length===0&&p.simulatedLedgerPostings.length===0&&p.realWorldActionAllowed===false&&p.collectionAuthorized===false,'Planning review boundary mismatch');
 check(['currentCompliance','approvedUnits','currentInfrastructureCapacity','projectFundingCommitted','currentMunicipalExpenditure','actualFinancialPosition'].every(k=>p.readiness[k]===null)&&p.readiness.officialGeographicBoundaryVerified===false&&p.readiness.modelAdmissionAllowed===false,'Unqualified capital inputs');
 check(p.sources.planning.transcriptionGitBlob===a.source.transcriptionGitBlob&&p.sources.planning.sha256===a.source.transcriptionSha256&&p.sources.development.transcriptionGitBlob===b.source.transcriptionGitBlob&&p.sources.development.sha256===b.source.transcriptionSha256,'Planning review provenance mismatch');
 const expected=a.facts.filter(x=>x.stage==='reported_requirement_deadline');
 check(expected.length===4&&p.tasks.slice(0,4).every((x,i)=>x.id==='planning-review:'+expected[i].key&&x.topic===expected[i].topic&&x.deadline===expected[i].date&&x.reportedWindow===null&&x.currentCompliance===null&&JSON.stringify(x.evidenceFactIds)===JSON.stringify([expected[i].id])),'Planning review deadline mismatch');
 const servicing=p.tasks[4],target=b.facts.find(x=>x.key==='servicing-plan-target');
 check(servicing.id==='planning-review:servicing'&&servicing.deadline===null&&servicing.reportedWindow===target.value&&servicing.scope===target.geography&&servicing.currentCompliance===null&&JSON.stringify(servicing.evidenceFactIds)===JSON.stringify(['servicing-review','servicing-plan-target','annapolis-total','stevens-total'].map(k=>b.facts.find(x=>x.key===k).id)),'Planning review servicing mismatch');
 check(p.tasks.every(x=>x.calendarStatus===planningCalendarStatus(x.deadline,p.cutoff))&&p.options.length===3&&JSON.stringify(p.options.map(x=>[x.id,x.status]))===JSON.stringify([['evidence_reconciliation','selected_next_evidence_task'],['capital_commitment','withheld_missing_cost_capacity_funding_and_authority_evidence'],['no_new_commitment','protect_existing_simulated_state']])&&p.options.every(x=>x.estimatedCostCents===null&&x.estimatedOutcome===null),'Planning review disposition mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Planning review hash mismatch');
 return {...r,selectedCutoff:opts.cutoff,selectedTasks:p.tasks.map(x=>({...x,calendarStatus:planningCalendarStatus(x.deadline,opts.cutoff)}))};
}

export async function loadBuildingPermitContext(opts){
 const r=isStatic()?(await publishedContext()).buildingPermitContext:await fetch(new URL('api/building-permit-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Building permit context unavailable');return x.json();});
 check(r?.schemaVersion==='public-building-permit-context-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Permit context unavailable at cutoff');
 const p=r.record.proposal,s=p.source;
 check(p.schemaVersion==='reported-building-permit-context-v1'&&p.classification==='reported_historical_cma_building_permit_values'&&p.cutoff===r.availableByDate&&p.entityId==='halifax-cma-building-permits'&&p.geography==='Halifax census metropolitan area'&&p.geographyCode===null&&p.boundaryVintage===null&&p.municipalCrosswalkVerified===false&&p.currencyCode===null&&p.priceBasis==='current_dollars'&&p.seasonalAdjustment==='seasonally_adjusted'&&["housingStarts","housingCompletions","housingStock","permitCount","actualConstructionExpenditure","municipalRevenue","currentFinancialPosition"].every(k=>p[k]===null)&&p.displayedChangesReconcile===true&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false,'Permit scope mismatch');
 const source={"publisher":"Statistics Canada","sourceTable":"34-10-0292-01","releaseTable":"3","publishedOn":"2026-11-12","sourceURL":"https://www150.statcan.gc.ca/n1/daily-quotidien/261112/t003a-eng.htm","releaseURL":"https://www150.statcan.gc.ca/n1/daily-quotidien/261112/dq261112a-eng.htm","licenceURL":"https://www.statcan.gc.ca/en/terms-conditions/open-licence","attribution":"Adapted from Statistics Canada, Building permits, September 2026, Table 3 (Table 34-10-0292-01), released November 12, 2026. This does not constitute an endorsement by Statistics Canada of this product.","originalSourceBytesRetained":false,"originalSourceSha256":null,"rawCopyAttempt":{"outcome":"local_dns_resolution_failed","curlExitCode":6,"httpStatus":null,"retryAllowed":false}},canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(s.transcriptionGitBlob==='1084e62370bd1f38b0b7d0506ad81b32a0ee9da1'&&Object.keys(source).every(k=>canonical(s[k])===canonical(source[k])),'Permit provenance mismatch');
 const expected=[["value-2025-09","permit_value","2025-09","",1423,"million_dollars","not_flagged"],["value-2026-07","permit_value","2026-07","",1178,"million_dollars","revised"],["value-2026-08","permit_value","2026-08","",1436,"million_dollars","revised"],["value-2026-09","permit_value","2026-09","",1113,"million_dollars","preliminary"],["monthly-change","reported_percent_change","2026-09","2026-08",-225,"percent","reported_change"],["annual-change","reported_percent_change","2026-09","2025-09",-218,"percent","reported_change"]],keys=["key","measure","referencePeriod","comparisonPeriod","displayedTenths","unit","revision"];
 check(p.factCount===6&&p.facts.length===6&&p.facts.every((x,i)=>JSON.stringify(keys.map(k=>x[k]??''))===JSON.stringify(expected[i])&&x.id===p.entityId+':'+x.key&&x.knownOn===r.availableByDate),'Permit facts mismatch');
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Permit context hash mismatch');return r;
}


export async function loadPairedGovernment(opts,linked,retained){
 const p=retained??(isStatic()?(await publishedContext()).pairedGovernment:await fetch(new URL('api/paired-government',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Paired government unavailable');return x.json();}));
 const r=p?.result,canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0')))));
 check(p?.schemaVersion==='public-paired-government-v1'&&p.availableByDate==='2026-12-03'&&p.availableByDate<=opts.cutoff&&p.periodSemanticReplayPassed===true&&p.privateHistoryPublished===false&&p.resultId==='14ee1ce969163ac6936e4d895f79e50e0402e4957637a8fd42fc4b0f73eb8022'&&p.receiptSha256==='f9681ae312ea6225a4e46080f033fe60e55602242d7e21b7aa9fe36357b43a4e'&&r?.pairId==='5b0e4dd69d22ce8821d7a6460bb3ce84267935139a234f121503a3645ded87df'&&r.schemaVersion==='atomic-paired-government-execution-v1'&&r.classification==='executed_bounded_atomic_synthetic_continuation'&&r.sourceResultId===linked.resultId&&r.period===6&&r.evidenceCutoff===p.availableByDate&&r.privateRecordCount===15,'Paired scope or cutoff mismatch');
 check(r.actualOutcomes===null&&r.actualLedgerPostings.length===0&&['realWorldActionAllowed','empiricalModelValidated','scheduledCycleExecutionEstablished','collectionAuthorized','privateDatabaseExported','originalPrivateEventChainReproduced'].every(k=>r[k]===false)&&['canonicalReplayPassed','atomicPairAppendVerified','databaseReopenedBeforeAndAfterExecution','duplicateNoOpVerified'].every(k=>r[k]===true),'Paired authority and execution mismatch');
 const {projectionId,...body}=p;check(await hash(body)===projectionId&&await hash(r)===p.resultId,'Paired receipt hash mismatch');
 const receiptText=canonical({result:r,resultId:p.resultId,...p.execution}).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'))+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(receiptText)))===p.receiptSha256&&p.execution.sourceCommit==='b44358c7b6a39c216c5967e3d45f73602b954f07'&&p.execution.workflowRunId==='47160180265'&&p.execution.event==='pull_request','Paired original receipt bytes mismatch');
 const prefix=[...linked.result.originalRecordIds,r.snapshotId,r.agendaId,...linked.result.periods.flatMap(x=>[x.realistic.recordId,x.integrated.recordId])];
 const domains=['works','mobility','planning','economy','safety','wellbeing','environment','water','culture','procurement'],extra=domains.slice(3),nn=v=>Number.isSafeInteger(v)&&v>=0,same=(a,b)=>canonical(a)===canonical(b);
 check(prefix.length===14&&new Set(prefix).size===14&&same(prefix,r.originalRecordIds)&&same(r.worlds.realistic.window,r.worlds.integrated.window)&&same(Object.keys(r.worlds).sort(),['integrated','realistic'])&&same(Object.keys(p.periodDetails).sort(),['integrated','realistic']),'Paired prefix mismatch');
 for(const mode of ['realistic','integrated']){
  const x=p.periodDetails[mode],summary=r.worlds[mode],q=linked.result.periods.at(-1)[mode],previous=linked.periodDetails.at(-1)[mode],cfg=x.registeredAssumptions,a=x.openingState,b=x.closingState,prev=x.priorClosingState,z=x.exogenousChanges,k=x.programs,budget=x.simulatedBudget;
  check(x.period===6&&x.mode===mode&&x.pairedRecordId===r.pairId&&x.periodId===summary.recordId&&x.priorPeriodId===summary.priorPeriodId&&x.priorPeriodId===q.recordId&&x.snapshotId===r.snapshotId&&x.snapshotId===previous.snapshotId&&x.agendaId===r.agendaId&&x.agendaId===previous.agendaId&&x.cutoff===r.evidenceCutoff&&same(x.window,summary.window)&&x.window.startInclusive===q.window.endExclusive&&same(prev,summary.priorClosingState)&&same(prev,q.closingState)&&same(a,summary.openingState)&&same(b,summary.closingState)&&same(budget,summary.budget)&&same(x.decision,summary.decision)&&same(x.audit,summary.audit)&&same(cfg,{...previous.registeredAssumptions,transitionProfile:{...previous.registeredAssumptions.transitionProfile,periods:6}})&&x.reassessAtSimulatedDate===x.window.endExclusive,'Paired detailed identity mismatch');
   check(x.actualEvidenceGates.actualPolicyEligible===false&&x.actualEvidenceGates.currentFinancialPosition===null&&x.actualEvidenceGates.currentHousingNeed===null&&x.actualEvidenceGates.currentDistrictGeometry===null&&x.decision.actualDecisionAdopted===false&&x.decision.simulatedDecisionAdopted===true&&x.decision.status==='simulated_implemented','Linked detailed authority mismatch');
   check(z.housingEntrants===cfg.transitionProfile.annualHousingEntrants&&z.transitOnTimeLoss===Math.min(prev.core.transitOnTime,cfg.transitionProfile.annualTransitOnTimeLoss)&&extra.every(d=>z.supplementalEntrants[d]===cfg.transitionProfile.annualSupplementalEntrants[d])&&a.core.facilityRemaining===prev.core.facilityRemaining&&a.core.housingEligible===prev.core.housingEligible+z.housingEntrants&&a.core.transitOnTime===prev.core.transitOnTime-z.transitOnTimeLoss&&extra.every(d=>a.supplemental[d]===prev.supplemental[d]+z.supplementalEntrants[d]),'Linked exogenous opening mismatch');
   check(Object.keys(k).sort().join(',')===domains.slice().sort().join(',')&&domains.every(d=>k[d].domain===d&&k[d].eligible===true&&['modeledNeed','attempts','completed','attainmentBp','reservedCents','allocatedCents'].every(f=>nn(k[d][f]))&&k[d].completed<=k[d].attempts&&k[d].allocatedCents<=k[d].reservedCents&&k[d].attainmentBp===(k[d].modeledNeed?Math.floor(Math.min(k[d].completed,k[d].modeledNeed)*10000/k[d].modeledNeed):0)),'Linked program mismatch');
   check(b.core.facilityRemaining===a.core.facilityRemaining-k.works.completed&&b.core.housingEligible===a.core.housingEligible-k.planning.completed&&b.core.transitOnTime===a.core.transitOnTime+k.mobility.completed&&b.core.transitOnTime<=cfg.coreProfile.mobility.observations&&extra.every(d=>b.supplemental[d]===a.supplemental[d]-k[d].completed)&&Object.values(b.core).concat(Object.values(b.supplemental)).every(nn),'Linked detailed stock mismatch');
   check(Object.values(budget).every(nn)&&budget.annualEnvelopeCents===cfg.citywideProfile.budgetCents&&budget.allocatedCents+budget.unallocatedReservedCents===budget.reservedCents&&budget.reservedCents+budget.unassignedCents===budget.annualEnvelopeCents&&domains.reduce((n,d)=>n+k[d].allocatedCents,0)===budget.allocatedCents&&domains.reduce((n,d)=>n+k[d].reservedCents,0)===budget.reservedCents&&x.simulatedLedger.reduce((n,q)=>n+q.cents,0)===budget.allocatedCents&&x.simulatedLedger.every(q=>q.world==='simulation'&&q.currency==='CAD'&&q.stage==='modeled_allocation'&&nn(q.cents)&&k[q.domain].allocatedCents===q.cents),'Linked detailed budget mismatch');
   for(const [pool,v] of Object.entries(x.resources))check(nn(v.capacity)&&nn(v.demand)&&v.capacity===cfg.citywideProfile.resourceCapacities[pool]&&v.demand===domains.reduce((n,d)=>n+k[d].resourceDemands[pool],0)&&v.demand<=v.capacity,'Linked resource mismatch');
   check(x.audit.budgetAndResourceConservation===true&&x.audit.stockConservation===true&&x.audit.exactSnapshotReproduced===true&&x.audit.frozenAgendaReproduced===true&&x.audit.externalIndependentReviewClaimed===false&&x.alternatives.balanced.selected===true&&x.alternatives.balanced.allocatedCents===budget.allocatedCents&&x.alternatives.weighted.selected===false&&x.alternatives.no_program.selected===false,'Linked detailed audit mismatch');
 }
 return p;
}

export async function loadHousingConstructionContext(opts){
 const r=isStatic()?(await publishedContext()).housingConstructionContext:await fetch(new URL('api/housing-construction-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Housing construction context unavailable');return x.json();});
 check(r?.schemaVersion==='public-housing-construction-context-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Construction context unavailable at cutoff');
 const p=r.record.proposal,s=p.source;
 check(p.schemaVersion==='reported-housing-construction-context-v1'&&p.classification==='reported_historical_housing_construction_context'&&p.cutoff===r.availableByDate&&p.entityId==='halifax-reported-housing-construction'&&p.geography==="Halifax as reported by the Province of Nova Scotia"&&p.geographyCode===null&&p.boundaryVintage===null&&p.municipalCrosswalkVerified===false&&p.seasonalAdjustment==='unadjusted'&&['currentHousingStock','currentHousingNeed','currentActualConstructionExpenditure','currentMunicipalRevenue','currentFinancialPosition'].every(k=>p[k]===null)&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false,'Construction scope mismatch');
 const source={"attribution":"Crown copyright, Province of Nova Scotia. Selected numerical facts reported by the Province, October 19, 2026. Underlying sources: Statistics Canada / CMHC, as identified in the release. No government endorsement is implied.","automatedCollectionAuthorized":false,"copyrightURL":"https://novascotia.ca/copyright","originalSourceBytesRetained":false,"originalSourceSha256":null,"publishedOn":"2026-10-19","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"Housing starts, September 2026","sourceURL":"https://novascotia.ca/finance/statistics/archive_news.asp?df=&dg=&dti=12&dto=0&id=22427"},canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(s.transcriptionGitBlob==="11e05131291cd673d8683b72dec763aada123ea2"&&Object.keys(source).every(k=>canonical(s[k])===canonical(source[k])),'Construction provenance mismatch');
 const keys=['key','measure','referencePeriod','units','measurementKind'],expected=[["starts-2026-09","housing_starts","2026-09",388,"monthly_flow"],["completions-2026-09","housing_completions","2026-09",205,"monthly_flow"],["construction-2026-09","units_under_construction","2026-09",14573,"reported_stock"],["construction-2025-09","units_under_construction","2025-09",12930,"reported_stock"]];
 check(p.factCount===4&&p.facts.length===4&&p.facts.every((x,i)=>JSON.stringify(keys.map(k=>x[k]))===JSON.stringify(expected[i])&&x.id===p.entityId+':'+x.key&&x.knownOn===r.availableByDate),'Construction facts mismatch');
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Construction context hash mismatch');return r;
}

export async function loadHousingTransitAccessContext(opts){
 const r=isStatic()?(await publishedContext()).housingTransitAccessContext:await fetch(new URL('api/housing-transit-access-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Housing-transit context unavailable');return x.json();});
 check(r?.schemaVersion==='public-housing-transit-access-context-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Housing-transit context unavailable at cutoff');
 const p=r.record.proposal,s=p.source;
 check(p.schemaVersion==='reported-housing-transit-access-context-v1'&&p.classification==='reported_historical_housing_transit_access_context'&&p.cutoff===r.availableByDate&&p.entityId==='halifax-reported-housing-transit-access'&&p.geography==="Halifax CMA as reported by the Province of Nova Scotia"&&p.geographyCode===null&&p.boundaryVintage===null&&p.municipalCrosswalkVerified===false&&p.measure==="proportion_of_in_scope_completed_housing_within_500m_of_public_transit_as_reported"&&p.distanceMetres===500&&p.distanceCapacityDefinitionVerified===false&&['currentHousingStock','currentTransitCapacity','currentTransitReliability','currentAccessibility','causalPolicyEffect','currentFinancialPosition'].every(k=>p[k]===null)&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false,'Housing-transit scope mismatch');
 const source={"attribution":"Crown copyright, Province of Nova Scotia. Selected numerical facts reported by the Province, August 14, 2026. Underlying source: Statistics Canada table 34-10-0298-01 (CMHC construction records). Independent non-commercial research; no government endorsement is implied.","automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"copyrightURL":"https://www.novascotia.ca/copyright","methodologyURL":"https://www150.statcan.gc.ca/n1/daily-quotidien/260814/dq260814e-eng.htm","originalSourceBytesRetained":false,"originalSourceSha256":null,"publishedOn":"2026-08-14","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"Housing development and transit access, 2024","sourceURL":"https://novascotia.ca/finance/statistics/archive_news.asp?df=&dg=&dti=36&dto=0&id=22260","underlyingTable":"34-10-0298-01","underlyingTableURL":"https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3410029801"},canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(s.transcriptionGitBlob==="0feec30c921325f46084f284123cdba628394c18"&&Object.keys(source).every(k=>canonical(s[k])===canonical(source[k])),'Housing-transit provenance mismatch');
 const keys=["key","dimension","category","referenceYear","displayedTenthsPercent","denominatorCount"],expected=[["urban","location","urban",2024,835,null],["rural","location","rural",2024,201,null],["rental","market_type","rental",2024,812,null],["owner-occupied","market_type","owner_occupied",2024,169,null]];
 check(p.factCount===4&&p.facts.length===4&&p.facts.every((x,i)=>JSON.stringify(keys.map(k=>x[k]))===JSON.stringify(expected[i])&&x.id===p.entityId+':'+x.key&&x.knownOn===r.availableByDate),'Housing-transit facts mismatch');
 const v=Object.fromEntries(p.facts.map(x=>[x.key,x.displayedTenthsPercent]));
 const gaps=[{dimension:'location',higherCategory:'urban',lowerCategory:'rural',displayedTenthsPercentagePoints:v.urban-v.rural},{dimension:'market_type',higherCategory:'rental',lowerCategory:'owner_occupied',displayedTenthsPercentagePoints:v.rental-v['owner-occupied']}];
 check(canonical(p.descriptiveGaps)===canonical(gaps),'Housing-transit descriptive gap mismatch');
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Housing-transit context hash mismatch');return r;
}

export async function loadLabourMarketContext(opts){
 const r=isStatic()?(await publishedContext()).labourMarketContext:await fetch(new URL('api/labour-market-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Labour market context unavailable');return x.json();});
 check(r?.schemaVersion==='public-labour-market-context-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Labour market unavailable at cutoff');
 const p=r.record.proposal,s=p.source;
 check(p.schemaVersion==='reported-labour-market-context-v1'&&p.classification==='reported_historical_cma_labour_market_estimates'&&p.cutoff===r.availableByDate&&p.entityId==='halifax-east-hants-reported-labour-market'&&p.geography==="Halifax and East Hants Census Metropolitan Area as reported"&&p.geographyCode===null&&p.boundaryVintage===null&&p.municipalCrosswalkVerified===false&&p.seasonalAdjustment==='seasonally_adjusted'&&p.averagingMonths===3&&['currentEmployment','currentUnemploymentRate','hrmEmployment','districtEmployment','samplingStandardErrors','actualMunicipalRevenue','causalPolicyEffect'].every(k=>p[k]===null)&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false,'Labour market scope mismatch');
 const source={"attribution":"Crown copyright, Province of Nova Scotia. Selected numerical facts reported in the September and October 2026 provincial Labour Force Survey releases, based on Statistics Canada table 14-10-0459-01. Independent non-commercial research; no government endorsement is implied.","automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"copyrightURL":"https://www.novascotia.ca/copyright","heldWdsEndpointRetried":false,"metadataURL":"https://www150.statcan.gc.ca/n1/en/catalogue/1410045901","originalSourceBytesRetained":false,"originalSourceSha256":null,"publisher":"Province of Nova Scotia, Department of Finance and Treasury Board, Economics and Statistics","releases":[{"id":"sep","publishedOn":"2026-10-09","referenceMonth":"2026-09","title":"Labour force survey, September 2026","url":"https://novascotia.ca/finance/statistics/news.asp?id=22408"},{"id":"oct","publishedOn":"2026-11-06","referenceMonth":"2026-10","title":"Labour force survey, October 2026","url":"https://novascotia.ca/finance/statistics/news.asp?id=22482"}],"underlyingTable":"14-10-0459-01"},canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(s.transcriptionGitBlob==="845b249819af1a05bab62ef19a5b021b6f1c52fc"&&Object.keys(source).every(k=>canonical(s[k])===canonical(source[k])),'Labour provenance mismatch');
 const keys=["key","referenceMonth","measure","displayedValue","unit","sourceId"],expected=[["sep-force","2026-09","labour_force",317600,"persons","sep"],["sep-employed","2026-09","employment",299300,"persons","sep"],["sep-unemployed","2026-09","unemployment",18300,"persons","sep"],["sep-rate","2026-09","unemployment_rate",58,"tenths_percent","sep"],["oct-force","2026-10","labour_force",320600,"persons","oct"],["oct-employed","2026-10","employment",303200,"persons","oct"],["oct-unemployed","2026-10","unemployment",17400,"persons","oct"],["oct-rate","2026-10","unemployment_rate",54,"tenths_percent","oct"]];
 check(p.factCount===8&&p.facts.length===8&&p.facts.every((x,i)=>JSON.stringify(keys.map(k=>x[k]))===JSON.stringify(expected[i])&&x.id===p.entityId+':'+x.key&&x.knownOn===r.availableByDate),'Labour facts mismatch');
 const values=Object.fromEntries(p.facts.map(x=>[x.key,x.displayedValue]));
 for(const k of ['sep','oct'])check(values[k+'-force']===values[k+'-employed']+values[k+'-unemployed']&&Math.floor((2000*values[k+'-unemployed']+values[k+'-force'])/(2*values[k+'-force']))===values[k+'-rate'],'Labour estimate reconciliation mismatch');
 const changes=[['labour_force','force'],['employment','employed'],['unemployment','unemployed'],['unemployment_rate','rate']].map(([measure,k])=>({measure,fromMonth:'2026-09',toMonth:'2026-10',displayedDifference:values['oct-'+k]-values['sep-'+k],unit:k==='rate'?'tenths_percentage_points':'persons'}));
 check(canonical(p.descriptiveChanges)===canonical(changes),'Labour change mismatch');
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 const hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Labour market context hash mismatch');return r;
}

async function verifyProgressionGovernment(opts,paired,p){
 const r=p?.result,canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0')),hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v)))),same=(a,b)=>canonical(a)===canonical(b);
 check(p?.schemaVersion==='public-matched-progression-v1'&&p.availableByDate==='2026-12-03'&&p.availableByDate<=opts.cutoff&&p.periodSemanticReplayPassed===true&&p.privateHistoryPublished===false&&p.previousResultId===paired.resultId&&p.resultId==='a69e9a3e4691b882a4c718d58743be2648a4785223f7b6fc17f9912e729e2261'&&p.receiptSha256==='c20873426e182c6bff858d932125d239ee030c87e5b41efacb65508e51a4b090'&&p.projectionId==='d351ddc390aac3672326bacc12a12b62c8b1fc136be23b0b22c56e80f58bf196'&&r?.schemaVersion==='matched-progression-execution-v1'&&r.classification==='executed_explicit_bounded_synthetic_progression'&&r.period===7&&r.pairId==='2b8de7bd3439ca682638e251701e887b43ac7728b552f571522c13b1279eb424'&&r.privateRecordCount===16,'Progression scope, exact identity or cutoff mismatch');
 check(r.actualOutcomes===null&&r.actualLedgerPostings.length===0&&['realWorldActionAllowed','empiricalModelValidated','scheduledCycleExecutionEstablished','collectionAuthorized','privateDatabaseExported','originalPrivateEventChainReproduced'].every(k=>r[k]===false)&&['canonicalReplayPassed','atomicPairAppendVerified','databaseReopenedBeforeAndAfterExecution','duplicateNoOpVerified'].every(k=>r[k]===true),'Progression authority or execution mismatch');
 const {projectionId,...body}=p;check(await hash(body)===projectionId&&await hash(r)===p.resultId&&await hash(r.request)===r.requestId,'Progression hash mismatch');
 const receiptText=encoded({result:r,resultId:p.resultId,...p.execution})+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(receiptText)))===p.receiptSha256&&p.execution.sourceCommit==='75234ddf2d512b29724831505355c9462e13768e'&&p.execution.workflowRunId==='47177859583'&&p.execution.event==='pull_request','Progression original receipt bytes mismatch');
 const prior=paired.result,prefix=[...prior.originalRecordIds,prior.pairId];
 check(prefix.length===15&&new Set(prefix).size===15&&same(r.originalRecordIds,prefix)&&same(r.addedRecordIds,[r.pairId])&&r.request.schemaVersion==='matched-progression-request-v1'&&r.request.classification==='explicit_bounded_synthetic_continuation'&&r.request.expectedParent===prior.pairId&&r.request.period===7&&r.request.cutoff===p.availableByDate&&r.snapshotId===prior.snapshotId&&r.agendaId===prior.agendaId&&same(r.worlds.realistic.window,r.worlds.integrated.window)&&same(Object.keys(r.worlds).sort(),['integrated','realistic'])&&same(Object.keys(p.periodDetails).sort(),['integrated','realistic']),'Progression prefix or frozen request mismatch');
 for(const mode of ['realistic','integrated']){
  const x=p.periodDetails[mode],q=paired.periodDetails[mode],s=r.worlds[mode],cfg=x.registeredAssumptions,b=x.simulatedBudget,k=x.programs;
  check(x.period===7&&x.mode===mode&&x.periodId===s.recordId&&x.pairedRecordId===r.pairId&&x.priorPeriodId===s.priorPeriodId&&s.priorPeriodId===q.periodId&&x.snapshotId===r.snapshotId&&x.agendaId===r.agendaId&&x.cutoff===r.request.cutoff&&same(x.window,s.window)&&x.window.startInclusive===q.window.endExclusive&&x.reassessAtSimulatedDate===x.window.endExclusive&&same(x.priorClosingState,q.closingState)&&same(x.priorClosingState,s.priorClosingState)&&same(x.openingState,s.openingState)&&same(x.closingState,s.closingState)&&same(x.exogenousChanges,s.exogenousChanges)&&same(b,s.budget)&&same(x.audit,s.audit)&&same(x.decision,s.decision)&&same(cfg,{...q.registeredAssumptions,transitionProfile:{...q.registeredAssumptions.transitionProfile,periods:7}}),'Progression detailed lineage mismatch');
  check(x.actualEvidenceGates.actualPolicyEligible===false&&x.actualEvidenceGates.currentFinancialPosition===null&&x.actualEvidenceGates.currentHousingNeed===null&&x.actualEvidenceGates.currentDistrictGeometry===null&&x.decision.actualDecisionAdopted===false&&x.audit.budgetAndResourceConservation===true&&x.audit.stockConservation===true&&x.audit.exactSnapshotReproduced===true&&x.audit.frozenAgendaReproduced===true&&x.audit.externalIndependentReviewClaimed===false,'Progression actual authority or audit mismatch');
  check(same(Object.fromEntries(Object.entries(k).map(([d,v])=>[d,{unit:v.unit,completed:v.completed,allocatedCents:v.allocatedCents}])),s.programs)&&b.allocatedCents+b.unallocatedReservedCents===b.reservedCents&&b.reservedCents+b.unassignedCents===b.annualEnvelopeCents&&Object.values(k).reduce((n,v)=>n+v.allocatedCents,0)===b.allocatedCents&&Object.values(k).reduce((n,v)=>n+v.reservedCents,0)===b.reservedCents&&x.simulatedLedger.reduce((n,v)=>n+v.cents,0)===b.allocatedCents,'Progression program and budget mismatch');
 }
 return p;
}
async function verifyTransitAlternative(opts,progression,p){
 if(opts.cutoff<'2026-12-10')return null;
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(p?.schemaVersion==='public-transit-counterfactual-v1'&&p.availableByDate==='2026-12-10'&&p.evidenceCutoff==='2026-12-03'&&p.period===7&&p.baselinePairId===progression.result.pairId&&p.projectionId==='298b69879e55a87d2160325fee0433d690e1f47ff64d782a48fd78134f4c300c'&&p.resultId==='b65c876fd9b8e3171f7f38c65314f86130ece961d3fe38a36cc847f2b98e189b','Transit alternative identity or cutoff mismatch');
 const {projectionId,...body}=p;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId,'Transit aggregate checksum mismatch');
 check(p.actualOutcomes===null&&p.actualLedgerPostings.length===0&&['realWorldActionAllowed','empiricalModelValidated','privateHistoryPublished','rawReceiptPublished','collectionAuthorized','scheduledCycleExecutionEstablished','externalIndependentReviewClaimed'].every(k=>p[k]===false),'Transit alternative authority mismatch');
 for(const mode of ['realistic','integrated']){
  const w=p.worlds[mode],q=progression.periodDetails[mode],a=w.alternatives;
  check(w.baselineRecordId===q.periodId&&a.retained.onTimeNominal===q.closingState.core.transitOnTime&&a.retained.totalAllocatedCents===q.simulatedBudget.allocatedCents&&a.targeted.onTimeAtStress>=w.targetOnTime&&w.decision.actualDecisionAdopted===false&&w.decision.simulatedDecisionAdopted===true,'Transit alternative baseline mismatch');
 }
 return p;
}
async function verifyTransitFeedback(opts,alternative,p){
 if(opts.cutoff<'2026-12-10')return null;
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(p?.schemaVersion==='public-transit-feedback-v1'&&p.availableByDate==='2026-12-10'&&p.evidenceCutoff===alternative.evidenceCutoff&&p.period===alternative.period&&p.baselinePairId===alternative.baselinePairId&&p.executedAlternativeId===alternative.alternativeRecordId&&p.projectionId==='b7571bf1f35b77a6ec61c89c8700b943e27af36b1d176a7b44374e1a06f0b29d'&&p.resultId==='87743d4074437eea9ac9b3569643c5dba9d88e18d89b984568c001f35ddbf877','Feedback identity or cutoff mismatch');
 const {projectionId,...body}=p;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId,'Feedback aggregate checksum mismatch');
 check(p.actualOutcomes===null&&p.actualLedgerPostings.length===0&&['realWorldActionAllowed','empiricalModelValidated','privateHistoryPublished','rawReceiptPublished','collectionAuthorized','scheduledCycleExecutionEstablished','externalIndependentReviewClaimed'].every(k=>p[k]===false),'Feedback authority mismatch');
 for(const mode of ['realistic','integrated']){
  const w=p.worlds[mode],a=alternative.worlds[mode],q=w.primary;
  check(q.observation.initialAttempts===a.alternatives.targeted.attempts&&q.decision.additionalAttempts<=q.decision.remainingAttemptCapacity&&q.result.totalAllocatedCents<=a.alternatives.retained.totalAllocatedCents&&q.result.targetMet===(q.result.closingOnTime>=a.targetOnTime)&&w.fixedProgramCount===9,'Feedback baseline mismatch');
 }
 return p;
}
async function verifyTransitMargin(opts,feedback,p){
 if(opts.cutoff<'2026-12-10')return null;
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(p?.schemaVersion==='public-transit-margin-v2'&&p.availableByDate==='2026-12-10'&&p.evidenceCutoff===feedback.evidenceCutoff&&p.period===feedback.period&&p.priorFeedbackRecordId===feedback.feedbackRecordId&&p.resultId==='14676de2a8b80a50caab4b3fe3522462f0b018de4cd6bfe51f4c910f6e3ce78b','Margin identity or cutoff mismatch');
 const {projectionId,...body}=p;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId,'Margin aggregate checksum mismatch');
 check(p.selectedMargin===null&&p.actualOutcomes===null&&p.actualLedgerPostings.length===0&&['simulatedDecisionAdopted','realWorldActionAllowed','empiricalModelValidated','privateHistoryPublished','rawReceiptPublished','collectionAuthorized','scheduledCycleExecutionEstablished','externalIndependentReviewClaimed'].every(k=>p[k]===false),'Margin authority mismatch');
 for(const mode of ['realistic','integrated']){
  const w=p.worlds[mode];
  check(w.fixedProgramCount===9&&w.rows.length===5&&w.rows.every((r,i)=>r.marginBp===[0,25,50,75,150][i]&&r.fixtureCount===6&&r.targetMetCount===3&&r.maximumTargetMetCount===3&&r.exampleAttempts===[150,125,100,75,0][i]&&r.exampleExtraAllocationCents===r.exampleAttempts*100000&&r.exampleClosingOnTime===8500+r.exampleAttempts),'Margin fixture mismatch');
 }
 return p;
}
async function verifyServiceRecovery(opts,progression,p){
 if(opts.cutoff<'2026-12-10')return null;
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0'));
 check(p?.schemaVersion==='public-service-recovery-v1'&&p.availableByDate==='2026-12-10'&&p.period===7&&p.evidenceCutoff==='2026-12-03'&&p.baselinePairId===progression.result.pairId&&p.resultId==='31feb96109e0cd31ed03dc530f3f15fdaac4345f5c24abd238a21b5025193807'&&p.receiptSha256==='58fc4529f5f2826bf2b145d589aa3c64917211be0e4ea8f792832a956e2358b9'&&p.floorBp===5000&&p.timeCap===20,'Recovery scope mismatch');
 const {projectionId,...body}=p;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(body))))===projectionId,'Recovery aggregate checksum mismatch');
 check(p.simulatedAlternativeDecisionAdopted===true&&p.actualOutcomes===null&&p.actualLedgerPostings.length===0&&['canonicalAdoption','realWorldActionAllowed','collectionAuthorized','privateHistoryPublished','rawReceiptPublished','empiricalModelValidated','scheduledCycleExecutionEstablished','externalIndependentReviewClaimed'].every(k=>p[k]===false),'Recovery authority mismatch');
 for(const mode of ['realistic','integrated']){
  const w=p.worlds[mode],a=w.alternatives;
  check(w.selectedAlternative==='targeted'&&w.fixtureCount===20&&w.zeroEffectNoCompletion===true&&w.zeroEffectTargetedAllocationCents===5700000&&w.rows.map(r=>r.program).join(',')==='culture,economy,environment,planning,procurement,safety,water,wellbeing','Recovery fixtures mismatch');
  check(a.no_retry.additionalAllocationCents===0&&a.targeted.additionalAllocationCents===5700000&&a.full_retry.additionalAllocationCents===12000000,'Recovery allocation mismatch');
  for(const r of w.rows)check(r.targetedAttempts===(r.failedCohort>=2?2:0)&&r.fullAttempts===r.failedCohort&&r.targetedCompleted===Math.floor(r.targetedAttempts/2)&&r.fullCompleted===Math.floor(r.fullAttempts/2),'Recovery outcomes mismatch');
  for(const v of Object.values(a)){const b=v.simulatedBudget;check(v.transferCents===0&&b.annualEnvelopeCents===350000000&&b.annualEnvelopeCents===b.reservedCents+b.unassignedCents&&b.reservedCents===b.allocatedCents+b.unallocatedReservedCents&&Object.values(v.resources).every(r=>r.demand>=0&&r.demand<=r.capacity),'Recovery conservation mismatch');}
  check(w.rows.reduce((n,r)=>n+r.targetedAllocationCents,0)===a.targeted.additionalAllocationCents&&w.rows.reduce((n,r)=>n+r.fullAllocationCents,0)===a.full_retry.additionalAllocationCents,'Recovery row allocation mismatch');
 }
 return p;
}
async function verifyCoordinatedRecovery(opts,recovery,p){
 if(opts.cutoff<'2026-12-11')return null;
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(p?.schemaVersion==='public-coordinated-recovery-test-v1'&&p.availableByDate==='2026-12-11'&&p.period===recovery.period&&p.baselineRecoveryResultId===recovery.resultId&&p.summary.evidenceCutoff===recovery.evidenceCutoff&&p.projectionId==='bc71df245031402ec274624fe28bbde68a088480f668c7059144b026165c3601','Coordinated test scope mismatch');
 const {projectionId,...body}=p;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId,'Coordinated summary checksum mismatch');
 check(p.actualOutcomes===null&&['canonicalAdoption','actualDecisionAdopted','realWorldActionAllowed','collectionAuthorized','privateHistoryPublished','rawReceiptPublished','empiricalModelValidated','scheduledCycleExecutionEstablished','externalIndependentReviewClaimed'].every(k=>p[k]===false),'Coordinated authority mismatch');
 return p;
}
async function verifyCorrectiveRecovery(opts,coordinated,p){
 if(opts.cutoff<'2026-12-14')return null;
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(p?.schemaVersion==='public-corrective-recovery-test-v1'&&p.availableByDate==='2026-12-14'&&p.period===coordinated.period&&p.predecessorProjectionId===coordinated.projectionId&&p.evidenceCutoff===coordinated.summary.evidenceCutoff&&p.recordId==='975ee268bbc26ec86025b174d79e353c03f06c961c32d385653ee339ca1290ae'&&p.projectionId==='0cdd8ab68559e8e108cc1bc0512240d748e1aa226abf8f9b9549052921bd2fe6','Corrective test scope mismatch');
 const {projectionId,...body}=p;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId,'Corrective summary checksum mismatch');
 check(p.actualOutcomes===null&&["canonicalAdoption","actualDecisionAdopted","realWorldActionAllowed","collectionAuthorized","privateHistoryPublished","rawReceiptPublished","empiricalModelValidated","scheduledCycleExecutionEstablished","externalIndependentReviewClaimed"].every(k=>p[k]===false),'Corrective authority mismatch');
 return p;
}
async function verifyEighthExecution(opts,progression,correction,p){
 if(opts.cutoff<'2026-12-14')return null;
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(p?.schemaVersion==='public-eighth-execution-summary-v1'&&p.period===8&&p.availableByDate==='2026-12-14'&&p.previousResultId===progression.resultId&&p.correctiveProjectionId===correction.projectionId&&p.projectionId==='3a4af48bc16c6b101f78c06b4377af670a15dae997efd715b83da74b3ccf59f8','Eighth summary scope mismatch');
 const {projectionId,...body}=p;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId,'Eighth summary checksum mismatch');
 check(p.actualOutcomes===null&&p.actualLedgerPostings.length===0&&['canonicalAdoption','realWorldActionAllowed','collectionAuthorized','privateHistoryPublished','rawReceiptPublished','empiricalModelValidated','persistentHostedStorageEstablished'].every(k=>p[k]===false),'Eighth authority mismatch');
 for(const w of Object.values(p.worlds)){const b=w.budget;check(b.allocatedCents+b.unallocatedReservedCents===b.reservedCents&&b.reservedCents+b.unassignedCents===b.annualEnvelopeCents&&Object.values(w.programs).reduce((n,r)=>n+r.allocatedCents,0)===b.allocatedCents&&w.housing.opening-w.programs.planning.completed===w.housing.closing,'Eighth budget or housing stock mismatch');}
 return p;
}
export async function loadGovernmentContinuation(opts,linked){
 // Both retained receipts are produced from one exact server replay. The
 // previous six-period endpoint remains a fail-closed historical fallback.
 let c;
 try{c=isStatic()?await publishedContext():await fetch(new URL('api/government-continuation',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Matched continuation unavailable');return x.json();});}
 catch(e){if(opts.signal?.aborted)throw e;return {paired:await loadPairedGovernment(opts,linked),progression:null};}
 const paired=await loadPairedGovernment(opts,linked,c.pairedGovernment);
 let progression=null;
 try{progression=await verifyProgressionGovernment(opts,paired,c.progressionGovernment);}catch(e){if(opts.signal?.aborted)throw e;}
 let transitAlternative=null;
 if(progression)try{transitAlternative=await verifyTransitAlternative(opts,progression,c.transitAlternative);}catch(e){if(opts.signal?.aborted)throw e;}
 let transitFeedback=null;
 if(transitAlternative)try{transitFeedback=await verifyTransitFeedback(opts,transitAlternative,c.transitFeedback);}catch(e){if(opts.signal?.aborted)throw e;}
 let transitMargin=null;
 if(transitFeedback)try{transitMargin=await verifyTransitMargin(opts,transitFeedback,c.transitMargin);}catch(e){if(opts.signal?.aborted)throw e;}
 let serviceRecovery=null;
 if(progression)try{serviceRecovery=await verifyServiceRecovery(opts,progression,c.serviceRecovery);}catch(e){if(opts.signal?.aborted)throw e;}
 let coordinatedRecovery=null;
 if(serviceRecovery)try{coordinatedRecovery=await verifyCoordinatedRecovery(opts,serviceRecovery,c.coordinatedRecovery);}catch(e){if(opts.signal?.aborted)throw e;}
 let correctiveRecovery=null;
 if(coordinatedRecovery)try{correctiveRecovery=await verifyCorrectiveRecovery(opts,coordinatedRecovery,c.correctiveRecovery);}catch(e){if(opts.signal?.aborted)throw e;}
 let eighthExecution=null;
 if(progression&&correctiveRecovery)try{eighthExecution=await verifyEighthExecution(opts,progression,correctiveRecovery,c.eighthExecution);}catch(e){if(opts.signal?.aborted)throw e;}
 return {paired,progression,transitAlternative,transitFeedback,transitMargin,serviceRecovery,coordinatedRecovery,correctiveRecovery,eighthExecution};
}

export async function loadUtilityRateContext(opts){
 const r=isStatic()?(await publishedContext()).utilityRateContext:await fetch(new URL('api/utility-rate-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Utility charge context unavailable');return x.json();});
 check(r?.schemaVersion==='public-utility-rate-context-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Utility charges unavailable at cutoff');
 const p=r.record.proposal,s=p.source;
 check(p.schemaVersion==='reported-utility-rate-context-v1'&&p.classification==='reported_historical_utility_charge_context'&&p.cutoff===r.availableByDate&&p.entityId==='halifax-water-reported-metered-rates'&&p.accountingPerimeter==='halifax_water'&&p.currency==='CAD'&&["currentLegalTariff","actualHouseholdBill","actualUtilityRevenue","currentFinancialPosition","currentServiceCapacity","municipalTaxRevenue","legalEffectiveEndDates"].every(k=>p[k]===null)&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false,'Utility charge scope mismatch');
 const source={"publisher":"Halifax Water","title":"Rates & Charges","url":"https://www.halifaxwater.ca/rates-charges","observedOn":"2026-12-03","publishedOn":null,"originalSourceBytesRetained":false,"originalSourceSha256":null,"automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"legalTariffOrderVerified":false,"attribution":"Selected numerical facts from Halifax Water, Rates & Charges, observed December 3, 2026. Independent research; no endorsement implied."},canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(s.transcriptionGitBlob==='50fd7c9fac6e47d16b166c66e8e45bc9eee74ab5'&&Object.keys(source).every(k=>canonical(s[k])===canonical(source[k])),'Utility charge provenance mismatch');
 const keys=["key","effectiveFrom","service","chargeType","meterSizeMm","displayedValue","unit"],expected=[["jan-water","2026-01-01","water","metered_volume",null,1596,"cad_mills_per_cubic_metre"],["jan-wastewater","2026-01-01","wastewater","metered_volume",null,2425,"cad_mills_per_cubic_metre"],["apr-water","2026-04-01","water","metered_volume",null,1722,"cad_mills_per_cubic_metre"],["apr-wastewater","2026-04-01","wastewater","metered_volume",null,2591,"cad_mills_per_cubic_metre"],["apr-water-base","2026-04-01","water","daily_base",15,4274,"cad_ten_thousandths_per_day"],["apr-wastewater-base","2026-04-01","wastewater","daily_base",15,4603,"cad_ten_thousandths_per_day"]];
 check(p.factCount===6&&p.facts.length===6&&p.facts.every((x,i)=>JSON.stringify(keys.map(k=>x[k]))===JSON.stringify(expected[i])&&x.id===p.entityId+':'+x.key&&x.knownOn===r.availableByDate),'Utility charge facts mismatch');
 const v=Object.fromEntries(p.facts.map(x=>[x.key,x.displayedValue]));
 const changes=['water','wastewater'].map(service=>({service,fromEffectiveDate:'2026-01-01',toEffectiveDate:'2026-04-01',differenceMillsPerCubicMetre:v['apr-'+service]-v['jan-'+service]}));
 check(canonical(p.descriptiveVolumeRateChanges)===canonical(changes),'Utility charge arithmetic mismatch');
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0')),hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Utility charge context hash mismatch');return r;
}

export async function loadDevelopmentValueContext(opts){
 const r=isStatic()?(await publishedContext()).developmentValueContext:await fetch(new URL('api/development-value-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Development values unavailable');return x.json();});
 check(r?.schemaVersion==='public-development-value-context-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Development values unavailable at cutoff');
 const p=r.record.proposal,s=p.source;
 check(p.schemaVersion==='reported-development-value-context-v1'&&p.classification==='reported_historical_development_value_context'&&p.cutoff===r.availableByDate&&p.entityId==='halifax-reported-development-values'&&p.geography==='Halifax as reported by the Province of Nova Scotia'&&p.referencePeriod==='2026-09'&&p.comparisonPeriod==='2026-08'&&p.seasonalAdjustment==='seasonally_adjusted'&&p.municipalCrosswalkVerified===false&&p.geographyCode===null&&p.boundaryVintage===null&&p.currencyCode===null&&p.priceBasis===null&&["actualMunicipalExpenditure","municipalRevenue","completedUnits","currentFinancialPosition","projectLevelInvestment","currentHousingStock"].every(k=>p[k]===null)&&p.displayedSectorSumsReconcile===true&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false,'Development value scope mismatch');
 const source={"attribution":"Crown copyright, Province of Nova Scotia. Selected numerical facts reported November 12 and November 19, 2026; no government endorsement implied.","automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"copyrightURL":"https://novascotia.ca/copyright","originalSourceBytesRetained":false,"originalSourceSha256":null,"publications":[{"publishedOn":"2026-11-12","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"Building permits, September 2026","sourceURL":"https://novascotia.ca/finance/statistics/news.asp?id=22493","underlyingTable":"34-10-0292-01"},{"publishedOn":"2026-11-19","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"Building construction, September 2026","sourceURL":"https://novascotia.ca/finance/statistics/news.asp?id=22513","underlyingTable":"34-10-0293-01"}]},canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(s.transcriptionGitBlob==='5237f974ff57d72886bdc506d6a63728b404258d'&&Object.keys(source).every(k=>canonical(s[k])===canonical(source[k])),'Development value provenance mismatch');
 const keys=["key","series","sector","amountTenthsMillions","monthlyChangeTenthsPercent"],expected=[["permit-residential","permit_value","residential",483,-533],["permit-nonresidential","permit_value","nonresidential",630,572],["investment-total","construction_investment","total",2404,-38],["investment-residential","construction_investment","residential",1834,-43],["investment-nonresidential","construction_investment","nonresidential",570,-20]];
 check(p.factCount===5&&p.facts.length===5&&p.facts.every((x,i)=>JSON.stringify(keys.map(k=>x[k]))===JSON.stringify(expected[i])&&x.id===p.entityId+':'+x.key&&x.knownOn===r.availableByDate),'Development value facts mismatch');
 const v=Object.fromEntries(p.facts.map(x=>[x.key,x.amountTenthsMillions]));
 check(v['permit-residential']+v['permit-nonresidential']===1113&&v['investment-residential']+v['investment-nonresidential']===v['investment-total'],'Development value arithmetic mismatch');
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0')),hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Development value context hash mismatch');return r;
}

export async function loadPriceIndexContext(opts){
 const r=isStatic()?(await publishedContext()).priceIndexContext:await fetch(new URL('api/price-index-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Price indices unavailable');return x.json();});
 check(r?.schemaVersion==='public-price-index-context-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.privateHistoryPublished===false&&r.persisted===false&&r.modelAdmissionAllowed===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false,'Price indices unavailable at cutoff');
 const p=r.record.proposal,s=p.source;
 check(p.schemaVersion==='reported-price-index-context-v1'&&p.classification==='reported_historical_price_index_context'&&p.cutoff===r.availableByDate&&p.entityId==='halifax-reported-price-indices'&&p.geographyCode===null&&p.boundaryVintage===null&&p.municipalCrosswalkVerified===false&&["currentHouseholdExpenditure","currentHouseholdIncome","currentRent","currentHomeSalePrice","currentHousingAffordability","municipalOperatingCostInflation","currentFinancialPosition"].every(k=>p[k]===null)&&p.modelAdmissionAllowed===false&&p.collectionAuthorized===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&p.decision.actualDecisionAdopted===false&&p.decision.simulatedDecisionAdopted===false,'Price-index scope mismatch');
 const source={"attribution":"Crown copyright, Province of Nova Scotia. Selected reported statistical facts from November 16 and 18, 2026. No government endorsement implied.","automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"copyrightURL":"https://novascotia.ca/copyright","originalSourceBytesRetained":false,"originalSourceSha256":null,"publications":[{"publishedOn":"2026-11-16","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"Consumer price index, October 2026","sourceURL":"https://novascotia.ca/finance/statistics/news.asp?id=22503","underlyingTable":"18-10-0004-01"},{"publishedOn":"2026-11-18","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"New housing price index, October 2026","sourceURL":"https://novascotia.ca/finance/statistics/news.asp?id=22509","underlyingTable":"18-10-0205-01"}]},canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 check(s.transcriptionGitBlob==='97067bb9894dbdd2b37ad69c97a46b1a785fc557'&&Object.keys(source).every(k=>canonical(s[k])===canonical(source[k])),'Price-index provenance mismatch');
 const keys=["key","measure","geography","referencePeriod","comparisonPeriod","comparisonKind","changeTenthsPercent","seasonalAdjustment"],expected=[["cpi-halifax-year","all_items_cpi","Halifax as reported","2026-10","2025-10","year_over_year",58,"not_seasonally_adjusted"],["cpi-ns-year","all_items_cpi","Nova Scotia","2026-10","2025-10","year_over_year",59,"not_seasonally_adjusted"],["cpi-canada-year","all_items_cpi","Canada","2026-10","2025-10","year_over_year",31,"not_seasonally_adjusted"],["cpi-halifax-month","all_items_cpi","Halifax as reported","2026-10","2026-09","month_over_month",5,"not_seasonally_adjusted"],["cpi-ns-month","all_items_cpi","Nova Scotia","2026-10","2026-09","month_over_month",4,"not_seasonally_adjusted"],["cpi-canada-month","all_items_cpi","Canada","2026-10","2026-09","month_over_month",2,"not_seasonally_adjusted"],["nhpi-halifax-year","new_housing_price_index","Halifax CMA as reported","2026-10","2025-10","year_over_year",-2,null],["nhpi-halifax-ytd","new_housing_price_index","Halifax CMA as reported","2026-01/2026-10","2025-01/2025-10","year_to_date",14,null]];
 check(p.factCount===8&&p.facts.length===8&&p.facts.every((x,i)=>JSON.stringify(keys.map(k=>x[k]))===JSON.stringify(expected[i])&&x.id===p.entityId+':'+x.key&&x.knownOn===r.availableByDate),'Price-index facts mismatch');
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0')),hash=async v=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(encoded(v))));
 const {projectionId,...body}=r;check(await hash(body)===projectionId&&await hash(p)===r.record.id,'Price-index context hash mismatch');return r;
}

export async function loadOperatingReassessment(opts){
 const r=isStatic()?(await publishedContext()).operatingReassessment:await fetch(new URL('api/operating-reassessment',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Reassessment unavailable');return x.json();});
 check(r?.schemaVersion==='public-retained-operating-reassessment-v1'&&r.availableByDate==='2026-12-03'&&r.availableByDate<=opts.cutoff&&r.classification==='archived_candidate_reassessment_not_scheduled_execution'&&r.privateHistoryPublished===false&&r.collectionAuthorized===false&&r.realWorldActionAllowed===false&&r.recurringGovernmentCycleEstablished===false,'Reassessment unavailable at cutoff');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const encoded=v=>canonical(v).replace(/[\u0080-\uffff]/g,ch=>'\\u'+ch.charCodeAt(0).toString(16).padStart(4,'0')),hash=async s=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)));
 const {projectionId,...body}=r,p=r.receipt.review.body;
 check(await hash(encoded(body))===projectionId&&r.receiptSha256==='36c4ef27a9b5c417fdb3fcdd63dc5ec46057fe2151e9eb0bf6dcf4f3854b4c9b'&&await hash(encoded(r.receipt)+'\n')===r.receiptSha256&&r.receipt.review.reviewId==='44499e4c3d2f3426ddd0c7dd3cf154a9c8fb2be0d92a75373463c1f5b3baa64a'&&await hash(encoded(p))===r.receipt.review.reviewId,'Reassessment identity mismatch');
 check(r.receipt.workflowEvent==='pull_request'&&r.receipt.workflowRunId==='47195719934'&&p.parent.period===7&&p.nextExplicitPeriod===8&&p.retainedCheckpoint.sequence===28&&p.retainedCheckpoint.evidenceComponentCount===772&&p.currentCheckpoint.evidenceComponentCount===794&&p.currentModelFacingComponentCount===684&&p.frozenModelFacingIdentity===p.currentModelFacingIdentity&&p.reviewDisposition==='retained_context_changed_without_model_parameter_admission'&&p.newSimulatedPeriods===0&&p.sourceRequestsDuringReview===0&&p.observationsAdmittedDuringReview===0&&p.simulatedDecisionAdopted===false&&p.actualDecisionAdopted===false&&p.modelRecalibrated===false&&p.newModelParameterAdmissionEstablished===false&&p.realWorldActionAllowed===false,'Unsafe reassessment scope');
 return r;
}

export async function loadCouncilIntelligenceLeads(opts){
 const r=isStatic()?(await publishedContext()).councilIntelligenceLeads:
 await fetch(new URL('api/council-intelligence-leads',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Council discovery unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed','originalSourceBytesRetained','primaryCouncilResolutionVerified','representativeEngagementEstablished','monitoringEstablished'];
 check(r?.schemaVersion==='public-council-intelligence-leads-v1'&&r.classification==='research_navigation_only_not_admitted_evidence'&&r.availableByDate==='2026-12-03'&&dateString(opts.cutoff)&&flags.every(k=>r[k]===false),'Council discovery boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='f354ca80ab0e081b2f692be051cfc0876e21e183'&&/^[0-9a-f]{64}$/.test(r.sourceRecordSha256),'Council discovery identity mismatch');
 const ids=['council-2026-12-01-15-2-1','council-2026-12-01-15-2-2','engagement-peninsula-south-2026-10-11','engagement-young-district-2026-11-13','finance-2026-09-29-actuals'];
 check(Array.isArray(r.entries)&&r.entries.length===ids.length&&r.entries.every((e,i)=>e.id===ids[i]&&e.outcome===null&&['secondary_agenda_index','publisher_public_notice','publisher_project_catalogue'].includes(e.sourceRole)&&['money','delivery','services?department=mobility','services?department=planning'].includes(e.route)&&(e.eventOn===null||(dateString(e.eventOn)&&e.eventOn<=r.availableByDate))&&/^https:\/\/(civic-lens\.ca|engagehalifax\.ca)\//.test(e.url)),'Council discovery entry mismatch');
 return opts.cutoff<r.availableByDate?null:r;
}

export async function loadBudgetDirectionContext(opts){
 const r=isStatic()?(await publishedContext()).budgetDirectionContext:
 await fetch(new URL('api/budget-direction-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Budget direction unavailable');return x.json();});
 check(r?.schemaVersion==='public-budget-direction-context-v1'&&r.availableByDate==='2026-12-03'&&dateString(opts.cutoff)&&r.collectionAuthorized===false&&r.modelAdmissionAllowed===false&&r.realWorldActionAllowed===false&&r.monitoringEstablished===false&&r.actualLedgerPostings.length===0,'Budget direction boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='1babad13715befc149bbd74a4c198a451856844a'&&/^[0-9a-f]{64}$/.test(r.sourceRecordSha256),'Budget direction identity mismatch');
 check(d.classification==='cross_reported_preliminary_budget_direction_not_adopted_budget'&&d.knownOn===r.availableByDate&&d.meetingOn==='2026-11-24'&&d.fiscalLabel==='2027/28'&&['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','originalSourceBytesRetained','primaryResolutionVerified'].every(k=>d[k]===false)&&['finalTaxRate','currentAuditedPosition','verifiedSavings','currencyCode'].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0,'Budget direction record boundary mismatch');
 const expected=[['initial-bill-increase',680],['target-bill-increase',540],['relative-reduction-request',20],['additional-net-expenditure',46200000],['savings-gap',12000000],['community-sessions',9],['survey-responses',875]];
 check(d.facts.length===expected.length&&d.facts.every((f,i)=>f.id===expected[i][0]&&f.value===expected[i][1]&&f.sourceIds.length>=2&&f.sourceIds.every(id=>d.sources.some(s=>s.id===id)))&&d.facts.at(-1).stage==='reported_strict_lower_bound'&&r.derived.unroundedRequestedIncreaseBp===544&&r.derived.reportedDisplayedGapBp===140,'Budget direction fact mismatch');
 return opts.cutoff<r.availableByDate?null:r;
}

// Explicit CAD inputs; never infer a tax rate or a spending reduction from this exercise.
export function fiscalOptions({targetCents,recurringSavingsCents,recurringCostsCents,oneTimeSavingsCents,implementationCostsCents}){
 const inputs=[targetCents,recurringSavingsCents,recurringCostsCents,oneTimeSavingsCents,implementationCostsCents];
 check(inputs.every(x=>Number.isSafeInteger(x)&&x>=0&&x<=99999999999),'Explicit bounded nonnegative CAD inputs required');
 const recurring=recurringSavingsCents-recurringCostsCents,first=recurring+oneTimeSavingsCents-implementationCostsCents;
 return {classification:'conditional_incremental_arithmetic_not_a_budget_or_forecast',recurringNetCents:recurring,firstYearNetCents:first,recurringGapCents:targetCents-recurring,firstYearGapCents:targetCents-first,actualLedgerPostings:[],adopted:false,realWorldActionAllowed:false};
}
export function illustrativeBill(baseCents,bp){
 check(Number.isSafeInteger(baseCents)&&baseCents>=0&&baseCents<=99999999999&&Number.isSafeInteger(bp)&&bp>=0&&bp<=10000,'Bounded bill assumption required');
 const increase=Math.floor((baseCents*bp+5000)/10000);
 return {baseCents,increaseCents:increase,illustrativeBillCents:baseCents+increase};
}

export async function loadAdaptiveSignalContext(opts){
 const r=isStatic()?(await publishedContext()).adaptiveSignalContext:
 await fetch(new URL('api/adaptive-signal-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Signal project unavailable');return x.json();});
 check(r?.schemaVersion==='public-adaptive-signal-context-v1'&&r.availableByDate==='2026-12-03'&&dateString(opts.cutoff)&&['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','empiricalValidationEstablished'].every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Signal project boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='73ec7184b4f035c2bd53e4d405e02bd45a88cee4'&&/^[0-9a-f]{64}$/.test(r.sourceRecordSha256),'Signal project identity mismatch');
 check(d.classification==='reported_project_scope_not_measured_outcomes'&&d.knownOn===r.availableByDate&&d.announcedOn==='2026-05-25'&&d.latestDatedUpdateInspected==='2026-08-24'&&['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','originalSourceBytesRetained'].every(k=>d[k]===false)&&['actualCommissioningDate','actualTotalCost','actualAnnualOperatingCost','actualTravelTimeEffect','actualTrafficCounts','qualifiedGeometry','currencyCode'].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0,'Signal project record boundary mismatch');
 check(d.funding.length===2&&d.funding[0].amountSourceDollars===700000&&d.funding[0].stage==='announced_contribution_not_total_cost'&&d.funding[1].amountSourceDollars===1000000&&d.funding[1].stage==='separate_reported_budget_not_this_project','Funding scopes mismatch');
 check(d.sites.length===8&&new Set(d.sites.map(x=>x.id)).size===8&&d.sites.filter(x=>x.area==='Dartmouth').length===3&&d.sites.filter(x=>x.area==='Halifax').length===5&&d.sites.every(x=>x.geometry===null&&x.commissioningDate===null)&&d.concurrentChanges.length===4&&d.accessObservation.retryAllowed===false,'Signal sites or restriction mismatch');
 return opts.cutoff<r.availableByDate?null:r;
}

// Constant annual exposure and cost, zero real discount: screening arithmetic only.
export function signalBreakEven({capitalCents,annualOperatingCents,years,annualPersonJourneys,valuePerPersonHourCents}){
 check([capitalCents,annualOperatingCents].every(x=>Number.isSafeInteger(x)&&x>=0&&x<=99999999999),'Bounded nonnegative CAD cost required');
 check(Number.isSafeInteger(years)&&years>=1&&years<=50&&Number.isSafeInteger(annualPersonJourneys)&&annualPersonJourneys>=1&&annualPersonJourneys<=100000000&&Number.isSafeInteger(valuePerPersonHourCents)&&valuePerPersonHourCents>=1&&valuePerPersonHourCents<=100000,'Positive bounded life, journeys and value of time required');
 const life=BigInt(years),total=BigInt(capitalCents)+BigInt(annualOperatingCents)*life,den=BigInt(annualPersonJourneys)*BigInt(valuePerPersonHourCents)*life;
 const seconds=(total*3600n+den-1n)/den;
 return {classification:'conditional_zero_discount_time_value_screen_not_forecast',lifeCostCents:Number(total),minimumWholeSeconds:Number(seconds),realDiscountRate:0,empiricalValidationEstablished:false,actualLedgerPostings:[],adopted:false};
}

export async function loadCouncilDecisionBriefs(opts){
 const r=isStatic()?(await publishedContext()).councilDecisionBriefs:
 await fetch(new URL('api/council-decision-briefs',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Decision briefs unavailable');return x.json();});
 check(r?.schemaVersion==='public-council-decision-briefs-v1'&&r.availableByDate==='2026-12-03'&&dateString(opts.cutoff)&&['sourceCollectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','monitoringEstablished'].every(k=>r[k]===false)&&r.actualLedgerPostings.length===0&&r.verifiedCashSavings===null,'Brief authority boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='b2a98046255ac466320802f9ceb9ade1431ff7d9'&&/^[0-9a-f]{64}$/.test(r.sourceRecordSha256),'Brief identity mismatch');
 check(d.classification==='independent_research_briefs_not_adopted_decisions'&&d.knownOn===r.availableByDate&&['originalSourceBytesRetained','primaryResolutionsAuthenticated','modelAdmissionAllowed','collectionAuthorized','realWorldActionAllowed','representativeEngagementEstablished','monitoringEstablished'].every(k=>d[k]===false)&&d.actualLedgerPostings.length===0,'Brief record boundary mismatch');
 check(d.briefs.length===2&&d.briefs[0].id==='municipal-service-review-2026-12-01'&&d.briefs[1].id==='robie-transit-engagement-2026-12-03'&&d.sources.length===3&&d.holds.length===2&&d.holds.every(x=>x.retryAllowed===false)&&d.briefs.every(b=>b.knownOn===r.availableByDate&&b.actualDecisionAuthenticated===false&&b.simulatedPolicyAdopted===false&&b.actualCost===null&&b.actualOutcome===null&&b.options.length===3&&b.sourceIds.every(id=>d.sources.some(s=>s.id===id))&&['money','services?department=mobility'].includes(b.route)),'Brief source and outcome mismatch');
 const a=d.briefs[0],b=d.briefs[1],facts=Object.fromEntries(a.facts.map(f=>[f.id,f.value]));
 check(a.eventOn==='2026-12-01'&&a.followUp.window==='March 2027'&&a.facts.length===10&&facts.opportunities===65&&facts['adopted-priorities']===45&&facts.in_progress_or_exploration===29&&facts['future-evaluation']===16&&facts.removed===1&&facts['other-consideration']===19&&facts['proposal-priorities']===46&&facts['impact-low']===11900000&&facts['impact-high']===56000000&&facts['proposal-impact-upper']===57000000&&b.facts.length===0&&b.eventOn===null&&b.followUp.window===null,'Brief factual scope mismatch');
 return opts.cutoff<r.availableByDate?null:r;
}

export async function loadEngagementCalendar(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-03')return null;
 const r=isStatic()?(await publishedContext()).engagementCalendar:
 await fetch(new URL('api/engagement-calendar',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Engagement calendar unavailable');return x.json();});
 check(r?.schemaVersion==='public-engagement-calendar-v1'&&r.availableByDate==='2026-12-03'&&['sourceCollectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','monitoringEstablished'].every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Engagement authority boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='612f2781d39d9f4875f6e6a8de27a840070883b6'&&/^[0-9a-f]{64}$/.test(r.sourceRecordSha256),'Engagement identity mismatch');
 check(d.schemaVersion==='engagement-calendar-transcription-v1'&&d.classification==='public_notice_metadata_not_participant_evidence'&&d.knownOn===r.availableByDate&&d.timezone==='America/Halifax'&&d.revision===1&&['originalSourceBytesRetained','broadReuseLicenceEstablished','automatedCollectionAuthorized','sourceContentPublicationAllowed','personalDataRetained','participantResponsesRetained','representativeEngagementEstablished','modelAdmissionAllowed','realWorldActionAllowed','monitoringEstablished'].every(k=>d[k]===false)&&d.actualLedgerPostings.length===0,'Engagement privacy boundary mismatch');
 const ids=['transit-access-followup','connector-openhouse-1','connector-openhouse-2','connector-survey','mass-timber-closure','planning-council-approach','connector-report'];
 check(d.items.length===ids.length&&d.items.every((e,i)=>e.id===ids[i]&&e.outcome===null&&['services?department=mobility','services?department=planning'].includes(e.route)&&(e.startOn===null||dateString(e.startOn))&&(e.endOn===null||dateString(e.endOn))&&d.sources.some(s=>s.id===e.sourceId))&&d.sources.length===3&&d.sources.every(s=>s.url.startsWith('https://engagehalifax.ca/')&&s.observedOn===d.knownOn),'Engagement item mismatch');
 check(d.items[0].endOn==='2026-12-18'&&d.items[0].basis==='indexed_deadline_not_visible_in_opened_text'&&d.items[4].reportedClosed===true&&d.items[6].endOn===null&&d.items[6].window==='Early 2027'&&d.context.connectorStudyReportedRanking.methodologyIndependentlyVerified===false,'Engagement date or ranking scope mismatch');
 return r;
}
export function engagementNoticeStatus(item,cutoff){
 if(item.basis==='indexed_deadline_not_visible_in_opened_text')return cutoff>item.endOn?'Indexed deadline passed; closure unverified':'Indexed deadline; confirm with publisher';
 if(item.basis==='publisher_reported_closed')return 'Closure reported by publisher';
 if(item.basis==='municipal_project_page_reported_council_step')return 'Council step reported by project page';
 if(item.basis==='publisher_expected_window_not_deadline')return 'Expected window; no exact date';
 if(item.endOn&&cutoff>item.endOn)return 'Announced date passed; outcome unverified';
 if(item.startOn&&cutoff<item.startOn)return 'Announced upcoming date';
 return 'Within announced date window; current status unverified';
}

export async function loadTransitDraftBudget(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).transitDraftBudget:
 await fetch(new URL('api/transit-draft-budget',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Transit draft unavailable');return x.json();});
 check(r?.schemaVersion==='public-transit-draft-budget-v1'&&r.availableByDate==='2026-12-04'&&['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'].every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Transit draft authority boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='e3da51ee1cd874258184351462981bbe0d5279f2'&&/^[0-9a-f]{64}$/.test(r.sourceRecordSha256),'Transit draft identity mismatch');
 check(d.classification==='primary_pdf_text_extraction_not_byte_qualified_draft_budget'&&d.knownOn===r.availableByDate&&d.reportOn==='2026-02-04'&&d.meetingOn==='2026-02-11'&&d.fiscalLabel==='2026/27'&&['originalSourceBytesRetained','sourceContentPublicationAllowed','independentReviewCompleted','primaryResolutionAuthenticated','adoptedBudgetAuthenticated','modelAdmissionAllowed','collectionAuthorized','realWorldActionAllowed'].every(k=>d[k]===false)&&['currentAuditedPosition','verifiedSavings','currencyCode'].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0,'Transit draft scope mismatch');
 check(d.source.url==='https://pub-halifax.escribemeetings.com/filestream.ashx?DocumentId=4107'&&d.source.pageImagesVerified===false&&d.accessObservation.url===d.source.url&&d.accessObservation.retryAllowed===false&&d.accessObservation.httpStatus===null,'Transit draft source restriction mismatch');
 const expected=[['actual-2024-25',151319710,79199980,72119729],['budget-2025-26',147858000,84395400,63462600],['projection-2025-26',148580000,84031000,64549000],['draft-2026-27',158012700,91448600,66564100]];
 check(d.totals.length===4&&d.totals.every((x,i)=>x.id===expected[i][0]&&x.expenditure===expected[i][1]&&x.revenueMagnitude===expected[i][2]&&x.reportedNet===expected[i][3]),'Transit draft totals mismatch');
 const prior=d.totals[1],draft=d.totals[3],sum=a=>a.reduce((n,x)=>n+x.amount,0),p=d.recommendedReductionPackage;
 check(d.changes.length===14&&d.changes.every(x=>Number.isSafeInteger(x.amount))&&sum(d.changes)===draft.reportedNet-prior.reportedNet&&sum(d.draftRevenue)===draft.revenueMagnitude&&sum(d.draftServiceNet)===draft.reportedNet&&d.reportedNetChange===3101500&&r.derived.netResiduals.join() === '1,0,0,0'&&r.derived.operatingChangesSum===3101500&&p.totalMagnitude===859700&&p.discretionaryMagnitude+p.capitalTimingOperatingMagnitude===p.totalMagnitude&&p.includedInDisplayedDraft===null&&p.verifiedRecurringSavings===null,'Transit draft arithmetic or overlap mismatch');
 return r;
}

// Complete nonrealization of selected projected *increments*, never total revenues.
export function transitDraftIncrementRisk(record){
 const expected=[['local-transit-tax',-6007100,'Projected local transit tax revenue increase'],['fare-other-revenue',-1046100,'Projected fares and other revenue adjustments'],['fuel',-1417600,'Projected fuel cost reduction']];
 check(record?.classification==='primary_pdf_text_extraction_not_byte_qualified_draft_budget'&&record.adoptedBudgetAuthenticated===false&&record.modelAdmissionAllowed===false&&record.verifiedSavings===null&&record.currencyCode===null&&record.totals?.length===4&&record.totals[1].reportedNet===63462600&&record.totals[3].reportedNet===66564100&&record.changes?.length===14,'Exact retained draft scope required');
 const magnitudes=expected.map(([id,value,label])=>{
  const rows=record.changes.filter(x=>x.id===id);
  check(rows.length===1&&rows[0].amount===value,'Exact projected draft increment required');
  return {id,label,magnitude:-value};
 });
 const make=(id,label,missingRevenue,missingFuelReduction)=>{
  const net=66564100+missingRevenue+missingFuelReduction;
  return {id,label,missingRevenue,missingFuelReduction,net,gap:net-63462600};
 };
 return {classification:'conditional_increment_nonrealization_not_forecast',cases:[
  make('draft','Draft assumptions realized',0,0),
  make('tax',magnitudes[0].label+' not realized',magnitudes[0].magnitude,0),
  make('fare',magnitudes[1].label+' not realized',magnitudes[1].magnitude,0),
  make('fuel',magnitudes[2].label+' not realized',0,magnitudes[2].magnitude),
  make('all','All three projected changes not realized',magnitudes[0].magnitude+magnitudes[1].magnitude,magnitudes[2].magnitude)
 ],automaticStaffReductionApplied:false,modelAdmissionAllowed:false,adopted:false,realWorldActionAllowed:false,actualLedgerPostings:[]};
}

// Explicit incremental assumptions, in whole displayed source-dollar units.
// No recommended reduction is applied automatically.
export function transitDraftStress({revenueShortfallBp,additionalRecurringReduction,additionalRecurringCost,oneTimeImplementationCost}){
 const bounded=x=>Number.isSafeInteger(x)&&x>=0&&x<=999999999;
 check(Number.isInteger(revenueShortfallBp)&&revenueShortfallBp>=0&&revenueShortfallBp<=10000&&[additionalRecurringReduction,additionalRecurringCost,oneTimeImplementationCost].every(bounded),'Explicit bounded nonnegative whole-dollar assumptions required');
 const prior=63462600,draft=66564100,revenues=91448600;
 const revenueShortfall=Number((BigInt(revenues)*BigInt(revenueShortfallBp)+9999n)/10000n);
 const beforeOneTime=draft+revenueShortfall+additionalRecurringCost-additionalRecurringReduction;
 const firstYear=beforeOneTime+oneTimeImplementationCost;
 return {classification:'conditional_draft_budget_arithmetic_not_adopted_budget',revenueShortfall,beforeOneTime,firstYear,beforeOneTimeGap:beforeOneTime-prior,firstYearGap:firstYear-prior,automaticStaffReductionApplied:false,actualLedgerPostings:[],modelAdmissionAllowed:false,adopted:false,realWorldActionAllowed:false};
}

/** Retrospective one-year comparisons on one exact retained annual report.
 * No independent time-vintage forecast, intervention estimate or current value.
 * Arithmetic in basis points; source percentages remain rounded whole values.
 */
export function transitReliabilityBenchmark(doc){
 const b=doc?.bundle,review='halifax-transit-annual-independent-review-20261111';
 check(doc?.entry?.id==='transit'&&doc.artifactSha256==='bf72517583e3f9bec89fe5a776046df268b877d35a0bae6791f0bc0fcad72fb9'&&doc.receipt?.evidenceId===review&&doc.receipt.status==='accepted'&&doc.receipt.bundleSha256===doc.artifactSha256,'Exact qualified annual transit evidence required');
 check(b?.schemaVersion==='halifax-transit-annual-service-v1'&&b.publication?.reviewId===review&&b.currentStatusVerified===false&&b.reliabilityContext?.observationCounts===null&&b.reliabilityContext.historicalComparabilityVerified===false&&b.reliabilityContext.earlyArrivalBoundaryEstablished===false,'Transit reliability scope mismatch');
 const rows=b.records.filter(x=>x.groupId==='reliability').sort((a,c)=>a.yearAsReported.localeCompare(c.yearAsReported));
 check(rows.length===7&&rows.every((x,i)=>{const y=2018+i,end=String((y+1)%100).padStart(2,'0');return x.id==='transit-on-time-'+y+'-'+end&&x.yearAsReported===y+'/'+end&&x.measureAsReported==='Annual Overall On Time Performance'&&x.unit==='percent'&&Number.isInteger(x.value)&&x.value>=0&&x.value<=100&&x.pdfPage===49;}),'Exact consecutive annual reliability rows required');
 const t=b.reliabilityContext.currentYearTarget;
 check(t.yearAsReported===rows.at(-1).yearAsReported&&t.actualPercent===rows.at(-1).value&&t.percent===85&&t.gapPercentagePoints===t.percent-t.actualPercent,'Historical target scope mismatch');
 const v=rows.map(x=>x.value*100),methods=[
  ['persistence','Last reported year',a=>a.at(-1)],
  ['trailing_mean_3','Mean of prior three years',a=>Math.round(a.slice(-3).reduce((s,x)=>s+x,0)/3)],
  ['last_change','Repeat prior annual change',a=>2*a.at(-1)-a.at(-2)]
 ];
 const scores=methods.map(([id,label,forecast])=>{
  const folds=[];
  for(let i=3;i<v.length;i++){
   const predictedBp=Math.max(0,Math.min(10000,forecast(v.slice(0,i))));
   folds.push({targetYear:rows[i].yearAsReported,trainingThrough:rows[i-1].yearAsReported,trainingYears:i,split:i===v.length-1?'final_holdout':'development',actualBp:v[i],predictedBp,absoluteErrorBp:Math.abs(predictedBp-v[i])});
  }
  const development=folds.slice(0,-1),final=folds.at(-1);
  return {id,label,folds,developmentAbsoluteErrorSumBp:development.reduce((s,x)=>s+x.absoluteErrorBp,0),developmentFoldCount:development.length,finalHoldoutAbsoluteErrorBp:final.absoluteErrorBp};
 });
 const minimum=Math.min(...scores.map(x=>x.developmentAbsoluteErrorSumBp));
 return {classification:'same_report_retrospective_reliability_benchmark_not_validated_forecast',artifactSha256:doc.artifactSha256,receiptSha256:doc.receiptSha256,reviewId:review,sourceURL:b.sourceURL,sourcePdfPage:49,reviewedOn:b.publication.reviewedOn,observationCount:null,reportedAnnualRowCount:rows.length,rows:rows.map(x=>({id:x.id,year:x.yearAsReported,reportedPercent:x.value})),historicalTarget:{year:t.yearAsReported,percent:t.percent,actualPercent:t.actualPercent,gapPercentagePoints:t.gapPercentagePoints},methods:scores,developmentLowestErrorMethodIds:scores.filter(x=>x.developmentAbsoluteErrorSumBp===minimum).map(x=>x.id),finalHoldoutYear:rows.at(-1).yearAsReported,currentPerformance:null,currentForecast:null,methodComparabilityEstablished:false,independentHistoricalVintagesEstablished:false,empiricalValidationEstablished:false,modelAdmissionAllowed:false,collectionAuthorized:false,realWorldActionAllowed:false,actualLedgerPostings:[]};
}

export async function loadMillCoveContext(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).millCoveContext:
 await fetch(new URL('api/mill-cove-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Mill Cove context unavailable');return x.json();});
 check(r?.schemaVersion==='public-mill-cove-ferry-context-v1'&&r.availableByDate==='2026-12-04'&&['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'].every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Mill Cove authority boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='830dc40fa38e10ba12df0deae88f87156424f724'&&/^[0-9a-f]{64}$/.test(r.sourceRecordSha256),'Mill Cove identity mismatch');
 check(d.classification==='dated_public_announced_funding_and_engagement_metadata_not_current_project_accounts'&&d.knownOn===r.availableByDate&&d.projectId==='mill-cove-ferry-phase-2'&&d.announcedOn==='2024-03-04'&&['originalSourceBytesRetained','broadReuseLicenceEstablished','sourceContentPublicationAllowed','collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','actualDecisionAdopted','simulatedDecisionAdopted'].every(k=>d[k]===false)&&['currencyCode','currentProjectCost','currentFundingAvailable','currentSpend','currentCompletionDate'].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0,'Mill Cove research scope mismatch');
 const expected=[['federal',155686984],['province',65000000],['municipality',38974016]];
 check(d.funding.length===3&&d.funding.every((f,i)=>f.id===expected[i][0]&&f.amount===expected[i][1]&&f.sourceId==='federal-20240304')&&r.announcedContributionTotal===d.funding.reduce((n,x)=>n+x.amount,0)&&r.announcedContributionTotal===259661000,'Mill Cove funding mismatch');
 const e=d.engagement,h=d.accessObservation,s=d.announcedScope;
 check(e.classification==='publisher_reported_land_use_engagement_completion_not_ferry_completion'&&e.reportedCompleteOn==='2026-11-16'&&e.eventOn==='2026-11-04'&&e.round===2&&e.participantCount===null&&['representativeEngagementEstablished','planningDecisionAuthenticated','constructionMilestoneAuthenticated'].every(k=>e[k]===false)&&s.originalExpectedCompletionFiscalYear==='2027/28'&&s.federalContributionConditionalOnEnvironmentalAssessmentAndIndigenousConsultation===true&&h.url==='https://pub-halifax.escribemeetings.com/filestream.ashx?DocumentId=3859'&&h.retryAllowed===false&&h.httpStatus===null&&h.sourceBytesRetained===false,'Mill Cove stage or access mismatch');
 return r;
}

// Funding sensitivity only: assume all originally announced contributions
// remain available for the same scope. No verified current project cost.
export function millCoveFundingCase({assumedCapitalNeed,additionalExternalContribution}){
 const valid=x=>Number.isSafeInteger(x)&&x>=0&&x<=9999999999;
 check(valid(assumedCapitalNeed)&&valid(additionalExternalContribution),'Explicit bounded whole source-dollar assumptions required');
 const announced=259661000,municipal=38974016;
 const gap=assumedCapitalNeed-announced-additionalExternalContribution;
 return {classification:'conditional_funding_gap_not_project_cost_estimate',assumedCapitalNeed,assumedOriginalFunding:announced,additionalExternalContribution,uncoveredGap:Math.max(0,gap),excessAssumedFunding:Math.max(0,-gap),municipalContributionIfItCoversAllGap:municipal+Math.max(0,gap),currentCostVerified:false,currentFundingVerified:false,actualLedgerPostings:[],modelAdmissionAllowed:false,adopted:false,realWorldActionAllowed:false};
}

export async function loadMarketStockContext(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).marketStockContext:
 await fetch(new URL('api/market-stock-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Market-stock context unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-market-stock-context-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Market-stock authority boundary mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='06a9ede4ba4ad5f272858249a8c35628c600987c'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Market-stock identity mismatch');
 check(d.schemaVersion==='reported-market-stock-transcription-v1'&&d.classification==='dated_reported_statistical_context_not_current_municipal_conditions'&&d.knownOn===r.availableByDate&&[...flags,'originalSourceBytesRetained','broadReuseLicenceEstablished','bulkRedistributionAuthorized','actualDecisionAdopted','simulatedDecisionAdopted','municipalCrosswalkVerified'].every(k=>d[k]===false)&&['currentHrmBusinessCount','currentHrmHousingStock','currentHrmHousingAvailability','currentHrmTaxRevenue','currentHomePrices'].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0,'Market-stock scope mismatch');
 check(d.facts.length===11&&d.facts.every(f=>Number.isSafeInteger(f.value)&&d.sources.some(s=>s.id===f.sourceId&&s.referencePeriod===f.referencePeriod)),'Market-stock facts mismatch');
 return r;
}

export async function loadEngagementFollowup(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).engagementFollowup:
 await fetch(new URL('api/engagement-followup',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Engagement follow-up unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-engagement-followup-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Engagement follow-up authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='f809b27fe826e9ef8a432c4990d344c544f9f6f2'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Engagement follow-up identity mismatch');
 check(d.schemaVersion==='community-engagement-followup-v1'&&d.classification==='dated_public_notice_facts_not_participant_evidence'&&d.knownOn===r.availableByDate&&d.timezone==='America/Halifax'&&[...flags,'originalSourceBytesRetained','broadReuseLicenceEstablished','automatedCollectionAuthorized','participantResponsesRetained','personalDataRetained','representativeEngagementEstablished','monitoringEstablished','actualDecisionAdopted','simulatedDecisionAdopted'].every(k=>d[k]===false)&&d.actualLedgerPostings.length===0,'Engagement privacy mismatch');
 check(d.items.length===4&&d.sources.length===3&&d.items.every(x=>x.outcome===null&&d.sources.some(s=>s.id===x.sourceId)&&['services?department=environment','services?department=mobility','services?department=culture'].includes(x.route)),'Engagement item mismatch');
 return r;
}
export function engagementFollowupStatus(item,cutoff){
 check(dateString(cutoff),'Valid evidence date required');
 switch(item.basis){
  case 'publisher_stated_survey_deadline':
   check(dateString(item.deadlineOn),'Valid deadline required');
   return cutoff>item.deadlineOn?'Announced deadline passed; closure unverified':'Announced deadline; confirm current availability';
  case 'publisher_expected_window_not_deadline':return 'Expected window; no scheduled date';
  case 'publisher_reported_past_webinar_and_report_availability':return 'Past webinar and report availability reported; findings not reviewed';
  case 'publisher_solicitation_without_verified_deadline':return 'Feedback requested; deadline unverified';
  default:throw Error('Unknown engagement notice basis');
 }
}

export async function loadConstructionPriceContext(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).constructionPriceContext:
 await fetch(new URL('api/construction-price-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Construction-price context unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-construction-price-context-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Construction-price authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='3913d044b438aa3e5c9bcf3f1c11a558366480eb'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Construction-price identity mismatch');
 check(d.schemaVersion==='construction-price-context-v1'&&d.classification==='dated_reported_contractor_price_index_changes_not_project_costs'&&d.knownOn===r.availableByDate&&[...flags,'originalSourceBytesRetained','broadReuseLicenceEstablished','bulkRedistributionAuthorized','municipalCrosswalkVerified','projectComparabilityVerified','actualDecisionAdopted','simulatedDecisionAdopted'].every(k=>d[k]===false)&&['currentProjectCost','currentMunicipalCapitalCostInflation','forecast'].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0,'Construction-price scope mismatch');
 const expected=[['res-halifax',590,true],['res-canada',270,false],['single',630,true],['townhouse',600,true],['highrise',580,true],['lowrise',560,true],['nonres-halifax',490,true],['nonres-15',430,false],['bus-depot',610,true],['shopping',560,true],['factory',540,true]];
 check(d.facts.length===expected.length&&d.facts.every((x,i)=>x.id===expected[i][0]&&x.changeBp===expected[i][1]&&x.illustrativeBridgeEligible===expected[i][2]&&x.referencePeriod==='2026-Q3'&&x.comparisonPeriod==='2025-Q3'&&x.seasonalAdjustment==='not_seasonally_adjusted')&&d.source.url==='https://novascotia.ca/finance/statistics/news.asp?id=22454'&&d.source.underlyingTable==='18-10-0289-01','Construction-price facts mismatch');
 return r;
}
export function constructionCostBridge({eligibleBase,excludedBase,changeBp}){
 const valid=x=>Number.isSafeInteger(x)&&x>=0&&x<=9999999999;
 check(valid(eligibleBase)&&valid(excludedBase),'Explicit bounded whole CAD assumptions required');
 check([490,540,560,580,590,600,610,630].includes(changeBp),'Only retained Halifax building-type annual changes are supported');
 const change=Math.floor((eligibleBase*changeBp+5000)/10000);
 return {classification:'conditional_historical_contractor_cost_bridge_not_project_estimate',eligibleBase,excludedCost:excludedBase,changeBp,change,adjustedEligibleCost:eligibleBase+change,total:eligibleBase+excludedBase+change,actualProjectCostVerified:false,forecast:false,actualLedgerPostings:[],modelAdmissionAllowed:false,realWorldActionAllowed:false};
}

export async function loadCouncilCapitalDocket(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).capitalDocket:
 await fetch(new URL('api/council-capital-docket',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Council capital docket unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-council-capital-docket-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Council docket authority mismatch');
 // Python city_state.canonical uses ensure_ascii=True, including the archive's licence attribution.
 const asciiJSON=v=>JSON.stringify(v).replace(/[\u007f-\uffff]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>asciiJSON(k)+':'+canonical(v[k])).join(',')+'}':asciiJSON(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='52a3f2c07fc33f2f2632c3922877efa70ce7ce84'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Council docket identity mismatch');
 check(d.schemaVersion==='council-capital-docket-context-v1'&&d.classification==='dated_secondary_agenda_proposals_and_primary_tender_notice_not_decisions'&&d.knownOn===r.availableByDate&&d.meetingOn==='2026-12-01'&&[...flags,'originalSourceBytesRetained','broadReuseLicenceEstablished','primaryCouncilResolutionVerified','primaryAwardVerified','actualDecisionAdopted','simulatedDecisionAdopted'].every(k=>d[k]===false)&&d.actualLedgerPostings.length===0&&d.currencyCode===null,'Council docket scope mismatch');
 check(d.sources.length===2&&d.sources[0].role==='primary_public_tender_notice'&&d.sources[1].role==='secondary_agenda_index_not_official_minutes'&&d.proposals.length===2&&d.proposals.every(x=>x.adopted===null&&x.sourceId==='agenda-index')&&d.proposals[0].proposedBudgetIncrease===675000&&d.proposals[0].proposedTenderAmount===null&&d.proposals[1].proposedBudgetIncrease===250000&&d.proposals[1].proposedTenderAmount===6363838&&d.tender.tenderId==='HRM-2025-0149'&&d.tender.portalStatus==='Closed'&&d.tender.closedOn==='2026-09-22'&&d.tender.actualAward===null&&d.tender.actualContractValue===null&&d.accessObservation.retryAllowed===false,'Council docket stage mismatch');
 const {designArchive:design,priorAwardProjectionId,...awardBody}=body;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(awardBody))))===priorAwardProjectionId,'Prior award projection identity mismatch');
 const {awardFollowup:f,priorProjectionId,...historical}=awardBody;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(historical))))===priorProjectionId,'Historical council docket identity mismatch');
 const a=f?.record,awardRaw=canonical(a)+'\n';
 check(f?.availableByDate==='2026-12-09'&&f.sourceGitBlob==='86f7e999ad8084cd0fd100864b6cc7e96fa76ccd'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(awardRaw)))===f.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(awardRaw).length+'\0'+awardRaw)))===f.sourceGitBlob,'Award research identity mismatch');
 check(a.knownOn===f.availableByDate&&a.tenderId===d.tender.tenderId&&a.sourceURL===d.sources[0].url&&a.portalStatus==='Awarded'&&a.reportedAwardOn==='2026-12-01'&&a.reportedAwardDisplayed===6127500&&a.priorCouncilProposalDisplayed===d.proposals[1].proposedTenderAmount&&a.vendorSummaryTableConflict===true&&['currencyCode','taxBasis','councilResolution','executedContractValue','actualExpenditure','outstandingCommitments','currentAppropriation','actualDeliveryOn'].every(k=>a[k]===null)&&[...flags,'sourceBytesRetained','broadReuseLicenceEstablished','actualDecisionAdopted','simulatedDecisionAdopted'].every(k=>a[k]===false)&&a.actualLedgerPostings.length===0,'Award research authority mismatch');
 const row=design?.row;
 check(design?.availableByDate==='2026-12-09'&&design.classification==='retained_tender_and_indexed_identifier_lead_not_verified_project_obligation'&&design.shardSha256==='cc81ae9b841443d2d52c6f16dffc4510ebaa325abafb47aa103138df098feaef'&&design.indexSha256==='4118d8b43061fafc195c9b65504f7ef8589edd4cfec93ddc62e9a3126bbce062'&&design.reviewSha256==='5c3127455432454e413ed4b8d220dc4bc58a56038b73a6ea01f084d997c29827'&&row?.id==='tender-observation-9714e74e80c26b9c2f93d5ec'&&row.tenderId==='HRM-18-186'&&row.reportedAmount==='91510.00'&&row.dateFields.awarded_date==='2018-10-10'&&['currency','taxBasis','phase','acceptedDeliverables','currentAppropriation','actualPayments','outstandingCommitments','remainingCost','combinedProjectCost','availableFunding'].every(k=>design[k]===null)&&['phaseLinkAuthenticated','originalReportAuthenticated','aggregationAllowed','paymentEvidence','collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed'].every(k=>design[k]===false)&&design.actualLedgerPostings.length===0,'Historical design archive authority mismatch');
 return opts.cutoff<f.availableByDate?{...historical,projectionId:priorProjectionId}:opts.cutoff<design.availableByDate?{...awardBody,projectionId:priorAwardProjectionId}:r;
}

export async function loadUtilityTrafficNotices(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).utilityTrafficNotices:
 await fetch(new URL('api/utility-traffic-notices',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Utility traffic notices unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-utility-traffic-notices-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Utility notice authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='748895b9da9977d54c502f1b4d4349f247efc1ce'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Utility notice identity mismatch');
 check(d.schemaVersion==='utility-traffic-notice-context-v1'&&d.classification==='dated_primary_public_work_notices_not_live_incidents'&&d.knownOn===r.availableByDate&&d.publisher==='Halifax Water'&&d.timezone==='America/Halifax'&&[...flags,'originalSourceBytesRetained','broadReuseLicenceEstablished','monitoringEstablished','actualDecisionAdopted','simulatedDecisionAdopted'].every(k=>d[k]===false)&&d.actualLedgerPostings.length===0,'Utility notice scope mismatch');
 check(d.notices.length===2&&d.notices[0].id==='robie-stormwater-20261203'&&d.notices[0].startOn==='2026-12-03'&&d.notices[0].endOn==='2026-12-03'&&d.notices[0].endBasis==='announced_window'&&d.notices[1].id==='eisener-sewer-20261202'&&d.notices[1].startOn===null&&d.notices[1].endOn==='2026-12-04'&&d.notices[1].endBasis==='minimum_reported_impact_horizon'&&d.notices.every(n=>n.actualCompletionOn===null&&n.currentConditionsVerified===false&&n.utilityServiceImpactExpected===false)&&d.accessObservation.retryAllowed===false,'Utility notice chronology mismatch');
 return r;
}
export function utilityTrafficNoticeStatus(n,cutoff){
 check(dateString(cutoff)&&dateString(n.endOn)&&n.actualCompletionOn===null&&n.currentConditionsVerified===false,'Valid unverified dated notice required');
 if(n.endBasis==='announced_window'){
  check(dateString(n.startOn)&&n.startOn<=n.endOn,'Valid announced window required');
  return cutoff<n.startOn?'Future announced work window; confirm with publisher':cutoff>n.endOn?'Announced work window elapsed; completion unverified':'Announced work date; actual conditions unknown';
 }
 if(n.endBasis==='minimum_reported_impact_horizon'){
  check(n.startOn===null,'Unknown actual start required');
  return cutoff<n.endOn?'Publisher reported impacts through at least the stated date':'Minimum reported impact horizon reached; reopening unverified';
 }
 throw Error('Unknown utility notice end basis');
}

export async function loadBudgetCalendarContext(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).budgetCalendarContext:
 await fetch(new URL('api/budget-calendar-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Budget calendar context unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-budget-calendar-context-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Budget calendar authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='942d68885e1b89c5df7e41c2f2157b5aba0de11b'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Budget calendar identity mismatch');
 check(d.schemaVersion==='budget-calendar-context-v1'&&d.classification==='dated_secondary_budget_timetable_not_official_schedule_or_decisions'&&d.knownOn===r.availableByDate&&d.fiscalLabel==='2027/28'&&d.timezone==='America/Halifax'&&[...flags,'originalSourceBytesRetained','broadReuseLicenceEstablished','monitoringEstablished','primaryScheduleVerified','actualDecisionAdopted','simulatedDecisionAdopted','personalDataRetained'].every(k=>d[k]===false)&&d.actualLedgerPostings.length===0,'Budget calendar scope mismatch');
 const expected=[['capital-update','2026-12-08','2026-12-08','coast,apna'],['public-input','2027-01-26','2027-01-26','coast,apna'],['capital-plan','2027-01-27','2027-01-28','coast'],['operations','2027-02-03','2027-02-05','coast'],['public-safety','2027-02-10','2027-02-12','coast'],['corporate','2027-02-17','2027-02-18','coast'],['adjustments','2027-03-02','2027-03-05','coast'],['approval','2027-03-30','2027-03-30','coast,apna']];
 check(d.events.length===8&&d.events.every((e,i)=>e.id===expected[i][0]&&e.startOn===expected[i][1]&&e.endOn===expected[i][2]&&e.sourceIds.join(',')===expected[i][3]&&e.outcome===null)&&d.events[1].timeLocal==='18:00'&&d.events[1].timeSourceId==='coast'&&d.sources.length===2&&d.sources.every(s=>s.role==='secondary_report_attributed_to_municipality')&&d.accessObservation.retryAllowed===false,'Budget calendar event mismatch');
 return r;
}
export function budgetCalendarStatus(item,cutoff){
 check(dateString(cutoff)&&dateString(item.startOn)&&dateString(item.endOn)&&item.startOn<=item.endOn&&item.outcome===null,'Valid unverified date window required');
 return cutoff<item.startOn?'Reported future date; confirm official schedule':cutoff>item.endOn?'Reported window elapsed; outcome unverified':'Within reported window; event unverified';
}

export async function loadMunicipalRoadAdvisory(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).municipalRoadAdvisory:await fetch(new URL('api/municipal-road-advisory',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Road advisory unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-municipal-road-advisory-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Road advisory authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='75cc6f582957ce55335685176898998a246461b2'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Road advisory identity mismatch');
 check(d.schemaVersion==='municipal-road-advisory-context-v1'&&d.classification==='dated_secondary_municipal_advisory_reports_not_live_conditions'&&d.knownOn===r.availableByDate&&d.source.role==='secondary_republication_attributed_to_municipality'&&["originalSourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","monitoringEstablished","actualDecisionAdopted","simulatedDecisionAdopted","primaryNoticeVerified","officialGeometryVerified"].every(k=>d[k]===false)&&d.actualLedgerPostings.length===0&&d.notices.length===4&&d.notices.every(n=>n.actualCompletionOn===null&&n.currentConditionsVerified===false&&n.measuredDelayMinutes===null&&n.actualProjectCost===null)&&d.accessObservation.retryAllowed===false,'Road advisory scope mismatch');
 for(const n of d.notices)municipalRoadAdvisoryStatus(n,opts.cutoff);
 return r;
}
export function municipalRoadAdvisoryStatus(n,cutoff){
 check(dateString(cutoff)&&n.actualCompletionOn===null&&n.currentConditionsVerified===false,'Valid unverified road advisory required');
 if(n.endBasis==='exact_window'){
  check(dateString(n.startOn)&&dateString(n.endOn)&&n.startOn<=n.endOn,'Valid reported window required');
  return cutoff<n.startOn?'Reported future work window; confirm official notice':cutoff>n.endOn?'Reported window elapsed; completion unverified':'Within reported dates; actual conditions unknown';
 }
 check(n.endBasis==='approximate_horizon'&&n.endOn===null&&(n.startOn===null||dateString(n.startOn)),'Approximate horizon cannot establish exact end');
 return 'Approximate reported horizon; current closure and completion unverified';
}

// Conditional service-review portfolio. Amounts are explicit assumptions, never recognized actual savings.
export function serviceBenefitLedger(targetCents,initiatives){
 const bounded=x=>Number.isSafeInteger(x)&&x>=0&&x<=99999999999;
 const key=x=>typeof x==='string'&&x.trim().length>0&&x.trim().length<=100?x.trim().replace(/\s+/g,' ').toLowerCase():null;
 const kinds=['cash_reduction','incremental_revenue','avoided_cost','staff_capacity'];
 check(bounded(targetCents)&&Array.isArray(initiatives)&&initiatives.length>=1&&initiatives.length<=10,'Assumed target and 1–10 initiatives required');
 const ids=new Set(),scopes=new Set();
 const result={annualCashReductionCents:0,annualRevenueCents:0,annualAvoidedCostCents:0,annualReleasedHours:0,annualRecurringCostCents:0,oneTimeImplementationCostCents:0,firstYearCashReductionCents:0,firstYearRevenueCents:0};
 const rows=[];
 for(const r of initiatives){
  check(r&&typeof r==='object'&&!Array.isArray(r),'Valid initiative required');
  const id=key(r.id),scope=key(r.scope);
  check(id&&scope&&!ids.has(id)&&!scopes.has(scope),'Unique initiative and budget line / scope required; overlapping scope must be consolidated');
  check(kinds.includes(r.kind)&&bounded(r.annualAmountCents)&&Number.isSafeInteger(r.annualHours)&&r.annualHours>=0&&r.annualHours<=10000000&&bounded(r.recurringCostCents)&&bounded(r.implementationCostCents)&&Number.isSafeInteger(r.firstYearBenefitBp)&&r.firstYearBenefitBp>=0&&r.firstYearBenefitBp<=10000,'Bounded nonnegative assumptions required; first-year benefit 0–100%');
  check(r.kind==='staff_capacity'?r.annualAmountCents===0:r.annualHours===0,'Staff hours and CAD benefit are distinct units');
  ids.add(id);scopes.add(scope);
  const first=Math.floor((r.annualAmountCents*r.firstYearBenefitBp+5000)/10000);
  const gross=r.kind==='cash_reduction'||r.kind==='incremental_revenue'?r.annualAmountCents:0;
  const firstCash=gross?first:0;
  if(r.kind==='cash_reduction'){result.annualCashReductionCents+=gross;result.firstYearCashReductionCents+=firstCash;}
  if(r.kind==='incremental_revenue'){result.annualRevenueCents+=gross;result.firstYearRevenueCents+=firstCash;}
  if(r.kind==='avoided_cost')result.annualAvoidedCostCents+=r.annualAmountCents;
  if(r.kind==='staff_capacity')result.annualReleasedHours+=r.annualHours;
  result.annualRecurringCostCents+=r.recurringCostCents;result.oneTimeImplementationCostCents+=r.implementationCostCents;
  rows.push({id:r.id.trim(),scope:r.scope.trim(),kind:r.kind,annualAmountCents:r.annualAmountCents,annualHours:r.annualHours,recurringCostCents:r.recurringCostCents,implementationCostCents:r.implementationCostCents,firstYearBenefitBp:r.firstYearBenefitBp,conditionalRecurringNetCashCents:gross-r.recurringCostCents,conditionalFirstYearNetCashCents:firstCash-r.recurringCostCents-r.implementationCostCents});
 }
 const recurring=result.annualCashReductionCents+result.annualRevenueCents-result.annualRecurringCostCents;
 const first=result.firstYearCashReductionCents+result.firstYearRevenueCents-result.annualRecurringCostCents-result.oneTimeImplementationCostCents;
 return {schemaVersion:'conditional-service-benefit-ledger-v1',classification:'user_assumptions_not_verified_savings_or_adopted_budget',targetCents,...result,conditionalRecurringNetCashCents:recurring,conditionalFirstYearNetCashCents:first,conditionalRecurringGapCents:targetCents-recurring,conditionalFirstYearGapCents:targetCents-first,rows,actualLedgerPostings:[],verifiedSavingsCents:null,nonOverlapVerified:false,adopted:false,realWorldActionAllowed:false,assumptions:['Cash reductions and incremental revenue are the only assumed cash offsets.','Avoided cost and staff hours are tracked separately and never counted toward the cash target.','All recurring and implementation costs are charged in full in year one; first-year realization applies only to assumed cash benefits.','Unique entered identifiers do not prove the underlying initiatives are independent.','No source admission, actual budget, verified savings, policy adoption or external action.']};
}

export async function loadProvincialAffordability(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).provincialAffordability:await fetch(new URL('api/provincial-affordability',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Provincial affordability unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-provincial-affordability-context-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Affordability projection authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='8c54f1d06548526e032f2e13030d8362491b4469'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Affordability identity mismatch');
 check(d.schemaVersion==='provincial-affordability-context-v1'&&d.classification==='dated_reported_provincial_price_and_wage_changes_not_hrm_household_affordability'&&d.knownOn===r.availableByDate&&d.geography==='Nova Scotia'&&d.referencePeriod==='2026-10'&&d.comparisonPeriod==='2025-10'&&["originalSourceBytesRetained","broadReuseLicenceEstablished","bulkRedistributionAuthorized","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted","municipalCrosswalkVerified","representativeHouseholdBasketVerified"].every(k=>d[k]===false)&&["currentHrmFoodPrices","currentHouseholdExpenditure","currentHouseholdIncome","currentHouseholdAffordability","currentMunicipalOperatingCostInflation"].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0&&d.facts.length===3&&d.facts.map(x=>x.changeBp).join(',')==='670,230,670'&&d.reportedProductCoverage===110&&d.selectedProductComparisons.length===5,'Affordability scope or fact mismatch');
 return r;
}

export async function loadNovemberLabourRelease(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).novemberLabourRelease:await fetch(new URL('api/november-labour-release',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'November labour release unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-november-labour-release-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'November labour authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='619690351a644666ad86b8e991402f244b40cb35'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'November labour identity mismatch');
 const keys=["id","unit","october","november","averageChangeStandardError","monthlyChange","annualChange"],expected=[["survey_population_15plus","persons",466500,467300,null,800,8500],["labour_force","persons",320600,322400,1400,1800,11400],["employment","persons",303200,305200,1500,2000,11700],["unemployment","persons",17400,17200,800,-200,-200],["participation_rate","tenths_percent",687,690,3,3,12],["unemployment_rate","tenths_percent",54,53,3,-1,-3],["employment_rate","tenths_percent",650,653,3,3,13]];
 check(d.schemaVersion==='november-labour-release-v1'&&d.classification==='reported_cma_survey_release_not_current_municipal_conditions'&&d.knownOn===r.availableByDate&&d.geography==='Halifax, Nova Scotia CMA as reported'&&d.averagingMonths===3&&d.seasonalAdjustment==='seasonally_adjusted'&&d.referenceMonth==='2026-11'&&d.comparisonMonth==='2026-10'&&d.source.underlyingTable==='14-10-0459-02'&&d.source.standardErrorMeaning==='average_standard_error_of_change_between_consecutive_months'&&["originalSourceBytesRetained","sourceContentPublicationAllowed","bulkCollectionAuthorized","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted","municipalCrosswalkVerified","heldWdsEndpointRetried","heldHistoricalCsvRetried","statisticalSignificanceEstablished"].every(k=>d[k]===false)&&["currentHrmEmployment","currentHrmUnemploymentRate","currentOfficialPopulation","currentMunicipalRevenue","causalPolicyEffect"].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0&&JSON.stringify(d.facts.map(x=>keys.map(k=>x[k])))===JSON.stringify(expected),'November labour scope or facts mismatch');
 return r;
}

// Prospective, same-service gross lifecycle cost arithmetic in one real CAD price basis.
export function capitalLifecycleOptions({scope,baseYear,discountBp,assumeEqualService,options}){
 const ids=['maintain','renew','new_capacity'],horizons=[1,5,10,25];
 const amount=x=>Number.isSafeInteger(x)&&x>=0&&x<=99999999999;
 check(typeof scope==='string'&&scope.trim().length>0&&scope.trim().length<=120&&Number.isSafeInteger(baseYear)&&baseYear>=2000&&baseYear<=2100,'Enter one common service scope and price base year');
 check(assumeEqualService===true,'Explicit comparable-service assumption required for cost comparison');
 check(Number.isSafeInteger(discountBp)&&discountBp>=0&&discountBp<=2000,'Real discount rate must be 0 to 20 percent');
 check(Array.isArray(options)&&options.length===3&&options.every((o,i)=>o?.id===ids[i]),'Exactly three named prospective alternatives required');
 const normalized=options.map(o=>{
  const {id,initialCapitalCents,contingencyCents,annualOperatingCents,renewalCents,renewalIntervalYears}=o;
  check([initialCapitalCents,contingencyCents,annualOperatingCents,renewalCents].every(amount)&&Number.isSafeInteger(renewalIntervalYears)&&renewalIntervalYears>=0&&renewalIntervalYears<=25,'Explicit bounded CAD costs and renewal interval 0–25 years required');
  check((renewalCents===0)===(renewalIntervalYears===0),'Enter both renewal amount and interval, or both zero');
  return {id,initialCapitalCents,contingencyCents,annualOperatingCents,renewalCents,renewalIntervalYears};
 });
 const pv=(c,t)=>{
  const numerator=BigInt(c)*10000n**BigInt(t),denominator=BigInt(10000+discountBp)**BigInt(t);
  return Number((2n*numerator+denominator)/(2n*denominator));
 };
 const results=horizons.map(horizonYears=>{
  const cases=normalized.map(o=>{
   const initial=o.initialCapitalCents+o.contingencyCents;
   let discountedOperating=0,discountedRenewals=0;const renewalYears=[];
   for(let year=1;year<=horizonYears;year++){
    discountedOperating+=pv(o.annualOperatingCents,year);
    // Renewal at the end of year k enables service in year k+1.
    if(o.renewalIntervalYears&&year<horizonYears&&year%o.renewalIntervalYears===0){
     renewalYears.push(year);discountedRenewals+=pv(o.renewalCents,year);
    }
   }
   const operating=o.annualOperatingCents*horizonYears,renewals=o.renewalCents*renewalYears.length;
   return {id:o.id,initialCents:initial,undiscountedOperatingCents:operating,undiscountedRenewalCents:renewals,discountedOperatingCents:discountedOperating,discountedRenewalCents:discountedRenewals,undiscountedTotalCents:initial+operating+renewals,presentCostCents:initial+discountedOperating+discountedRenewals,renewalYears};
  });
  return {horizonYears,options:cases.map(o=>({...o,presentCostDifferenceVsMaintainCents:o.presentCostCents-cases[0].presentCostCents}))};
 });
 return {schemaVersion:'conditional-capital-lifecycle-options-v1',classification:'assumed_equal_service_gross_cost_comparison_not_project_estimate_or_decision',scope:scope.trim(),baseYear,currency:'CAD',priceBasis:'constant_real_base_year_dollars',discountBp,assumeEqualService:true,serviceEquivalenceVerified:false,options:normalized,results,actualProjectCostVerified:false,modelAdmissionAllowed:false,actualLedgerPostings:[],simulatedDecisionAdopted:false,realWorldActionAllowed:false,assumptions:['Prospective incremental capital and contingency at year zero; no sunk costs.','Constant real operating costs paid at each year end. Renewal costs paid at the end of each interval only if another service year remains.','Each discounted operating or renewal cash flow is rounded half-up to cents before summation.','No residual value, inflation uplift, financing, grants, taxes beyond entered amounts, demand or benefit differences modeled.','Equal service is a user assumption, not verified; lower cost does not imply higher public value or affordability.']};
}

export async function loadProvincialBudgetEngagement(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).provincialBudgetEngagement:await fetch(new URL('api/provincial-budget-engagement',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Provincial budget engagement unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-provincial-budget-engagement-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Provincial budget engagement authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='0e09ba0f3ac6c408d1d2cd83aa15c96c34e1f355'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Provincial budget engagement identity mismatch');
 const keys=['id','value','unit','precision'],expected=[["people-overall",4000,"people","approximate"],["in-person-sessions",6,"sessions","reported"],["virtual-sessions",3,"sessions","reported"],["online-budgets",2177,"people","reported"],["session-attendance",393,"people","reported"],["email-submissions",334,"submissions","reported"],["stakeholder-organizations",350,"organizations","strictly_more_than"],["polling",703,"people","reported"],["expected-cost",400000,"displayed_source_dollars","approximate_expected_not_actual"],["online-health-increase",31800000,"displayed_source_dollars","reported_participant_choice_not_budget"]];
 check(d.schemaVersion==='provincial-budget-engagement-v1'&&d.classification==='reported_provincial_engagement_context_not_municipal_mandate'&&d.geography==='Nova Scotia'&&d.budgetYear==='2027/28'&&d.knownOn===r.availableByDate&&d.source.url==='https://news.novascotia.ca/en/2026/12/04/building-our-budget-together-report-released'&&d.source.publishedOn===r.availableByDate&&["originalSourceBytesRetained","sourceContentPublicationAllowed","bulkCollectionAuthorized","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted","representativeHrmEngagementEstablished","uniqueParticipantCountVerified","pollingMethodVerified","participantResponsesRetained","personalDataRetained"].every(k=>d[k]===false)&&["uniqueHrmParticipants","actualConsultationExpenditure","currentMunicipalBudgetEffect","pollingMarginOfError"].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0&&JSON.stringify(d.facts.map(x=>keys.map(k=>x[k])))===JSON.stringify(expected)&&d.accessObservation.url==='https://www.novascotia.ca/documents/building-our-budget-together-what-we-heard-report'&&d.accessObservation.retryAllowed===false&&d.accessObservation.collectionAuthorized===false&&d.accessObservation.httpStatus===null,'Provincial engagement facts or boundaries mismatch');
 return r;
}


export async function loadWindsorExchangeContext(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).windsorExchangeContext:await fetch(new URL('api/windsor-exchange-context',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Windsor context unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-windsor-exchange-funding-context-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0&&r.disclosureAddedToSum===false,'Windsor authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record,raw=canonical(d)+'\n';
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='e6a13fdc1ebeb921cc1cb2a47f464addafe82f6f'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw)))===r.sourceRecordSha256&&hex(await crypto.subtle.digest('SHA-1',new TextEncoder().encode('blob '+new TextEncoder().encode(raw).length+'\0'+raw)))===r.sourceGitBlob,'Windsor identity mismatch');
 const g=d.disclosure;
 check(d.schemaVersion==='windsor-exchange-funding-context-v1'&&d.classification==='dated_primary_announcement_and_contribution_disclosure_not_project_accounts'&&d.knownOn===r.availableByDate&&d.announcedOn==='2026-11-27'&&d.projectId==='windsor-street-exchange-redevelopment'&&[...flags,'originalSourceBytesRetained','broadReuseLicenceEstablished','actualDecisionAdopted','simulatedDecisionAdopted'].every(k=>d[k]===false)&&['currencyCode','currentProjectCost','currentFundingAvailable','currentSpend','approvedMunicipalContribution','currentCompletionDate','observedTrafficEffect','observedHousingCompletions','selectedAlternative'].every(k=>d[k]===null)&&d.actualLedgerPostings.length===0,'Windsor research scope mismatch');
 check(JSON.stringify(d.funding.map(x=>[x.id,x.amount]))===JSON.stringify([['atf',2400000],['ntcf',23500000],['bcsf',28000000],['province',10750000]])&&r.displayedAnnouncementAmountSum===64650000&&d.funding.reduce((a,x)=>a+x.amount,0)===r.displayedAnnouncementAmountSum&&d.announcedScope.federalFundingConditionalOnAgreement===true,'Windsor funding mismatch');
 check(g.reference==='278-2026-2027-Q2-00059'&&g.agreementNumber===null&&g.recipientPerimeter==='halifax-water'&&g.recipient==='Halifax Regional Water Commission'&&g.linkedAnnouncementId==='bcsf'&&g.amount===d.funding[2].amount&&g.countAsAdditionalFunding===false&&g.transactionIdentityVerified===false&&g.agreementStart==='2026-09-28'&&g.agreementEnd==='2031-12-31'&&g.housingUnitsExpectedToBeServed===5000&&g.housingUnitPrecision==='approximate_expected_service_not_completions','Windsor disclosure scope mismatch');
 return r;
}


export async function loadRobieCorridorReadiness(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).robieCorridorReadiness:await fetch(new URL('api/robie-corridor-readiness',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Robie research unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-robie-corridor-readiness-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&r.actualLedgerPostings.length===0,'Robie authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
 const {projectionId,...body}=r,d=r.record;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='3c5b6958b6432a66a7066e47cb1a78a0962b130b'&&r.sourceRecordSha256==='e4d1ae607b8fd5e65dc81a283485a04d85695243fd8861eac557ddf6ee2773ea'&&r.canonicalRecordSha256==='661669eed65b0e5281528facd77b61cb36ebafddbe0d45f90693846f676778e6'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(d))))===r.canonicalRecordSha256,'Robie identity mismatch');
 const p=d.predecessor,h=d.hold,q=d.readiness;
 check(d.id==='robie-corridor-options-readiness-2026-12-04'&&d.knownOn===r.availableByDate&&d.classification==='unadmitted_research_successor_not_a_decision'&&['collectionAuthorized','modelAdmissionAllowed','originalSourceBytesRetained','realWorldActionAllowed','simulatedPolicyAdopted','nativePublicationEstablished'].every(k=>d[k]===false)&&d.actualLedgerPostings.length===0&&p.id==='robie-transit-engagement-2026-12-03'&&p.revision===1&&p.blob==='b2a98046255ac466320802f9ceb9ade1431ff7d9'&&h.status==='retained_existing_no_retry'&&h.retried===false&&h.indexedExtractAdmitted===false,'Robie predecessor or hold mismatch');
 check(d.alternatives.map(x=>x.id).join(',')==='A0,A1,A2,A3'&&d.inputs.length===14&&d.inputs.every(x=>x.required===true&&x.value===null)&&new Set(d.inputs.map(x=>x.id)).size===14&&q.alternativesSpecified===4&&q.requiredInputs===14&&q.qualifiedInputs===0&&q.empiricalModelValidated===false&&q.actualDecisionAuthenticated===false&&q.costedComparisonEstablished===false&&q.preferredOption===null&&d.claims.every(x=>x.useInModel!==true),'Robie decision readiness mismatch');
 return r;
}

export function robieCostEffectiveness({baseYear,horizonYears,discountBp,assumeComparableBasis,options}){
 const ids=['A0','A1','A2','A3'],bounded=n=>Number.isSafeInteger(n)&&Math.abs(n)<=999999999999;
 check(Number.isInteger(baseYear)&&baseYear>=2000&&baseYear<=2100&&Number.isInteger(horizonYears)&&horizonYears>=1&&horizonYears<=50&&Number.isInteger(discountBp)&&discountBp>=0&&discountBp<=2000&&assumeComparableBasis===true,'Explicit common price year, horizon, discount and comparison basis required');
 check(Array.isArray(options)&&options.length===4&&options.every((x,i)=>x?.id===ids[i]&&[x.incrementalPresentCostCents,x.transitPersonMinutesSaved,x.otherModePersonMinutesSaved].every(bounded)),'Exactly four named options with bounded signed integer inputs required');
 check(options[0].incrementalPresentCostCents===0&&options[0].transitPersonMinutesSaved===0&&options[0].otherModePersonMinutesSaved===0,'A0 must be the exact zero incremental reference');
 const results=options.map(x=>{
  const {id,incrementalPresentCostCents,transitPersonMinutesSaved,otherModePersonMinutesSaved}=x;
  const net=transitPersonMinutesSaved+otherModePersonMinutesSaved;
  let ratio=null;
  if(net>0){const n=BigInt(incrementalPresentCostCents)*60n,d=BigInt(net),a=n<0n?-n:n;ratio=Number((2n*a+d)/(2n*d))*(n<0n?-1:1);if(ratio===0)ratio=0;}
  return {id,incrementalPresentCostCents,transitPersonMinutesSaved,otherModePersonMinutesSaved,netDiscountedPersonMinutesSaved:net,costChangePerNetPersonHourCents:ratio};
 });
 return {schemaVersion:'robie-conditional-cost-effectiveness-v1',classification:'assumed_discounted_incremental_inputs_not_observed_or_forecast',baseYear,horizonYears,discountBp,currency:'CAD',assumeComparableBasis:true,comparabilityVerified:false,inputsAlreadyDiscounted:true,results,preferredOption:null,empiricalModelValidated:false,actualProjectCostsVerified:false,modelAdmissionAllowed:false,simulatedPolicyAdopted:false,actualLedgerPostings:[],realWorldActionAllowed:false,limitations:['All entries are user assumptions already discounted on the same basis; the screen does not perform discounting or infer demand.','Negative person-minutes are adverse effects; no ratio when net time saving is zero or negative.','The ratio is signed incremental cost per net person-hour saved, rounded to the nearest cent; a negative ratio indicates assumed net cost savings.','No ranking, funding feasibility, safety, accessibility, displacement, heritage, equity, carbon or welfare monetization established.']};
}


// Original proposed verification actions; not copied recommendation text or official priorities.
const AUDIT_REMEDIATION_TASKS=[
 {
  "id": "hrm-2024-diversity-inclusion-02",
  "label": "Onboarding completion check",
  "dependsOn": [],
  "verificationEvidence": "Compare anonymized new-hire totals with documented training completion and exception follow-up."
 },
 {
  "id": "hrm-2024-enterprise-risk-01",
  "label": "Oversight accountability",
  "dependsOn": [
   "hrm-2024-enterprise-risk-03",
   "hrm-2024-enterprise-risk-04"
  ],
  "verificationEvidence": "Review approved control assignments and sample evidence that assigned checks ran."
 },
 {
  "id": "hrm-2024-enterprise-risk-02",
  "label": "Governance review",
  "dependsOn": [
   "hrm-2024-enterprise-risk-01",
   "hrm-2024-enterprise-risk-09"
  ],
  "verificationEvidence": "Compare a dated review schedule with the latest documented governance assessment."
 },
 {
  "id": "hrm-2024-enterprise-risk-03",
  "label": "Responsibility map",
  "dependsOn": [],
  "verificationEvidence": "Verify an approved responsibility matrix and acknowledgments at role level."
 },
 {
  "id": "hrm-2024-enterprise-risk-04",
  "label": "Framework version",
  "dependsOn": [
   "hrm-2024-enterprise-risk-03"
  ],
  "verificationEvidence": "Inspect a dated approval, change history and next review trigger."
 },
 {
  "id": "hrm-2024-enterprise-risk-05",
  "label": "Operating standards",
  "dependsOn": [
   "hrm-2024-enterprise-risk-03",
   "hrm-2024-enterprise-risk-04"
  ],
  "verificationEvidence": "Check that approved procedures and guidance are accessible and internally consistent."
 },
 {
  "id": "hrm-2024-enterprise-risk-06",
  "label": "Risk intake",
  "dependsOn": [
   "hrm-2024-enterprise-risk-05"
  ],
  "verificationEvidence": "Sample de-identified risk records against documented intake criteria."
 },
 {
  "id": "hrm-2024-enterprise-risk-07",
  "label": "Control testing",
  "dependsOn": [
   "hrm-2024-enterprise-risk-06"
  ],
  "verificationEvidence": "Examine a restricted-to-authorized-review control test summary, exceptions and follow-up."
 },
 {
  "id": "hrm-2024-enterprise-risk-09",
  "label": "Monitoring evidence",
  "dependsOn": [
   "hrm-2024-enterprise-risk-01",
   "hrm-2024-enterprise-risk-07"
  ],
  "verificationEvidence": "Inspect aggregate indicators, their definitions, reporting coverage and review evidence."
 },
 {
  "id": "hrm-2024-enterprise-risk-13",
  "label": "Training design",
  "dependsOn": [
   "hrm-2024-enterprise-risk-05"
  ],
  "verificationEvidence": "Review approved learning objectives and assessment criteria against role requirements."
 },
 {
  "id": "hrm-2024-enterprise-risk-14",
  "label": "Training coverage",
  "dependsOn": [
   "hrm-2024-enterprise-risk-13"
  ],
  "verificationEvidence": "Reconcile aggregate attendance, mandatory-role coverage and documented exceptions."
 },
 {
  "id": "hrm-2024-business-continuity-01",
  "label": "Corporate continuity plan",
  "dependsOn": [
   "hrm-2024-business-continuity-03",
   "hrm-2024-business-continuity-04"
  ],
  "verificationEvidence": "Verify approval and review of a current plan without publishing sensitive service details."
 },
 {
  "id": "hrm-2024-business-continuity-03",
  "label": "Programme milestones",
  "dependsOn": [],
  "verificationEvidence": "Obtain an approved milestone register, accountable roles and resourcing assumptions."
 },
 {
  "id": "hrm-2024-business-continuity-04",
  "label": "Continuity standards",
  "dependsOn": [
   "hrm-2024-business-continuity-03"
  ],
  "verificationEvidence": "Inspect approved versioned procedures and their distribution records."
 },
 {
  "id": "hrm-2024-business-continuity-05",
  "label": "Staff readiness",
  "dependsOn": [
   "hrm-2024-business-continuity-04"
  ],
  "verificationEvidence": "Review aggregate training coverage and assessment results."
 },
 {
  "id": "hrm-2024-business-continuity-06",
  "label": "Council reporting",
  "dependsOn": [
   "hrm-2024-business-continuity-01",
   "hrm-2024-business-continuity-03"
  ],
  "verificationEvidence": "Match scheduled reporting obligations with dated, publicly releasable progress summaries."
 },
 {
  "id": "hrm-2024-business-continuity-07",
  "label": "Exercise assurance",
  "dependsOn": [
   "hrm-2024-business-continuity-05",
   "hrm-2024-business-continuity-10"
  ],
  "verificationEvidence": "Verify aggregate exercise coverage, remediation tracking and evidence of retesting."
 },
 {
  "id": "hrm-2024-business-continuity-10",
  "label": "Unit plan coverage",
  "dependsOn": [
   "hrm-2024-business-continuity-01",
   "hrm-2024-business-continuity-04"
  ],
  "verificationEvidence": "Reconcile aggregate unit coverage with authorized evidence of plan reviews and exceptions."
 }
];
export function auditRemediationPlan(doc,cutoff,selectedIds){
 check(dateString(cutoff)&&cutoff>='2026-12-04','Audit planning research unavailable at selected cutoff');
 check(doc?.entry?.id==='hrm-audits'&&doc.entry.artifactGitBlob==='b9fe4ea521fb06d9a403c6ed518f0ad04922e89a'&&doc.entry.receiptGitBlob==='7b53d14f8b88960c907444ff336d72f018c8db92'&&doc.artifactSha256==='f9171cfa466d09389976cb38172b735ea22488ac161db77463b726f1f7c893a4'&&doc.receipt?.status==='accepted'&&doc.receipt.evidenceId==='hrm-follow-up-independent-review-20261111'&&doc.receipt.bundleSha256===doc.artifactSha256&&/^[a-f0-9]{64}$/.test(doc.receiptSha256),'Exact reviewed audit evidence required');
 const b=doc.bundle;
 check(b?.schemaVersion==='hrm-audit-followup-status-v1'&&b.reportMonth==='2026-10'&&b.statusObservationAsOf===null&&b.assurance?.level==='limited assurance'&&Array.isArray(b.records)&&b.records.length===32&&Array.isArray(b.audits)&&b.audits.length===3&&new Set(b.records.map(x=>x.id)).size===32&&b.records.every(x=>['Completed','Incomplete'].includes(x.statusAsReported)&&x.currentStatusVerified===false),'Historical audit scope mismatch');
 const recordMap=new Map(b.records.map(x=>[x.id,x]));
 const audits=new Map(b.audits.map(x=>[x.id,x]));
 check(audits.size===3&&b.records.every(x=>audits.has(x.auditId)),'Audit identity mismatch');
 for(const a of b.audits){
  const rows=b.records.filter(x=>x.auditId===a.id),complete=rows.filter(x=>x.statusAsReported==='Completed').map(x=>x.recommendationNumber).sort((x,y)=>x-y);
  check(rows.length===a.reportedTotal&&new Set(rows.map(x=>x.recommendationNumber)).size===rows.length&&complete.length===a.reportedCompleted&&JSON.stringify(complete)===JSON.stringify(a.completedRecommendationNumbers),'Audit cohort mismatch');
 }
 const incomplete=b.records.filter(x=>x.statusAsReported==='Incomplete'),tasks=new Map(AUDIT_REMEDIATION_TASKS.map(x=>[x.id,x]));
 check(incomplete.length===18&&b.reportedSummary.recommendations===32&&b.reportedSummary.completed===14&&tasks.size===18&&incomplete.every(x=>tasks.has(x.id))&&AUDIT_REMEDIATION_TASKS.every(x=>recordMap.get(x.id)?.statusAsReported==='Incomplete'&&x.dependsOn.every(id=>id!==x.id&&tasks.has(id))&&new Set(x.dependsOn).size===x.dependsOn.length),'Proposed package coverage must match the entire historical incomplete cohort');
 check(Array.isArray(selectedIds)&&selectedIds.length>=1&&selectedIds.length<=18&&new Set(selectedIds).size===selectedIds.length&&selectedIds.every(id=>tasks.has(id)),'Select one or more distinct historical incomplete recommendations');
 const chosen=new Set(selectedIds),closure=new Set(),visiting=new Set(),levels=new Map();
 const visit=id=>{
  if(levels.has(id))return levels.get(id);
  check(!visiting.has(id),'Cyclic proposed dependencies');
  visiting.add(id);
  const t=tasks.get(id),level=1+Math.max(0,...t.dependsOn.map(visit));
  visiting.delete(id);closure.add(id);levels.set(id,level);return level;
 };
 for(const id of selectedIds)visit(id);
 const rows=AUDIT_REMEDIATION_TASKS.filter(x=>closure.has(x.id)).map(x=>{
  const src=recordMap.get(x.id),audit=audits.get(src.auditId);
  return {id:x.id,auditId:src.auditId,auditTitle:audit.auditTitle,sourceRecommendationNumber:src.recommendationNumber,sourcePdfPage:src.pdfPage,sourceStatusAsReported:src.statusAsReported,sourceBusinessUnit:audit.businessUnitAsReported,currentStatus:null,currentStatusVerified:false,proposedWork:x.label,proposedVerificationEvidence:x.verificationEvidence,proposedDependencies:[...x.dependsOn],sequenceStage:levels.get(x.id),explicitlySelected:chosen.has(x.id),estimatedStaffHours:null,estimatedCostCents:null,completionVerified:false};
 });
 const stages=[...new Set(rows.map(x=>x.sequenceStage))].sort((a,b)=>a-b).map(stage=>({stage,items:rows.filter(x=>x.sequenceStage===stage)}));
 return {schemaVersion:'conditional-audit-remediation-plan-v1',classification:'independent_proposed_verification_sequence_not_current_backlog_or_approved_work',knownOn:'2026-12-04',cutoff,source:{artifactSha256:doc.artifactSha256,receiptSha256:doc.receiptSha256,reviewId:doc.receipt.evidenceId,reportMonth:b.reportMonth,statusObservationAsOf:null,assurance:b.assurance.level,sourceURL:b.sourceURL},historicalCohort:{recommendations:32,reportedCompleted:14,reportedIncomplete:18},selectedIds:rows.filter(x=>x.explicitlySelected).map(x=>x.id),prerequisiteIds:rows.filter(x=>!x.explicitlySelected).map(x=>x.id),stages,actualCurrentBacklogCount:null,totalEstimatedCostCents:null,totalEstimatedStaffHours:null,actualCompletionEstablished:false,sourceCollectionAuthorized:false,modelAdmissionAllowed:false,actualLedgerPostings:[],simulatedPolicyAdopted:false,realWorldActionAllowed:false,limitations:['First reconfirm whether each historical item still needs work. The source is a limited-assurance review, not a current compliance assessment.','Sequence stages are logical dependencies proposed by HalifaxData, not source requirements, priority scores, dates, durations or official commitments.','Completed historical rows are not assumed effective today. Cost, capacity, severity, legal obligations and actual completion require evidence.','Verification evidence is a proposal; do not publish personal records or sensitive operational details. No municipal action or expenditure authorized.']};
}


// Exact reviewed primary historical revenue slice; not a current budget or new model admission.
export function transitRevenueDecisionSlice(finance,service,cutoff){
 check(dateString(cutoff)&&cutoff>='2026-12-04','Transit revenue decision slice unavailable at selected cutoff');
 const expect=(doc,id,blob,reviewBlob,hash,reviewHash,reviewId)=>{
  check(doc?.entry?.id===id&&doc.entry.artifactGitBlob===blob&&doc.entry.receiptGitBlob===reviewBlob&&doc.artifactSha256===hash&&doc.receipt?.status==='accepted'&&doc.receipt.reviewedOn==='2026-11-11'&&doc.receipt.evidenceId===reviewId&&doc.receipt.bundleSha256===hash&&doc.receiptSha256===reviewHash,'Exact reviewed transit evidence required');
  return {entryId:id,artifactGitBlob:blob,artifactSha256:hash,receiptGitBlob:reviewBlob,receiptSha256:doc.receiptSha256,reviewId};
 };
 const refs=[expect(finance,'transit-finance','ae462ca14bd50ca913eacd675093ff14cbde5102','29fdea62551bc57acc43013d9b3310691f4dc8d6','b1a7dfb335afe1c0880d993af9273470681a376f4a94c49ad5eb7f45567103b2','73533a1d3cd5865591a403e41046b6c29376776fa117e056a8552e4dd47d3c7c','halifax-transit-finance-independent-review-20261111'),expect(service,'transit','8d2d822bb96524d6976653753b9821f7ad373728','8b21efef3c6c0a9a42ef1f3db8d588413f865d3f','bf72517583e3f9bec89fe5a776046df268b877d35a0bae6791f0bc0fcad72fb9','fe25249bb223ba7a22cd3997ba0136b28a2088dce98a0c80f849e55c34e263b4','halifax-transit-annual-independent-review-20261111')];
 const b=finance.bundle,s=service.bundle,src='2f6df924c46bef304aabe14842ac0ae21f0552f556943ea24b029b7bb8d24542';
 check(b?.schemaVersion==='halifax-transit-financial-context-v1'&&s?.schemaVersion==='halifax-transit-annual-service-v1'&&b.reportingYearAsReported==='2024/25'&&s.reportingYearAsReported==='2024/25'&&b.currentStatusVerified===false&&s.currentStatusVerified===false&&b.sourceSha256===src&&s.sourceSha256===src&&finance.receipt.sourceSha256===src&&service.receipt.sourceSha256===src&&b.parentArtifact==='data/transit/records.json'&&b.parentSha256===service.artifactSha256&&b.sourceURL==='https://cdn.halifax.ca/sites/default/files/documents/city-hall/standing-committees/250821tsc1312.pdf'&&b.sourceURL===s.sourceURL,'Shared primary report identity mismatch');
 check(b.units.currencyCode===null&&b.units.amountScale===1&&b.revenueContext.actualBasis==='staff_reported_actual_revenue'&&b.revenueContext.planBasis==='staff_reported_planned_budget_revenue'&&b.revenueContext.accountingBasis===null&&b.revenueContext.annualExpensesEstablished===false&&b.revenueContext.includesAllFundingEstablished===false&&b.revenueContext.specificCouncilApprovalVerified===false,'Transit revenue scope mismatch');
 const expected=[['transit-revenue-conventional-2024-25',33751558,33400400],['transit-revenue-ferry-2024-25',2803087,2602400],['transit-revenue-access-2024-25',260349,258000],['transit-revenue-overall-2024-25',36814993,36260800]];
 check(Array.isArray(b.revenueRecords)&&b.revenueRecords.length===4&&b.revenueRecords.every((x,i)=>x.id===expected[i][0]&&x.serviceAsReported===['Conventional','Ferry','Access-A-Bus','Halifax Transit overall'][i]&&x.actual===expected[i][1]&&x.planned===expected[i][2]&&x.actualMinusPlanned===x.actual-x.planned&&x.isOverall===(i===3)&&x.yearAsReported==='2024/25'&&x.pdfPage===(i===3?38:37)),'Transit revenue record mismatch');
 const rows=b.revenueRecords.map(x=>{const delta=x.actual-x.planned,n=BigInt(delta)*10000n,d=BigInt(x.planned),a=n<0n?-n:n;return {id:x.id,service:x.serviceAsReported,pdfPage:x.pdfPage,isOverall:x.isOverall,actualSourceDollars:x.actual,plannedSourceDollars:x.planned,varianceSourceDollars:delta,varianceBp:Number((2n*a+d)/(2n*d))*(n<0n?-1:1)};});
 const components=rows.slice(0,3),total=rows[3],sum=k=>components.reduce((n,x)=>n+x[k],0),actualResidual=sum('actualSourceDollars')-total.actualSourceDollars,plannedResidual=sum('plannedSourceDollars')-total.plannedSourceDollars,varianceResidual=sum('varianceSourceDollars')-total.varianceSourceDollars,rec=b.reconciliation;
 check(actualResidual===1&&plannedResidual===0&&varianceResidual===actualResidual-plannedResidual&&rec.actualComponentSum===sum('actualSourceDollars')&&rec.actualReportedTotal===total.actualSourceDollars&&rec.componentSumMinusReportedTotal===actualResidual&&rec.plannedComponentSum===sum('plannedSourceDollars')&&rec.plannedReportedTotal===total.plannedSourceDollars&&rec.totalId===total.id&&JSON.stringify(rec.componentIds)===JSON.stringify(components.map(x=>x.id)),'Exact displayed revenue reconciliation mismatch');
 const t=s.reliabilityContext.currentYearTarget,observed=s.records.filter(x=>x.id==='transit-on-time-2024-25');
 check(t.yearAsReported==='2024/25'&&t.percent===85&&t.actualPercent===71&&t.gapPercentagePoints===14&&s.reliabilityContext.observationCounts===null&&observed.length===1&&observed[0].value===t.actualPercent&&observed[0].pdfPage===49,'Historical conventional reliability scope mismatch');
 const access=s.records.filter(x=>x.groupId==='accessible-trips'&&x.yearAsReported==='2024/25');
 const expectedAccess=[['transit-access-actual-trips-operated-2024-25','Actual Trips Operated',157381],['transit-access-not-provided-2024-25','Not Provided',6974],['transit-access-cancelled-2024-25','Cancelled',39294],['transit-access-no-shows-2024-25','No Shows',5763],['transit-access-user-trip-refusals-2024-25','User Trip Refusals',879]];
 check(access.length===expectedAccess.length&&access.every((x,i)=>x.pdfPage===41&&x.unit==='reported category count'&&x.id===expectedAccess[i][0]&&x.measureAsReported===expectedAccess[i][1]&&x.value===expectedAccess[i][2])&&s.accessContext.combinedDemandTotalEstablished===false&&s.accessContext.unservedDemandRateEstablished===false,'Separate access categories required');
 return {schemaVersion:'transit-revenue-decision-slice-v1',classification:'reviewed_historical_revenue_reconciliation_and_proposed_budget_gate_not_adopted',knownOn:'2026-12-04',cutoff,perimeter:'hrm-transit',fiscalLabel:'2024/25',currencyCode:null,sourceAmountScale:1,sourceURL:b.sourceURL,sourceSha256:src,evidence:refs,rows,bridge:{actualComponentSum:sum('actualSourceDollars'),actualReportedTotal:total.actualSourceDollars,actualComponentMinusReported:actualResidual,plannedComponentMinusReported:plannedResidual,componentVarianceSum:sum('varianceSourceDollars'),reportedOverallVariance:total.varianceSourceDollars,varianceComponentMinusReported:varianceResidual,sourceResidualCause:null},serviceContext:{reliability:{id:observed[0].id,pdfPage:49,actualPercent:71,targetPercent:85,gapPercentagePoints:14,observationCounts:null,scope:'Conventional bus timepoint observations, not whole trips'},accessibleTripCategories:access.map(x=>({id:x.id,label:x.measureAsReported,count:x.value,pdfPage:x.pdfPage})),combinedDemand:null,causalRevenueServiceLinkEstablished:false},decision:{status:'blocked_pending_current_budget_and_service_evidence',proposedApproach:'Retain current service commitments pending reconciliation; do not use a historical revenue variance as a recurring savings measure.',currentApprovedBudget:null,currentAuditedActuals:null,verifiedRecurringCashSavings:null,eligibleBudgetReductionSourceDollars:null,requirements:['Authenticated current approved and amended transit budget, revenue line definitions and actual revenue/expenditure postings','Reconcile current revenue to exact accounting scope, funding, period and cash/accrual basis; explain residuals without invented balancing entries','Current comparable conventional reliability, accessibility and service-capacity baseline; service and equity safeguards','Identify one recurring budget measure, implementation cost, resource constraints, quantified uncertainty and independent evaluation before crediting savings'],actualDecisionAdopted:false,simulatedDecisionAdopted:false},modelAdmissionAllowed:false,collectionAuthorized:false,realWorldActionAllowed:false,actualLedgerPostings:[],limitations:['Primary retained historical staff report and exact reviewed projections; not audited municipal accounts or a current budget.','Overall revenue overlaps components; preserve one source-dollar display residual. Relative variance rounded half-up to basis points.','No annual expense, current revenue, surplus, subsidy, realized cash savings or current service outcome inferred.','Conventional reliability and Access-A-Bus categories are separate scopes and do not establish causal effects of funding. No actual or simulated policy adoption.']};
}


// Assemble only verified projections returned by the existing source loaders.
const EXECUTIVE_SOURCES=[{"key":"budget","label":"Budget timetable","known":"2026-12-04","schema":"public-budget-calendar-context-v1","blob":"942d68885e1b89c5df7e41c2f2157b5aba0de11b"},{"key":"roads","label":"Road advisories","known":"2026-12-04","schema":"public-municipal-road-advisory-v1","blob":"75cc6f582957ce55335685176898998a246461b2"},{"key":"engagement","label":"Community engagement","known":"2026-12-03","schema":"public-engagement-calendar-v1","blob":"612f2781d39d9f4875f6e6a8de27a840070883b6"},{"key":"followup","label":"Engagement follow-up","known":"2026-12-04","schema":"public-engagement-followup-v1","blob":"f809b27fe826e9ef8a432c4990d344c544f9f6f2"},{"key":"briefs","label":"Council research briefs","known":"2026-12-03","schema":"public-council-decision-briefs-v1","blob":"b2a98046255ac466320802f9ceb9ade1431ff7d9"}];
function assembleExecutiveAgenda(cutoff,settled){
 check(dateString(cutoff)&&Array.isArray(settled)&&settled.length===EXECUTIVE_SOURCES.length,'Valid cutoff and five source outcomes required');
 const through=new Date(Date.parse(cutoff)+45*86400000).toISOString().slice(0,10),coverage=[],dated=[],gates=[];
 check(dateString(through),'Valid calendar horizon required');
 for(const [i,def] of EXECUTIVE_SOURCES.entries()){
  const outcome=settled[i];
  if(cutoff<def.known){coverage.push({key:def.key,label:def.label,status:'withheld_at_cutoff',knownOn:def.known});continue;}
  if(outcome?.status!=='fulfilled'||!outcome.value){coverage.push({key:def.key,label:def.label,status:'unavailable_or_verification_failed',knownOn:def.known});continue;}
  const p=outcome.value,d=p.record;
  check(p.schemaVersion===def.schema&&p.sourceGitBlob===def.blob&&p.availableByDate===def.known&&d.knownOn===def.known&&p.modelAdmissionAllowed===false&&p.realWorldActionAllowed===false&&p.actualLedgerPostings.length===0&&/^[a-f0-9]{64}$/.test(p.projectionId)&&/^[a-f0-9]{64}$/.test(p.sourceRecordSha256),'Executive source identity mismatch');
  const identity={sourceKey:def.key,projectionId:p.projectionId,sourceGitBlob:p.sourceGitBlob,sourceRecordSha256:p.sourceRecordSha256,knownOn:p.availableByDate};
  coverage.push({key:def.key,label:def.label,status:'verified_retained_context',...identity});
  const sources=Array.isArray(d.sources)?d.sources:[d.source];
  const add=(item,opts)=>{
   const refs=(opts.sourceIds||[item.sourceId]).map(id=>id===null?sources[0]:sources.find(s=>s?.id===id));
   check(refs.length>0&&refs.every(s=>typeof s?.url==='string'&&s.url.startsWith('https://')),'Missing executive source link');
   const row={id:def.key+':'+item.id,title:opts.title,kind:opts.kind,route:opts.route,proposedReviewRole:opts.role,dateBasis:opts.dateBasis,dateLabel:opts.dateLabel,startOn:opts.startOn??null,endOn:opts.endOn??null,status:opts.status,nextAction:opts.action,estimatedCostCents:null,actualOutcome:null,actualDecisionAuthenticated:false,simulatedDecisionAdopted:false,source:identity,sourceLinks:refs.map(s=>({publisher:s.publisher,url:s.url}))};
   if(opts.kind==='dated'){check(dateString(row.startOn)&&dateString(row.endOn)&&row.startOn<=row.endOn,'Exact reported date range required');dated.push(row);}
   else {check(row.startOn===null&&row.endOn===null,'Do not invent a date for an unresolved decision');gates.push(row);}
  };
  if(def.key==='budget')for(const x of d.events){
   check(x.outcome===null,'Unverified budget event required');
   const role=x.id==='capital-update'||x.id==='capital-plan'?'Treasury / Infrastructure':x.id==='public-input'?'Treasury / Community Engagement':'Treasury';
   add(x,{kind:'dated',title:x.label,route:'money',role,dateBasis:'Secondary reported budget timetable; official schedule unverified',dateLabel:x.startOn===x.endOn?x.startOn:x.startOn+' to '+x.endOn,startOn:x.startOn,endOn:x.endOn,status:budgetCalendarStatus(x,cutoff),action:x.decisionPrerequisite,sourceIds:x.sourceIds});
  }
  if(def.key==='roads')for(const x of d.notices)if(x.endBasis==='exact_window'){
   check(x.actualCompletionOn===null&&x.currentConditionsVerified===false,'Unverified road conditions required');
   add(x,{kind:'dated',title:x.label+' — road work',route:'delivery',role:'Transportation / Public Works',dateBasis:'Secondary reported road work window; actual conditions unknown',dateLabel:x.reportedHorizon,startOn:x.startOn,endOn:x.endOn,status:municipalRoadAdvisoryStatus(x,cutoff),action:'Confirm the official traffic notice and accessible detours; coordinate service impacts and measure delays before recommending changes.',sourceIds:[null]});
  }
  if(def.key==='engagement')for(const x of d.items)if(x.id==='transit-access-followup'){
   check(x.outcome===null&&x.basis==='indexed_deadline_not_visible_in_opened_text','Indexed accessibility deadline required');
   add(x,{kind:'dated',title:x.project+' survey',route:x.route,role:'Transportation / Community Engagement',dateBasis:'Indexed deadline not verified in opened page',dateLabel:x.endOn,startOn:x.endOn,endOn:x.endOn,status:engagementNoticeStatus(x,cutoff),action:x.followUp});
  }
  if(def.key==='followup')for(const x of d.items)if(x.basis==='publisher_stated_survey_deadline'){
   check(x.outcome===null,'Unverified engagement outcome required');
   add(x,{kind:'dated',title:x.title,route:x.route,role:'Environment / Community Engagement',dateBasis:'Publisher-stated survey deadline; current availability unverified',dateLabel:x.deadlineOn,startOn:x.deadlineOn,endOn:x.deadlineOn,status:engagementFollowupStatus(x,cutoff),action:x.independentNextStep});
  }
  if(def.key==='briefs')for(const x of d.briefs){
   check(x.actualDecisionAuthenticated===false&&x.simulatedPolicyAdopted===false&&x.actualCost===null&&x.actualOutcome===null,'Unadopted research brief required');
   const service=x.id==='municipal-service-review-2026-12-01';
   add(x,{kind:'decision',title:service?'Service review — budget credit':'Robie Street — corridor choice',route:x.route,role:service?'Treasury / Service Delivery':'Transportation / Planning',dateBasis:service?'Reported follow-up window, not a deadline':'No official follow-up date established',dateLabel:x.followUp.window??'Date unknown',status:'Research decision gate; not adopted',action:x.proposedNextAction,sourceIds:x.sourceIds});
  }
 }
 const eligible=dated.filter(x=>x.endOn>=cutoff&&x.startOn<=through).sort((a,b)=>a.startOn.localeCompare(b.startOn)||a.id.localeCompare(b.id));
 return {schemaVersion:'executive-agenda-v1',classification:'retained_source_triage_not_official_agenda_or_adopted_policy',cutoff,horizonThrough:through,calendarBasis:'Halifax local calendar dates; selected cutoff is not current source status',coverage,dated:eligible.slice(0,4),additionalWithinHorizon:Math.max(0,eligible.length-4),reportedWindowsElapsed:dated.filter(x=>x.endOn<cutoff).length,reportedWindowsAfterHorizon:dated.filter(x=>x.startOn>through).length,decisionGates:gates,priorityBasis:'Earliest reported date first, not crisis severity or policy priority; decision gates independent of date',monitoringEstablished:false,actualLedgerPostings:[],modelAdmissionAllowed:false,simulatedDecisionAdopted:false,realWorldActionAllowed:false,limitations:['Selected retained records only; the calendar is incomplete and not refreshed for the selected date.','A reported date or elapsed window does not establish occurrence, closure, reopening, currentness or adoption.','Proposed review roles are independent research assignments, not actual municipal responsibilities or orders.','Costs and outcomes remain unknown; no expenditure, policy approval, performance forecast or new evidence acquisition.']};
}
export async function loadExecutiveAgenda(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.signal?.aborted)throw new DOMException('Cancelled','AbortError');
 const loaders=[loadBudgetCalendarContext,loadMunicipalRoadAdvisory,loadEngagementCalendar,loadEngagementFollowup,loadCouncilDecisionBriefs];
 const results=await Promise.allSettled(loaders.map((load,i)=>opts.cutoff<EXECUTIVE_SOURCES[i].known?Promise.resolve(null):load(opts)));
 if(opts.signal?.aborted)throw new DOMException('Cancelled','AbortError');
 return assembleExecutiveAgenda(opts.cutoff,results);
}


export async function loadSchoolTravelResearch(opts){
 check(dateString(opts.cutoff),'Valid evidence date required');
 if(opts.cutoff<'2026-12-04')return null;
 const r=isStatic()?(await publishedContext()).schoolTravelResearch:await fetch(new URL('api/school-travel-research',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'School-travel research unavailable');return x.json();});
 const flags=['collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','sourceContentPublicationAllowed'];
 check(r?.schemaVersion==='public-school-travel-research-v1'&&r.availableByDate==='2026-12-04'&&flags.every(k=>r[k]===false)&&Array.isArray(r.actualLedgerPostings)&&r.actualLedgerPostings.length===0,'School-travel authority mismatch');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v).replace(/[^\x00-\x7f]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
 const {projectionId,...body}=r,d=r.record;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId&&r.sourceGitBlob==='d868747809d8d769584bc599c6afe061623a2cf4'&&r.sourceRecordSha256==='30b9f07b6692ecb1fb581380d3eea18e14b6cabc201547e3eebe5ae46b9ade4e'&&r.canonicalRecordSha256==='3f7a21a15fad28d12f304fc131f9bdf080dc179dd8ef689bae627c2950adaf69'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(d))))===r.canonicalRecordSha256,'School-travel identity mismatch');
 check(d.knownOn===r.availableByDate&&d.classification==='manually_reviewed_aggregate_engagement_not_measured_traffic_or_policy'&&["originalSourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","personalDataRetained","participantRecordsRetained","representativeEngagementEstablished","empiricalTrafficValidationEstablished","collectionAuthorized","automatedCollectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted"].every(k=>d[k]===false)&&d.actualLedgerPostings.length===0&&d.proposedResponse.selectedOption===null&&d.proposedResponse.currentApprovedBudgetCents===null&&d.sources.award.actualPaidCents===null&&d.sources.award.currentAvailableImplementationFundingCents===null,'School-travel evidence or funding mismatch');
 const p=r.procurementReferences,q=p?.record;
 check(p?.sourceGitBlob==='6db81e6e63c4105957984012006108e498e62eed'&&p.sourceRecordSha256==='59ed5f4c04b38877d3cabf6e19b6285e4a7458a241d6be9c6ab97081f2cb418a'&&p.canonicalRecordSha256==='a914bed93199ed51945f28fc9addc5b4d236116c3984d919842916de912c0162'&&hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(q))))===p.canonicalRecordSha256,'School-travel procurement identity mismatch');
 check(q.predecessorSchoolResearchGitBlob===r.sourceGitBlob&&q.classification==='bounded_reported_award_crosscheck_not_project_estimate_or_payment'&&q.knownOn===r.availableByDate&&['originalPublisherBytesRetained','sourceContentPublicationAllowed','collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','actualDecisionAdopted','simulatedDecisionAdopted'].every(k=>q[k]===false)&&q.actualLedgerPostings.length===0&&q.references.length===4&&q.references.every(x=>['currencyCode','taxBasis','paidAmountCents','currentFundingCents','unitCostCents','schoolInterventionCostCents'].every(k=>x[k]===null)),'School-travel procurement authority mismatch');
 return r;
}

// Bounded historical union of deficient workplan test results; not a current backlog.
export function capitalAuditFollowup(doc){
 const b=doc?.bundle,t=b?.documentationTests;
 if(doc?.entry?.id!=='capital-sample'||doc.artifactSha256!=='a33e4b93da00253b70125f4a34163cffa996a2cad8dacfb514ed6a150b6def7e'||doc.receipt?.status!=='accepted'||doc.receipt?.bundleSha256!==doc.artifactSha256||doc.receipt?.evidenceId!=='hrm-capital-independent-review-20261111'||b?.reportedTotal?.projectsTested!==12||!Array.isArray(t)||t.length!==2||t[0].id!=='current-workplans'||t[1].id!=='carryover-workplans'||t[0].totalProjects!==12||t[1].totalProjects!==9||t[0].insufficientInformation!==6||t[1].insufficientInformation!==6||t[0].sufficientInformation!==6||t[1].sufficientInformation!==3)throw Error('Capital audit follow-up evidence mismatch');
 const [a,c]=t.map(x=>x.insufficientInformation);
 return {minimumDistinct:Math.max(a,c),maximumDistinct:a+c,insufficientTestResults:a+c,currentOpenProjects:null,implementationCost:null,currentImplementationVerified:false,actualLedgerPostings:[],simulatedDecisionAdopted:false};
}

export async function loadHerringCoveDecision(opts){
 check(dateString(opts.cutoff),'Valid cutoff required');
 if(opts.cutoff<'2026-12-07')return null;
 const r=isStatic()?(await publishedContext()).herringCoveDecision:await fetch(new URL('api/herring-cove-decision',import.meta.url),{signal:opts.signal,redirect:'error',cache:'no-cache'}).then(x=>{check(x.ok,'Herring Cove decision unavailable');return x.json();});
 check(r?.schemaVersion==='public-herring-cove-decision-v1'&&r.classification==='retained_procurement_and_reported_proposal_not_authenticated_decision'&&r.availableByDate==='2026-12-07'&&r.meetingOn==='2026-12-08'&&r.agendaItem==='15.1.1','Herring Cove date boundary');
 check(['actualDecisionAuthenticated','simulatedDecisionAdopted','collectionAuthorized','modelAdmissionAllowed','realWorldActionAllowed','newPublisherBytesRetained','sourceContentPublicationAllowed'].every(k=>r[k]===false)&&Array.isArray(r.actualLedgerPostings)&&!r.actualLedgerPostings.length&&['reportedDecision','currentAppropriation','actualExpenditure','outstandingCommitments','constructionCost','verifiedCashSavings','measuredOutcome','selectedOption'].every(k=>r[k]===null),'Herring Cove authority boundary');
 const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v).replace(/[^\x00-\x7f]/g,c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'));
 const {projectionId,...body}=r;
 check(hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(body))))===projectionId,'Herring Cove projection identity');
 const a=r.archive,l=r.indexedResearchLead;
 check(a.indexSha256==='4118d8b43061fafc195c9b65504f7ef8589edd4cfec93ddc62e9a3126bbce062'&&a.reviewSha256==='5c3127455432454e413ed4b8d220dc4bc58a56038b73a6ea01f084d997c29827'&&a.shardSha256==='8d52ea9f92ce051ad8005434ae793b880a70c3669d58ef260aedced0f6895aa2'&&a.row.id==='tender-observation-cc598d14a22e1e38ef6d221f'&&a.row.tenderId==='HRM-2025-0472'&&a.row.reportedAmount==='387740'&&a.currency===null&&a.taxBasis===null&&a.paymentEvidence===false&&l.originalBytesAuthenticated===false&&l.actualSavings===null&&l.projectIdentifier===null&&l.vendorSummaryTableConflict===true&&r.alternatives.map(x=>x.id).join(',')==='defer,design,phased','Herring Cove evidence boundary');
 const h=r.designHandoff;
 check(h?.availableByDate==='2026-12-08'&&h.classification==='retained_award_and_indexed_scope_leads_not_verified_deliverables'&&h.priorAward.shardSha256==='277a375adba7d5a1ed2a2082b858473e013173f3a086fa4f401f623678a67fef'&&h.priorAward.row.id==='tender-observation-dca010f4c09bdbc070a80758'&&h.priorAward.row.tenderId==='HRM-2023-303'&&h.priorAward.row.reportedAmount==='451140.01'&&h.aggregationAllowed===false&&h.originalBytesAuthenticated===false&&h.vendorSummaryTableConflict===true&&['acceptedDeliverables','remainingDesignCost','scopeOverlap','combinedProjectCost','availableFunding','verifiedPayments'].every(k=>h[k]===null),'Herring Cove design handoff boundary');
 if(opts.cutoff<h.availableByDate){
  const {designHandoff,...historical}=body;
  return {...historical,projectionId:hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(canonical(historical))))};
 }
 return r;
}

/** Historical March 2026 amended-estimate sensitivity, not an actual ledger or forecast. */
export function provincialFiscalStress(doc,rates){
 const ok=(v)=>check(v,'Provincial budget source or scenario contract mismatch');
 const levels=[[0,-100,-300],[0,-100,-300],[0,200,500],[0,500,1000]];
 ok(Array.isArray(rates)&&rates.length===4&&rates.every((v,i)=>Number.isInteger(v)&&levels[i].includes(v)));
 ok(doc?.entry?.id==='province-budget'&&doc.artifactSha256==='549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07'&&doc.receiptSha256==='96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9');
 const b=doc.bundle,rv=doc.receipt;ok(rv?.status==='accepted'&&rv.bundleSha256===doc.artifactSha256&&rv.sourcePdfSha256===b.sourcePdfSha256&&b.records.length===219&&new Set(b.records.map(r=>r.id)).size===219);
 const pick=(table,section,label)=>{
  const matches=b.records.filter(r=>r.table===table&&r.section===section&&r.label===label&&r.provenance.columnIndex===2);
  ok(matches.length===1);const r=matches[0];
  ok(r.stage==='amended_estimate'&&r.fiscalYearLabel==='2026-27'&&r.currency==='CAD'&&r.multiplier===1000&&r.unit==='CAD_thousands'&&r.presence==='present'&&r.paymentEvidence===false&&r.latestForecastClaim===false&&r.provenance.sourcePdfSha256===b.sourcePdfSha256&&typeof r.rawValue==='string'&&/^-?\d+$/.test(r.rawValue));
  const v=Number(r.rawValue);ok(Number.isSafeInteger(v));return {id:r.id,label,thousands:v,locator:r.sourceLocator};
 };
 const specs=[['Major provincial taxes','Provincial Revenue Sources',['Personal Income Tax','Corporate Income Tax','Harmonized Sales Tax']],['Major federal transfers','Federal Revenue Sources',['Equalization Payments','Canada Health Transfer','Canada Social Transfer']],['Health and long-term care departments','Expenses',['Health and Wellness','Seniors and Long-term Care']],['Debt servicing expenses','Expenses',['Debt Servicing Costs']]];
 const groups=specs.map(([label,section,labels],i)=>{const rows=labels.map(x=>pick('2.2',section,x)),thousands=rows.reduce((a,r)=>a+r.thousands,0);ok(rows.every(r=>r.thousands>=0)&&thousands===[8581323,5516727,8321303,1030107][i]);return {label,rows,baseCents:thousands*100000,rateBp:rates[i],changeCents:thousands*rates[i]*10};});
 ok(new Set(groups.flatMap(g=>g.rows.map(r=>r.id))).size===9);
 const labels=['Total Revenues','Total Expenses','Consolidation and Accounting Adjustments','Provincial Surplus (Deficit) - Before Contingency','Contingency','Provincial Surplus (Deficit) - After Contingency'];
 const summary=labels.map((l,i)=>pick('2.1',i===0?'Revenues':'Expenses',l));
 const [rev,exp,adj,before,cont,after]=summary.map(r=>r.thousands);
 ok(rev-exp+adj===before&&before+cont===after&&after===-1294542&&groups[0].baseCents+groups[1].baseCents<=rev*100000&&groups[2].baseCents+groups[3].baseCents<=exp*100000);
 const revenueCents=rev*100000+groups[0].changeCents+groups[1].changeCents,expenseCents=exp*100000+groups[2].changeCents+groups[3].changeCents;
 const balanceCents=revenueCents-expenseCents+(adj+cont)*100000;
 ok([revenueCents,expenseCents,balanceCents].every(Number.isSafeInteger));
 return {classification:'conditional_historical_amended_estimate',fiscalYear:'2026-27',baseBalanceCents:after*100000,balanceCents,revenueCents,expenseCents,groups,summary,sourceBundleSha256:doc.artifactSha256,reviewSha256:doc.receiptSha256,actualOutcome:null,forecast:false};
}

// Conditional incremental financing pressure only. No later-year baseline or
// net-debt forecast is loaded, and existing debt service is not charged twice.
export function provincialRepeatedPressure(doc,rates,persistence,rateBp){
 const stress=provincialFiscalStress(doc,rates);
 check(['one_year_only','repeat_nominal'].includes(persistence)&&[0,200,400,600].includes(rateBp),'Invalid persistence or financing assumption');
 const pressure=BigInt(stress.baseBalanceCents)-BigInt(stress.balanceCents);
 check(pressure>=0n,'Nonnegative additional pressure required');
 let opening=0n;
 const rows=['2026-27','2027-28','2028-29','2029-30'].map((year,i)=>{
  const primary=i===0||persistence==='repeat_nominal'?pressure:0n;
  const interest=(opening*BigInt(rateBp)+5000n)/10000n;
  const closing=opening+primary+interest;
  const row={year,openingCents:Number(opening),primaryPressureCents:Number(primary),illustrativeInterestCents:Number(interest),closingCents:Number(closing)};
  check(Object.values(row).filter(x=>typeof x==='number').every(Number.isSafeInteger),'Unsafe incremental financing amount');
  opening=closing;return row;
 });
 return {classification:'conditional_incremental_financing_not_net_debt_forecast',sourceBundleSha256:stress.sourceBundleSha256,reviewSha256:stress.reviewSha256,initialRatesBp:stress.groups.map(g=>g.rateBp),persistence,rateBp,rows,actualOutcome:null,forecast:false,actualDebt:null,limitations:['No later-year official budget baseline is used.','Additional annual pressure is held constant in nominal CAD or ends after year one, by assumption.','All additional pressure and interest are assumed borrowed with no repayment; interest is charged on opening incremental financing only, rounded to cents.','This is not a prediction of debt, actual borrowing, savings or service outcomes.']};
}

/** Same-year historical budget-balancing arithmetic, not a feasible policy or service outcome. */
export function provincialBudgetProtection(doc,tier,share){
 const ok=v=>check(v,'Provincial budget protection contract mismatch');
 ok([0,1,2,3].includes(tier)&&[0,25,50,75,100].includes(share));
 const baseline=provincialFiscalStress(doc,[0,0,0,0]),b=doc.bundle;
 const rows=b.records.filter(x=>x.table==='2.2'&&x.provenance.columnIndex===2);
 const pick=(section,label)=>{
  const m=rows.filter(x=>x.section===section&&x.label===label);ok(m.length===1);const x=m[0];
  ok(x.fiscalYearLabel==='2026-27'&&x.stage==='amended_estimate'&&x.currency==='CAD'&&x.unit==='CAD_thousands'&&x.multiplier===1000&&x.presence==='present'&&x.paymentEvidence===false&&x.latestForecastClaim===false&&x.provenance.sourcePdfSha256===b.sourcePdfSha256&&typeof x.rawValue==='string'&&/^-?\d+$/.test(x.rawValue));
  const cents=Number(x.rawValue)*100000;ok(Number.isSafeInteger(cents));return {id:x.id,label,cents,locator:x.sourceLocator};
 };
 const fixed=['Restructuring Costs','Refundable Tax Credits','Pension Valuation Adjustment','Debt Servicing Costs'];
 const health=['Health and Wellness','Seniors and Long-term Care'],education=['Education and Early Childhood Development','Advanced Education'],social=['Opportunities and Social Development'];
 const labels=rows.filter(x=>x.section==='Expenses'&&x.label!=='Total - Expenses').map(x=>x.label);
 ok(labels.length===25&&new Set(labels).size===25&&[...fixed,...health,...education,...social].every(x=>labels.includes(x)));
 const lines=labels.map(label=>({...pick('Expenses',label),fixed:fixed.includes(label),protected:!fixed.includes(label)&&((tier>=1&&health.includes(label))||(tier>=2&&education.includes(label))||(tier>=3&&social.includes(label)))}));
 const sum=xs=>xs.reduce((s,x)=>s+x.cents,0);
 const departmental=sum(lines.filter(x=>!x.fixed)),eligible=sum(lines.filter(x=>!x.fixed&&!x.protected));
 ok(lines.filter(x=>!x.fixed).every(x=>x.cents>=0)&&sum(lines)===pick('Expenses','Total - Expenses').cents&&sum(lines)===1898574400000&&departmental===1729626100000&&eligible===[1729626100000,897495800000,608697700000,428740100000][tier]);
 const gap=-pick('summary','Provincial Surplus (Deficit) - After Contingency').cents;
 ok(gap===-baseline.baseBalanceCents&&gap===129454200000);
 const taxBase=baseline.groups[0].baseCents;
 const revenue=gap*share/100,reduction=gap-revenue;
 ok(Number.isSafeInteger(revenue)&&reduction<=eligible);
 const ceilBp=(x,y)=>Number((BigInt(x)*10000n+BigInt(y)-1n)/BigInt(y));
 return {classification:'conditional_historical_budget_protection_not_service_protection',fiscalYear:'2026-27',tier,revenueSharePct:share,baseDeficitCents:gap,extraRevenueCents:revenue,expenseReductionCents:reduction,remainingDepartmentBaseCents:eligible,protectedDepartmentBaseCents:departmental-eligible,majorTaxReceiptBaseCents:taxBase,expenseBurdenBpCeil:ceilBp(reduction,eligible),revenueBurdenBpCeil:ceilBp(revenue,taxBase),conditionalBalanceCents:-gap+revenue+reduction,lines,taxSourceRows:baseline.groups[0].rows,balanceSource:pick('summary','Provincial Surplus (Deficit) - After Contingency'),sourceBundleSha256:baseline.sourceBundleSha256,reviewSha256:baseline.reviewSha256,actualOutcome:null,forecast:false,limitations:['Historical March 2026 amended estimate only; no current forecast.','Remaining departmental budgets are not discretionary expenditure.','Ratios are arithmetic requirements rounded upward to a basis point, not proposed tax rates or achievable savings.','Fixed departmental budgets do not establish protected service outcomes; implementation costs, access, staffing, statutory constraints and economic response are unknown.','Consolidation adjustments, contingency and four nondepartmental expense lines remain fixed.']};
}

// Apply the existing disjoint historical stress before the existing protection policy arithmetic.
function composeStressedProtection(stress, protection){
 const require=(v)=>{if(!v)throw Error('Stressed budget protection does not reconcile');};
 const {tier,revenueSharePct:share}=protection;
 const gap=-stress.balanceCents;
 const healthChange=stress.groups[2].changeCents;
 const eligible=protection.remainingDepartmentBaseCents+(tier===0?healthChange:0);
 const protectedBase=protection.protectedDepartmentBaseCents+(tier===0?0:healthChange);
 const taxBase=stress.groups[0].baseCents+stress.groups[0].changeCents;
 require([gap,eligible,protectedBase,taxBase].every(Number.isSafeInteger)&&gap>=0&&eligible>0&&taxBase>0);
 require(eligible+protectedBase===protection.remainingDepartmentBaseCents+protection.protectedDepartmentBaseCents+healthChange);
 // Round the revenue share to nearest cent, half up, and allocate the residual to expense reduction.
 const revenue=Number((BigInt(gap)*BigInt(share)+50n)/100n);
 const reduction=gap-revenue;
 require(reduction>=0&&reduction<=eligible);
 const ceilBp=(x,y)=>Number((BigInt(x)*10000n+BigInt(y)-1n)/BigInt(y));
 const balance=stress.balanceCents+revenue+reduction;
 require(balance===0);
 return {...protection,classification:'conditional_stressed_historical_budget_protection_not_service_protection',
  baseDeficitCents:gap,unstressedDeficitCents:protection.baseDeficitCents,
  noActionBalanceCents:stress.balanceCents,stressRatesBp:stress.groups.map(g=>g.rateBp),
  stressGroups:stress.groups,stressSummary:stress.summary,
  extraRevenueCents:revenue,expenseReductionCents:reduction,
  remainingDepartmentBaseCents:eligible,protectedDepartmentBaseCents:protectedBase,majorTaxReceiptBaseCents:taxBase,
  expenseBurdenBpCeil:ceilBp(reduction,eligible),revenueBurdenBpCeil:ceilBp(revenue,taxBase),
  conditionalBalanceCents:balance,actualOutcome:null,forecast:false,
  limitations:[...protection.limitations,'Stress is applied first to disjoint reviewed source groups; the balancing response is then measured on the stressed denominators. The original line-level amounts in this export are the historical source inputs, not a proposed allocation of reductions.','Health and long-term care cost pressure increases the eligible envelope only when those departments are not protected; otherwise it increases the protected envelope. Debt servicing remains outside the reduction envelope.','Additional revenue and expense reduction are assumed arithmetic adjustments, not feasible measures or a policy adoption. No service outcome or implementation authority is established.']};
}
export function provincialStressedBudgetProtection(doc,rates,tier,share){
 return composeStressedProtection(provincialFiscalStress(doc,rates),provincialBudgetProtection(doc,tier,share));
}

/** Conditional balancing range under explicitly assumed contribution ceilings, not implementation feasibility. */
export function provincialBudgetResponseLimits(doc,rates,tier,share,revenueCapBp,reductionCapBp){
 const q=provincialStressedBudgetProtection(doc,rates,tier,share);
 const valid=v=>v===null||(Number.isSafeInteger(v)&&v>=0&&v<=10000);
 check(valid(revenueCapBp)&&valid(reductionCapBp),'Invalid assumed response ceiling');
 const result={classification:'conditional_historical_response_limits_not_policy_feasibility',fiscalYear:q.fiscalYear,tier,stressRatesBp:q.stressRatesBp,revenueSharePct:share,revenueCapBp,reductionCapBp,deficitCents:q.baseDeficitCents,majorTaxReceiptBaseCents:q.majorTaxReceiptBaseCents,eligibleDepartmentBaseCents:q.remainingDepartmentBaseCents,sourceBundleSha256:q.sourceBundleSha256,reviewSha256:q.reviewSha256,actualSavings:null,actualOutcome:null,forecast:false,limitations:['Illustrative arithmetic ceilings only, not verified legal, economic or operational capacity.','Revenue ceiling is a share of stressed major tax receipts, not a proposed tax rate. Eligible budget is not discretionary spending.','Holding budgets fixed does not establish protected service outcomes. No implementation costs, timing or actual funding established.']};
 if(revenueCapBp===null||reductionCapBp===null)return {...result,status:'unknown',maxRevenueCents:null,maxReductionCents:null,unclosedGapCents:null,balancingRevenueRangeCents:null,selectedMixWithinLimits:null,nearestBalancingMix:null};
 const gap=BigInt(q.baseDeficitCents),rev=BigInt(q.majorTaxReceiptBaseCents)*BigInt(revenueCapBp)/10000n,cut=BigInt(q.remainingDepartmentBaseCents)*BigInt(reductionCapBp)/10000n;
 const lo=gap>cut?gap-cut:0n,hi=gap<rev?gap:rev,unclosed=lo>hi?gap-rev-cut:0n;
 const ints=[rev,cut,unclosed,lo,hi].map(Number);check(ints.every(Number.isSafeInteger),'Unsafe assumed response amount');
 const chosen=BigInt(q.extraRevenueCents),nearest=lo<=hi?(chosen<lo?lo:chosen>hi?hi:chosen):null;
 const nearestBalancingMix=nearest===null?null:{extraRevenueCents:Number(nearest),expenseReductionCents:Number(gap-nearest),conditionalBalanceCents:0,rule:'nearest_to_selected_revenue_amount_not_policy_optimum'};
 return {...result,status:lo<=hi?'within_arithmetic_limits':'insufficient_arithmetic_limits',maxRevenueCents:ints[0],maxReductionCents:ints[1],unclosedGapCents:ints[2],balancingRevenueRangeCents:lo<=hi?[ints[3],ints[4]]:null,selectedMixWithinLimits:BigInt(q.extraRevenueCents)<=rev&&BigInt(q.expenseReductionCents)<=cut,nearestBalancingMix};
}

/** First-year conditional arithmetic with explicit realization and implementation expense. */
export function provincialBudgetFirstYearResponse(doc,rates,tier,share,revenueCapBp,reductionCapBp,realizationBp,implementationExpenseCents){
 const q=provincialBudgetResponseLimits(doc,rates,tier,share,revenueCapBp,reductionCapBp);
 check(realizationBp===null||(Number.isSafeInteger(realizationBp)&&realizationBp>=0&&realizationBp<=10000),'Invalid first-year realization assumption');
 check(implementationExpenseCents===null||(Number.isSafeInteger(implementationExpenseCents)&&implementationExpenseCents>=0&&implementationExpenseCents<=100000000000),'Invalid first-year implementation expense assumption');
 const result={classification:'conditional_first_year_response_not_policy_feasibility',fiscalYear:q.fiscalYear,tier,stressRatesBp:q.stressRatesBp,revenueCapBp,reductionCapBp,realizationBp,implementationExpenseCents,baselineDeficitCents:q.deficitCents,sourceBundleSha256:q.sourceBundleSha256,reviewSha256:q.reviewSha256,actualOutcome:null,actualSavings:null,forecast:false,limitations:['Common first-year realization fraction applies to each assumed gross contribution ceiling, rounded down separately to cents.','Assumed implementation expense is additional to the historical stressed budget deficit and charged once in full in the first year on the same hypothetical budget basis; no actual accounting classification is established.','Maximum response assumes both ceilings can be attained concurrently. No implementation plan, service effect, actual funding or verified savings is established.']};
 const unknown={status:'unknown',requiredResponseCents:null,maximumRealizedRevenueCents:null,maximumRealizedReductionCents:null,maximumNetResponseCents:null,minimumRemainingDeficitCents:null,minimumCommonRealizationBp:null};
 if(q.status==='unknown'||implementationExpenseCents===null||realizationBp===null)return {...result,...unknown};
 const rev=BigInt(q.maxRevenueCents),cut=BigInt(q.maxReductionCents),cost=BigInt(implementationExpenseCents),gap=BigInt(q.deficitCents)+cost;
 const realized=(amount,bp)=>amount*BigInt(bp)/10000n;
 const at=bp=>realized(rev,bp)+realized(cut,bp);
 let threshold=null;
 if(at(10000)>=gap){let lo=0,hi=10000;while(lo<hi){const mid=Math.floor((lo+hi)/2);if(at(mid)>=gap)hi=mid;else lo=mid+1;}threshold=lo;}
 const r=realized(rev,realizationBp),c=realized(cut,realizationBp),remaining=gap>r+c?gap-r-c:0n;
 const amounts=[gap,r,c,r+c-cost,remaining].map(Number);check(amounts.every(Number.isSafeInteger),'Unsafe first-year response amount');
 return {...result,status:remaining===0n?'within_arithmetic_limits':'insufficient_arithmetic_limits',requiredResponseCents:amounts[0],maximumRealizedRevenueCents:amounts[1],maximumRealizedReductionCents:amounts[2],maximumNetResponseCents:amounts[3],minimumRemainingDeficitCents:amounts[4],minimumCommonRealizationBp:threshold};
}

// Conditional integer count bounds from the already accepted historical hospital table.
export function historicalOffloadBounds(doc){
 const need=(ok)=>{if(!ok)throw Error('Historical offload volume bounds unavailable');};
 need(doc?.entry?.id==='ambulance-service'&&doc.artifactSha256==='dc4226a5232e68a489c9e094676d012499d8cfa5b89706f2ea0d34ffc23dfe12'&&doc.receiptSha256==='6656b8643cd601b7dbe9cc2ca71c9b0a1e80e3f94a4a9d45a49871710553f8d8'&&doc.receipt?.status==='accepted'&&doc.receipt.bundleSha256===doc.artifactSha256);
 const b=doc.bundle,rs=b.offloadResults;
 need(b.schemaVersion==='ambulance-service-evidence-v1'&&Array.isArray(rs)&&rs.length===14&&b.offloadStandard.thresholdMinutes===30&&b.offloadStandard.iwkDirectiveApplicabilityIndependentlyEstablished===false&&b.offloadStandard.targetPercent===null);
 const integerBounds=(n,p)=>{
  need(Number.isSafeInteger(n)&&n>0&&n<=1000000000&&Number.isInteger(p)&&p>=0&&p<=100);
  // Include both half-point endpoints because the source tie convention is unknown.
  return [Math.max(0,Math.ceil(n*(2*p-1)/200)),Math.min(n,Math.floor(n*(2*p+1)/200))];
 };
 const rows=rs.slice(0,12).map((x,i)=>{
  need(x.id==='ambulance-offload-2022-r'+(i+1)&&x.role==='hospital'&&x.thresholdMinutes===30&&x.periodType==='calendar_year'&&x.sourcePeriodLabel==='2022'&&x.populationNote===(i===2?'Patients aged 16 years and younger only':null));
  return {id:x.id,institutionAsReported:x.institutionAsReported,offloadCount:x.offloadCount,reportedWithinPercent:x.withinThresholdPercent,populationNote:x.populationNote,withinBounds:integerBounds(x.offloadCount,x.withinThresholdPercent),sourceLocator:x.locator};
 });
 const n=rows.reduce((s,x)=>s+x.offloadCount,0),average=rs[12],total=rs[13];
 need(n===73188&&average.id==='ambulance-offload-2022-r13'&&average.role==='aggregate'&&average.offloadCount===null&&average.withinThresholdPercent===23&&total.id==='ambulance-offload-2022-r14'&&total.role==='aggregate'&&total.offloadCount===n&&total.withinThresholdPercent===null&&[average,total].every(x=>x.thresholdMinutes===30&&x.sourcePeriodLabel==='2022'&&x.periodType==='calendar_year'));
 const sum=(xs,i)=>xs.reduce((s,x)=>s+x.withinBounds[i],0);
 const aggregate=integerBounds(n,average.withinThresholdPercent);
 const within=[Math.max(aggregate[0],sum(rows,0)),Math.min(aggregate[1],sum(rows,1))];
 need(within[0]<=within[1]);
 const group=(ids)=>{
  const included=rows.filter(x=>ids.includes(x.id)),rest=rows.filter(x=>!ids.includes(x.id)),count=included.reduce((s,x)=>s+x.offloadCount,0);
  need(included.length===ids.length&&ids.length>0);
  const w=[Math.max(sum(included,0),within[0]-sum(rest,1)),Math.min(sum(included,1),within[1]-sum(rest,0))];
  need(w[0]<=w[1]);
  return {ids,offloadCount:count,withinBounds:w,outsideBounds:[count-w[1],count-w[0]]};
 };
 const all=group(rows.map(x=>x.id)),selected=group([10,11,12].map(i=>'ambulance-offload-2022-r'+i));
 const boundedRows=rows.map(x=>({...x,outsideBounds:group([x.id]).outsideBounds}));
 return {classification:'derived_conditional_historical_rounding_bounds',period:'2022',thresholdMinutes:30,all,selected,rows:boundedRows,planning:offloadPlanning(boundedRows,all),source: b.source,artifactSha256:doc.artifactSha256,receiptSha256:doc.receiptSha256,aggregateSourceLocators:[average.locator,total.locator],actualCurrentOutcome:null,exactCountsEstablished:false,limitations:['Assumes the printed percentages were rounded to nearest whole percentage point; both half-point boundaries included because tie convention is unknown.','Aggregate 23% is treated as the weighted result for these same 12 hospital rows; bounds are conditional, not observed exact counts.','Selected cohort is Halifax Infirmary, Dartmouth General and Cobequid only; IWK remains in the 12-hospital aggregate with its stated pediatric scope.','Source exclusions and recording limitations remain. Counts outside 30 minutes do not quantify excess minutes, staff hours, clinical harm, current service, cost or intervention effectiveness.']};
}

function offloadAllocationAlternatives(rows,top,slots){
 const need=ok=>{if(!ok)throw Error('Historical offload allocation unavailable');};
 const sum=(xs,key)=>xs.reduce((s,x)=>s+x[key],0);
 const n=sum(rows,'offloadCount'),ids=new Set(top.map(x=>x.id));
 need(rows.length===11&&n===72033&&ids.size===3&&top.every(x=>rows.includes(x))&&slots===3602);
 // Hamilton apportionment, deterministic tie-break by stable source ID.
 const apportion=(count,eligible)=>{
  const total=sum(eligible,'offloadCount');
  need(Number.isSafeInteger(count)&&count>=0&&total>0);
  const parts=eligible.map(x=>({id:x.id,allocated:Math.floor(count*x.offloadCount/total),remainder:(count*x.offloadCount)%total}));
  const left=count-sum(parts,'allocated');
  need(left>=0&&left<parts.length);
  parts.sort((a,b)=>b.remainder-a.remainder||(a.id<b.id?-1:a.id>b.id?1:0));
  for(let i=0;i<left;i++)parts[i].allocated++;
  return new Map(parts.map(x=>[x.id,x.allocated]));
 };
 const floor=new Map(rows.map(x=>[x.id,Math.ceil(x.offloadCount/100)]));
 const floorTotal=[...floor.values()].reduce((a,b)=>a+b,0);
 need(floorTotal<=slots);
 const robustFloor=new Map(rows.map(x=>[x.id,Math.ceil(5*floor.get(x.id)/4)]));
 const robustFloorTotal=[...robustFloor.values()].reduce((a,b)=>a+b,0);
 need(robustFloorTotal<=slots);
 const uniform=apportion(slots,rows),concentrated=apportion(slots,top),hybrid=apportion(slots-floorTotal,top),robustHybrid=apportion(slots-robustFloorTotal,top);
 const options=[['no_action','No additional transfer opportunities',new Map()],['distributed','Across 11 listed hospitals',uniform],['concentrated','Three largest delayed-volume hospitals',concentrated],['minimum_access','At least one point at each hospital, remainder at three',new Map(rows.map(x=>[x.id,floor.get(x.id)+(hybrid.get(x.id)??0)]))],['adverse_minimum_access','One-point floor under assumed 80% realization, remainder at three',new Map(rows.map(x=>[x.id,robustFloor.get(x.id)+(robustHybrid.get(x.id)??0)]))]].map(([id,label,allocation])=>{
  const sites=rows.map(x=>{
   const attempts=allocation.get(x.id)??0;
   need(Number.isSafeInteger(attempts)&&attempts>=0&&attempts<=x.outsideBounds[0]);
   return {id:x.id,institutionAsReported:x.institutionAsReported,offloadCount:x.offloadCount,conditionalDelayedLowerBound:x.outsideBounds[0],assumedOpportunities:attempts,nominalGainPoints:100*attempts/x.offloadCount,adverseTimely:Math.floor(attempts*80/100)};
  });
  const used=sum(sites,'assumedOpportunities'),adverse=sum(sites,'adverseTimely');
  need(used===(id==='no_action'?0:slots));
  if(id==='minimum_access')need(sites.every(x=>x.assumedOpportunities>=floor.get(x.id)));
  if(id==='adverse_minimum_access')need(sites.every(x=>x.adverseTimely>=floor.get(x.id)));
  return {id,label,sites,usedOpportunities:used,unusedOpportunities:slots-used,coveredSites:sites.filter(x=>x.assumedOpportunities>0).length,nominalGainPoints:100*used/n,minimumSiteGainPoints:Math.min(...sites.map(x=>x.nominalGainPoints)),maximumSiteGainPoints:Math.max(...sites.map(x=>x.nominalGainPoints)),adverseTimelyOffloads:adverse,adverseSitesMeetingFloor:sites.filter(x=>x.adverseTimely>=floor.get(x.id)).length,adverseGainPoints:100*adverse/n,adverseShortfallToTarget:slots-adverse};
 });
 return {classification:'conditional_historical_resource_allocation_not_adopted',targetPoints:5,assumedOpportunityEnvelope:slots,denominator:n,minimumAccessAssumptionPoints:1,minimumAccessRequiredOpportunities:floorTotal,adverseMinimumAccessRequiredOpportunities:robustFloorTotal,adverseConversionAssumptionPercent:80,options,actualCost:null,staffedCapacity:null,actualServiceOutcome:null,adopted:false,limitations:'One opportunity is assumed to yield one additional timely transfer in the nominal case; adverse sensitivity assumes 80% realization, rounded down separately at each hospital. A one-point floor is an illustrative access constraint, not a clinical equity standard. Equal opportunity counts do not establish equal staffing, costs, feasibility, clinical safety or patient outcomes. No current data or adopted policy.'};
}

// Exact bounded hypothetical optimizer; shared group rates, integer cents/minutes, no real effect.
export function optimizeOffloadResources(sites, inputs, envelope=3602, percent=80, floorPercent=percent) {
 const valid=x=>Number.isSafeInteger(x)&&x>=0;
 if(!Array.isArray(sites)||!sites.length||new Set(sites.map(s=>s.id)).size!==sites.length||!valid(envelope)||envelope>3602||!Number.isInteger(percent)||percent<1||percent>100||!Number.isInteger(floorPercent)||floorPercent<1||floorPercent>percent) throw Error('invalid model');
 const {budgetCents,staffMinutes,topCost,otherCost,topMinutes,otherMinutes}=inputs??{};
 const resources=[budgetCents,staffMinutes,topCost,otherCost,topMinutes,otherMinutes];
 if(resources.some(x=>!valid(x)||x>1e12)||sites.some(s=>!valid(s.capacity)))return {status:'unknown'};
 if(sites.some(s=>!valid(s.n)||s.n<1||!valid(s.delayed)||typeof s.top!=='boolean'))throw Error('invalid site');
 const gain=a=>Math.floor(a*percent/100), attempts=g=>Math.ceil(g*100/percent);
 const prepared=sites.map(s=>{const minAttempts=Math.ceil(Math.ceil(s.n/100)*100/floorPercent),cap=Math.min(s.capacity,s.delayed,envelope);return {...s,minAttempts,cap,lo:gain(minAttempts),hi:gain(cap)};});
 if(prepared.some(s=>s.minAttempts>s.cap||s.lo>s.hi))return {status:'infeasible',reason:'site_floor'};
 const M=gain(envelope), INF=envelope+1;
 function frontier(group){
  let dp=new Int32Array(M+1).fill(INF);dp[0]=0;const parents=[];
  for(const s of group){const next=new Int32Array(M+1).fill(INF),take=new Int32Array(M+1).fill(-1);
   for(let j=0;j<=M;j++)if(dp[j]<INF){for(let k=s.lo;k<=Math.min(s.hi,M-j);k++){
    const a=dp[j]+Math.max(s.minAttempts,attempts(k));if(a<next[j+k]){next[j+k]=a;take[j+k]=k;}
   }}dp=next;parents.push(take);}
  const low=group.reduce((a,s)=>a+s.lo,0);let high=M;while(high>=low&&dp[high]===INF)high--;
  return {dp,low,high,recover(g){const out=[];for(let i=group.length-1;i>=0;i--){const k=parents[i][g];if(k<0)throw Error('reconstruction');out.push({id:group[i].id,opportunities:Math.max(group[i].minAttempts,attempts(k)),modeledGain:k});g-=k;}if(g!==0)throw Error('reconstruction total');return out.reverse();}};
 }
 const t=frontier(prepared.filter(s=>s.top)),o=frontier(prepared.filter(s=>!s.top));
 let best=null;
 const fits=(ta,oa)=>ta+oa<=envelope&&ta*topCost+oa*otherCost<=budgetCents&&ta*topMinutes+oa*otherMinutes<=staffMinutes;
 // Minimum attempts are monotone in total gains: reduce one site's gain.
 for(let j=o.low;j<=o.high;j++){
  const oa=o.dp[j];if(t.high<t.low||!fits(t.dp[t.low],oa))continue;
  let lo=t.low,hi=t.high;while(lo<hi){const mid=Math.floor((lo+hi+1)/2);if(fits(t.dp[mid],oa))lo=mid;else hi=mid-1;}
  const ta=t.dp[lo],g=lo+j,staff=ta*topMinutes+oa*otherMinutes,cost=ta*topCost+oa*otherCost,used=ta+oa;
  const key=[-g,staff,cost,used,j];if(!best||key.some((v,i)=>v<best.key[i]&&key.slice(0,i).every((x,k)=>x===best.key[k])))best={key,g,staff,cost,used,tg:lo,og:j};
 }
 if(!best)return {status:'infeasible',reason:'resource_floor'};
 const allocations=[...t.recover(best.tg),...o.recover(best.og)];
 return {status:'conditional_optimum',gain:best.g,staffMinutes:best.staff,costCents:best.cost,opportunities:best.used,allocations,adopted:false,actualCost:null,actualOutcome:null};
}

export function offloadResourceFeasibility(planning,scenario){
 const need=ok=>{if(!ok)throw Error('Conditional offload resource comparison unavailable');};
 const a=planning?.allocationAlternatives,top=new Set(planning?.topIds??[]);
 need(a?.assumedOpportunityEnvelope===3602&&a.denominator===72033&&top.size===3&&a.options?.length===5);
 const ids=a.options[0].sites.map(s=>s.id),expected=['no_action','distributed','concentrated','minimum_access','adverse_minimum_access'];
 need(ids.length===11&&new Set(ids).size===11&&[...top].every(id=>ids.includes(id)));
 // Scenario inputs are explicit decimal CAD strings and integer minutes/opportunities, never observed costs.
 const amount=v=>typeof v==='string'&&/^\d{1,10}(?:\.\d{1,2})?$/.test(v)?Number(v.split('.')[0])*100+Number((v.split('.')[1]??'').padEnd(2,'0')):null;
 const integer=v=>typeof v==='string'&&/^\d{1,10}$/.test(v)?Number(v):null;
 const budget=amount(scenario?.budgetCAD),minutes=integer(scenario?.availableStaffMinutes);
 const rates={top:{cost:amount(scenario?.topCostCAD),minutes:integer(scenario?.topStaffMinutes)},other:{cost:amount(scenario?.otherCostCAD),minutes:integer(scenario?.otherStaffMinutes)}};
 const capacity=Object.fromEntries(ids.map(id=>[id,integer(scenario?.siteCapacity?.[id])]));
 const options=a.options.map((o,i)=>{
  need(o.id===expected[i]&&o.sites.length===11&&o.sites.every((s,j)=>s.id===ids[j]&&Number.isSafeInteger(s.assumedOpportunities)&&s.assumedOpportunities>=0&&s.assumedOpportunities<=s.conditionalDelayedLowerBound));
  const used=o.sites.reduce((n,s)=>n+s.assumedOpportunities,0);need(used===(i===0?0:3602)&&used===o.usedOpportunities);
  let totalCost=0,totalMinutes=0,costUnknown=false,minutesUnknown=false;
  const checks=o.sites.map(s=>{
   const n=s.assumedOpportunities,r=rates[top.has(s.id)?'top':'other'],cap=capacity[s.id];
   if(n>0){if(r.cost===null)costUnknown=true;else totalCost+=n*r.cost;if(r.minutes===null)minutesUnknown=true;else totalMinutes+=n*r.minutes;}
   return {id:s.id,assumedOpportunities:n,assumedCapacity:cap,status:n===0?'not_required':cap===null?'unknown':n>cap?'exceeded':'within'};
  });
  need(Number.isSafeInteger(totalCost)&&Number.isSafeInteger(totalMinutes));
  const cost=costUnknown?null:totalCost,staff=minutesUnknown?null:totalMinutes;
  const budgetStatus=used===0?'not_required':cost===null||budget===null?'unknown':cost>budget?'exceeded':'within';
  const minutesStatus=used===0?'not_required':staff===null||minutes===null?'unknown':staff>minutes?'exceeded':'within';
  const statuses=[budgetStatus,minutesStatus,...checks.map(x=>x.status)];
  return {id:o.id,label:o.label,usedOpportunities:used,costCents:cost,staffMinutes:staff,budgetStatus,minutesStatus,siteChecks:checks,modeledAdverseTimely:o.adverseTimelyOffloads,classification:used===0?'no_incremental_intervention':statuses.includes('exceeded')?'conditional_constraint_exceeded':statuses.includes('unknown')?'unknown':'conditional_resource_fit'};
 });
 const optimizerSites=a.options[0].sites.map(s=>({id:s.id,n:s.offloadCount,delayed:s.conditionalDelayedLowerBound,capacity:capacity[s.id],top:top.has(s.id)}));
 const optimizerInputs={budgetCents:budget,staffMinutes:minutes,topCost:rates.top.cost,otherCost:rates.other.cost,topMinutes:rates.top.minutes,otherMinutes:rates.other.minutes};
 const optimized=optimizeOffloadResources(optimizerSites,optimizerInputs,a.assumedOpportunityEnvelope,a.adverseConversionAssumptionPercent);
 const resilienceAlternatives=[80,70,60].map(floorPercent=>{
  const plan=floorPercent===80?optimized:optimizeOffloadResources(optimizerSites,optimizerInputs,a.assumedOpportunityEnvelope,a.adverseConversionAssumptionPercent,floorPercent);
  const outcomes=plan.status==='conditional_optimum'?[80,70,60].map(realizationPercent=>{const gains=plan.allocations.map(x=>({id:x.id,gain:Math.floor(x.opportunities*realizationPercent/100)}));return {realizationPercent,modeledGain:gains.reduce((n,x)=>n+x.gain,0),sitesMeetingFloor:gains.filter(x=>x.gain>=Math.ceil(optimizerSites.find(s=>s.id===x.id).n/100)).length};}):null;
  return {floorPercent,objectiveRealizationPercent:a.adverseConversionAssumptionPercent,plan,outcomes};
 });
 const optimizedAlternative={...optimized,adopted:false,actualCost:null,actualOutcome:null,realizationAssumptionPercent:a.adverseConversionAssumptionPercent,minimumAccessAssumptionPoints:a.minimumAccessAssumptionPoints,objective:'Maximize integer modeled timely transfers within the common resource envelope, with illustrative minimum at every included hospital; ties minimize staff minutes, cost, then opportunities. Not a clinical or financial recommendation.'};
 return {optimizedAlternative,resilienceAlternatives,classification:'hypothetical_resource_screen_not_adopted',jurisdiction:'Nova Scotia; 11 listed non-IWK hospitals',historicalReferencePeriod:'2022',scenarioInputs:{budgetCAD:scenario?.budgetCAD??null,availableStaffMinutes:scenario?.availableStaffMinutes??null,topCostCAD:scenario?.topCostCAD??null,otherCostCAD:scenario?.otherCostCAD??null,topStaffMinutes:scenario?.topStaffMinutes??null,otherStaffMinutes:scenario?.otherStaffMinutes??null,siteCapacity:capacity},budgetCents:budget,availableStaffMinutes:minutes,options,actualFunding:null,actualStaffedCapacity:null,actualCost:null,adopted:false,limitations:'All resource inputs are user-supplied hypothetical assumptions; blank or invalid required input is unknown. Costs and staff minutes are constant per opportunity within each group, not verified hospital costs. Site capacities are assumed, not historical delayed volumes. A resource fit is not clinical feasibility, effectiveness, safety, funding authorization or adoption.'};
}

// Historical service benchmarks; conditional allocation alternatives, no funding or decision adoption.
function offloadPlanning(rows,all){
 const need=ok=>{if(!ok)throw Error('Historical offload planning bounds unavailable');};
 const sum=(a,k)=>a.reduce((s,x)=>s+x[k],0),bound=(a,i)=>a.reduce((s,x)=>s+x.outsideBounds[i],0);
 const nonIwk=rows.filter(x=>x.populationNote===null);
 need(rows.length===12&&nonIwk.length===11&&sum(nonIwk,'offloadCount')===72033);
 const ranked=[...nonIwk].sort((a,b)=>b.outsideBounds[0]-a.outsideBounds[0]);
 need(ranked.every((x,i)=>i===0||ranked[i-1].outsideBounds[0]>x.outsideBounds[1]));
 const top=ranked.slice(0,3),rest=rows.filter(x=>!top.includes(x)),[L,U]=all.outsideBounds;
 const group=a=>{const b=rows.filter(x=>!a.includes(x));return [Math.max(bound(a,0),L-bound(b,1)),Math.min(bound(a,1),U-bound(b,0))];};
 const [a0,a1]=group(top),bMax=Math.min(bound(rest,1),U-a0),bMin=Math.max(bound(rest,0),L-a1);
 need(a0<=a1&&bMax>=bound(rest,0)&&bMin<=bound(rest,1)&&a0+bMax>=L&&a1+bMin<=U);
 const n=sum(nonIwk,'offloadCount'),t=sum(top,'offloadCount'),targetOutsideBounds=group(nonIwk);
 const scenarios=[1,5,10].map(targetPoints=>{const additionalTimelyOffloads=Math.ceil(n*targetPoints/100);need(additionalTimelyOffloads<=targetOutsideBounds[0]&&additionalTimelyOffloads<=a0);return {targetPoints,additionalTimelyOffloads,allListedNonIwkRequiredGainPoints:100*additionalTimelyOffloads/n,concentratedRequiredGainPoints:100*additionalTimelyOffloads/t};});
 return {classification:'conditional_historical_service_planning_not_adopted',period:'2022',rankingBasis:'outside-30-minute count, not rate or harm; IWK excluded from ranking and targets',ranked:ranked.map(x=>({id:x.id,institutionAsReported:x.institutionAsReported,outsideBounds:x.outsideBounds})),topIds:top.map(x=>x.id),topOffloads:t,topOutsideBounds:[a0,a1],topShareOfAllTwelvePercent:[100*a0/(a0+bMax),100*a1/(a1+bMin)],shareDenominator:'all 12 listed hospitals including pediatric IWK',targetDenominator:'11 listed non-IWK hospitals, not all provincial hospitals or an adult-only patient population',targetOffloads:n,targetOutsideBounds,scenarios,allocationAlternatives:offloadAllocationAlternatives(nonIwk,top,scenarios[1].additionalTimelyOffloads),actualCost:null,staffingFeasibility:null,clinicalOutcome:null,adopted:false,limitations:'Fixed historical volume; each extra timely offload replaces one outside threshold. Targets are illustrative aggregate percentage-point gains, not facility-specific allocations, measured savings, achievable gains or policy recommendations.'};
}


// Historical fee-control decision benchmark, not current contract terms or recoverable funds.
export function ambulanceFeeControl(doc){
 const need=ok=>{if(!ok)throw Error('Historical fee-control evidence unavailable');};
 need(doc?.entry?.id==='ambulance-pay'&&doc.artifactSha256==='b50fb2055dc53c46244a8aca3e6d523e76c5599180be0f6322f58c347b618e92'&&doc.receiptSha256==='e9c61ef1169254e6666ae7b220d2e55de75cd2477ee64e2a81f107e249d63971'&&doc.receipt?.status==='accepted'&&doc.receipt.bundleSha256===doc.artifactSha256);
 const b=doc.bundle;need(b?.id==='ambulance-contract-compensation-2017-2022'&&b.schemaVersion==='ambulance-contract-compensation-v1'&&b.facts?.length===24&&b.recommendationLinks?.length===2);
 const find=(m)=>{const rows=b.facts.filter(x=>x.measure===m&&x.sourceColumnLabel==='2021-22');need(rows.length===1);return rows[0];};
 const fee=find('management_fee'),rate=find('management_fee_rate'),a=b.recommendationLinks[0],c=b.recommendationLinks[1];
 need(fee.value==='6500000'&&fee.rawValue==='$6.5'&&fee.precision==='rounded_to_one_decimal_million_as_published'&&fee.currency==='CAD'&&fee.currencyExplicitlySpecified===false&&fee.exactBankAmount===false&&rate.value==='5'&&rate.rawValue==='5%');
 need(a.sourceRecommendationId==='1.12'&&c.sourceRecommendationId==='1.13'&&[a,c].every(x=>x.historicalStatus==='reported_not_completed'&&x.statusAsOf==='2025-10-10'&&x.currentComplianceVerified===false)&&a.targetCompletionAsReported===null&&c.targetCompletionAsReported==='End of December 2026');
 const ratePercent=Number(rate.value),reportedFee=Number(fee.value),halfRounding=50000;
 const impliedFeeBaseBounds=[(reportedFee-halfRounding)*100/ratePercent,(reportedFee+halfRounding)*100/ratePercent];
 const scenarios=[25000,50000,100000].map(assumedOneTimeAuditCost=>({assumedOneTimeAuditCost,requiredLawfullyExcludedCostBase:assumedOneTimeAuditCost*100/ratePercent}));
 return {classification:'historical_conditional_fee_control_benchmark',fiscalLabel:'2021-22',ratePercent,reportedFee,impliedFeeBaseBounds,scenarios,sourceFacts:[fee.id,rate.id],recommendations:[a,c].map(x=>({id:x.sourceRecommendationId,statusAsOf:x.statusAsOf,historicalStatus:x.historicalStatus,targetCompletionAsReported:x.targetCompletionAsReported})),sourceURL:b.source.url,followUpURL:b.followUpSource.url,artifactSha256:doc.artifactSha256,receiptSha256:doc.receiptSha256,currentContractRate:null,currentCompliance:null,actualAuditCost:null,actualEligibleExclusions:null,actualSavings:null,adopted:false,limitations:'Assumes the historical 5% rate applied to a single reconciled fee base and conventional nearest $0.1M rounding, including both tie endpoints. CAD is contextual. Illustrative one-time audit costs are not quotes or approved amounts. A fee-only first-year break-even requires lawful, independently verified exclusions, unchanged service and no other implementation costs; no recovery, waste, future fee rate, or current contract compliance is established.'};
}
