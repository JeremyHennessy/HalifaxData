import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import {evaluateBrowserCycle} from '../cityos/browser-cycle.js';
const read=async p=>new Response(await fs.readFile(p));
const opts={cutoff:'2026-11-30',fetcher:read};
function config(){
 const pools={shared_staff_hours:null,shared_equipment_hours:null,shared_servicing_review_slots:null};
 return {schemaVersion:'offline-government-cycle-v1',cutoff:opts.cutoff,mode:'realistic',
  assessment:{budgetCents:25000000,unitCostCents:500000,staffCapacity:60,alternativeId:'full_envelope'},
  mobility:{observations:100,onTime:71,targetBasisPoints:8500,budgetCents:5000000,costPerAttemptCents:100000,attemptCapacity:20,alternativeId:'half_envelope'},
  housing:{eligibleUnits:20,planningCapacity:15,servicingCapacity:12,constructionCapacity:8,budgetCents:10000000,supportPerUnitCents:1250000,alternativeId:'full_envelope'},
  sharedEnvelopeCents:40000000,opinions:{legal:'not_reviewed',finance:'not_reviewed',science:'not_reviewed',audit:'not_reviewed'},votes:null,
  window:{startInclusive:'2026-12-01',endExclusive:'2027-12-01'},resourceCapacities:{...pools},
  resourceDemands:Object.fromEntries(['hrm-facilities','hrm-transit','hrm-planning'].map(d=>[d,{...pools}]))};
}
test('browser calculation matches authoritative Python numerical outputs for varied explicit synthetic scenarios',async()=>{
 const cases=[config(),config(),config(),config()];
 cases[1].sharedEnvelopeCents=100;cases[1].resourceCapacities.shared_staff_hours=10;cases[1].resourceDemands['hrm-transit'].shared_staff_hours=12;cases[1].votes=['yes','yes','no'];
 cases[2].mode='integrated';cases[2].opinions=Object.fromEntries(Object.keys(cases[2].opinions).map(k=>[k,'no_concern_assumed']));cases[2].votes=['yes','yes','abstain'];cases[2].housing.alternativeId='half_envelope';
 for(const k of Object.keys(cases[2].resourceCapacities)){cases[2].resourceCapacities[k]=100;for(const d of Object.keys(cases[2].resourceDemands))cases[2].resourceDemands[d][k]=20;}
 cases[3].assessment.alternativeId='no_additional_work';cases[3].mobility.observations=7;cases[3].mobility.onTime=2;cases[3].mobility.targetBasisPoints=6667;cases[3].mobility.budgetCents=99;cases[3].mobility.costPerAttemptCents=3;cases[3].mobility.alternativeId='full_envelope';cases[3].housing.budgetCents=0;cases[3].votes=['yes','absent','absent'];
 const python=spawnSync('python3',['-c','import json,sys; from cityos.local_server import evaluate; print(json.dumps([evaluate(json.dumps(c).encode()) for c in json.load(sys.stdin)]))'],{input:JSON.stringify(cases),encoding:'utf8',timeout:120000,maxBuffer:8000000});
 assert.equal(python.status,0,python.stderr);const oracle=JSON.parse(python.stdout);
 for(const [i,c] of cases.entries()){
  const r=await evaluateBrowserCycle(c,opts),p=oracle[i];
  for(const k of ['budgetCheck','fictionalReview','fictionalBallot','resourceCheck','prospectiveMetrics'])assert.deepEqual(r.summary[k],p.summary[k],k+' case '+i);
  assert.deepEqual(r.resources,p.resources);assert.deepEqual(r.departments.map(x=>x.alternatives),p.departments.map(x=>x.alternatives));
  assert.equal(r.summary.snapshotId,null);assert.equal(r.canonicalPythonReplayPerformed,false);assert.equal(r.persisted,false);assert.equal(r.summary.realWorldActionAllowed,false);assert.deepEqual(r.summary.actualLedgerPostings,[]);
 }
});
test('browser cycle refuses invalid assumptions, cutoff or unavailable required evidence',async()=>{
 const c=config();await assert.rejects(evaluateBrowserCycle({...c,assessment:{...c.assessment,unitCostCents:0}},opts));
 await assert.rejects(evaluateBrowserCycle({...c,resourceDemands:{...c.resourceDemands,'hrm-transit':{shared_staff_hours:0}}},opts));
 await assert.rejects(evaluateBrowserCycle({...c,cutoff:'2026-11-11'},{...opts,cutoff:'2026-11-11'}));
 await assert.rejects(evaluateBrowserCycle(c,{...opts,fetcher:async p=>p==='data/transit/records.json'?new Response('',{status:404}):read(p)}));
});
