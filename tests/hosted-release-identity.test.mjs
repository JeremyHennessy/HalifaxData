import test from 'node:test';
import assert from 'node:assert/strict';
import {SITE,hostedTarget,loadHostedManifest} from './hosted-release-identity.mjs';
const sha='a'.repeat(40),id='b'.repeat(64),hash='c'.repeat(64);
const manifest={sourceCommitSha:sha,workbench:{id,runtime:'public_static_browser_cycle_with_local_canonical_replay',unadmittedResearchPublished:false,files:{'cityos/main.js':hash}},files:{['workbench/'+id+'/cityos/main.js']:hash}};
test('hosted gate rejects non-production origins, path changes and invalid commits',()=>{
 assert.equal(hostedTarget(SITE,sha),SITE);assert.equal(hostedTarget(SITE.slice(0,-1),sha),SITE);
 for(const url of ['http://127.0.0.1:4173/','https://jeremyhennessy.github.io/','https://example.org/HalifaxData/',SITE+'?test=1',SITE+'#/'])assert.throws(()=>hostedTarget(url,sha));
 for(const value of [undefined,'main','A'.repeat(40),'a'.repeat(39)])assert.throws(()=>hostedTarget(SITE,value));
});
test('exact hosted manifest admission preserves no-redirect and expected identity',async()=>{
 const fetcher=async(url,opts)=>{assert.equal(url,SITE+'release.json?commit='+sha);assert.equal(opts.redirect,'error');assert.equal(opts.cache,'no-store');return{status:200,json:async()=>structuredClone(manifest)};};
 assert.deepEqual(await loadHostedManifest(SITE,sha,{fetcher}),manifest);
});
test('stale source or mismatched workbench bytes cannot qualify a hosted run',async()=>{
 for(const m of [{...manifest,sourceCommitSha:'d'.repeat(40)},{...manifest,files:{}},{...manifest,workbench:{...manifest.workbench,unadmittedResearchPublished:true}}]){
  await assert.rejects(loadHostedManifest(SITE,sha,{fetcher:async()=>({status:200,json:async()=>m})}));
 }
 await assert.rejects(loadHostedManifest(SITE,sha,{fetcher:async()=>({status:404})}));
});
