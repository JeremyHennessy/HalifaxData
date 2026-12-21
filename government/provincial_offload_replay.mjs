// Offline native bridge from a qualified Services export to a conditional witness.
// A trusted acceptance receipt must supply the release pins; hashes alone are not authority.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const sha=x=>createHash('sha256').update(x).digest('hex');
const canonical=x=>JSON.stringify(x,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
const code=['cityos/evidence.js','cityos/catalog.js','app/model.js','app/tenders.js'];
const data=['data/ambulance/service.json','data/ambulance/service-review.json'];
const hex=(v,n)=>typeof v==='string'&&v.length===n&&/^[a-f0-9]+$/.test(v);
function read(root,rel){
 const file=path.join(root,rel);assert.equal(fs.realpathSync(file),file,'symlink or aliased release path');
 const stat=fs.statSync(file);assert(stat.isFile()&&stat.size>0&&stat.size<=8_000_000,'bounded release file required');
 return fs.readFileSync(file);
}
export async function replayOffloadExport({releaseRoot,manifestSHA256,sourceCommit,cutoff,exported,designFloorPercent}){
 assert(hex(manifestSHA256,64)&&hex(sourceCommit,40),'trusted acceptance pins required');
 assert([80,70,60].includes(designFloorPercent),'unsupported design floor');
 const root=fs.realpathSync(releaseRoot),raw=read(root,'release.json');
 assert.equal(sha(raw),manifestSHA256,'release manifest identity mismatch');
 const m=JSON.parse(raw);assert.equal(m.sourceCommitSha,sourceCommit,'release commit mismatch');
 const workbenchId=m.workbench?.id;assert(hex(workbenchId,64),'invalid workbench identity');
 const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'offload-replay-'));
 try{
  const verified=new Map();
  for(const rel of [...code,...data]){
   const key=code.includes(rel)?`workbench/${workbenchId}/${rel}`:rel;
   const b=read(root,key),h=sha(b);assert.equal(h,m.files?.[key],`release file mismatch: ${rel}`);
   if(code.includes(rel))assert.equal(h,m.workbench.files?.[rel],`workbench file mismatch: ${rel}`);
   verified.set(rel,b);
   if(code.includes(rel)){const target=path.join(tmp,rel);fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target,b,{mode:0o600});}
  }
  fs.writeFileSync(path.join(tmp,'package.json'),'{"type":"module"}\n',{mode:0o600});
  const model=await import(pathToFileURL(path.join(tmp,'cityos/evidence.js')).href);
  const doc=await model.loadEvidence('ambulance-service',{cutoff,fetcher:async key=>{assert(data.includes(key),'no external or undeclared evidence fetch');return new Response(verified.get(key));}});
  const planning=model.historicalOffloadBounds(doc).planning,ids=planning.allocationAlternatives.options[0].sites.map(s=>s.id);
  assert(exported?.classification==='hypothetical_resource_screen_not_adopted'&&exported.adopted===false,'not an unadopted hypothetical scenario');
  const input=exported.scenarioInputs;assert(input?.siteCapacity,'missing scenario inputs');
  assert.deepEqual(Object.keys(input.siteCapacity).sort(),[...ids].sort(),'cohort mismatch');
  for(const value of Object.values(input.siteCapacity))assert(Number.isSafeInteger(value)&&value>=0,'unknown or invalid site capacity');
  const normalized={...input,siteCapacity:Object.fromEntries(ids.map(id=>[id,String(input.siteCapacity[id])]))};
  const replay=model.offloadResourceFeasibility(planning,normalized);
  assert.equal(canonical(replay),canonical(exported),'export differs from exact native replay');
  const alt=replay.resilienceAlternatives.find(x=>x.floorPercent===designFloorPercent);
  assert(alt?.plan.status==='conditional_optimum','no feasible qualified witness');
  assert(alt.plan.adopted===false&&alt.plan.actualOutcome===null&&replay.actualFunding===null&&replay.actualCost===null,'actual or adopted field');
  const body={schema:'isolated-native-offload-replay-v1',classification:'replayed_conditional_witness_not_adopted',sourceCommit,manifestSHA256,workbenchId,evidenceSHA256:doc.artifactSha256,reviewSHA256:doc.receiptSha256,modelSHA256:sha(verified.get('cityos/evidence.js')),scenarioSHA256:sha(canonical(replay)),designFloorPercent,objectiveRealizationPercent:alt.objectiveRealizationPercent,inputs:replay.scenarioInputs,witness:alt.plan,outcomes:alt.outcomes,actualActionAllowed:false,canonicalAdoption:false};
  return {body,receiptSHA256:sha(canonical(body))};
 }finally{fs.rmSync(tmp,{recursive:true,force:true});}
}
if(process.argv[1]&&pathToFileURL(path.resolve(process.argv[1])).href===import.meta.url){
 const [releaseRoot,manifestSHA256,sourceCommit,cutoff,scenarioFile,design,...extra]=process.argv.slice(2);
 assert(scenarioFile&&!extra.length,'usage: node government/provincial_offload_replay.mjs RELEASE_ROOT TRUSTED_MANIFEST_SHA256 SOURCE_COMMIT CUTOFF SCENARIO_JSON DESIGN_FLOOR');
 const exported=JSON.parse(fs.readFileSync(scenarioFile,'utf8'));
 console.log(JSON.stringify(await replayOffloadExport({releaseRoot,manifestSHA256,sourceCommit,cutoff,exported,designFloorPercent:Number(design)}),null,2));
}
