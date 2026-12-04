import test from 'node:test';
import assert from 'node:assert/strict';
import {transitDraftStress,loadTransitDraftBudget} from '../cityos/evidence.js';

const base={revenueShortfallBp:0,additionalRecurringReduction:0,additionalRecurringCost:0,oneTimeImplementationCost:0};
test('draft revenue stress and conditional additional reduction reconcile without automatic double count',()=>{
 const baseline=transitDraftStress(base);assert.equal(baseline.firstYear,66564100);assert.equal(baseline.firstYearGap,3101500);
 const one=transitDraftStress({...base,revenueShortfallBp:100});assert.equal(one.revenueShortfall,914486);assert.equal(one.firstYearGap,4015986);
 const five=transitDraftStress({...base,revenueShortfallBp:500});assert.equal(five.revenueShortfall,4572430);assert.equal(five.firstYearGap,7673930);
 const x=transitDraftStress({...base,revenueShortfallBp:100,additionalRecurringReduction:5000000,additionalRecurringCost:200000,oneTimeImplementationCost:300000});
 assert.equal(x.beforeOneTime,62678586);assert.equal(x.firstYear,62978586);assert.equal(x.beforeOneTimeGap,-784014);assert.equal(x.firstYearGap,-484014);
 for(const q of [baseline,one,five,x]){assert.equal(q.automaticStaffReductionApplied,false);assert.equal(q.adopted,false);assert.equal(q.realWorldActionAllowed,false);assert.deepEqual(q.actualLedgerPostings,[]);}
 for(let bp=0;bp<=10000;bp+=137){const y=transitDraftStress({...base,revenueShortfallBp:bp});assert.equal(y.revenueShortfall,Math.ceil(91448600*bp/10000));}
});
test('reject invalid assumptions and withhold before the research date',async()=>{
 for(const value of [-1,10001,1.2,NaN,'100',Infinity])assert.throws(()=>transitDraftStress({...base,revenueShortfallBp:value}));
 for(const value of [-1,1000000000,0.5,'0',NaN])assert.throws(()=>transitDraftStress({...base,additionalRecurringReduction:value}));
 assert.equal(await loadTransitDraftBudget({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadTransitDraftBudget({cutoff:'2026-02-30'}),/Valid evidence date/);
});
