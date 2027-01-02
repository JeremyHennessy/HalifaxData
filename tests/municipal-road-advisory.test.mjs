import test from 'node:test';
import assert from 'node:assert/strict';
import {municipalRoadAdvisoryStatus,loadMunicipalRoadAdvisory} from '../cityos/evidence.js';

test('exact window cannot establish actual status',()=>{
 const n={startOn:'2026-12-07',endOn:'2026-12-10',endBasis:'exact_window',actualCompletionOn:null,currentConditionsVerified:false};
 assert.equal(municipalRoadAdvisoryStatus(n,'2026-12-04'),'Reported future work window; confirm official notice');
 assert.equal(municipalRoadAdvisoryStatus(n,'2026-12-08'),'Within reported dates; actual conditions unknown');
 assert.equal(municipalRoadAdvisoryStatus(n,'2026-12-11'),'Reported window elapsed; completion unverified');
 assert.throws(()=>municipalRoadAdvisoryStatus({...n,actualCompletionOn:'2026-12-10'},'2026-12-11'));
});
test('approximate horizon cannot invent completion dates',()=>{
 const n={startOn:null,endOn:null,endBasis:'approximate_horizon',actualCompletionOn:null,currentConditionsVerified:false};
 assert.equal(municipalRoadAdvisoryStatus(n,'2028-12-31'),'Approximate reported horizon; current closure and completion unverified');
 assert.throws(()=>municipalRoadAdvisoryStatus({...n,endOn:'2028-08-04'},'2028-12-31'));
 assert.throws(()=>municipalRoadAdvisoryStatus({...n,currentConditionsVerified:true},'2026-12-04'));
});
test('no evidence before retained date',async()=>{
 assert.equal(await loadMunicipalRoadAdvisory({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadMunicipalRoadAdvisory({cutoff:'2026-02-30'}),/Valid evidence date/);
});
