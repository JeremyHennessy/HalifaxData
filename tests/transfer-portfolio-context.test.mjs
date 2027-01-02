import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {loadEvidence} from '../cityos/evidence.js';
import {transferPortfolioContext} from '../cityos/lifecycle.js';
const fetcher=async path=>new Response(readFileSync(new URL(path,new URL('../',import.meta.url))));
const opts={cutoff:'2026-11-30',fetcher};
const docs=()=>Promise.all(['province-budget','federal-transfers','transfer-links'].map(id=>loadEvidence(id,opts)));
test('historical full-year portfolio preserves exact reviewed observations and distinct adjustment columns',async()=>{
 const p=transferPortfolioContext(...await docs());
 assert.deepEqual(p.totals,{forecast:'5357278000',primaryDisclosure:'5369116000',arithmeticDifference:'11838000'});
 assert.deepEqual(p.adjustments.map(x=>x.reportedColumnSum),['-768324','768324']);
 assert.equal(p.netChtTotal,null);assert.equal(p.actualProvincialReceipts,null);assert.equal(p.accountingReconciliationEstablished,false);
 assert.equal(new Set(p.rows.flatMap(x=>x.paymentObservationIds)).size,72);
 assert.equal(new Set(p.rows.map(x=>x.budgetObservationId)).size,3);
});
test('portfolio rejects incomplete, altered or incompatible evidence',async()=>{
 const original=await docs();
 const changes=[d=>d[2].bundle.links.pop(),d=>d[2].bundle.links.push(d[2].bundle.links[0]),d=>d[2].bundle.links[0].budget.stage='amended_estimate',d=>d[2].bundle.links[0].comparison.accountingReconciliationEstablished=true,d=>d[2].bundle.links[0].payments.observationIds[0]='fake',d=>d[0].bundle.records.find(x=>x.id===d[2].bundle.links[0].budget.observationId).rawValue='1',d=>d[1].bundle.records.find(x=>x.id===d[2].bundle.links[0].payments.observationIds[0]).rawValue='1'];
 for(const change of changes){const d=structuredClone(original);change(d);assert.throws(()=>transferPortfolioContext(...d));}
 await assert.rejects(loadEvidence('transfer-links',{...opts,cutoff:'2026-10-01'}));
 await assert.rejects(loadEvidence('federal-transfers',{...opts,fetcher:async path=>{let bytes=readFileSync(new URL(path,new URL('../',import.meta.url)));if(path.endsWith('records.json'))bytes[0]^=1;return new Response(bytes);}}));
});
