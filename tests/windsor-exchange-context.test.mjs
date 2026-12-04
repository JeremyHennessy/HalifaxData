import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {loadWindsorExchangeContext} from '../cityos/evidence.js';
const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
const hash=(algorithm,v)=>createHash(algorithm).update(v).digest('hex');
const raw=readFileSync(new URL('../government/research/20261204/windsor-exchange-funding-context.json',import.meta.url),'utf8');
const makeProjection=record=>{
 const recordBytes=canonical(record)+'\n';
 const body={schemaVersion:'public-windsor-exchange-funding-context-v1',availableByDate:'2026-12-04',sourceGitBlob:hash('sha1','blob '+Buffer.byteLength(recordBytes)+'\0'+recordBytes),sourceRecordSha256:hash('sha256',recordBytes),record,displayedAnnouncementAmountSum:record.funding.reduce((n,x)=>n+x.amount,0),disclosureAddedToSum:false,collectionAuthorized:false,modelAdmissionAllowed:false,realWorldActionAllowed:false,sourceContentPublicationAllowed:false,actualLedgerPostings:[]};
 return {...body,projectionId:hash('sha256',canonical(body))};
};
test('Windsor research respects known-at cutoff without a request',async()=>{
 const previous=globalThis.fetch;globalThis.fetch=()=>{throw Error('Unexpected request');};
 try{assert.equal(await loadWindsorExchangeContext({cutoff:'2026-12-03'}),null);await assert.rejects(loadWindsorExchangeContext({cutoff:'2026-02-30'}),/Valid evidence date/);}finally{globalThis.fetch=previous;}
});
test('exact Windsor projection accepts source identity and rejects recomputed altered records',async()=>{
 const previous=globalThis.fetch,record=JSON.parse(raw),r=makeProjection(record);let payload=r,requests=0;
 assert.equal(canonical(record)+'\n',raw);assert.equal(r.sourceGitBlob,'e6a13fdc1ebeb921cc1cb2a47f464addafe82f6f');
 globalThis.fetch=async url=>{assert.match(String(url),/api\/windsor-exchange-context$/);requests++;return {ok:true,json:async()=>payload};};
 try{
  const verified=await loadWindsorExchangeContext({cutoff:'2026-12-04'});assert.deepEqual(verified,r);assert.equal(verified.displayedAnnouncementAmountSum,64650000);assert.equal(verified.record.disclosure.recipientPerimeter,'halifax-water');assert.equal(verified.disclosureAddedToSum,false);assert.equal(verified.record.currentSpend,null);
  for(const mutate of [d=>{d.funding[2].amount++;},d=>{d.disclosure.countAsAdditionalFunding=true;},d=>{d.currentSpend=0;},d=>{d.observedHousingCompletions=5000;}]){
   const altered=structuredClone(record);mutate(altered);payload=makeProjection(altered);await assert.rejects(loadWindsorExchangeContext({cutoff:'2026-12-04'}),/Windsor identity mismatch/);
  }
  payload={...r,disclosureAddedToSum:true};await assert.rejects(loadWindsorExchangeContext({cutoff:'2026-12-04'}),/Windsor authority mismatch/);
  assert.equal(requests,6);
 }finally{globalThis.fetch=previous;}
});
