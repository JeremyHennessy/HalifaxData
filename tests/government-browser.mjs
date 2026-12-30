import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {createServer} from 'node:http';

// Serve only the isolated research preview and the exact public evidence it consumes.
const paths=['government/index.html','government/style.css','government/command.js','government/model.js','government/source-map.json','government/authority.json','government/treasury.js','government/operations.js','government/operations-model.js','government/procurement.js','government/procurement-model.js','government/funding-model.js','government/funding.js','government/utility-approval.js','government/utility-approval-model.js','app/water-approvals.js','app/transfers.js','app/budget-tables.js','app/hrm-audits.js','app/water-projects.js','app/municipal.js','app/municipal-capital.js','app/transit-finance.js','app/hrm-winter.js','app/hrm-facilities.js','app/hrm-capital.js','app/transit.js','app/source-references.js','app/tenders.js','app/model.js'];
for(const id of ['source-references','hrm-facilities','hrm-capital','transit','municipal','municipal-capital','hrm-winter','hrm-audits','water-projects'])for(const name of ['records.json','publication-review.json'])paths.push('data/'+id+'/'+name);
for(const name of ['context.json','publication-review.json'])paths.push('data/transit-finance/'+name);
for(const name of ['tender-index.json','publication-review.json',...Array.from({length:34},(_,i)=>'tenders-'+String(i).padStart(3,'0')+'.json')])paths.push('data/tenders/'+name);
for(const name of ['records.json','publication-review.json','links.json','links-review.json'])paths.push('data/transfers/'+name);
for(const name of ['records.json','publication-review.json'])paths.push('data/budget-tables/'+name);
for(const name of ['m10687.json','m10687-review.json','m10687-v1.json','m10687-v1-review.json'])paths.push('data/water-projects/'+name);
for(const name of ['cowie.json','cowie-review.json','akerley.json','akerley-review.json'])paths.push('data/water-approvals/'+name);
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
   assert.match(await page.locator('#fiscal-status').innerText(),/11 historical HRM/);
   assert.equal(await page.locator('#fiscal-year option').count(),11);
   assert.equal(await page.locator('#fiscal-year').inputValue(),'2023-24');
   assert.equal(await page.locator('#fiscal-rows tr').count(),23);
   await page.locator('#fiscal-year').selectOption('2013-14');
   assert.equal(await page.locator('#fiscal-rows tr').count(),23);
   assert.equal(await page.locator('#capital-rows tr').count(),9);
   assert.equal(await page.locator('#transit-money-rows tr').count(),4);
   assert.equal(await page.locator('#winter-rows tr').count(),2);
   assert.match(await page.locator('#operating-check-status').innerText(),/15 exact zero residuals of 15 testable identities; 7 not testable/);
   assert.equal(await page.locator('#operating-checks tr').count(),11);
   assert.match(await page.locator('#audit-queue-status').innerText(),/14 of 32 reported completed; 18 reported incomplete/);
   assert.equal(await page.locator('#audit-group-rows tr').count(),3);
   assert.equal(await page.locator('#audit-question-rows tr').count(),18);
   assert.equal(await page.locator('#water-group-rows tr').count(),2);
   assert.match(await page.locator('#water-group-rows').innerText(),/29,270,322/);
   assert.match(await page.locator('#winter-rows').innerText(),/Not established/);
   assert.match(await page.locator('#treasury').innerText(),/Current financial position: not established/);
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
   assert.equal(await page.locator('#alternative-results article').count(),3);
   assert.match(await page.locator('[data-alternative=half_envelope]').innerText(),/25 assessments; 71 remaining/);
   assert.match(await page.locator('[data-alternative=no_additional_work]').innerText(),/0 assessments; 96 remaining/);
   assert.match(await page.locator('#result').innerText(),/blocked_pending_review/);
   await page.locator('#mode').selectOption('integrated');
   await page.locator('#simulate').click();
   assert.match(await page.locator('#result').innerText(),/blocked_pending_review/);
   assert.match(await page.locator('#procurement-status').innerText(),/^Not loaded/);
   assert.equal(await page.locator('#procurement-rows tr').count(),0);
   if(width!==768){
    await page.locator('#procurement-load').click();
    await page.waitForFunction(()=>!document.querySelector('#procurement-load').disabled,{},{timeout:60000});
    assert.match(await page.locator('#procurement-status').innerText(),/33,670 observations verified across 34/);
    assert.equal(await page.locator('#procurement-summary tr').count(),3);
    assert.match(await page.locator('#procurement-page').innerText(),/3,880 observations/);
    await page.locator('#procurement-label').selectOption('Halifax Regional Municipality');
    await page.locator('#procurement-year').selectOption('2026');
    assert.match(await page.locator('#procurement-page').innerText(),/209 observations/);
    assert.equal(await page.locator('#procurement-rows tr').count(),25);
    await page.locator('#procurement-next').click();
    assert.match(await page.locator('#procurement-page').innerText(),/page 2 of 9/);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'procurement viewport overflow '+width);
    report.assertions.push('Government procurement '+width+': exact label/year/pagination and complete retained snapshot');
   }
   assert.match(await page.locator('#funding-status').innerText(),/^Not loaded/);
   if(width!==768){
    await page.locator('#funding-load').click();
    await page.waitForFunction(()=>!document.querySelector('#funding-load').disabled,{},{timeout:60000});
    assert.match(await page.locator('#funding-status').innerText(),/358 retained federal source slots verified/);
    assert.equal(await page.locator('#funding-primary tr').count(),12);
    assert.equal(await page.locator('#funding-other tr').count(),12);
    assert.equal(await page.locator('#funding-links tr').count(),3);
    assert.match(await page.locator('#funding-other').innerText(),/Not established/);
    assert.match(await page.locator('#funding-links').innerText(),/3,464,825,000/);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'funding viewport overflow '+width);
    report.assertions.push('Government funding '+width+': exact separate accounting scopes and blank adjustment cells');
   }
   assert.match(await page.locator('#utility-approval-status').innerText(),/^Not loaded/);
   if(width!==768){
    await page.locator('#utility-approval-load').click();
    await page.waitForFunction(()=>!document.querySelector('#utility-approval-load').disabled,{},{timeout:60000});
    assert.match(await page.locator('#utility-approval-status').innerText(),/3 projects have verified retained decision context covering 4 matter references/);
    assert.equal(await page.locator('#utility-approval-rows tr').count(),6);
    assert.equal(await page.locator('#utility-approval-details details').count(),6);
    await page.locator('#utility-approval-details details').first().locator('summary').click();
    assert.match(await page.locator('#utility-approval-details details').first().innerText(),/8,710,000/);
    const utilityDetail=page.locator('#utility-approval-details details').first();
    assert.equal(await utilityDetail.locator('a[data-utility-source-id]').count(),4);
    assert.match(await utilityDetail.locator('a[data-utility-source-id="cowie-m09997"]').getAttribute('href'),/^https:\/\//);
    assert.match(await utilityDetail.innerText(),/Public Board Decision Letter 83194/);
    assert.match(await utilityDetail.innerText(),/Not established for this individual project/);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'utility approvals viewport overflow '+width);
    report.assertions.push('Government utility approval '+width+': stage-separated exact parent and retained contexts');
   }
   await page.screenshot({path:out+'/government-'+width+'.png',fullPage:true});
   await page.locator('#budget').fill('1e3');
   await page.locator('#simulate').click();
   assert.match(await page.locator('#result').innerText(),/CAD amount/);
   assert.equal(await page.locator('#alternative-results article').count(),0);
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
  const missingFinance=await open(768,page=>page.route('**/data/municipal/records.json',route=>route.fulfill({status:404,body:'missing historical data'})));
  assert.match(await missingFinance.locator('#fiscal-status').innerText(),/^Unavailable/);
  assert.equal(await missingFinance.locator('#fiscal-year').isDisabled(),true);
  assert.equal(await missingFinance.locator('#fiscal-rows tr').count(),0);
  assert.equal(await missingFinance.locator('#capital-rows tr').count(),9);
  assert.match(await missingFinance.locator('#operating-check-status').innerText(),/^Unavailable/);
  assert.equal(await missingFinance.locator('#operating-checks tr').count(),0);
  assert.equal(await missingFinance.locator('#audit-question-rows tr').count(),18);
  const missingWater=await open(768,page=>page.route('**/data/water-projects/records.json',route=>route.fulfill({status:404,body:'missing water'})));
  assert.match(await missingWater.locator('#water-closeout-status').innerText(),/^Unavailable/);
  assert.equal(await missingWater.locator('#water-group-rows tr').count(),0);
  assert.equal(await missingWater.locator('#operating-checks tr').count(),11);
  const alteredAudit=await open(768,page=>page.route('**/data/hrm-audits/records.json',async route=>{const response=await route.fetch();const body=await response.text();await route.fulfill({response,body:body+' '});}));
  assert.match(await alteredAudit.locator('#audit-queue-status').innerText(),/^Unavailable/);
  assert.equal(await alteredAudit.locator('#audit-question-rows tr').count(),0);
  assert.equal(await alteredAudit.locator('#water-group-rows tr').count(),2);
  const missingTender=await open(768,page=>page.route('**/data/tenders/tenders-033.json',route=>route.fulfill({status:404,body:'test missing shard'})));
  await missingTender.locator('#procurement-load').click();
  await missingTender.waitForFunction(()=>!document.querySelector('#procurement-load').disabled,{},{timeout:60000});
  assert.match(await missingTender.locator('#procurement-status').innerText(),/^Unavailable/);
  assert.equal(await missingTender.locator('#procurement-summary tr').count(),0);
  assert.equal(await missingTender.locator('#procurement-rows tr').count(),0);
  assert.equal(await missingTender.locator('#procurement-label').isDisabled(),true);
  assert.equal(await missingTender.locator('#audit-question-rows tr').count(),18);
  report.assertions.push('Government procurement: missing final shard rejects all partial results');
  const missingFunding=await open(768,page=>page.route('**/data/transfers/links-review.json',route=>route.fulfill({status:404,body:'test missing review'})));
  await missingFunding.locator('#funding-load').click();
  await missingFunding.waitForFunction(()=>!document.querySelector('#funding-load').disabled,{},{timeout:60000});
  assert.match(await missingFunding.locator('#funding-status').innerText(),/^Unavailable/);
  assert.equal(await missingFunding.locator('#funding-primary tr').count(),0);
  assert.equal(await missingFunding.locator('#funding-links tr').count(),0);
  assert.equal(await missingFunding.locator('#audit-question-rows tr').count(),18);
  report.assertions.push('Government funding: missing exact linked review rejects partial output');
  const missingApproval=await open(768,page=>page.route('**/data/water-approvals/cowie-review.json',route=>route.fulfill({status:404,body:'test missing review'})));
  await missingApproval.locator('#utility-approval-load').click();
  await missingApproval.waitForFunction(()=>!document.querySelector('#utility-approval-load').disabled,{},{timeout:60000});
  assert.match(await missingApproval.locator('#utility-approval-status').innerText(),/2 projects have verified retained decision context covering 2 matter references/);
  assert.match(await missingApproval.locator('#utility-approval-status').innerText(),/lower bounds/);
  assert.equal(await missingApproval.locator('#utility-approval-rows tr').count(),6);
  assert.match(await missingApproval.locator('#utility-approval-rows tr').first().innerText(),/Retained context unavailable/);
  assert.equal(await missingApproval.locator('#utility-approval-details details').first().locator('table').count(),0);
  assert.equal(await missingApproval.locator('#utility-approval-details details').first().locator('a[data-utility-source-id]').count(),1);
  report.assertions.push('Government utility approvals: missing context retains exact staff observations');
  report.assertions.push('Government preview: missing evidence does not become zero; altered source status rejected before display; independent historical Treasury panels and alternatives');
 }finally{
  for(const context of contexts)await context.close();
  await new Promise(resolve=>server.close(resolve));
 }
}
