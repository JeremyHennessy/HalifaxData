import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {loadEvidence,transitReliabilityBenchmark} from '../cityos/evidence.js';
const opts={fetcher:async url=>new Response(await fs.readFile(url)),cutoff:'2026-11-30'};
test('exact retained transit series gives chronological development and untouched final comparison',async()=>{
 const d=await loadEvidence('transit',opts),r=transitReliabilityBenchmark(d);
 assert.deepEqual(r.rows.map(x=>x.reportedPercent),[78,78,88,84,79,73,71]);
 assert.deepEqual(r.methods.map(x=>x.developmentAbsoluteErrorSumBp),[1500,1767,1600]);
 assert.deepEqual(r.methods.map(x=>x.finalHoldoutAbsoluteErrorBp),[200,767,400]);
 assert.deepEqual(r.developmentLowestErrorMethodIds,['persistence']);
 assert.deepEqual(r.methods.map(x=>x.folds.map(f=>f.predictedBp)),[[8800,8400,7900,7300],[8133,8333,8367,7867],[9800,8000,7400,6700]]);
 for(const m of r.methods){assert.equal(m.developmentFoldCount,3);assert.equal(m.folds.at(-1).split,'final_holdout');assert.ok(m.folds.every((f,i)=>f.trainingYears===i+3&&f.trainingThrough<f.targetYear));}
 assert.equal(r.historicalTarget.gapPercentagePoints,14);assert.equal(r.finalHoldoutYear,'2024/25');
 assert.equal(r.currentForecast,null);assert.equal(r.observationCount,null);
 assert.equal(r.empiricalValidationEstablished,false);assert.equal(r.modelAdmissionAllowed,false);assert.deepEqual(r.actualLedgerPostings,[]);
 // Development selection and every prediction are invariant to changing the final outcome
 // in a synthetic in-memory fixture. This is a leakage test, never source evidence.
 const f=structuredClone(d);f.bundle.records.find(x=>x.id==='transit-on-time-2024-25').value=60;f.bundle.reliabilityContext.currentYearTarget.actualPercent=60;f.bundle.reliabilityContext.currentYearTarget.gapPercentagePoints=25;
 const altered=transitReliabilityBenchmark(f);
 assert.deepEqual(altered.developmentLowestErrorMethodIds,r.developmentLowestErrorMethodIds);
 assert.deepEqual(altered.methods.map(x=>x.folds.map(z=>z.predictedBp)),r.methods.map(x=>x.folds.map(z=>z.predictedBp)));
 assert.notDeepEqual(altered.methods.map(x=>x.finalHoldoutAbsoluteErrorBp),r.methods.map(x=>x.finalHoldoutAbsoluteErrorBp));
});
test('cutoff, wrong artifact and invalid period or denominator fail closed',async()=>{
 await assert.rejects(loadEvidence('transit',{...opts,cutoff:'2026-11-11'}));
 const d=await loadEvidence('transit',opts);
 for(const mutate of [x=>{x.artifactSha256='0'.repeat(64)},x=>{x.bundle.reliabilityContext.observationCounts=100},x=>{x.bundle.records[1].yearAsReported='2018/19'},x=>{x.bundle.records[1].value=101},x=>{x.bundle.reliabilityContext.currentYearTarget.gapPercentagePoints=15}]){
  const f=structuredClone(d);mutate(f);assert.throws(()=>transitReliabilityBenchmark(f));
 }
 await assert.rejects(loadEvidence('transit',{...opts,fetcher:async p=>p.endsWith('records.json')?new Response((await fs.readFile(p,'utf8'))+' '):opts.fetcher(p)}));
});
