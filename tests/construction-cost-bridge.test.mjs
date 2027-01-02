import test from 'node:test';
import assert from 'node:assert/strict';
import {constructionCostBridge,loadConstructionPriceContext} from '../cityos/evidence.js';
test('historical bridge changes only assumed comparable contractor costs',()=>{
 for(const eligibleBase of [0,1,12345,10000000,9999999999])for(const excludedBase of [0,1,2000000,9999999999])for(const changeBp of [490,540,560,580,590,600,610,630]){
  const q=constructionCostBridge({eligibleBase,excludedBase,changeBp});
  const delta=Number((BigInt(eligibleBase)*BigInt(changeBp)+5000n)/10000n);
  assert.equal(q.change,delta);assert.equal(q.excludedCost,excludedBase);assert.equal(q.adjustedEligibleCost,eligibleBase+delta);assert.equal(q.total,eligibleBase+excludedBase+delta);assert.equal(q.actualProjectCostVerified,false);assert.equal(q.forecast,false);assert.deepEqual(q.actualLedgerPostings,[]);
 }
 assert.deepEqual(constructionCostBridge({eligibleBase:10000000,excludedBase:2000000,changeBp:610}),{classification:'conditional_historical_contractor_cost_bridge_not_project_estimate',eligibleBase:10000000,excludedCost:2000000,changeBp:610,change:610000,adjustedEligibleCost:10610000,total:12610000,actualProjectCostVerified:false,forecast:false,actualLedgerPostings:[],modelAdmissionAllowed:false,realWorldActionAllowed:false});
});
test('invalid cost, unqualified comparator and pre-availability dates fail closed',async()=>{
 for(const v of [-1,1.1,'100',NaN,Infinity,10000000000]){assert.throws(()=>constructionCostBridge({eligibleBase:v,excludedBase:0,changeBp:610}));assert.throws(()=>constructionCostBridge({eligibleBase:0,excludedBase:v,changeBp:610}));}
 for(const v of [270,430,0,-590,591,'610',Infinity])assert.throws(()=>constructionCostBridge({eligibleBase:0,excludedBase:0,changeBp:v}));
 assert.equal(await loadConstructionPriceContext({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadConstructionPriceContext({cutoff:'2026-02-30'}),/Valid evidence date/);
});
