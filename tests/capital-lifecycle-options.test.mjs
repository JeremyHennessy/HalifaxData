import test from 'node:test';
import assert from 'node:assert/strict';
import {capitalLifecycleOptions} from '../cityos/evidence.js';

const option=(id,initial,contingency,annual,renewal,interval)=>({id,initialCapitalCents:initial,contingencyCents:contingency,annualOperatingCents:annual,renewalCents:renewal,renewalIntervalYears:interval});
const base={scope:'Assumed equal service',baseYear:2026,discountBp:0,assumeEqualService:true,options:[option('maintain',0,0,50000000,200000000,10),option('renew',200000000,0,20000000,100000000,10),option('new_capacity',500000000,0,10000000,100000000,15)]};
test('common horizons, renewal timing and real-cost accounting',()=>{
 const r=capitalLifecycleOptions(base);
 assert.deepEqual(r.results.map(h=>h.horizonYears),[1,5,10,25]);
 assert.deepEqual(r.results[2].options.map(o=>o.renewalYears),[[],[],[]]);
 assert.deepEqual(r.results[3].options.map(o=>o.renewalYears),[[10,20],[10,20],[15]]);
 assert.deepEqual(r.results[3].options.map(o=>o.presentCostCents),[1650000000,900000000,850000000]);
 assert.deepEqual(r.results[3].options.map(o=>o.presentCostDifferenceVsMaintainCents),[0,-750000000,-800000000]);
 for(const h of r.results)for(const o of h.options){
  assert.equal(o.presentCostCents,o.undiscountedTotalCents);
  assert.equal(o.presentCostCents,o.initialCents+o.discountedOperatingCents+o.discountedRenewalCents);
 }
 assert.equal(r.serviceEquivalenceVerified,false);assert.equal(r.actualProjectCostVerified,false);assert.equal(r.modelAdmissionAllowed,false);assert.equal(r.simulatedDecisionAdopted,false);assert.deepEqual(r.actualLedgerPostings,[]);
});
test('positive discount, no negative costs, and half-up rounding',()=>{
 const r=capitalLifecycleOptions({...base,discountBp:1000,options:[option('maintain',100,50,110,110,1),option('renew',100,50,0,0,0),option('new_capacity',0,0,0,0,0)]});
 assert.equal(r.results[0].options[0].presentCostCents,250);
 assert.equal(r.results[0].options[0].undiscountedTotalCents,260);
 assert.deepEqual(r.results[0].options[0].renewalYears,[]);
 const half=capitalLifecycleOptions({...base,discountBp:2000,options:[option('maintain',0,0,3,0,0),option('renew',0,0,0,0,0),option('new_capacity',0,0,0,0,0)]});
 assert.equal(half.results[0].options[0].presentCostCents,3);
});
test('fail closed on invalid comparability, timing, cost or scope',()=>{
 for(const patch of [{scope:''},{baseYear:1999},{discountBp:-1},{discountBp:2001},{discountBp:NaN},{assumeEqualService:false},{options:[]},{options:[base.options[1],base.options[0],base.options[2]]},{options:[{...base.options[0],annualOperatingCents:-1},...base.options.slice(1)]},{options:[{...base.options[0],renewalIntervalYears:0},...base.options.slice(1)]},{options:[{...base.options[0],renewalCents:0},...base.options.slice(1)]},{options:[{...base.options[0],contingencyCents:100000000000},...base.options.slice(1)]}])assert.throws(()=>capitalLifecycleOptions({...base,...patch}));
});
