// Read-only exact deployed version smoke. Never contacts government publishers.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {chromium} from '@playwright/test';
import fs from 'node:fs/promises';
const BASE='https://jeremyhennessy.github.io/HalifaxData/';
const EXPECTED='bdab0f21572fcb5b0b53ad67f033322b2795783f';
const out='artifacts/cityos-live';await fs.mkdir(out,{recursive:true});
const report={expectedSourceCommit:EXPECTED,observedSourceCommit:null,startedAt:new Date().toISOString(),routes:[],errors:[],checkedAssets:0,productionWrites:false,sourceCollection:false};
const digest=b=>createHash('sha256').update(b).digest('hex');
async function get(path,limit=512000){
 assert.match(path,/^(?:release\.json(?:\?smoke=[a-f0-9]{40})?|index\.html|watchdog\.html|cityos\/index\.html|workbench\/[a-f0-9]{64}\/(?:cityos|government|app)\/[a-z0-9-]+\.(?:js|css))$/);
 const r=await fetch(BASE+path,{redirect:'error',headers:{'Cache-Control':'no-cache'},signal:AbortSignal.timeout(20000)});
 assert.equal(r.status,200,path);
 const reader=r.body.getReader(),parts=[];let size=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;assert.ok(size<=limit,'Bounded response exceeded');parts.push(value);}}finally{await reader.cancel().catch(()=>{});}
 return Buffer.concat(parts);
}
const browser=await chromium.launch({headless:true});
try{
 const raw=await get('release.json?smoke='+EXPECTED,2000000),m=JSON.parse(raw);
 report.observedSourceCommit=m.sourceCommitSha;assert.equal(m.sourceCommitSha,EXPECTED);
 assert.equal(m.workbench.runtime,'public_static_browser_cycle_with_local_canonical_replay');assert.equal(m.workbench.unadmittedResearchPublished,false);
 assert.match(m.workbench.id,/^[a-f0-9]{64}$/);assert.equal(Object.keys(m.workbench.files).length,20);
 const paths=['index.html','watchdog.html','cityos/index.html',...Object.keys(m.workbench.files).map(p=>'workbench/'+m.workbench.id+'/'+p)];
 for(const p of paths){const h=m.files[p];assert.match(h,/^[a-f0-9]{64}$/);assert.equal(digest(await get(p)),h,p);report.checkedAssets++;}
 for(const width of [360,768,1440]){
  const ctx=await browser.newContext({viewport:{width,height:900}}),page=await ctx.newPage();
  page.on('pageerror',e=>report.errors.push(e.message));
  const requests=[];await page.route('**/*',route=>{const u=new URL(route.request().url());if(u.origin!=='https://jeremyhennessy.github.io'||!u.pathname.startsWith('/HalifaxData/'))return route.abort();requests.push(u.pathname);return route.continue();});
  try{
   await page.goto(BASE,{timeout:30000});await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='briefing');assert.ok(page.url().startsWith(BASE+'cityos/'));
   assert.match(await page.locator('#content').innerText(),/71% \/ 85%/);assert.equal(await page.locator('.status').isVisible(),true);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));await page.screenshot({path:out+'/briefing-'+width+'.png',fullPage:true});report.routes.push({width,route:'default cityos briefing',passed:true});
   await page.goto(BASE+'cityos/#/policy');await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='policy');
   await page.getByText('Browser scenario engine available; exact retained context checked.').waitFor();
   await page.getByRole('button',{name:'Load explicit synthetic assumptions'}).click();
   await page.getByRole('button',{name:'Evaluate government cycle'}).click();
   await page.getByText('Browser scenario arithmetic completed. No canonical history or adoption.').waitFor();
   assert.match(await page.locator('#content').innerText(),/Prospective evaluation protocol/);assert.match(await page.locator('#content').innerText(),/Unknown/);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));report.routes.push({width,route:'public policy arithmetic',passed:true});
   assert.ok(!requests.some(p=>p.includes('/cityos/api/')),'Unexpected hosted private/local API request');
   await page.getByRole('link',{name:'Original public evidence desk'}).click();await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='#/');assert.ok(page.url().includes('/watchdog.html#/'));report.routes.push({width,route:'legacy explicit entry',passed:true});
   await page.goto(BASE+'#/money');await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='#/money');report.routes.push({width,route:'legacy bookmarked route',passed:true});
  }finally{await ctx.close();}
 }
 assert.equal(report.errors.length,0);
 const last=await get('release.json?smoke='+EXPECTED,2000000);assert.equal(digest(last),digest(raw),'Manifest changed during smoke');
 report.manifestSha256=digest(raw);report.workbenchId=m.workbench.id;report.sameManifestAtEnd=true;report.passed=true;
 console.log('CITYOS_LIVE_SMOKE',JSON.stringify(report));
}finally{report.finishedAt=new Date().toISOString();await fs.writeFile(out+'/report.json',JSON.stringify(report,null,2));await browser.close();}
