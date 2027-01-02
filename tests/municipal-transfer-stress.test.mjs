import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {municipalTransferStress} from '../government/operations-model.js';
const rows=JSON.parse(readFileSync(new URL('../data/municipal/records.json',import.meta.url),'utf8')).records.filter(r=>r.municipalityLabel==='HRM'&&r.municipalityType==='Regional Municipality');
test('municipal transfer stress uses exact historical source fields and does not adopt policy',()=>{assert.equal(rows.length,11);const r=rows.find(x=>x.fiscalYearLabel==='2023-24');const o=municipalTransferStress(r);assert.equal(o.status,'hypothetical_not_adopted');assert.equal(o.transferSourceUnits,'36082000');assert.equal(o.scenarios[2].loss,'3608200');assert.equal(o.scenarios[2].balance,'-3608200');assert.equal(o.scenarios[2].gap,'3608200');assert.equal(o.actualAvailableFinancing,null);assert.equal(o.simulatedDecisionAdopted,false);for(const r of rows){const x=municipalTransferStress(r);if(x.status==='not_testable')assert.deepEqual(x.scenarios,[]);else{assert.equal(x.scenarios.length,4);assert.equal(x.scenarios[0].loss,'0');assert.equal(x.scenarios[0].balance,BigInt(x.baselineSourceUnits).toString());}}});
test('reject inconsistent or missing accounting inputs',()=>{const r=structuredClone(rows.find(x=>x.fiscalYearLabel==='2023-24'));r.measures.annual_surplus_deficit_.rawValue='1';assert.equal(municipalTransferStress(r).status,'not_testable');const n=structuredClone(rows.find(x=>x.fiscalYearLabel==='2023-24'));n.measures.conditional_transfers_from_other_governments={presence:'missing',rawValue:null};assert.equal(municipalTransferStress(n).status,'not_testable');const k=structuredClone(rows.find(x=>x.fiscalYearLabel==='2023-24'));k.currency='CAD';assert.throws(()=>municipalTransferStress(k));});

test('financing alternative is capped mathematically, never inferred available or adopted',()=>{
 const row=rows.find(r=>r.fiscalYearLabel==='2023-24'), a=municipalTransferStress(row).financingAlternative;
 assert.equal(a.assumedCap,'125467000');assert.equal(a.netFinancingSourceUnits,'-125467000');assert.equal(a.baselineGap,'0');
 assert.deepEqual(a.scenarios[2],{bps:1000,adjustment:'3608200',alternativeBalance:'0',remainingGap:'0'});
 assert.equal(a.actualFlexibleFinancing,null);assert.equal(a.actualServiceEffect,null);assert.equal(a.simulatedDecisionAdopted,false);
 for(const r of rows){
  const stress=municipalTransferStress(r),alt=stress.financingAlternative;
  if(!alt)continue;
  const scaled=v=>{const [w,f='']=v.replace(/^-/,'').split('.');return (v.startsWith('-')?-1n:1n)*BigInt(w+f.padEnd(4,'0'));};
  for(const [i,s] of alt.scenarios.entries()){
   const fixed=scaled(stress.scenarios[i].balance),gap=fixed<0n?-fixed:0n,cap=scaled(alt.assumedCap),applied=scaled(s.adjustment);
   assert.equal(applied,gap<cap?gap:cap);assert.equal(scaled(s.alternativeBalance),fixed+applied);assert.equal(scaled(s.remainingGap),gap-applied);
  }
 }
 const missing=structuredClone(row);missing.measures.total_financing_and_transfers={presence:'missing',rawValue:null};
 assert.equal(municipalTransferStress(missing).financingAlternative,null);
 // Reconciled synthetic perturbation: a small negative financing cap leaves a residual, positive financing permits no adjustment.
 for(const net of [-1000000,0,1000000]){
  const fixture=structuredClone(row);fixture.measures.total_financing_and_transfers.rawValue=String(net);
  fixture.measures.annual_surplus_deficit_.rawValue=String(125467000+net);
  // Change expenditure and before-financing together to keep the annual balance zero.
  fixture.measures.total_expenditures.rawValue=String(1003070000+net);
  fixture.measures.operating_surplus_deficit_before_financing_and_transfers.rawValue=String(-net);
  fixture.measures.annual_surplus_deficit_.rawValue='0';
  const x=municipalTransferStress(fixture).financingAlternative;
  assert.ok(x);assert.equal(x.assumedCap,String(Math.max(0,-net)));
  assert.equal(x.scenarios[2].adjustment,String(Math.max(0,-net)));
  assert.equal(x.scenarios[2].remainingGap,String(3608200-Math.max(0,-net)));
 }
});
