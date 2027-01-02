import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {operatingRevenueBridge} from '../government/operations-model.js';
const rows=JSON.parse(readFileSync(new URL('../data/municipal/records.json',import.meta.url),'utf8')).records.filter(r=>r.municipalityLabel==='HRM'&&r.municipalityType==='Regional Municipality');
test('exact revenue bridge respects both historical reporting layouts',()=>{
 assert.equal(rows.length,11);
 for(const row of rows){const x=operatingRevenueBridge(row);assert.equal(x.components.length,row.fiscalYearLabel<'2016-17'?8:7);assert.equal(x.status,'matches');assert.equal(x.sum,x.total);assert.equal(x.residual,'0');assert.equal(x.availableFunds,null);assert.equal(x.currency,null);assert.equal(x.multiplier,null);assert.deepEqual(x.actualLedgerPostings,[]);assert.equal(x.predictionAllowed,false);}
 assert.equal(operatingRevenueBridge(rows.find(r=>r.fiscalYearLabel==='2023-24')).total,'1003070000');
});
test('revenue missing, signed residual and missing total remain distinct',()=>{
 const row=structuredClone(rows.find(r=>r.fiscalYearLabel==='2023-24'));row.measures.sales_of_services={presence:'missing',rawValue:null};assert.equal(operatingRevenueBridge(row).status,'not_testable');
 row.measures.sales_of_services={presence:'present',rawValue:'82876999.75'};assert.equal(operatingRevenueBridge(row).residual,'-0.25');
 row.measures.total_revenues={presence:'missing',rawValue:null};assert.equal(operatingRevenueBridge(row).residual,null);assert.equal(operatingRevenueBridge(row).sum,'1003069999.75');
});
test('reject foreign scope, unknown year, mixed schema and malformed input',()=>{
 const row=structuredClone(rows.find(r=>r.fiscalYearLabel==='2023-24'));assert.throws(()=>operatingRevenueBridge({...row,currency:'CAD'}));assert.throws(()=>operatingRevenueBridge({...row,fiscalYearLabel:'2024-25'}));
 row.measures.conditional_transfers_from_other_local_governments={presence:'present',rawValue:'0'};assert.throws(()=>operatingRevenueBridge(row));
 row.measures.conditional_transfers_from_other_local_governments={presence:'missing',rawValue:null};row.measures.sales_of_services={presence:'missing',rawValue:null};row.measures.grants_in_lieu_of_taxes={presence:'present',rawValue:'1e9'};assert.throws(()=>operatingRevenueBridge(row));
});

test('nonzero and missing intergovernmental service receipts affect revenue only',()=>{
 const row=structuredClone(rows.find(r=>r.fiscalYearLabel==='2023-24'));row.measures.services_provided_to_other_governments={presence:'present',rawValue:'123'};
 let x=operatingRevenueBridge(row);assert.equal(x.residual,'123');assert.equal(x.components.find(r=>r.key==='services_provided_to_other_governments').rawValue,'123');
 row.measures.services_provided_to_other_governments={presence:'missing',rawValue:null};assert.equal(operatingRevenueBridge(row).status,'not_testable');
});
