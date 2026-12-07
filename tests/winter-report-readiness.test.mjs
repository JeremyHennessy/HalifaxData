import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {winterReportReadiness} from '../government/operations-model.js';
const bundle=JSON.parse(readFileSync(new URL('../data/hrm-winter/records.json',import.meta.url),'utf8'));
test('historical winter sample gaps and quality bounds stay category-specific',()=>{
 const r=winterReportReadiness(bundle);assert.deepEqual(r.categories.map(x=>x.notObtained),[18,10,9,1,32]);assert.deepEqual(r.categories.map(x=>x.validObtainedUpper),[12,0,0,59,58]);assert.ok(r.categories.every(x=>x.validObtainedLower===0));assert.equal(r.combinedRateAllowed,false);assert.equal(r.currentServicePerformance,null);assert.equal(r.currentImplementation,null);assert.equal(r.implementationCost,null);assert.equal(r.availableFunding,null);assert.equal(r.policyAdoptionAllowed,false);assert.deepEqual(r.recommendations.map(x=>[x.number,x.currentImplementation,x.sourcePage]),[[2,null,7],[7,null,14]]);
});
test('reject changed scope, missing or duplicate categories, invalid counts and unsupported implementation',()=>{
 const change=fn=>{const b=structuredClone(bundle);fn(b);assert.throws(()=>winterReportReadiness(b));};
 change(b=>b.currentStatusVerified=true);change(b=>b.sampleContext.combinedRateAllowed=true);change(b=>b.records.splice(2,1));change(b=>b.records[3].id=b.records[2].id);change(b=>b.records[2].reportsObtained=null);change(b=>b.records[2].reportsObtained=31);change(b=>b.records[2].reportsExpected=0);change(b=>b.managementContext[0].implementationVerified=true);change(b=>b.managementContext[1].recommendationNumber=2);
});

test('exact reviewed winter sample and management source facts reject plausible in-memory alterations',()=>{
 const reports=b=>b.records.filter(r=>r.groupId==='reports');
 const change=fn=>{const b=structuredClone(bundle);fn(b);assert.throws(()=>winterReportReadiness(b),/Winter/);};
 for(let i=0;i<5;i++){
  const r=reports(bundle)[i];
  for(const [key,value] of [['reportsObtained',r.reportsObtained===0?1:0],['reportsExpected',r.reportsExpected+1],['reportAsReported','Altered report'],['applicableContractsAsReported','Different contracts'],['frequencyAsReported','Different frequency'],['pdfPage',99]]){
   change(b=>reports(b)[i][key]=value);
  }
 }
 for(let i=0;i<2;i++){
  change(b=>b.managementContext[i].summary='Altered plan');
  change(b=>b.managementContext[i].pdfPage=99);
 }
 change(b=>b.sourceURL='https://example.invalid/audit');
 change(b=>b.statusObservationAsOf='2026-12-07');
});
