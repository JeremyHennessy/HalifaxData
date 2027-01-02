import {loadOperating} from './treasury.js';
import {getHRMAudits} from '../app/hrm-audits.js';
import {getWater} from '../app/water-projects.js';
import {operatingChecks,auditQueue,waterCloseouts} from './operations-model.js';
export async function historicalOperations(signal,fetcher=fetch){
 const tasks=[['fiscal',async()=>{const v=await loadOperating(signal,fetcher);return {...operatingChecks(v.rows),reviewId:v.review.evidenceId,reviewedOn:v.review.reviewedOn};}],['audit',async()=>{const v=await getHRMAudits(signal,fetcher);return {...auditQueue(v.bundle),reviewId:v.review.evidenceId,reviewedOn:v.review.reviewedOn};}],['water',async()=>{const v=await getWater(signal,fetcher);return {...waterCloseouts(v.bundle),reviewId:v.review.evidenceId,reviewedOn:v.review.reviewedOn};}]];
 return Object.fromEntries(await Promise.all(tasks.map(async([id,load])=>{try{return [id,{status:'historical_evidence_checked',value:await load()}];}catch{return [id,{status:'unavailable',value:null}];}})));
}
const $=id=>document.getElementById(id);
const el=(tag,text)=>{const n=document.createElement(tag);n.textContent=String(text??'Unknown');return n;};
function row(id,values){const tr=document.createElement('tr');for(const v of values)tr.append(el('td',v));$(id).append(tr);}
const number=v=>v.toLocaleString('en-CA');
const review=v=>' Reviewed '+v.reviewedOn+'; receipt '+v.reviewId+'.';
function reset(){for(const id of ['operating-checks','audit-group-rows','audit-question-rows','water-group-rows'])$(id).replaceChildren();for(const id of ['operating-check-status','audit-queue-status','water-closeout-status'])$(id).textContent='Checking retained evidence…';}
export async function initHistoricalOperations(){
 reset();
 const result=await historicalOperations();
 for(const [id,statusId] of [['fiscal','operating-check-status'],['audit','audit-queue-status'],['water','water-closeout-status']]){
  if(result[id].status==='unavailable'){$(statusId).textContent='Unavailable — historical evidence or arithmetic gate failed; no zero or current status substituted.';continue;}
  const v=result[id].value;
  if(id==='fiscal'){
   $(statusId).textContent=v.matched+' exact zero residuals of '+v.testable+' testable identities; '+v.untestable+' not testable because source inputs are missing.'+review(v);
   for(const r of v.rows)row('operating-checks',[r.year,r.operatingResidual??'Not testable',r.annualResidual??'Not testable',r.sourceRowId]);
  }else if(id==='audit'){
   $(statusId).textContent=v.reportedCompleted+' of '+v.total+' reported completed; '+v.reportedIncomplete+' reported incomplete in three historical audit groups. Current backlog unknown.'+review(v);
   for(const g of v.groups)row('audit-group-rows',[g.title,g.unit,g.total,g.reportedCompleted,g.reportedIncomplete]);
   for(const q of v.questions)row('audit-question-rows',[q.audit,q.recommendation,q.reportedStatus,'Unknown',q.pdfPage,q.nextAction]);
  }else{
   $(statusId).textContent='Six selected staff-reported closeouts; both separate service-group arithmetic reconciliations match. Costs are cumulative through March 31, 2024, not annual payments.'+review(v);
   for(const g of v.groups)row('water-group-rows',[g.serviceGroup,g.projectCount,number(g.reportedProjectBudget),number(g.reportedCumulativeSpent),number(g.displayedBudgetLessSpent),g.narrativePdfPage]);
  }
 }
}
