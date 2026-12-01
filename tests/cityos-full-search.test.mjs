import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {searchEvidence,amountStateOf} from '../cityos/evidence.js';
const read=async url=>new Response(await fs.readFile(url));
const opts={fetcher:read,cutoff:'2026-11-30',query:'',ids:['tenders'],publisher:'Halifax Water'};
test('every selected Water observation reachable with bounded source-order pages',async()=>{
 const pages=[];
 for(const offset of [0,250,500]){
  const r=await searchEvidence({...opts,limit:250,offset});
  assert.equal(r.total,661);assert.equal(r.scanned,33670);assert.equal(r.offset,offset);assert.ok(r.hits.length<=250);assert.equal(r.complete,true);pages.push(r);
 }
 assert.deepEqual(pages.map(r=>r.hits.length),[250,250,161]);assert.deepEqual(pages.map(r=>r.nextOffset),[250,500,null]);assert.deepEqual(pages.map(r=>r.previousOffset),[null,0,250]);
 const all=pages.flatMap(r=>r.hits);assert.equal(new Set(all.map(h=>h.id)).size,661);assert.ok(all.every(h=>h.row.publisherEntityLabel==='Halifax Water'));
});
test('advanced source filters match independent actual rows with no implied monetary totals',async()=>{
 const expected=[];
 for(let i=0;i<34;i++){const d=JSON.parse(await fs.readFile('data/tenders/tenders-'+String(i).padStart(3,'0')+'.json','utf8'));expected.push(...d.records.filter(r=>r.publisherEntityLabel==='Halifax Water'&&r.dateFields.awarded_date>='2026-01-01'&&r.dateFields.awarded_date<='2026-10-28'&&r.categories.service==='Y'&&r.reportedAmount!==null&&r.reportedAmount!=='0'&&!r.reportedAmount.startsWith('-')&&/[1-9]/.test(r.reportedAmount)));}
 const r=await searchEvidence({...opts,from:'2026-01-01',to:'2026-10-28',category:'service',amountState:'positive',limit:500});
 assert.equal(r.total,expected.length);assert.deepEqual(r.hits.map(h=>h.id),expected.map(x=>x.id));
 assert.deepEqual([null,'0','-0.0','-2','2'].map(reportedAmount=>amountStateOf({reportedAmount})),['unreported','zero','zero','negative','positive']);
 await assert.rejects(searchEvidence({...opts,from:'2026-02-30'}));await assert.rejects(searchEvidence({...opts,offset:-1}));await assert.rejects(searchEvidence({...opts,category:'all'}));
});
test('failed projection commits no match or offset, including in mixed search',async()=>{
 const plain=await searchEvidence({fetcher:read,cutoff:'2026-11-30',query:'',ids:['hrm-audits'],limit:5,offset:3});
 const mixed=await searchEvidence({fetcher:async p=>p.endsWith('tenders-033.json')?new Response('',{status:404}):read(p),cutoff:'2026-11-30',query:'',ids:['tenders','hrm-audits'],limit:5,offset:3});
 assert.equal(mixed.complete,false);assert.equal(mixed.errors.length,1);assert.deepEqual(mixed.hits,plain.hits);assert.equal(mixed.total,plain.total);
});
