import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {operatingExpenditureBridge} from '../government/operations-model.js';
const rows=JSON.parse(readFileSync(new URL('../data/municipal/records.json',import.meta.url))).records.filter(r=>r.municipalityLabel==='HRM'&&r.municipalityType==='Regional Municipality');
test('each of the eleven historical HRM operating-fund rows reconciles expenditure components',()=>{
 assert.equal(rows.length,11);
 for(const row of rows){const x=operatingExpenditureBridge(row);assert.equal(x.components.length,8);assert.equal(x.status,'matches');assert.equal(x.residual,'0');assert.equal(x.sum,x.total);assert.equal(x.availableFunds,null);assert.equal(x.currency,null);assert.equal(x.multiplier,null);assert.deepEqual(x.actualLedgerPostings,[]);assert.equal(x.predictionAllowed,false);}
 const x=operatingExpenditureBridge(rows.find(r=>r.fiscalYearLabel==='2023-24'));assert.equal(x.total,'877603000');assert.equal(x.components.find(r=>r.key==='transportation_services').rawValue,'252896000');
});
test('missing is not zero and signed differences are preserved',()=>{
 const row=structuredClone(rows[0]);row.measures.public_health_services={presence:'missing',rawValue:null};let x=operatingExpenditureBridge(row);assert.equal(x.status,'not_testable');assert.equal(x.residual,null);assert.equal(x.sum,null);
 row.measures.public_health_services={presence:'present',rawValue:'-0.25'};x=operatingExpenditureBridge(row);assert.equal(x.status,'does_not_match');assert.equal(x.residual,'-0.25');
 row.measures.public_health_services={presence:'present',rawValue:'0'};row.measures.total_expenditures={presence:'missing',rawValue:null};x=operatingExpenditureBridge(row);assert.equal(x.status,'not_testable');assert.equal(x.residual,null);assert.equal(x.sum,'877603000');
});
test('reject malformed source values even when another component is missing and reject foreign perimeter',()=>{
 const row=structuredClone(rows[0]);row.measures.public_health_services={presence:'missing',rawValue:null};row.measures.transportation_services={presence:'present',rawValue:'1e9'};assert.throws(()=>operatingExpenditureBridge(row));assert.throws(()=>operatingExpenditureBridge({...rows[0],municipalityLabel:'Other'}));assert.throws(()=>operatingExpenditureBridge({...rows[0],currency:'CAD'}));
});

test('intergovernmental services are not added to expense; other scopes remain rejected',()=>{
 const row=structuredClone(rows[0]);row.measures.services_provided_to_other_governments={presence:'present',rawValue:'123'};
 const x=operatingExpenditureBridge(row);assert.equal(x.residual,'0');assert.ok(!x.components.some(r=>r.key==='services_provided_to_other_governments'));
});
