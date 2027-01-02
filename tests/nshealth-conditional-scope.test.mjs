import assert from 'node:assert/strict';
import fs from 'node:fs';
import {test} from 'node:test';
import {conditionalHealthUnitExpense,validateNSHealth} from '../app/nshealth.js';
const load=name=>JSON.parse(fs.readFileSync(new URL('../data/nshealth/'+name,import.meta.url),'utf8'));
const b=validateNSHealth(load('records.json'),load('publication-review.json'));
test('conditional workload and allocation model preserves actual unknowns',()=>{
 for(const row of [1,4]){
  const p=Number(b.facts.find(f=>f.id==='nshealth-service-expenses-r'+row+'-2025').value),c=Number(b.facts.find(f=>f.id==='nshealth-service-expenses-r'+row+'-2026').value);
  for(const v of [-99.99,-20,0,1.46,2.12,10,100,1000])for(const s of [-99.99,-10,0,10,100,1000]){
   const a=conditionalHealthUnitExpense(b,row,String(v),String(s));
   assert.ok(Math.abs(Number(a.conditionalUnitExpenseChangePercent)-100*(c/p*(1+s/100)/(1+v/100)-1))<=0.0051);
   assert.ok(Math.abs(Number(a.requiredRelativeShareChangePercent)-100*(p/c*(1+v/100)-1))<=0.0051);
   assert.equal(a.actualUnitExpenseChangePercent,null);
  }
  assert.equal(conditionalHealthUnitExpense(b,row,'','0').requiredRelativeShareChangePercent,null);
  assert.equal(conditionalHealthUnitExpense(b,row,'0','').conditionalUnitExpenseChangePercent,null);
  for(const bad of ['-100','1001','NaN','1.001','1e2',' '])assert.throws(()=>conditionalHealthUnitExpense(b,row,bad,'0'));
 }
 assert.throws(()=>conditionalHealthUnitExpense(b,9,'0','0'));
});

test('minimum workload threshold rounds upward and stays conditional',()=>{
 for(const row of [1,4]){
  const p=BigInt(b.facts.find(f=>f.id==='nshealth-service-expenses-r'+row+'-2025').value),c=BigInt(b.facts.find(f=>f.id==='nshealth-service-expenses-r'+row+'-2026').value);
  for(const share of [-99.99,-10,0,1.25,50,1000]){
   const a=conditionalHealthUnitExpense(b,row,'',String(share));
   const bp=BigInt(Math.round(Number(a.minimumWorkloadGrowthPercent)*100)),target=c*BigInt(10000+Math.round(share*100));
   assert.ok(p*(10000n+bp)>=target);
   assert.ok(p*(9999n+bp)<target);
   assert.equal(a.workloadThresholdWithinInputRange,bp>-10000n&&bp<=100000n);
   assert.equal(a.conditionalUnitExpenseChangePercent,null);
   assert.equal(a.actualUnitExpenseChangePercent,null);
  }
  assert.equal(conditionalHealthUnitExpense(b,row,'0','').minimumWorkloadGrowthPercent,null);
  assert.equal(conditionalHealthUnitExpense(b,row,'','0').minimumWorkloadGrowthPercent,row===1?'2.52':'6.08');
 }
});
