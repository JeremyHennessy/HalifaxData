import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {exactResidual,operatingChecks,operatingHistory,auditQueue,waterCloseouts} from '../government/operations-model.js';
import {historicalOperations} from '../government/operations.js';
const read=p=>JSON.parse(fs.readFileSync(p));
const fetcher=async url=>new Response(fs.readFileSync(url));
const m=v=>({presence:'present',rawValue:v});
test('exact decimal arithmetic preserves missing, explicit zero and arbitrary decimal precision',()=>{
 assert.equal(exactResidual([[m('0.1'),1],[m('0.2'),1],[m('0.3'),-1]]),'0');
 assert.equal(exactResidual([[m('-0.15'),1],[m('0.1'),1]]),'-0.05');
 assert.equal(exactResidual([[m('9007199254740993'),1],[m('9007199254740992'),-1]]),'1');
 assert.equal(exactResidual([[m('0'),1],[{presence:'missing',rawValue:null},-1]]),null);
 assert.throws(()=>exactResidual([[m('1e4'),1]]));
});
test('missing fiscal terms never conceal malformed inputs or invalid arithmetic signs',()=>{
 const missing={presence:'missing',rawValue:null};
 const invalid=[
  [[missing,1],[m('1e4'),-1]], [[m('1e4'),1],[missing,-1]],
  [[missing,0],[m('1'),1]], [[missing,1],[{presence:'missing',rawValue:'0'},1]],
  [[missing,1],[null,-1]], [[missing,1],[m('2'),2]]
 ];
 for(const terms of invalid)assert.throws(()=>exactResidual(terms),/Unsupported exact source number/);
 assert.equal(exactResidual([[missing,1],[m('1'),-1]]),null);
 assert.equal(exactResidual([[m('0'),1],[m('0'),-1]]),'0');
});
test('historical HRM operating equations reconcile only where reported inputs exist',()=>{
 const b=read('data/municipal/records.json'),rows=b.records.filter(r=>r.municipalityLabel==='HRM'&&r.municipalityType==='Regional Municipality');
 const v=operatingChecks(rows);
 assert.equal(v.identityCount,22);assert.equal(v.testable,15);assert.equal(v.matched,15);assert.equal(v.untestable,7);
 assert.equal(v.rows.find(r=>r.year==='2019-20').annualResidual,null);
 assert.equal(v.rows.find(r=>r.year==='2022-23').annualResidual,'0');
 assert.equal(v.currentBalance,null);assert.deepEqual(v.actualLedgerPostings,[]);
 const mutated=structuredClone(rows);mutated[0].currency='CAD';assert.throws(()=>operatingChecks(mutated));
});
test('all-year operating bridge preserves source-stage numbers and absent values',()=>{
 const b=read('data/municipal/records.json'),rows=b.records.filter(r=>r.municipalityLabel==='HRM'&&r.municipalityType==='Regional Municipality');
 const v=operatingHistory(rows);
 assert.equal(v.series.length,11);assert.equal(v.matched,15);assert.equal(v.untestable,7);
 const recent=v.series.at(-1),prior=v.series.at(-2);
 assert.equal(recent.year,'2023-24');assert.equal(recent.sourceValues.total_revenues,'1003070000');
 assert.equal(recent.displayedRevenueLessExpense,'125467000');assert.equal(recent.sourceValues.total_financing_and_transfers,'-125467000');
 assert.equal(recent.sourceValues.annual_surplus_deficit_,'0');assert.equal(recent.annualIdentity,'matches');
 assert.equal(prior.sourceValues.annual_surplus_deficit_,'296');assert.equal(prior.annualIdentity,'matches');
 assert.equal(v.series.find(r=>r.year==='2019-20').sourceValues.annual_surplus_deficit_,null);
 assert.equal(v.series.find(r=>r.year==='2019-20').annualIdentity,'not_testable');
 assert.equal(v.availableFunds,null);assert.equal(v.currentBalance,null);assert.equal(v.currency,null);assert.deepEqual(v.actualLedgerPostings,[]);
 const changed=structuredClone(rows);changed[0].fiscalYearLabel='2024-25';assert.throws(()=>operatingHistory(changed));
 const wrong=structuredClone(rows);wrong[0].stage='cash_payment';assert.throws(()=>operatingHistory(wrong));
});
test('audit queue preserves historical status and exact IDs without claiming current backlog',()=>{
 const b=read('data/hrm-audits/records.json'),v=auditQueue(b);
 assert.deepEqual(v.groups.map(g=>[g.total,g.reportedCompleted,g.reportedIncomplete]),[[8,7,1],[14,4,10],[10,3,7]]);
 assert.equal(v.questions.length,18);assert.equal(v.currentBacklog,null);
 assert.deepEqual(v.questions.map(q=>q.id).sort(),b.records.filter(r=>r.statusAsReported==='Incomplete').map(r=>r.id).sort());
 assert.ok(v.questions.every(q=>q.currentStatus===null));
 const changed=structuredClone(b);changed.records[0].statusAsReported='Incomplete';assert.throws(()=>auditQueue(changed));
});
test('selected utility closeouts stay separate, with no inferred savings or current balance',()=>{
 const b=read('data/water-projects/records.json'),v=waterCloseouts(b);
 assert.deepEqual(v.groups.map(g=>[g.serviceGroup,g.projectCount,g.reportedProjectBudget,g.reportedCumulativeSpent,g.displayedBudgetLessSpent]),[['water',5,34121000,29270322,4850678],['wastewater',1,1500000,1335538,164462]]);
 assert.equal(v.perimeter,'halifax-water');assert.equal(v.verifiedSavings,null);assert.equal(v.availableFunding,null);assert.equal(v.currentUtilityBalance,null);
 const changed=structuredClone(b);changed.records[0].overBudgetAsReported.value=0;assert.throws(()=>waterCloseouts(changed));
});
test('actual pinned loaders isolate unavailable or altered evidence for each panel',async()=>{
 const all=await historicalOperations(undefined,fetcher);
 assert.ok(Object.values(all).every(v=>v.status==='historical_evidence_checked'));
 const missing=await historicalOperations(undefined,async url=>url==='data/water-projects/records.json'?new Response('',{status:404}):fetcher(url));
 assert.equal(missing.water.value,null);assert.equal(missing.audit.value.total,32);assert.equal(missing.fiscal.value.matched,15);
 const altered=await historicalOperations(undefined,async url=>url==='data/hrm-audits/records.json'?new Response(fs.readFileSync(url,'utf8')+' '):fetcher(url));
 assert.equal(altered.audit.value,null);assert.equal(altered.water.value.groups.length,2);
 const missingFiscal=await historicalOperations(undefined,async url=>url==='data/municipal/publication-review.json'?new Response('',{status:404}):fetcher(url));
 assert.equal(missingFiscal.fiscal.value,null);assert.equal(missingFiscal.audit.value.questions.length,18);
});
