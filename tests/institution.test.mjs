import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import {validateInstitution,filterInstitution,getInstitution} from '../app/institution.js';
const b=JSON.parse(fs.readFileSync('data/nscc/records.json')),review=JSON.parse(fs.readFileSync('data/nscc/publication-review.json'));
test('institution statement retains 54 cells, six stock balances and two source dashes',()=>{const x=validateInstitution(structuredClone(b),review);assert.equal(x.records.length,54);assert.equal(filterInstitution(x.records,{type:'stock'}).length,6);assert.equal(x.records.filter(r=>r.presence==='source_dash').length,2);assert.equal(filterInstitution(x.records,{stage:'audited_statement_actual'}).length,18);});
test('stock dates and flow periods are not interchangeable',()=>{for(const mutate of[x=>x.records.find(r=>r.measureType==='stock').periodStart='2025-04-01',x=>x.records.find(r=>r.measureType==='stock').asOf='2026-03-31',x=>x.records[0].asOf='2026-03-31',x=>x.records[0].stage='audited_statement_actual',x=>x.records[0].currencyExplicitlySpecified=true,x=>x.records[0].paymentEvidence=true,x=>x.records[0].perimeter='College only',x=>x.records.find(r=>r.presence==='source_dash').rawValue='0',x=>x.records[0].privateEmployee='secret']){const x=structuredClone(b);mutate(x);assert.throws(()=>validateInstitution(x,review));}});
test('institution loader accepts exact reviewed source bytes with cancellation',async()=>{const c=new AbortController();const fetcher=async(url,options)=>{assert.equal(options.signal,c.signal);return new Response(fs.readFileSync(url));};assert.equal((await getInstitution(c.signal,fetcher)).bundle.records.length,54);await assert.rejects(()=>getInstitution(c.signal,async url=>new Response(url.endsWith('records.json')?'{}':fs.readFileSync(url))),/checksum/);});

test('coordinated role and date changes cannot relabel an opening stock as spending',()=>{const x=structuredClone(b),r=x.records.find(r=>r.aggregationRole==='opening_balance');r.aggregationRole='component';r.measureType='flow';r.asOf=null;r.periodStart='2025-04-01';r.periodEnd='2026-03-31';assert.throws(()=>validateInstitution(x,review));});

import {collegeRevenueDecision} from '../app/institution.js';
import {loadEvidence} from '../cityos/evidence.js';
test('college funding context uses verified native source bytes, separates recognized revenue from cash and respects cutoff',async()=>{
 const fetcher=async url=>new Response(fs.readFileSync(url));
 const d=await loadEvidence('college',{cutoff:'2026-12-31',fetcher});
 const x=collegeRevenueDecision(d);
 assert.equal(x.current.provinciallyLabelled,217966319);assert.equal(x.prior.provinciallyLabelled,212484833);
 assert.equal(x.current.total.value,293622862);assert.equal(x.change,-1233676);assert.equal(x.otherChange,-6715162);
 assert.equal(x.current.provincialSharePercent.toFixed(2),'74.23');assert.equal(x.prior.provincialSharePercent.toFixed(2),'72.06');
 assert.equal(x.actualPaymentCAD,null);assert.equal(x.serviceOutcome,null);assert.equal(x.receivingDepartmentAmendedEstimateCAD,null);
 await assert.rejects(()=>loadEvidence('college',{cutoff:'2026-10-27',fetcher}));
 for(const mutate of [d=>d.receipt.bundleSha256='wrong',d=>d.bundle.records.find(x=>x.stage==='audited_statement_actual'&&x.label==='Tuition and fees').paymentEvidence=true,d=>d.bundle.records.find(x=>x.stage==='audited_statement_actual'&&x.label==='Tuition and fees').rawValue='0',d=>d.bundle.records.push(d.bundle.records.find(x=>x.stage==='audited_statement_actual'&&x.label==='Tuition and fees')),d=>{let x=d.bundle.records.find(x=>x.stage==='audited_statement_actual'&&x.label==='Tuition and fees');x.rawValue='1';x.rawToken='1';},d=>d.bundle.records.find(x=>x.stage==='audited_statement_actual'&&x.label==='Tuition and fees').perimeter='College only']){const bad=structuredClone(d);mutate(bad);assert.throws(()=>collegeRevenueDecision(bad));}
});

import {collegeLiquidityDecision} from '../app/institution.js';
test('college cash sensitivity uses the reviewed cash bridge, not a forecast or payment claim',async()=>{
 const fetcher=async url=>new Response(fs.readFileSync(url));
 const d=await loadEvidence('cash-bridge',{cutoff:'2026-12-31',fetcher});
 const z=collegeLiquidityDecision(d);
 assert.equal(z.current.operating,-19018487);assert.equal(z.prior.operating,33024832);
 assert.deepEqual(z.scenarios.map(x=>x.requiredWorkingCapitalChange),[19018487,16643757,22966651]);
 assert.deepEqual(z.scenarios.map(x=>x.net),[2374730,0,0]);assert.equal(z.scenarios[1].operating,-2374730);
 assert.equal(z.actualAvailableFunds,null);assert.equal(z.actualPayment,null);assert.equal(z.serviceOutcome,null);assert.equal(z.adopted,false);
 await assert.rejects(()=>loadEvidence('cash-bridge',{cutoff:'2026-10-27',fetcher}));
 for(const mutate of [d=>d.receipt.bundleSha256="wrong",d=>d.bundle.records[0].individualPaymentEvidence=true,d=>d.bundle.records[0].rawValue="0",d=>d.bundle.records[0].periodStart="2024-04-01",d=>d.bundle.checks[0].equations[0].inputRecordIds.pop(),d=>d.bundle.records[1].id=d.bundle.records[0].id]){const bad=structuredClone(d);mutate(bad);assert.throws(()=>collegeLiquidityDecision(bad));}
});
