import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {loadRobieCorridorReadiness,robieCostEffectiveness} from '../cityos/evidence.js';
const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
const hash=(a,v)=>createHash(a).update(v).digest('hex');
const raw=readFileSync(new URL('../government/research/20261204/robie-corridor-options-readiness.json',import.meta.url),'utf8');
const record=JSON.parse(raw);
const projection=d=>{
 const body={schemaVersion:'public-robie-corridor-readiness-v1',availableByDate:'2026-12-04',sourceGitBlob:hash('sha1','blob '+Buffer.byteLength(raw)+'\0'+raw),sourceRecordSha256:hash('sha256',raw),canonicalRecordSha256:hash('sha256',canonical(d)),record:d,collectionAuthorized:false,modelAdmissionAllowed:false,realWorldActionAllowed:false,sourceContentPublicationAllowed:false,actualLedgerPostings:[]};
 return {...body,projectionId:hash('sha256',canonical(body))};
};
test('Robie cutoff does not request later evidence; exact record and rehashed changes',async()=>{
 const old=globalThis.fetch;let payload=projection(record),requests=0;
 globalThis.fetch=async()=>{requests++;return {ok:true,json:async()=>payload};};
 try{
  assert.equal(await loadRobieCorridorReadiness({cutoff:'2026-12-03'}),null);assert.equal(requests,0);
  await assert.rejects(loadRobieCorridorReadiness({cutoff:'2026-02-30'}),/Valid evidence date/);assert.equal(requests,0);
  assert.equal((await loadRobieCorridorReadiness({cutoff:'2026-12-04'})).record.readiness.qualifiedInputs,0);
  for(const mutate of [d=>d.inputs[0].value=0,d=>d.hold.retried=true,d=>d.readiness.preferredOption='A1',d=>d.claims[1].useInModel=true]){
   const copy=structuredClone(record);mutate(copy);payload=projection(copy);await assert.rejects(loadRobieCorridorReadiness({cutoff:'2026-12-04'}),/Robie identity mismatch/);
  }
  assert.equal(requests,5);
 }finally{globalThis.fetch=old;}
});
const option=(id,c,t,o)=>({id,incrementalPresentCostCents:c,transitPersonMinutesSaved:t,otherModePersonMinutesSaved:o});
const args={baseYear:2026,horizonYears:25,discountBp:300,assumeComparableBasis:true,options:[option('A0',0,0,0),option('A1',100000000,1200000,-600000),option('A2',-60000000,600000,0),option('A3',100000,100,-200)]};
test('Signed effects preserve adverse delay; no ratio without positive net time saved',()=>{
 const r=robieCostEffectiveness(args);
 assert.deepEqual(r.results.map(x=>[x.netDiscountedPersonMinutesSaved,x.costChangePerNetPersonHourCents]),[[0,null],[600000,10000],[600000,-6000],[-100,null]]);
 assert.equal(r.preferredOption,null);assert.equal(r.comparabilityVerified,false);assert.equal(r.empiricalModelValidated,false);assert.deepEqual(r.actualLedgerPostings,[]);assert.equal(r.modelAdmissionAllowed,false);
});
test('Rounding and bounded integer cost/time arithmetic against independent numeric oracle',()=>{
 for(const c of [-999999999999,-1001,-1,0,1,1001,999999999999])for(const t of [-1000,0,1,120,3000])for(const o of [-3000,-1,0,1,1000]){
  const r=robieCostEffectiveness({...args,options:[args.options[0],option('A1',c,t,o),...args.options.slice(2)]}).results[1];
  const want=t+o>0?Math.sign(c)*Math.floor(Math.abs(c)*60/(t+o)+.5):null;
  assert.equal(r.costChangePerNetPersonHourCents,want===0?0:want);
 }
});
test('Comparison rejects missing scope, nonzero reference and invalid entries',()=>{
 for(const patch of [{baseYear:1999},{horizonYears:0},{discountBp:-1},{assumeComparableBasis:false},{options:[]},{options:[option('A0',1,0,0),...args.options.slice(1)]},{options:[args.options[0],option('A1',NaN,0,0),...args.options.slice(2)]},{options:[args.options[0],option('A1',1,1e12,0),...args.options.slice(2)]}])assert.throws(()=>robieCostEffectiveness({...args,...patch}));
});
