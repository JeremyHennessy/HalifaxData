import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
export async function cityosJourneys(browser,out,report){
 const proc=spawn('python3',['-m','cityos.local_server','--port','0'],{stdio:['ignore','pipe','pipe']});
 const port=await new Promise((resolve,reject)=>{let buf='';const t=setTimeout(()=>reject(Error('Local cityos bridge startup timeout')),20000);proc.on('exit',code=>{clearTimeout(t);reject(Error('Local bridge stopped '+code));});proc.stdout.on('data',chunk=>{buf+=chunk;const m=buf.match(/CITYOS_READY (\d+)/);if(m){clearTimeout(t);resolve(m[1]);}});proc.stderr.on('data',chunk=>{if(buf.length<5000)buf+=chunk;});});
 const origin='http://127.0.0.1:'+port,base=origin+'/cityos/';const contexts=[];
 async function open(width,config){
  const context=await browser.newContext({viewport:{width,height:900}});contexts.push(context);const page=await context.newPage();page.on('pageerror',e=>report.errors.push('cityos: '+e.message));await page.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());if(config)await config(page);await page.goto(base);await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='briefing');return page;
 }
 async function nav(page,route){await page.goto(base+'#/'+route);await page.waitForFunction(key=>document.querySelector('main')?.dataset.route===key,route.split('/')[0].split('?')[0]);}
 try{
  for(const width of [360,768,1440]){
   const page=await open(width);assert.match(await page.locator('#content').innerText(),/96/);assert.match(await page.locator('#content').innerText(),/71% \/ 85%/);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));assert.equal(await page.locator('.status').isVisible(),true);assert.equal(await page.locator('#navigation a').count(),8);assert.ok(await page.evaluate(()=>document.querySelector('#navigation').scrollWidth<=document.querySelector('#navigation').clientWidth+1));await page.screenshot({path:out+'/cityos-briefing-'+width+'.png',fullPage:true});
   await nav(page,'territory');assert.equal(await page.locator('.districts button').count(),16);await page.locator('.districts button').nth(10).click();assert.match(await page.locator('#content').innerText(),/District 11 · evidence status/);assert.match(await page.locator('#content').innerText(),/Geometry unavailable/i);
   await nav(page,'services');assert.equal(await page.locator('.bar-row').count(),7);assert.match(await page.locator('#content').innerText(),/Departmental responsibility index/);
   await nav(page,'money');await page.locator('#finance-year').selectOption('2023-24');assert.equal(await page.locator('#content table').nth(1).locator('tbody tr').count(),23);
   await nav(page,'evidence/hrm-audits?section=records');await page.locator('#record-filter').fill('Incomplete');assert.match(await page.locator('.pagebar').innerText(),/18 records/);await page.getByRole('button',{name:'Inspect',exact:true}).first().click();await page.waitForFunction(()=>document.querySelector('#inspector-content')?.textContent.includes('Artifact SHA-256'));assert.match(await page.locator('#inspector-content').innerText(),/Reviewed historical evidence/i);await page.screenshot({path:out+'/cityos-inspector-'+width+'.png',fullPage:true});await page.locator('#close-inspector').click();
   await nav(page,'policy');await page.getByRole('button',{name:'Load synthetic example',exact:true}).click();await page.getByRole('button',{name:'Compare alternatives',exact:true}).click();assert.match(await page.locator('#content').innerText(),/50/);
   if(width===1440){
    await page.getByRole('button',{name:'Load explicit synthetic assumptions'}).click();await page.getByRole('button',{name:'Evaluate government cycle'}).click();await page.getByText('Read-only engine evaluation completed. No history write or adoption.').waitFor({timeout:60000});
    assert.match(await page.locator('#content').innerText(),/Prospective evaluation protocol/);assert.match(await page.locator('#content').innerText(),/Unknown/);await page.screenshot({path:out+'/cityos-policy-'+width+'.png',fullPage:true});
    await nav(page,'delivery');await page.getByRole('button',{name:'Verify utility approval trace'}).click();await page.getByText(/3 of 6 selected projects have verified retained decision context covering 4 of 10/).waitFor();await page.getByRole('button',{name:'Trace selected supplier'}).click();await page.getByText(/exact source-row associations/).waitFor({timeout:60000});assert.match(await page.locator('#content').innerText(),/Exact publisher-supplied supplier label/);
    await nav(page,'money');await page.getByRole('button',{name:'Replay matched funding windows'}).click();await page.getByText('Historical evidence dossier checked. No actual payment or action established.').waitFor();assert.match(await page.locator('#content').innerText(),/Difference from prior window/);
    await page.getByRole('button',{name:'Verify approval and budget context'}).click();await page.getByText('Supplemental appropriation · 2026-335 / clause k').waitFor();
    await nav(page,'evidence/hrm-audits?section=records');await page.getByRole('button',{name:'Inspect',exact:true}).first().click();await page.getByRole('button',{name:'Export verified record'}).waitFor();const download=page.waitForEvent('download');await page.getByRole('button',{name:'Export verified record'}).click();const item=await download;assert.equal(item.suggestedFilename(),'halifax-retained-evidence.json');await page.keyboard.press('Escape');assert.equal(await page.locator('#inspector').isVisible(),false);
    report.assertions.push('CityOS native approval/utility/supplier lifecycle, matched transfer report, exact record export and Escape focus');
    await nav(page,'investigate?scope=tenders');await page.locator('#investigation-publisher').selectOption('Halifax Water');await page.getByRole('button',{name:'Search retained records'}).click();await page.getByText(/661 matching record-section occurrences across 33,670/).waitFor({timeout:60000});assert.match(await page.locator('.pagebar').innerText(),/661 matching occurrences/);await page.screenshot({path:out+'/cityos-investigation-'+width+'.png',fullPage:true});
   }
   await nav(page,'assurance');assert.match(await page.locator('#content').innerText(),/139 frozen original references/);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   assert.equal((await page.request.get(origin+'/package.json')).status(),404);assert.equal((await page.request.get(origin+'/cityos/local_server.py')).status(),404);
   report.assertions.push('CityOS '+width+': new task navigation, retained evidence, inspector, financial rows, district unknowns, scenario and responsive scope');
  }
  const failed=await open(768,page=>page.route('**/data/hrm-facilities/records.json',route=>route.fulfill({status:404,body:'missing evidence'})));assert.match(await failed.locator('#content').innerText(),/unavailable/);await nav(failed,'policy');assert.equal(await failed.getByRole('button',{name:'Compare alternatives'}).isDisabled(),true);
  report.assertions.push('CityOS missing evidence: blocked model, no zero imputation');
 }finally{for(const c of contexts)await c.close();proc.kill();}
}
