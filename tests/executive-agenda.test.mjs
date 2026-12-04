import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {loadExecutiveAgenda} from '../cityos/evidence.js';
const specs=[{"key":"budget","label":"Budget timetable","known":"2026-12-04","schema":"public-budget-calendar-context-v1","blob":"942d68885e1b89c5df7e41c2f2157b5aba0de11b","path":"government/research/20261204/budget-calendar-context.json","endpoint":"budget-calendar-context"},{"key":"roads","label":"Road advisories","known":"2026-12-04","schema":"public-municipal-road-advisory-v1","blob":"75cc6f582957ce55335685176898998a246461b2","path":"government/research/20261204/municipal-road-advisory.json","endpoint":"municipal-road-advisory"},{"key":"engagement","label":"Community engagement","known":"2026-12-03","schema":"public-engagement-calendar-v1","blob":"612f2781d39d9f4875f6e6a8de27a840070883b6","path":"government/research/20261203/engagement-calendar.json","endpoint":"engagement-calendar"},{"key":"followup","label":"Engagement follow-up","known":"2026-12-04","schema":"public-engagement-followup-v1","blob":"f809b27fe826e9ef8a432c4990d344c544f9f6f2","path":"government/research/20261204/community-engagement-followup.json","endpoint":"engagement-followup"},{"key":"briefs","label":"Council research briefs","known":"2026-12-03","schema":"public-council-decision-briefs-v1","blob":"b2a98046255ac466320802f9ceb9ade1431ff7d9","path":"government/research/20261203/council-decision-briefs.json","endpoint":"council-decision-briefs"}];
const canonical=v=>Array.isArray(v)?'['+v.map(canonical).join(',')+']':v!==null&&typeof v==='object'?'{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',')+'}':JSON.stringify(v);
const sha=(a,v)=>createHash(a).update(v).digest('hex');
const fixtures=new Map();
for(const s of specs){
 const raw=await readFile(new URL('../'+s.path,import.meta.url));
 assert.equal(sha('sha1',Buffer.concat([Buffer.from('blob '+raw.length+'\0'),raw])),s.blob);
 const record=JSON.parse(raw),body={schemaVersion:s.schema,availableByDate:s.known,sourceGitBlob:s.blob,sourceRecordSha256:sha('sha256',raw),record,modelAdmissionAllowed:false,realWorldActionAllowed:false,actualLedgerPostings:[]};
 if(['engagement','briefs'].includes(s.key)){body.sourceCollectionAuthorized=false;body.monitoringEstablished=false;}else{body.collectionAuthorized=false;body.sourceContentPublicationAllowed=false;}
 if(s.key==='briefs')body.verifiedCashSavings=null;
 fixtures.set(s.endpoint,{...body,projectionId:sha('sha256',canonical(body))});
}
test('exact five-source agenda respects cutoff, date precision, horizon and missing inputs',async()=>{
 const old=globalThis.fetch;let requested=[],failed=null,altered=null;
 globalThis.fetch=async url=>{const key=String(url).split('/').at(-1);requested.push(key);if(key===failed)return new Response('',{status:503});const p=fixtures.get(key);assert.ok(p,key);return new Response(JSON.stringify(key===altered?{...p,sourceGitBlob:'0'.repeat(40)}:p));};
 try{
  let q=await loadExecutiveAgenda({cutoff:'2026-12-02'});assert.equal(requested.length,0);assert.equal(q.dated.length,0);assert.equal(q.coverage.filter(x=>x.status==='withheld_at_cutoff').length,5);
  q=await loadExecutiveAgenda({cutoff:'2026-12-03'});assert.equal(requested.length,2);assert.deepEqual(q.dated.map(x=>x.id),['engagement:transit-access-followup']);assert.equal(q.decisionGates.length,2);
  requested=[];q=await loadExecutiveAgenda({cutoff:'2026-12-04'});assert.equal(requested.length,5);assert.deepEqual(q.dated.map(x=>x.id),['roads:barrington-south-crane','budget:capital-update','engagement:transit-access-followup','followup:climate-survey']);assert.equal(q.horizonThrough,'2027-01-18');assert.equal(q.reportedWindowsAfterHorizon,7);assert.equal(q.reportedWindowsElapsed,0);assert.equal(q.decisionGates.length,2);assert.ok(q.dated.every(x=>x.estimatedCostCents===null&&x.actualOutcome===null&&x.actualDecisionAuthenticated===false));assert.ok(q.decisionGates.every(x=>x.startOn===null&&x.endOn===null));assert.deepEqual(q.actualLedgerPostings,[]);
  q=await loadExecutiveAgenda({cutoff:'2026-12-08'});assert.equal(q.dated.find(x=>x.id==='roads:barrington-south-crane').status,'Within reported dates; actual conditions unknown');
  q=await loadExecutiveAgenda({cutoff:'2026-12-11'});assert.equal(q.reportedWindowsElapsed,2);assert.ok(!q.dated.some(x=>x.id==='roads:barrington-south-crane'));
  failed='budget-calendar-context';altered='municipal-road-advisory';q=await loadExecutiveAgenda({cutoff:'2026-12-04'});assert.equal(q.coverage.filter(x=>x.status==='unavailable_or_verification_failed').length,2);assert.deepEqual(q.dated.map(x=>x.id),['engagement:transit-access-followup','followup:climate-survey']);
  await assert.rejects(loadExecutiveAgenda({cutoff:'2026-02-30'}),/Valid evidence date required/);
  const controller=new AbortController();controller.abort();await assert.rejects(loadExecutiveAgenda({cutoff:'2026-12-04',signal:controller.signal}),/Cancelled/);
 }finally{globalThis.fetch=old;}
});
