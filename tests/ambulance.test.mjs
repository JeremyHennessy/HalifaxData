import test from 'node:test';import assert from 'node:assert/strict';import fs from 'node:fs';import {webcrypto} from 'node:crypto';import {validateAmbulance,validateService,getAmbulance,getAmbulanceService} from '../app/ambulance.js';import {getCoverage} from '../app/coverage.js';
globalThis.crypto??=webcrypto;const read=p=>JSON.parse(fs.readFileSync(p)),b=read('data/ambulance/compensation.json'),r=read('data/ambulance/compensation-review.json'),s=read('data/ambulance/service.json'),sr=read('data/ambulance/service-review.json'),a=read('data/audits/records.json'),ar=read('data/audits/publication-review.json');
test('compensation preserves 16 money values, five rates, two NA and one blank',()=>{assert.equal(validateAmbulance(b,r,a,ar).bundle.facts.length,24);assert.equal(b.facts.filter(f=>f.value!==null&&f.currency).length,16);assert.equal(b.facts.filter(f=>f.value!==null&&f.rowRole==='rate').length,5);});
test('money/rate/period/current status mutations are rejected',()=>{for(const mutate of [x=>x.facts[0].value='2400001',x=>x.facts[6].currency='CAD',x=>x.facts[3].value='0',x=>x.facts[0].periodStart='2017-04-01',x=>x.facts[18].rowRole='component',x=>x.recommendationLinks[0].currentComplianceVerified=true,x=>x.recommendationLinks[0].sourceRecommendationId='1.11']){const c=structuredClone(b);mutate(c);assert.throws(()=>validateAmbulance(c,r,a,ar));}});
test('service context remains distinct, historical and noncausal',()=>{assert.equal(validateService(s,sr,b).bundle.offloadResults.length,14);for(const mutate of [x=>x.institutionalLink.causalSpendingRelationshipEstablished=true,x=>x.responseResults[0].targetPercent=80,x=>x.responseStandards[0].targetPercent=90,x=>x.offloadStandard.iwkDirectiveApplicabilityIndependentlyEstablished=true,x=>x.offloadResults[2].populationNote=null]){const c=structuredClone(s);mutate(c);assert.throws(()=>validateService(c,sr,b));}});
test('actual-byte loaders bind both independent receipts and artifacts',async()=>{const fetcher=async u=>new Response(fs.readFileSync(u));assert.equal((await getAmbulance(a,ar,null,fetcher)).bundle.id,b.id);assert.equal((await getAmbulanceService(b,null,fetcher)).bundle.id,s.id);await assert.rejects(()=>getAmbulanceService(b,null,async()=>new Response('{}')));assert.equal((await getAmbulance(a,ar,null,fetcher)).bundle.facts.length,24);});
test('optional compensation failure leaves other collections available',async()=>{const c=await getCoverage(read('data/foundation.json').sources.map(s=>s.id),null,async u=>new Response(u==='data/ambulance/compensation-review.json'?'{}':fs.readFileSync(u)));assert.equal(c.collections.length,25);assert.deepEqual(c.unavailableOptionalCollections,['ambulance']);});

import {historicalOffloadBounds,ambulanceFeeControl,offloadResourceFeasibility,optimizeOffloadResources,loadEvidence} from '../cityos/evidence.js';
test('conditional offload bounds preserve rounding uncertainty and cohort perimeter',async()=>{
 const doc=await loadEvidence('ambulance-service',{cutoff:'2026-12-20',fetcher:async u=>new Response(fs.readFileSync(u))});
 const q=historicalOffloadBounds(doc);assert.deepEqual(q.all.outsideBounds,[55989,56435]);assert.deepEqual(q.selected.outsideBounds,[25567,25844]);assert.equal(q.selected.offloadCount,28110);assert.equal(q.actualCurrentOutcome,null);assert.equal(q.exactCountsEstablished,false);
 for(const row of q.rows){const candidates=[];for(let k=0;k<=row.offloadCount;k++)if(Math.abs(200*k-2*row.reportedWithinPercent*row.offloadCount)<=row.offloadCount)candidates.push(k);assert.deepEqual(row.withinBounds,[candidates[0],candidates.at(-1)]);}
 for(const mutate of [x=>x.artifactSha256='x',x=>x.bundle.offloadResults.pop(),x=>x.bundle.offloadResults[2].populationNote=null,x=>x.bundle.offloadResults[0].offloadCount=0,x=>x.bundle.offloadResults[12].withinThresholdPercent=90,x=>x.bundle.offloadResults[0].sourcePeriodLabel='2025',x=>x.bundle.offloadStandard.iwkDirectiveApplicabilityIndependentlyEstablished=true]){const d=structuredClone(doc);mutate(d);assert.throws(()=>historicalOffloadBounds(d));}
});

test('historical offload planning has fixed denominators and exact conditional share extrema',async()=>{
 const doc=await loadEvidence('ambulance-service',{cutoff:'2026-12-20',fetcher:async u=>new Response(fs.readFileSync(u))});
 const q=historicalOffloadBounds(doc),p=q.planning;
 assert.equal(p.targetOffloads,72033);assert.equal(p.topOffloads,35708);assert.deepEqual(p.topIds,[10,7,11].map(i=>'ambulance-offload-2022-r'+i));assert.equal(p.adopted,false);assert.equal(p.actualCost,null);assert.equal(p.staffingFeasibility,null);
 assert.deepEqual(p.scenarios.map(x=>x.additionalTimelyOffloads),[721,3602,7204]);assert.deepEqual(p.topOutsideBounds,[30733,31086]);assert.deepEqual(p.targetOutsideBounds,[55556,56002]);
 const top=q.rows.filter(x=>p.topIds.includes(x.id)),rest=q.rows.filter(x=>!p.topIds.includes(x.id)),sum=(a,i)=>a.reduce((n,x)=>n+x.outsideBounds[i],0);
 let min=Infinity,max=-Infinity;
 for(let a=sum(top,0);a<=sum(top,1);a++)for(let b=sum(rest,0);b<=sum(rest,1);b++){if(a+b<q.all.outsideBounds[0]||a+b>q.all.outsideBounds[1])continue;min=Math.min(min,100*a/(a+b));max=Math.max(max,100*a/(a+b));}
 assert.ok(Math.abs(min-p.topShareOfAllTwelvePercent[0])<1e-12);assert.ok(Math.abs(max-p.topShareOfAllTwelvePercent[1])<1e-12);
 for(const x of p.scenarios){assert.ok((x.additionalTimelyOffloads-1)*100<p.targetOffloads*x.targetPoints);assert.ok(x.additionalTimelyOffloads*100>=p.targetOffloads*x.targetPoints);assert.equal(x.concentratedRequiredGainPoints,100*x.additionalTimelyOffloads/p.topOffloads);}
});

test('historical ambulance fee control binds the original fee and incomplete recommendation scope',async()=>{
 const doc=await loadEvidence('ambulance-pay',{cutoff:'2026-12-20',fetcher:async u=>new Response(fs.readFileSync(u))});
 const q=ambulanceFeeControl(doc);assert.deepEqual(q.impliedFeeBaseBounds,[129000000,131000000]);assert.deepEqual(q.scenarios.map(x=>x.requiredLawfullyExcludedCostBase),[500000,1000000,2000000]);assert.equal(q.actualSavings,null);assert.equal(q.currentContractRate,null);assert.equal(q.currentCompliance,null);assert.equal(q.adopted,false);
 for(const s of q.scenarios)assert.equal(s.requiredLawfullyExcludedCostBase*q.ratePercent/100,s.assumedOneTimeAuditCost);
 for(const mutate of [x=>x.artifactSha256='x',x=>x.bundle.facts.find(f=>f.measure==='management_fee'&&f.sourceColumnLabel==='2021-22').value='6500001',x=>x.bundle.recommendationLinks[1].currentComplianceVerified=true,x=>x.bundle.recommendationLinks[0].targetCompletionAsReported='2026',x=>x.bundle.recommendationLinks[1].targetCompletionAsReported=null,x=>x.bundle.facts.pop(),x=>x.bundle.facts.find(f=>f.measure==='management_fee_rate'&&f.sourceColumnLabel==='2021-22').value='3']){const d=structuredClone(doc);mutate(d);assert.throws(()=>ambulanceFeeControl(d));}
});

test('equal opportunity allocation compares explicit access floor and adverse conversion without adoption',async()=>{
 const doc=await loadEvidence('ambulance-service',{cutoff:'2026-12-20',fetcher:async u=>new Response(fs.readFileSync(u))});
 const q=historicalOffloadBounds(doc),a=q.planning.allocationAlternatives;
 assert.equal(a.assumedOpportunityEnvelope,3602);assert.equal(a.denominator,72033);assert.equal(a.minimumAccessRequiredOpportunities,727);assert.equal(a.actualCost,null);assert.equal(a.staffedCapacity,null);assert.equal(a.adopted,false);
 assert.deepEqual(a.options.map(o=>o.coveredSites),[0,11,3,11,11]);assert.deepEqual(a.options.map(o=>o.usedOpportunities),[0,3602,3602,3602,3602]);assert.deepEqual(a.options.map(o=>o.adverseTimelyOffloads),[0,2876,2880,2877,2877]);assert.deepEqual(a.options.map(o=>o.adverseSitesMeetingFloor),[0,11,3,3,11]);assert.equal(a.adverseMinimumAccessRequiredOpportunities,913);
 for(const o of a.options){assert.equal(o.usedOpportunities+o.unusedOpportunities,3602);assert.equal(o.sites.reduce((n,s)=>n+s.assumedOpportunities,0),o.usedOpportunities);assert.equal(o.sites.reduce((n,s)=>n+Math.floor(s.assumedOpportunities*4/5),0),o.adverseTimelyOffloads);assert.equal(o.sites.length,11);assert.ok(o.sites.every(s=>s.assumedOpportunities<=s.conditionalDelayedLowerBound&&!s.id.endsWith('-r3')));}
 const hybrid=a.options.find(o=>o.id==='minimum_access');assert.ok(hybrid.sites.every(s=>s.assumedOpportunities*100>=s.offloadCount));assert.ok(a.options[2].maximumSiteGainPoints>hybrid.maximumSiteGainPoints);assert.equal(a.options[2].minimumSiteGainPoints,0);
 const robust=a.options.find(o=>o.id==='adverse_minimum_access');for(const s of robust.sites){const f=Math.ceil(s.offloadCount/100),k=Math.ceil(5*f/4);assert.ok(Math.floor(k*4/5)>=f);assert.ok(Math.floor((k-1)*4/5)<f);assert.ok(s.adverseTimely>=f);}
 assert.deepEqual(historicalOffloadBounds(doc).planning.allocationAlternatives,a);
});

test('hypothetical offload funding and staffed capacity are exact and fail closed',async()=>{
 const doc=await loadEvidence('ambulance-service',{cutoff:'2026-12-20',fetcher:async u=>new Response(fs.readFileSync(u))});
 const p=historicalOffloadBounds(doc).planning,sites=p.allocationAlternatives.options[0].sites;
 const s={budgetCAD:'500000',availableStaffMinutes:'100000',topCostCAD:'100',otherCostCAD:'150',topStaffMinutes:'10',otherStaffMinutes:'20',siteCapacity:Object.fromEntries(sites.map(x=>[x.id,'3602']))};
 const run=x=>offloadResourceFeasibility(p,x),r=run(s);
 assert.deepEqual(r.options.map(x=>x.costCents),[0,45100000,36020000,37860000,38335000]);
 assert.equal(r.options[4].staffMinutes,40650);assert.equal(r.options[4].classification,'conditional_resource_fit');
 assert.equal(r.options[4].costCents-r.options[3].costCents,475000);assert.equal(r.adopted,false);assert.equal(r.actualFunding,null);
 assert.equal(run({}).options[0].classification,'no_incremental_intervention');assert.equal(run({}).options[4].classification,'unknown');
 assert.equal(run({...s,budgetCAD:'383349.99'}).options[4].budgetStatus,'exceeded');assert.equal(run({...s,budgetCAD:'383350.00'}).options[4].budgetStatus,'within');
 assert.equal(run({...s,availableStaffMinutes:'40649'}).options[4].minutesStatus,'exceeded');assert.equal(run({...s,availableStaffMinutes:'40650'}).options[4].minutesStatus,'within');
 assert.equal(run({...s,siteCapacity:{...s.siteCapacity,[sites[0].id]:'0'}}).options[4].classification,'conditional_constraint_exceeded');
 assert.equal(run({...s,topCostCAD:'1e2'}).options[4].costCents,null);assert.equal(run({...s,otherCostCAD:''}).options[2].costCents,36020000);
 assert.doesNotThrow(()=>JSON.stringify(r));
});


test('bounded optimizer uses exact retained evidence and explicit hypothetical resources',async()=>{
 const doc=await loadEvidence('ambulance-service',{cutoff:'2026-12-20',fetcher:async u=>new Response(fs.readFileSync(u))});
 const p=historicalOffloadBounds(doc).planning,sites=p.allocationAlternatives.options[0].sites;
 const s={budgetCAD:'400000',availableStaffMinutes:'40000',topCostCAD:'100',otherCostCAD:'150',topStaffMinutes:'10',otherStaffMinutes:'20',siteCapacity:Object.fromEntries(sites.map(x=>[x.id,'3602']))};
 const run=x=>offloadResourceFeasibility(p,x).optimizedAlternative,r=run(s);
 assert.deepEqual([r.status,r.gain,r.opportunities,r.staffMinutes,r.costCents],['conditional_optimum',2827,3537,40000,37685000]);assert.equal(r.adopted,false);assert.equal(r.actualOutcome,null);
 for(const a of r.allocations){const site=sites.find(x=>x.id===a.id);assert.ok(a.opportunities<=Math.min(3602,site.conditionalDelayedLowerBound));assert.equal(a.modeledGain,Math.floor(a.opportunities*4/5));assert.ok(a.modeledGain>=Math.ceil(site.offloadCount/100));}
 assert.equal(r.allocations.reduce((n,x)=>n+x.modeledGain,0),r.gain);assert.equal(run({}).status,'unknown');assert.equal(run({...s,availableStaffMinutes:'0'}).reason,'resource_floor');assert.equal(run({...s,siteCapacity:{...s.siteCapacity,[sites[0].id]:'0'}}).reason,'site_floor');assert.deepEqual(run(s),r);
});

test('bounded exact optimizer agrees with exhaustive small-instance oracle',()=>{
 function brute(s,p,env,percent){let best=-1;function walk(i,a,g,c,m){if(a>env||c>p.budgetCents||m>p.staffMinutes)return;if(i===s.length){best=Math.max(best,g);return;}const x=s[i];for(let k=0;k<=Math.min(x.capacity,x.delayed);k++){const y=Math.floor(k*percent/100);if(y>=Math.ceil(x.n/100))walk(i+1,a+k,g+y,c+k*(x.top?p.topCost:p.otherCost),m+k*(x.top?p.topMinutes:p.otherMinutes));}}walk(0,0,0,0,0);return best;}
 for(const percent of [60,75,80,90,100])for(const budgetCents of [4,10,17,30,100])for(const staffMinutes of [4,12,20,100])for(const rates of [[1,2,2,1],[2,1,1,2],[0,0,0,0]]){const s=[{id:'a',n:101,delayed:7,capacity:6,top:true},{id:'b',n:50,delayed:7,capacity:5,top:false},{id:'c',n:100,delayed:6,capacity:4,top:true}];const [topCost,otherCost,topMinutes,otherMinutes]=rates;const p={budgetCents,staffMinutes,topCost,otherCost,topMinutes,otherMinutes};const got=optimizeOffloadResources(s,p,12,percent);assert.equal(got.status==='conditional_optimum'?got.gain:-1,brute(s,p,12,percent));}
});

test('resilient resource designs preserve common envelope and explicit adverse floors',async()=>{
 const doc=await loadEvidence('ambulance-service',{cutoff:'2026-12-20',fetcher:async u=>new Response(fs.readFileSync(u))});
 const p=historicalOffloadBounds(doc).planning,sites=p.allocationAlternatives.options[0].sites;
 const s={budgetCAD:'400000',availableStaffMinutes:'40000',topCostCAD:'100',otherCostCAD:'150',topStaffMinutes:'10',otherStaffMinutes:'20',siteCapacity:Object.fromEntries(sites.map(x=>[x.id,'3602']))};
 const run=x=>offloadResourceFeasibility(p,x),r=run(s);
 assert.deepEqual(r.resilienceAlternatives.map(x=>x.plan.gain),[2827,2772,2705]);
 assert.deepEqual(r.resilienceAlternatives.map(x=>x.outcomes[1].sitesMeetingFloor),[1,11,11]);
 assert.deepEqual(r.resilienceAlternatives.map(x=>x.outcomes[2].sitesMeetingFloor),[1,1,11]);
 assert.deepEqual(r.resilienceAlternatives.map(x=>x.plan.costCents),[37685000,37350000,36920000]);
 assert.equal(r.optimizedAlternative.gain,2827);assert.equal(r.options.length,5);assert.equal(r.actualFunding,null);assert.equal(r.adopted,false);
 for(const a of r.resilienceAlternatives){assert.equal(a.plan.staffMinutes,40000);assert.equal(a.plan.adopted,false);assert.equal(a.plan.actualOutcome,null);}
 assert.ok(run({}).resilienceAlternatives.every(x=>x.plan.status==='unknown'&&x.outcomes===null));
 assert.ok(run({...s,availableStaffMinutes:'0'}).resilienceAlternatives.every(x=>x.plan.status==='infeasible'&&x.outcomes===null));
 assert.ok(run({...s,siteCapacity:{...s.siteCapacity,[sites[0].id]:'0'}}).resilienceAlternatives.every(x=>x.plan.status==='infeasible'&&x.outcomes===null));
 assert.deepEqual(run(s),r);assert.throws(()=>optimizeOffloadResources([{id:'a',n:1,capacity:1,delayed:1,top:true}],{},3602,70,80));
});
