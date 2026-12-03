import test from 'node:test';
import assert from 'node:assert/strict';
import {signalBreakEven} from '../cityos/evidence.js';

test('conditional lifecycle screen uses whole seconds rounded up and full assumed costs',()=>{
 const v=signalBreakEven({capitalCents:70000000,annualOperatingCents:3000000,years:10,annualPersonJourneys:1000000,valuePerPersonHourCents:2000});
 assert.equal(v.lifeCostCents,100000000);
 assert.equal(v.minimumWholeSeconds,18);
 assert.equal(v.empiricalValidationEstablished,false);
 assert.equal(v.adopted,false);assert.deepEqual(v.actualLedgerPostings,[]);
 const w=signalBreakEven({capitalCents:1,annualOperatingCents:0,years:1,annualPersonJourneys:100000000,valuePerPersonHourCents:100000});
 assert.equal(w.minimumWholeSeconds,1);
 assert.equal(signalBreakEven({capitalCents:0,annualOperatingCents:0,years:1,annualPersonJourneys:1,valuePerPersonHourCents:1}).minimumWholeSeconds,0);
});
test('invalid and missing exposure or cost inputs fail closed',()=>{
 const x={capitalCents:100,annualOperatingCents:0,years:5,annualPersonJourneys:100,valuePerPersonHourCents:2000};
 for(const change of [{capitalCents:-1},{annualOperatingCents:0.5},{years:0},{years:51},{annualPersonJourneys:0},{valuePerPersonHourCents:0},{capitalCents:undefined},{annualPersonJourneys:100000001}])assert.throws(()=>signalBreakEven({...x,...change}));
});
