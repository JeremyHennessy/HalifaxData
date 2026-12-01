import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {loadFunding} from '../government/funding-model.js';
const read=async url=>new Response(await fs.readFile(url));
test('exact retained primary and forecast scopes reproduce without interentity posting',async()=>{
 const r=await loadFunding({fetcher:read});
 assert.deepEqual([r.coverage.valueSlots,r.coverage.numericSlots,r.coverage.blankSourceSlots],[358,268,90]);
 assert.equal(r.primary.length,12);assert.equal(r.other.length,12);assert.equal(r.links.length,3);
 const p=r.primary.filter(x=>x.fiscalYear==='2025-26');
 assert.deepEqual(p.map(x=>x.sourceReportedSum),['1444265000','460026000','3464825000']);
 assert.ok(p.every(x=>x.fullFiscalYearDatesPresent&&x.observedPaymentDates===24&&x.hrmAllocation===null));
 assert.ok(r.primary.filter(x=>x.fiscalYear==='2026-27').every(x=>!x.fullFiscalYearDatesPresent&&x.observedPaymentDates===14&&x.lastPaymentDate==='2026-10-20'));
 assert.deepEqual(r.links.map(x=>[x.programCode,x.federal.reportedNumber,x.provincial.reportedScaledForecast,x.equalNumericValues]),[['EQ','3464825000','3464825000',true],['CHT','1444265000','1435328000',false],['CST','460026000','457125000',false]]);
 assert.ok(r.links.every(x=>!x.accountingReconciliationEstablished&&x.sharedTransactionId===null&&x.hrmAllocation===null));
 assert.ok(Object.values(r.actualLedgerBalances).every(x=>x===null));assert.deepEqual(r.actualLedgerPostings,[]);assert.equal(r.hrmFundingAvailable,null);
});
test('blank and absent adjustment cells are not zero, numeric cells remain separate',async()=>{
 const r=await loadFunding({fetcher:read}),get=(y,c)=>r.other.find(x=>x.fiscalYear===y&&x.programCode===c);
 assert.ok(r.other.filter(x=>x.programCode==='TFF').every(x=>x.numericSourceSlots===0&&x.numericCellsSubtotal===null));
 assert.deepEqual([get('2026-27','CHT_DEDUCTION').observedSourceSlots,get('2026-27','CHT_DEDUCTION').numericCellsSubtotal],[0,null]);
 assert.deepEqual([get('2026-27','CHT_REIMBURSEMENT').observedSourceSlots,get('2026-27','CHT_REIMBURSEMENT').blankSourceSlots,get('2026-27','CHT_REIMBURSEMENT').numericCellsSubtotal],[2,2,null]);
 assert.equal(get('2025-26','CHT_DEDUCTION').numericCellsSubtotal,'-768324');
 assert.equal(get('2025-26','CHT_REIMBURSEMENT').numericCellsSubtotal,'768324');
 assert.equal(r.netTransfersReconciled,false);assert.ok(r.other.every(x=>!x.netPaymentEstablished));
});
test('all six exact artifacts and receipts are mandatory',async()=>{
 for(const path of ['data/budget-tables/records.json','data/budget-tables/publication-review.json','data/transfers/records.json','data/transfers/publication-review.json','data/transfers/links.json','data/transfers/links-review.json']){
  await assert.rejects(loadFunding({fetcher:async url=>url===path?new Response((await fs.readFile(url,'utf8'))+' '):read(url)}),/checksum mismatch/i);
 }
 await assert.rejects(loadFunding({fetcher:async url=>url==='data/transfers/links-review.json'?new Response('',{status:404}):read(url)}),/unavailable/i);
});
