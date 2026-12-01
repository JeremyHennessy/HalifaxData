import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {LABELS,loadProcurement,selectObservations,describeGroup} from '../government/procurement-model.js';
const read=async url=>new Response(await fs.readFile(url));
test('exact all-shard snapshot preserves distinct publisher labels, raw amount signs and chronology',async()=>{
 const r=await loadProcurement({fetcher:read});
 assert.equal(r.verifiedObservationCount,33670);assert.equal(r.verifiedShardCount,34);
 assert.deepEqual(r.summaries.map(s=>s.label),LABELS);
 assert.deepEqual(r.summaries.map(s=>s.observationCount),[3880,993,661]);
 assert.deepEqual(r.summaries.map(s=>s.distinctTenderStrings),[3880,847,615]);
 assert.deepEqual(r.summaries.map(s=>s.repeatedTenderStrings),[0,84,20]);
 assert.deepEqual(r.summaries.map(s=>s.amountPresenceAndSign.reportedZero),[0,263,7]);
 assert.deepEqual(r.summaries.map(s=>s.amountPresenceAndSign.reportedNegative),[1,0,0]);
 assert.deepEqual(r.summaries.map(s=>s.dateSequence.nonsequential),[36,0,5]);
 assert.deepEqual(r.overlaps.map(o=>o.sharedTenderStrings),[0,0,0]);
 assert.deepEqual(r.summaries.map(s=>[s.firstReportedAwardDate,s.lastReportedAwardDate]),[['2010-07-10','2023-01-27'],['2023-02-10','2026-10-06'],['2012-08-08','2026-10-13']]);
 assert.ok(r.summaries.every(s=>s.paymentTotal===null&&!s.amountAggregationAllowed&&s.currentContractCount===null));
 assert.equal(r.collectionAuthorized,false);assert.deepEqual(r.actualLedgerPostings,[]);
 const selected=selectObservations(r,{label:LABELS[1],year:'2026'});
 assert.equal(selected.total,209);assert.equal(selected.rows.length,25);assert.equal(selected.pageCount,9);
 const last=selectObservations(r,{label:LABELS[1],year:'2026',page:9});
 assert.equal(last.rows.length,9);assert.ok(last.rows.every(x=>x.publisherEntityLabel===LABELS[1]));
 assert.throws(()=>selectObservations(r,{label:'HRM'}));
 assert.throws(()=>selectObservations(r,{label:LABELS[1],year:'2026',page:10}));
 assert.throws(()=>describeGroup(r.groups[LABELS[0]],LABELS[1]));
});
test('missing late shard prevents any complete report',async()=>{
 await assert.rejects(loadProcurement({fetcher:async url=>url.endsWith('tenders-033.json')?new Response('',{status:404}):read(url)}),/unavailable/i);
});
test('altered review or index rejected before any shard load',async()=>{
 for(const suffix of ['publication-review.json','tender-index.json']){
  const calls=[];
  await assert.rejects(loadProcurement({fetcher:async url=>{calls.push(url);return url.endsWith(suffix)?new Response((await fs.readFile(url,'utf8'))+' '):read(url);}}),/checksum mismatch/i);
  assert.ok(calls.every(p=>!p.match(/tenders-\d{3}/)));
 }
});
test('explicit zero, null, negative and unknown date sequence stay distinct',()=>{
 const seed={publisherEntityLabel:LABELS[0],tenderId:'repeat',dateFields:{awarded_date:null,tender_close_date:null,tender_start_date:null},categories:{construction:'Y',goods:'Y',service:'N'}};
 const r=describeGroup([null,'0','-0.00','-1','1'].map(reportedAmount=>({...seed,reportedAmount})),LABELS[0]);
 assert.deepEqual(r.amountPresenceAndSign,{unreported:1,reportedZero:2,reportedNegative:1,reportedPositive:1});
 assert.equal(r.dateSequence.unknown,5);assert.equal(r.repeatedTenderStrings,1);assert.equal(r.rowsSharingRepeatedString,5);
 assert.equal(r.categoryFlags.goods,5);assert.equal(r.categoryFlags.construction,5);
 assert.equal(r.paymentTotal,null);
});
