import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {commandDecisionAgenda} from '../cityos/evidence.js';
const paths=["government/research/20261204/budget-calendar-context.json","government/research/20261203/engagement-calendar.json","government/research/20261204/community-engagement-followup.json","government/research/20261204/council-capital-docket-context.json"];
const fixtures=Object.fromEntries(['budget','engagement','followup','docket'].map((key,i)=>{
 const record=JSON.parse(readFileSync(new URL('../'+paths[i],import.meta.url),'utf8'));
 // Exact retained record fixtures with dummy projection identifiers; loader hash checks are separate.
 return [key,{availableByDate:record.knownOn,record,modelAdmissionAllowed:false,realWorldActionAllowed:false,actualLedgerPostings:[],projectionId:'a'.repeat(64),sourceGitBlob:'b'.repeat(40)}];
}));
test('chronological retained agenda separates outcomes and dates',()=>{
 const q=commandDecisionAgenda({cutoff:'2026-12-04',...fixtures});
 assert.deepEqual([q.upcoming.length,q.past.length,q.undated.length,q.council.length],[10,6,3,2]);
 assert.deepEqual(q.upcoming.slice(0,5).map(x=>x.id),['budget:capital-update','engagement:transit-access-followup','followup:climate-survey','budget:public-input','budget:capital-plan']);
 assert.deepEqual(q.upcoming.slice(0,5).map(x=>x.endOn),['2026-12-08','2026-12-18','2027-01-06','2027-01-26','2027-01-28']);
 assert.equal(q.upcoming[1].status,'Indexed deadline; confirm with publisher');
 assert.equal(q.upcoming[3].timeLocal,'18:00');
 assert.deepEqual(q.council.map(x=>x.actualOutcome),[null,null]);
 assert.equal(q.actualDecisionsAuthenticated,false);assert.equal(q.monitoringEstablished,false);
 assert.equal(q.modelAdmissionAllowed,false);assert.deepEqual(q.actualLedgerPostings,[]);
 assert.equal(new Set([...q.upcoming,...q.past,...q.undated,...q.council].map(x=>x.id)).size,21);
});
test('cutoff changes reveal only eligible sources and never imply closure',()=>{
 const early=commandDecisionAgenda({cutoff:'2026-12-03',engagement:fixtures.engagement});
 assert.equal(early.upcoming.length,1);
 assert.deepEqual(early.sources.map(x=>x.status),['not_yet_known','retained','not_yet_known','not_yet_known']);
 assert.deepEqual(commandDecisionAgenda({cutoff:'2026-12-02'}).sources.map(x=>x.status),Array(4).fill('not_yet_known'));
 assert.deepEqual(commandDecisionAgenda({cutoff:'2026-12-04'}).sources.map(x=>x.status),Array(4).fill('unavailable'));
 const later=commandDecisionAgenda({cutoff:'2027-01-28',...fixtures});
 assert.equal(later.upcoming[0].id,'budget:capital-plan');
 assert.equal(later.upcoming[0].status,'Within reported window; event unverified');
 assert.ok(commandDecisionAgenda({cutoff:'2027-01-29',...fixtures}).past.some(x=>x.id==='budget:capital-plan'&&x.actualOutcome===null));
 assert.equal(commandDecisionAgenda({cutoff:'2027-04-01',...fixtures}).upcoming.length,0);
});
test('reject malformed dates, later-known facts, authority changes and claimed outcomes',()=>{
 assert.throws(()=>commandDecisionAgenda({cutoff:'2026-02-30',...fixtures}));
 assert.throws(()=>commandDecisionAgenda({cutoff:'2026-12-03',...fixtures}));
 assert.throws(()=>commandDecisionAgenda({cutoff:'2026-12-04',...fixtures,budget:{...fixtures.budget,modelAdmissionAllowed:true}}));
 assert.throws(()=>commandDecisionAgenda({cutoff:'2026-12-04',...fixtures,docket:{...fixtures.docket,record:{...fixtures.docket.record,proposals:fixtures.docket.record.proposals.map((x,i)=>i===0?{...x,adopted:true}:x)}}}));
});
