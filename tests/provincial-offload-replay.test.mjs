import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {replayOffloadExport} from '../government/provincial_offload_replay.mjs';
import {loadEvidence,historicalOffloadBounds,offloadResourceFeasibility} from '../cityos/evidence.js';
const sha=x=>createHash('sha256').update(x).digest('hex');
const root=fileURLToPath(new URL('../',import.meta.url));
const cutoff='2026-12-21';
const code=['cityos/evidence.js','cityos/catalog.js','app/model.js','app/tenders.js'];
const data=['data/ambulance/service.json','data/ambulance/service-review.json'];
// Test-only release manifest over actual repository source; never a hosted acceptance receipt.
test('native provincial export replay authenticates model and evidence, rejects mutations',async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'offload-release-test-'));
 try{
  const sourceCommit='a'.repeat(40),workbenchId='b'.repeat(64),files={},workbenchFiles={};
  for(const rel of [...code,...data]){
   const b=fs.readFileSync(path.join(root,rel)),key=code.includes(rel)?`workbench/${workbenchId}/${rel}`:rel;
   const target=path.join(dir,key);fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target,b);files[key]=sha(b);if(code.includes(rel))workbenchFiles[rel]=sha(b);
  }
  const manifest=JSON.stringify({sourceCommitSha:sourceCommit,files,workbench:{id:workbenchId,files:workbenchFiles}});fs.writeFileSync(path.join(dir,'release.json'),manifest);
  const doc=await loadEvidence('ambulance-service',{cutoff,fetcher:async p=>new Response(fs.readFileSync(path.join(root,p)))});
  const planning=historicalOffloadBounds(doc).planning,siteCapacity=Object.fromEntries(planning.allocationAlternatives.options[0].sites.map(s=>[s.id,'3602']));
  const base={budgetCAD:'400000',availableStaffMinutes:'40000',topCostCAD:'100',otherCostCAD:'150',topStaffMinutes:'10',otherStaffMinutes:'20',siteCapacity};
  const exported=offloadResourceFeasibility(planning,base),args={releaseRoot:dir,sourceCommit,manifestSHA256:sha(manifest),cutoff,exported,designFloorPercent:60};
  const witness=await replayOffloadExport(args);assert.equal(witness.body.witness.gain,2705);assert.equal(witness.body.outcomes[2].sitesMeetingFloor,11);assert.equal(witness.body.canonicalAdoption,false);assert.deepEqual(await replayOffloadExport(args),witness);
  const changed=structuredClone(exported);changed.resilienceAlternatives[2].plan.gain++;
  await assert.rejects(replayOffloadExport({...args,exported:changed}),/differs/);
  await assert.rejects(replayOffloadExport({...args,manifestSHA256:'0'.repeat(64)}),/manifest identity/);
  await assert.rejects(replayOffloadExport({...args,sourceCommit:'0'.repeat(40)}),/commit mismatch/);
  await assert.rejects(replayOffloadExport({...args,cutoff:'2020-01-01'}));
  const p=path.join(dir,`workbench/${workbenchId}/cityos/evidence.js`);fs.appendFileSync(p,'\n// tamper');await assert.rejects(replayOffloadExport(args),/release file mismatch/);
 }finally{fs.rmSync(dir,{recursive:true,force:true});}
});
