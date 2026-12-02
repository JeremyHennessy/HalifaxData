import assert from 'node:assert/strict';
// The gate targets the owner's actual production app, never an arbitrary
// origin, local fixture, redirected endpoint or other deployment.
export const SITE='https://jeremyhennessy.github.io/HalifaxData/';
export function hostedTarget(site,commit){
 assert.ok(typeof site==='string'&&(site===SITE||site===SITE.slice(0,-1)),'Exact production URL required');
 assert.match(commit??'',/^[a-f0-9]{40}$/,'Exact expected source commit required');
 return SITE;
}
export async function loadHostedManifest(site,commit,{fetcher=fetch}={}){
 const base=hostedTarget(site,commit);
 const r=await fetcher(base+'release.json?commit='+commit,{cache:'no-store',redirect:'error',signal:AbortSignal.timeout(20000)});
 assert.equal(r.status,200);
 const m=await r.json();
 assert.equal(m.sourceCommitSha,commit,'Hosted source commit does not match');
 assert.match(m.workbench?.id??'',/^[a-f0-9]{64}$/);
 assert.equal(m.workbench.runtime,'public_static_browser_cycle_with_local_canonical_replay');
 assert.equal(m.workbench.unadmittedResearchPublished,false);
 const main='workbench/'+m.workbench.id+'/cityos/main.js';
 assert.match(m.workbench.files?.['cityos/main.js']??'',/^[a-f0-9]{64}$/);
 assert.equal(m.files?.[main],m.workbench.files['cityos/main.js']);
 return m;
}
