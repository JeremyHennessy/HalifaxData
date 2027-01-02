import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {CATALOG} from '../cityos/catalog.js';
import {loadEvidence,recordsFor,searchEvidence,linkedTender,loadResponsibilityIndex,capitalAuditFollowup} from '../cityos/evidence.js';
const read=async url=>new Response(await fs.readFile(url));
const opts={fetcher:read,cutoff:'2026-11-30'};
test('39 exact retained projection and receipt pairs expose all configured sections',async()=>{
 assert.equal(CATALOG.length,39);assert.equal(new Set(CATALOG.map(e=>e.path)).size,39);
 for(const e of CATALOG){const d=await loadEvidence(e.id,opts);assert.equal(d.receipt.status,'accepted');assert.equal(d.artifactSha256,e.id==='tenders'?d.receipt.indexSha256:d.receipt.bundleSha256);if(e.id!=='tenders')for(const s of e.sections)assert.ok(Array.isArray(recordsFor(d,s)),e.id+':'+s);}
});
test('recalculate source counts from actual retained artifacts and responsibility index',async()=>{
 const ids=['municipal-finance','fiscal-facts','physicians','hrm-audits','suppliers','tenders','sources'];const docs=await Promise.all(ids.map(id=>loadEvidence(id,opts)));const [municipal,fiscal,phys,audit,supplier,tender,sources]=docs.map(d=>d.bundle);
 assert.equal(municipal.records.length,555);assert.equal(fiscal.moneyFacts.length,29);assert.equal(phys.records.length,435);assert.equal(audit.records.length,32);assert.equal(supplier.reviewedLabelCount,71);assert.equal(supplier.records.length,4658);assert.equal(tender.recordCount,33670);assert.equal(tender.shards.length,34);assert.equal(sources.references.length,139);
 const {map,authority}=await loadResponsibilityIndex(opts);assert.equal(Object.keys(map.departments).length,14);assert.equal(map.collections.length,26);assert.ok(authority.roles.every(r=>!r.canExecute));
});
test('cutoff and exact-byte tampering fail closed before presentation',async()=>{
 await assert.rejects(loadEvidence('transit',{...opts,cutoff:'2026-11-11'}));
 for(const suffix of ['publication-review.json','records.json']){
  await assert.rejects(loadEvidence('transit',{...opts,fetcher:async p=>p.endsWith(suffix)?new Response((await fs.readFile(p,'utf8'))+' '):read(p)}));
 }
 const r=await searchEvidence({...opts,cutoff:'2026-11-11',query:'',ids:['transit','municipal-finance'],limit:2});assert.deepEqual(r.withheld,['transit']);assert.equal(r.hits.length,2);assert.equal(r.complete,false);
});
test('actual row search streams all tender partitions and withholds partial corruption',async()=>{
 const r=await searchEvidence({...opts,ids:['tenders'],query:'',publisher:'Halifax Water',limit:3});assert.equal(r.scanned,33670);assert.equal(r.total,661);assert.equal(r.hits.length,3);assert.ok(r.hits.every(x=>x.row.publisherEntityLabel==='Halifax Water'));
 const missing=await searchEvidence({...opts,ids:['tenders'],query:'Halifax',fetcher:async p=>p.endsWith('tenders-033.json')?new Response('',{status:404}):read(p)});assert.equal(missing.hits.length,0);assert.equal(missing.complete,false);assert.equal(missing.errors.length,1);
});
test('exact supplier observation and source-row pairing, no fuzzy join',async()=>{
 const s=await loadEvidence('suppliers',opts),row=s.bundle.records[0],match=await linkedTender(row,opts);assert.equal(match.id,row.observationId);assert.equal(match.sourceRowId,row.sourceRowId);
 assert.equal(await linkedTender({...row,sourceRowId:'wrong-id'},opts),null);
});

 test('capital audit follow-up bounds distinct historical projects without inferring current workload or cost',async()=>{
 const d=await loadEvidence('capital-sample',opts),r=capitalAuditFollowup(d);
 assert.deepEqual(r,{minimumDistinct:6,maximumDistinct:12,insufficientTestResults:12,currentOpenProjects:null,implementationCost:null,currentImplementationVerified:false,actualLedgerPostings:[],simulatedDecisionAdopted:false});
 for(let overlap=0;overlap<=6;overlap++){const a=[0,1,2,3,4,5],b=Array.from({length:6},(_,i)=>i<overlap?i:6+i-overlap);const n=new Set([...a,...b]).size;assert.equal(n,12-overlap);assert.ok(n>=r.minimumDistinct&&n<=r.maximumDistinct);}
 for(const mutate of [x=>x.entry.id='other',x=>x.artifactSha256='wrong',x=>x.receipt.status='pending',x=>x.receipt.bundleSha256='wrong',x=>x.bundle.reportedTotal.projectsTested=13,x=>x.bundle.documentationTests[0].insufficientInformation=5,x=>x.bundle.documentationTests[1].totalProjects=10,x=>x.bundle.documentationTests.reverse()]){const x=structuredClone(d);mutate(x);assert.throws(()=>capitalAuditFollowup(x),/evidence mismatch/);}
 });
