import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {createServer} from 'node:http';

// Serve only the isolated research preview and the exact public evidence it consumes.
const paths=['government/index.html','government/style.css','government/command.js','government/model.js','government/source-map.json','government/authority.json','app/hrm-facilities.js','app/hrm-capital.js','app/transit.js','app/source-references.js','app/tenders.js','app/model.js'];
for(const id of ['source-references','hrm-facilities','hrm-capital','transit'])for(const name of ['records.json','publication-review.json'])paths.push('data/'+id+'/'+name);
const allowed=new Set(paths);
const mime={html:'text/html; charset=utf-8',css:'text/css; charset=utf-8',js:'text/javascript; charset=utf-8',json:'application/json'};
export async function governmentJourneys(browser,out,report){
 const server=createServer(async(req,res)=>{
  try{
   let path=new URL(req.url,'http://127.0.0.1').pathname.slice(1);
   if(path==='government/')path='government/index.html';
   if(req.method!=='GET'||!allowed.has(path)){res.writeHead(404);res.end();return;}
   const bytes=await fs.readFile(new URL('../'+path,import.meta.url));
   res.writeHead(200,{'Content-Type':mime[path.split('.').at(-1)],'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});res.end(bytes);
  }catch(e){res.writeHead(500);res.end();}
 });
 await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve);});
 const root='http://127.0.0.1:'+server.address().port;
 const contexts=[];
 const open=async(width,configure)=>{
  const context=await browser.newContext({viewport:{width,height:900}});contexts.push(context);
  const page=await context.newPage();page.on('pageerror',e=>report.errors.push('government: '+e.message));
  await page.route('**/*',route=>new URL(route.request().url()).origin===root?route.continue():route.abort());
  if(configure)await configure(page);
  await page.goto(root+'/government/');
  await page.waitForFunction(()=>document.querySelector('#state')?.textContent!=='Loading retained evidence…');
  return page;
 };
 try{
  for(const width of [360,768,1440]){
   const page=await open(width);
   assert.match(await page.locator('#state').innerText(),/^Historical evidence integrity checks passed/);
   assert.deepEqual(await page.locator('#facts strong').allTextContents(),['96','71% vs 85%','12 projects']);
   assert.equal(await page.locator('#sources tr').count(),139);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'government viewport overflow '+width);
   await page.locator('#search').fill('SI001');
   assert.equal(await page.locator('#sources tr').count(),1);
   assert.match(await page.locator('#sources').innerText(),/paused after an unsuccessful access check/);
   await page.locator('#department').selectOption('mobility');
   assert.equal(await page.locator('#sources tr').count(),0);
   await page.locator('#search').fill('');
   assert.ok(await page.locator('#sources tr').count()>0);
   await page.locator('#department').selectOption('');
   assert.equal(await page.locator('#sources tr').count(),139);
   await page.locator('#simulate').click();
   assert.match(await page.locator('#result').innerText(),/50 assessments, 46 remaining/);
   assert.match(await page.locator('#result').innerText(),/blocked_pending_review/);
   await page.locator('#mode').selectOption('integrated');
   await page.locator('#simulate').click();
   assert.match(await page.locator('#result').innerText(),/blocked_pending_review/);
   await page.screenshot({path:out+'/government-'+width+'.png',fullPage:true});
   await page.locator('#budget').fill('1e3');
   await page.locator('#simulate').click();
   assert.match(await page.locator('#result').innerText(),/CAD amount/);
   assert.equal((await page.request.get(root+'/package.json')).status(),404);
   report.assertions.push('Government preview '+width+': admitted historical facts, filters, bounded calculation, two fail-closed modes, invalid input, allowlist and responsive width');
  }
  const partial=await open(768,page=>page.route('**/data/hrm-facilities/records.json',route=>route.fulfill({status:404,body:'test failure'})));
  assert.match(await partial.locator('#state').innerText(),/^Partial historical evidence/);
  assert.deepEqual(await partial.locator('#facts strong').allTextContents(),['Unavailable','71% vs 85%','12 projects']);
  assert.equal(await partial.locator('#simulate').isDisabled(),true);
  const mismatch=await open(768,page=>page.route('**/government/source-map.json',async route=>{
   const response=await route.fetch();const json=await response.json();
   json.mapping[0].coverageAtFrozenCheckpoint.reviewedSubset=true;
   await route.fulfill({response,json});
  }));
  assert.match(await mismatch.locator('#state').innerText(),/Preview unavailable: Reference identity mismatch/);
  assert.equal(await mismatch.locator('#facts article').count(),0);
  assert.equal(await mismatch.locator('#simulate').isDisabled(),true);
  report.assertions.push('Government preview: missing evidence does not become zero; altered source status rejected before display');
 }finally{
  for(const context of contexts)await context.close();
  await new Promise(resolve=>server.close(resolve));
 }
}
