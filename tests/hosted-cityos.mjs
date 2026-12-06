// Real, read-only hosted verification. Reuse the exact prepublication CityOS
// journeys; do not introduce a less demanding mock, fixture or source request.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {chromium} from '@playwright/test';
import {publishedCityosJourneys} from './cityos-public-browser.mjs';
import {loadHostedManifest,hostedTarget} from './hosted-release-identity.mjs';
const out='artifacts/live-cityos';
await fs.mkdir(out,{recursive:true});
const report={schemaVersion:'hosted-cityos-browser-verification-v1',site:null,expectedCommit:process.env.EXPECTED_SHA??null,workbenchId:null,startedAt:new Date().toISOString(),assertions:[],errors:[],status:'incomplete'};
let browser;
try{
 const base=hostedTarget(process.env.SITE_URL,process.env.EXPECTED_SHA);report.site=base;
 const first=await loadHostedManifest(base,report.expectedCommit);report.workbenchId=first.workbench.id;
 browser=await chromium.launch({headless:true});
 await publishedCityosJourneys(browser,out,report,base,{expectedCommit:report.expectedCommit});
 assert.deepEqual(report.errors,[]);
 // Require positive evidence from each width; a returned/empty test suite
 // must not yield a successful operational receipt.
 for(const width of [360,768,1440]){
  assert.ok(report.assertions.some(x=>typeof x==='string'&&x.startsWith('Published CityOS '+width+':')));
  assert.ok(report.assertions.some(x=>typeof x==='string'&&x.startsWith('Published department operations '+width+':')));
  assert.ok(report.assertions.some(x=>typeof x==='string'&&x.startsWith('Published executed government history '+width+':')));
  assert.ok(report.assertions.some(x=>typeof x==='string'&&x.startsWith('Published experimental Treasury '+width+':')));
  assert.ok(report.assertions.includes('Experimental Treasury complete date endpoints and narrow layout '+width));
  assert.ok(report.assertions.includes('Historical capital estimating follow-up preserves uncertainty '+width));
  assert.ok(report.assertions.some(x=>typeof x==='string'&&x.startsWith('Published evidence check-ins '+width+':')));
  assert.ok(report.assertions.includes('Published third scheduled offline check-in and subsequent source-status history '+width));
 }
 assert.ok(report.assertions.includes('December 5 cutoff withholds December 6 journal receipt without dropping earlier scheduled evidence'));
 assert.ok(report.assertions.includes('Published policy cutoff cancellation: aborted obsolete render cannot append duplicate panels'),'Hosted cancellation regression must execute');
 const last=await loadHostedManifest(base,report.expectedCommit);
 assert.deepEqual(last,first,'Hosted manifest changed during browser verification');
 report.status='verified';
 console.log('Hosted CityOS interactive journeys verified:',report.expectedCommit,report.workbenchId,report.assertions.length);
}catch(error){
 report.status='failed';report.failure=String(error.message??error);
 throw error;
}finally{
 report.finishedAt=new Date().toISOString();
 if(browser)await browser.close();
 await fs.writeFile(out+'/report.json',JSON.stringify(report,null,2)+'\n');
}
