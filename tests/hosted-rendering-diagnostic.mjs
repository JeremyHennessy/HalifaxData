// Diagnostic branch only. No source acquisition, app writes or deployment.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import fs from 'node:fs/promises';

const BASE='https://jeremyhennessy.github.io/HalifaxData/';
const EXPECTED='7bd538f0af6fc2b01dcf37dba01082dfdec19513';
const EXPECTED_MANIFEST='9b1c44d1bf7bf998619e94b28a5fc3179420e583bc7231f7fd71cd83c20a3bf7';
const MAX_REQUESTS=260,MAX_RESPONSE=2_000_000,MAX_TOTAL=64_000_000;
const hash=b=>createHash('sha256').update(b).digest('hex');
const origin=new URL(BASE).origin, prefix=new URL(BASE).pathname;
export function publicPath(url,files){
 const u=new URL(url);
 if(u.origin!==origin||!u.pathname.startsWith(prefix)||u.username||u.password)return null;
 const path=u.pathname.slice(prefix.length)||'index.html';
 return Object.hasOwn(files,path)?path:null;
}
async function manifestEnd(raw,nonce){
 const r=await fetch(BASE+'release.json?browser-identity-end='+nonce,{redirect:'error',cache:'no-store',signal:AbortSignal.timeout(30000),headers:{'Cache-Control':'no-cache'}});
 assert.equal(r.status,200,'Final public manifest not available');
 let size=0;const chunks=[];
 for await(const chunk of r.body){
  size+=chunk.length;assert.ok(size<=MAX_RESPONSE,'Final manifest exceeds byte limit');chunks.push(Buffer.from(chunk));
 }
 assert.ok(Buffer.concat(chunks).equals(raw),'Hosted manifest changed during browser test');
}
export async function verifyHostedRendering(browser,out){
 assert.equal(process.env.GITHUB_EVENT_NAME,'pull_request');
 assert.equal(process.env.GITHUB_HEAD_REF,'diagnostic/hosted-identity-20261201');
 const nonce=process.env.GITHUB_SHA;assert.match(nonce,/^[0-9a-f]{40}$/);
 const raw=await fs.readFile(out+'/hosted-manifest.json');
 assert.ok(raw.length<=MAX_RESPONSE);
 assert.equal(hash(raw),EXPECTED_MANIFEST,'Live manifest differs from independently checked prior identity');
 const manifest=JSON.parse(raw);assert.equal(manifest.sourceCommitSha,EXPECTED);
 const files=manifest.files;
 assert.equal(Object.keys(files).length,390);
 const current=manifest.codeReleases[0].id;
 let requests=0,bytes=0;
 const observed=new Set(),routes=[],problems=[];
 for(const width of [360,1440]){
  const ctx=await browser.newContext({viewport:{width,height:900},serviceWorkers:'block'});
  const page=await ctx.newPage();const pending=[];
  page.on('pageerror',e=>problems.push('page error: '+e.message));
  await ctx.route('**/*',async route=>{
   const req=route.request(),path=publicPath(req.url(),files);
   if(req.method()!=='GET'||!path||req.redirectedFrom()||++requests>MAX_REQUESTS){
    problems.push('Blocked unexpected or over-limit browser request');
    return route.abort();
   }
   return route.continue();
  });
  page.on('response',response=>{
   // Attach the rejection handler at once; no unhandled promise on failed navigation.
   pending.push((async()=>{
    const path=publicPath(response.url(),files);
    assert.ok(path,'Unknown response path');
    assert.equal(response.status(),200,'Hosted asset failed: '+path);
    if(response.request().resourceType()==='script'||response.request().resourceType()==='stylesheet')
     assert.ok(path.startsWith('code/'+current+'/app/'),'Code version mismatch');
    const n=Number(response.headers()['content-length']||0);
    assert.ok(Number.isFinite(n)&&n<=MAX_RESPONSE,'Oversized advertised response');
    const body=await response.body();bytes+=body.length;
    assert.ok(body.length<=MAX_RESPONSE&&bytes<=MAX_TOTAL,'Response byte budget exceeded');
    assert.equal(hash(body),files[path],'Actual browser response hash mismatch: '+path);
    observed.add(path);
   })().catch(e=>problems.push(e.message)));
  });
  try{
   for(const [id,route] of [['home','#/'],['transit','#/transit'],['hrm-audits','#/audits?view=hrm']]){
    await page.goto(BASE+route,{waitUntil:'domcontentloaded',timeout:30000});
    await page.waitForFunction(route=>document.querySelector('main')?.dataset.route===route,route,{timeout:30000});
    if(id==='home'){
     await page.getByText('26 reviewed evidence collections',{exact:true}).waitFor({timeout:30000});
    }else if(id==='transit'){
     await page.waitForFunction(()=>document.querySelector('.results-count')?.textContent.startsWith('17 matching evidence rows'),undefined,{timeout:30000});
     assert.equal(await page.locator('.transit-reliability').count(),7);
     assert.equal(await page.locator('.transit-access').count(),10);
     assert.match(await page.locator('main').innerText(),/71%.*85%.*14 percentage points/);
    }else{
     await page.waitForFunction(()=>document.querySelector('.results-count')?.textContent.startsWith('32 matching HRM'),undefined,{timeout:30000});
     assert.equal(await page.locator('.hrm-status-row').count(),32);
     assert.match(await page.locator('main').innerText(),/14 of 32/);
    }
    await page.waitForLoadState('networkidle',{timeout:30000});
    await Promise.all(pending);
    assert.deepEqual(problems,[]);
    assert.equal(await page.locator('main h1').count(),1);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Hosted viewport overflow');
    await page.screenshot({path:out+'/hosted-'+width+'-'+id+'.png',fullPage:true});
    routes.push({width,route});
   }
   await Promise.all(pending);assert.deepEqual(problems,[]);
  }finally{await ctx.close();}
 }
 for(const path of ['index.html','data/transit/records.json','data/transit/publication-review.json','data/hrm-audits/records.json','data/hrm-audits/publication-review.json'])
  assert.ok(observed.has(path),'Expected actual browser asset absent: '+path);
 assert.ok([...observed].some(p=>p==='code/'+current+'/app/main.js'));
 await manifestEnd(raw,nonce);
 const result={classification:'bounded_actual_hosted_browser_journeys',sourceCommitSha:EXPECTED,manifestSha256:EXPECTED_MANIFEST,
  routes,observedAssetCount:observed.size,browserRequests:requests,observedResponseBytes:bytes,
  sameManifestAtEnd:true,errors:problems,productionWritePerformed:false,governmentSourceCollectionAuthorized:false};
 await fs.writeFile(out+'/hosted-rendering-report.json',JSON.stringify(result,null,2));
 console.log('HOSTED_RENDERING_DIAGNOSTIC',JSON.stringify(result));
 return result;
}
