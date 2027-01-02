import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {regularTransferSummary} from '../cityos/lifecycle.js';

const b=JSON.parse(readFileSync(new URL('../data/transfers/records.json',import.meta.url)));
const years=['2023-24','2024-25','2025-26','2026-27'],programs=['CHT','CST','EQ'];
function report(){
 const matchedWindows=years.flatMap((year,i)=>programs.map(program=>{
  const rows=b.records.filter(x=>x.fiscalYear===year&&x.programCode===program&&+x.paymentDate.slice(5,7)>=4&&+x.paymentDate.slice(5,7)<=10);
  assert.equal(rows.length,14);assert.ok(rows.every(x=>x.presence==='present'));
  const sum=rows.reduce((s,x)=>s+Number(x.rawValue),0);
  const prior=i?b.records.filter(x=>x.fiscalYear===years[i-1]&&x.programCode===program&&+x.paymentDate.slice(5,7)>=4&&+x.paymentDate.slice(5,7)<=10).reduce((s,x)=>s+Number(x.rawValue),0):null;
  return {fiscalYear:year,program,months:[4,5,6,7,8,9,10],slots:14,reportedSlots:14,blankSlots:0,reportedOnlySum:sum,observationIds:rows.map(x=>x.id),priorWindowFiscalYear:i?years[i-1]:null,differenceFromPriorWindow:i?sum-prior:null};
 }));
 return {status:'historical_context_replayed',realWorldActionAllowed:false,currentHrmAllocation:null,currentHrmRevenue:null,accountingReconciliationEstablished:false,netChtTotal:null,annualizationAllowed:false,actualLedgerPostings:[],currencyExplicitlySpecified:false,matchedWindows};
}
test('combined regular federal disclosures preserve complete matched periods and source identities',()=>{
 const r=report(),m=regularTransferSummary(r);
 assert.deepEqual(m.rows.map(x=>x.amounts.total),['2658630750','2978607264','3117428824','3223344750']);
 assert.deepEqual(m.comparisons.at(-1).changes,{CHT:{dollars:'51869926',percentHundredths:'624'},CST:{dollars:'11130750',percentHundredths:'420'},EQ:{dollars:'42915250',percentHundredths:'212'},total:{dollars:'105915926',percentHundredths:'340'}});
 assert.equal(new Set(m.rows.flatMap(x=>Object.values(x.observationIds).flat())).size,168);
 for(const row of m.rows)for(const p of programs){const expected=r.matchedWindows.find(x=>x.fiscalYear===row.year&&x.program===p);assert.equal(row.amounts[p],String(expected.reportedOnlySum));assert.deepEqual(row.observationIds[p],expected.observationIds);}
});
test('combined transfer summary rejects incomplete evidence and unsafe accounting interpretations',()=>{
 const mutations=[x=>x.matchedWindows.pop(),x=>x.matchedWindows.push(x.matchedWindows[0]),x=>x.matchedWindows[0].blankSlots=1,x=>x.matchedWindows[0].reportedSlots=13,x=>x.matchedWindows[0].months=[4,5],x=>x.matchedWindows[0].reportedOnlySum=0,x=>x.matchedWindows[4].differenceFromPriorWindow++,x=>x.matchedWindows[4].priorWindowFiscalYear='2022-23',x=>x.matchedWindows[1].observationIds[0]=x.matchedWindows[0].observationIds[0],x=>x.accountingReconciliationEstablished=true,x=>x.netChtTotal=10,x=>x.realWorldActionAllowed=true,x=>x.actualLedgerPostings.push({amount:1}),x=>x.currentHrmAllocation=0,x=>x.annualizationAllowed=true];
 for(const change of mutations){const r=report();change(r);assert.throws(()=>regularTransferSummary(r));}
});
