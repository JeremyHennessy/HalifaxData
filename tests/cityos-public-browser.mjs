import assert from 'node:assert/strict';
export async function publishedCityosJourneys(browser,out,report,root,{expectedCommit}={}){
 const base=root.replace(/\/$/,'')+'/',origin=new URL(base).origin;
 const manifestResponse=await fetch(base+'release.json',{cache:'no-store',redirect:'error',signal:AbortSignal.timeout(20000)});
 assert.equal(manifestResponse.status,200);const manifest=await manifestResponse.json();
 if(expectedCommit!==undefined){assert.match(expectedCommit,/^[a-f0-9]{40}$/);assert.equal(manifest.sourceCommitSha,expectedCommit,'Exact release identity required');}
 assert.equal(manifest.workbench.runtime,'public_static_browser_cycle_with_local_canonical_replay');
 assert.equal(manifest.workbench.unadmittedResearchPublished,false);
 const codePath='workbench/'+manifest.workbench.id+'/';
 const sha=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),n=>n.toString(16).padStart(2,'0')).join('');
 for(const [p,h] of Object.entries(manifest.workbench.files)){
  const r=await fetch(base+codePath+p);assert.equal(r.status,200);assert.equal(await sha(await r.arrayBuffer()),h);assert.equal(manifest.files[codePath+p],h);
 }
 assert.ok(Array.isArray(manifest.workbenchReleases));
 assert.ok(manifest.workbenchReleases.length>=1&&manifest.workbenchReleases.length<=7);
 assert.deepEqual(manifest.workbenchReleases[0],{id:manifest.workbench.id,files:manifest.workbench.files});
 const retainedIds=new Set();
 for(const entry of manifest.workbenchReleases){
  assert.match(entry.id,/^[a-f0-9]{64}$/);assert.ok(!retainedIds.has(entry.id));retainedIds.add(entry.id);
  const canonical=JSON.stringify(Object.fromEntries(Object.entries(entry.files).sort(([a],[b])=>a<b?-1:a>b?1:0)));
  assert.equal(await sha(new TextEncoder().encode(canonical)),entry.id);
  if(entry.id===manifest.workbench.id)continue;
  for(const [p,h] of Object.entries(entry.files)){
   const path='workbench/'+entry.id+'/'+p;
   assert.equal(manifest.files[path],h);const r=await fetch(base+path);assert.equal(r.status,200);assert.equal(await sha(await r.arrayBuffer()),h);
  }
 }
 assert.equal(manifest.files['watchdog.html'],await sha(await (await fetch(base+'watchdog.html')).arrayBuffer()));
 for(const path of ['government/research/20261201/provincial-profile.json','government/source-map.json','government/evidence_intake.py','cityos/local_server.py','cityos/serve-paths.json','government/evidence/operating-world-20261202/manifest.json','government/evidence/operating-world-20261202/periods/000001.json','government/evidence/boc-overnight-2025/journal/raw/88259545ffc1011a20680d98ce294e9b63783c280cc736ca9ea4ab94ba3196ab.json'])assert.equal((await fetch(base+path)).status,404,path);
 for(const width of [360,768,1440]){
  const c=await browser.newContext({viewport:{width,height:900},acceptDownloads:true});const page=await c.newPage();
  const requested=[];page.on('pageerror',e=>report.errors.push('published CityOS: '+e.message));
  await page.route('**/*',route=>{const url=new URL(route.request().url());requested.push(url.pathname);return url.origin===origin?route.continue():route.abort();});
  try{
   await page.goto(base);await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='briefing');assert.ok(page.url().startsWith(base+'cityos/'));
   assert.ok(requested.includes(new URL(base+codePath+'cityos/main.js').pathname),'Browser must execute the current manifest workbench, not a retained older bundle');
   await page.locator('#agenda-tier').waitFor();assert.match(await page.locator('#content').innerText(),/Government operating agenda/);
   assert.ok(await page.getByRole('heading',{name:'City Command Centre',exact:true}).isVisible());
   const developments=page.locator('#command-evidence-developments');assert.match(await developments.innerText(),/Latest archived check-in #8/);assert.match(await developments.innerText(),/701 → 707/);assert.match(await developments.innerText(),/New source requests\s+0/);assert.match(await developments.innerText(),/New observations admitted\s+0/);assert.match(await developments.innerText(),/0 archived schedule-triggered check-in/);assert.match(await developments.innerText(),/Source status\s+Changed/);
   const perspective=page.locator('#command-perspective'),overview=page.locator('#command-perspective-content');
   assert.equal(await perspective.inputValue(),'real');assert.match(await overview.innerText(),/516,822/);assert.match(await overview.innerText(),/10,716/);assert.match(await overview.innerText(),/not completed housing stock/);assert.match(await overview.innerText(),/31\.4%/);assert.match(await overview.innerText(),/19\.9%/);assert.match(await overview.innerText(),/1,078/);assert.match(await overview.innerText(),/Minimum people enumerated on 2026-10-14/);
   await perspective.selectOption('ai');assert.match(await overview.innerText(),/1,946,500/);assert.match(await overview.innerText(),/Hypothetical allocation/);assert.equal(await overview.getByText('10,716',{exact:true}).count(),0);assert.equal(await overview.getByText('1,078',{exact:true}).count(),0);
   await perspective.selectOption('compare');assert.match(await overview.innerText(),/10,716/);assert.match(await overview.innerText(),/1,946,500/);assert.match(await overview.innerText(),/no numerical difference or policy effect is calculated/);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await perspective.selectOption('real');assert.equal(await page.locator('#command-execution').isVisible(),false);await perspective.selectOption('compare');report.assertions.push('Command centre real, AI and non-comparable context summary '+width);
   assert.match(await page.locator('#content').innerText(),/Reassess housing and service evidence against demographic history/);
   await page.locator('#agenda-tier').selectOption('1');assert.equal(await page.getByText('Establish housing supply, need and affordability',{exact:true}).count(),1);
   assert.equal(await page.getByText('Review financing sensitivity using historical national context',{exact:true}).count(),0);
   await page.locator('#agenda-tier').selectOption('all');
   await page.getByText('Executed hypothetical government',{exact:true}).waitFor();
   const command=await page.locator('#command-execution').innerText();
   assert.match(command,/Retained simulated period 3 of 3/);
   assert.match(command,/1,946,500/);
   assert.match(command,/7,960 of 10,000 assumed observations/);
   assert.match(command,/Modeled eligible housing units remaining\s+45/);
   assert.match(command,/Current actual service outcomes remain unknown/);
   report.assertions.push('Command centre shows the exact latest retained simulated period and separate actual-unknown boundary');
   if(width===1440){const cutoff=page.locator('#cutoff'),original=await cutoff.inputValue();
    await cutoff.fill('2026-11-30');await page.locator('#agenda-tier').waitFor();assert.match(await developments.innerText(),/No archived evidence check-ins available at selected cutoff/);assert.doesNotMatch(await developments.innerText(),/701 → 707/);
    await page.getByText('Establish housing supply, need and affordability',{exact:true}).waitFor();
    assert.equal(await page.getByText('Reassess housing and service evidence against demographic history',{exact:true}).count(),0);
    await cutoff.fill(original);await page.getByText('Reassess housing and service evidence against demographic history',{exact:true}).waitFor();
   }
   report.assertions.push('Published evidence agenda '+width+': historical availability, filter, actual/synthetic boundary');
   assert.match(await page.locator('#content').innerText(),/71% \/ 85%/);assert.equal(await page.locator('.status').isVisible(),true);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));await page.screenshot({path:out+'/published-cityos-'+width+'.png',fullPage:true});
   const nav=async p=>{await page.goto(base+'cityos/#/'+p);await page.waitForFunction(k=>document.querySelector('main')?.dataset.route===k,p.split('?')[0].split('/')[0]);};
   await nav('services');await page.locator('#department-responsibility-index > details').first().waitFor();assert.equal(await page.locator('#department-responsibility-index > details').count(),14);
   await page.locator('#department-operation').waitFor();assert.equal(await page.locator('#department-operation option').count(),14);
   await page.locator('#department-operation').selectOption('planning');await page.locator('#department-period').selectOption('2');
   assert.match(await page.locator('#content').innerText(),/10,716/);assert.match(await page.locator('#content').innerText(),/At least 2,630/);assert.match(await page.locator('#content').innerText(),/More than 60,000/);assert.equal(await page.getByText('Exact housing programme provenance',{exact:true}).count(),1);
   assert.equal(await perspective.inputValue(),'compare');
   await perspective.selectOption('real');assert.equal(await page.locator('#department-period').isVisible(),false);assert.match(await page.locator('#content').innerText(),/10,716/);assert.doesNotMatch(await page.locator('#content').innerText(),/15 supported housing completions/);
   await perspective.selectOption('ai');assert.ok(await page.locator('#department-period').isVisible());assert.doesNotMatch(await page.locator('#content').innerText(),/10,716/);assert.ok(await page.getByText('15 supported housing completions',{exact:true}).isVisible());
   await perspective.selectOption('compare');assert.ok(await page.getByText('15 supported housing completions',{exact:true}).isVisible());report.assertions.push('Shared perspective filters actual and hypothetical Services panels '+width);
   assert.match(await page.locator('#content').innerText(),/Conditional housing support, not actual housing construction/);
   await page.locator('#department-operation').selectOption('mobility');
   assert.ok(await page.getByRole('heading',{name:'Actual evidence versus experimental service state',exact:true}).isVisible());
   assert.match(await page.locator('#content').innerText(),/71% · 2024\/25 annual reported on-time performance/);
   assert.match(await page.locator('#content').innerText(),/of 10,000 assumed observations/);
   assert.match(await page.locator('#content').innerText(),/No actual-versus-simulated improvement is calculated/);
   await page.locator('#department-operation').selectOption('works');
   assert.match(await page.locator('#content').innerText(),/96 buildings · historical never-assessed group/);
   assert.match(await page.locator('#content').innerText(),/modeled buildings remaining/);
   await page.getByRole('heading',{name:'Historical winter operations',exact:true}).waitFor();
   assert.match(await page.locator('#content').innerText(),/29\.4 million/);assert.match(await page.locator('#content').innerText(),/30\.4 million/);assert.match(await page.locator('#content').innerText(),/Morning Report\s+Streets Only\s+Daily\s+59\s+60/);assert.match(await page.locator('#content').innerText(),/no combined rate or extrapolation is calculated/);
   await perspective.selectOption('ai');assert.equal(await page.getByRole('heading',{name:'Historical winter operations',exact:true}).isVisible(),false);await perspective.selectOption('real');assert.ok(await page.getByRole('heading',{name:'Historical winter operations',exact:true}).isVisible());await perspective.selectOption('compare');
   await nav('services?department=works');assert.equal(await page.locator('#department-operation').inputValue(),'works');assert.ok(await page.getByRole('heading',{name:'Historical winter operations',exact:true}).isVisible());report.assertions.push('Public Works historical winter costs and contractor samples retain scope, mode and deep link '+width);
   report.assertions.push('Actual and simulated service states separately identified with historical source and no unqualified improvement');
   await page.locator('#department-operation').selectOption('mobility');const transitFinance=page.locator('#transit-department-finance');await transitFinance.getByText(/2024\/25 reported overall revenue/).waitFor();assert.match(await transitFinance.innerText(),/\$36,814,993 versus \$36,260,800 planned/);assert.match(await transitFinance.innerText(),/1 source dollar above/);assert.match(await transitFinance.innerText(),/\$6\.23\s+\$6\.72/);assert.match(await transitFinance.innerText(),/Currency code and accounting basis unverified/);await perspective.selectOption('ai');assert.equal(await transitFinance.isVisible(),false);await perspective.selectOption('compare');assert.ok(await transitFinance.isVisible());report.assertions.push('Transit reported revenue, costs and one-dollar difference remain separate from simulation '+width);
   await page.locator('#department-operation').selectOption('economy');assert.match(await page.locator('#content').innerText(),/Historical airport traffic/);assert.match(await page.locator('#content').innerText(),/4,140,668/);
   await nav('services?department=wellbeing');await page.waitForFunction(()=>document.querySelector('#department-operation')?.value==='wellbeing');await page.getByRole('heading',{name:'Reported community well-being',exact:true}).waitFor();assert.equal(await page.locator('#department-operation').inputValue(),'wellbeing');
   const wellbeing=page.getByRole('heading',{name:'Reported community well-being',exact:true});assert.ok(await wellbeing.isVisible());assert.match(await page.locator('#content').innerText(),/19\.9%/);assert.match(await page.locator('#content').innerText(),/6\.4 \/ 10/);assert.match(await page.locator('#content').innerText(),/not population-wide prevalence/);
   await perspective.selectOption('ai');assert.equal(await wellbeing.isVisible(),false);await perspective.selectOption('real');assert.ok(await wellbeing.isVisible());await perspective.selectOption('compare');
   await nav('services?department=planning');await page.waitForFunction(()=>document.querySelector('#department-operation')?.value==='planning');await page.getByRole('heading',{name:'Reported rental affordability',exact:true}).waitFor();assert.equal(await page.locator('#department-operation').inputValue(),'planning');assert.match(await page.locator('#content').innerText(),/31\.4%/);assert.match(await page.locator('#content').innerText(),/not the proportion of households in housing need/);report.assertions.push('Historical survey and affordability context, exact scope and shared perspectives '+width);
   const counts=page.getByRole('heading',{name:'Historical homelessness counts',exact:true});await counts.waitFor();assert.match(await page.locator('#content').innerText(),/2022\s+Exact date unknown\s+586/);assert.match(await page.locator('#content').innerText(),/2024\s+2024-11-25\s+1,132/);assert.match(await page.locator('#content').innerText(),/2025\s+2025-10-15\s+1,150/);assert.match(await page.locator('#content').innerText(),/2026\s+2026-10-14\s+1,078/);assert.match(await page.locator('#content').innerText(),/Minimum single-night counts/);await perspective.selectOption('ai');assert.equal(await counts.isVisible(),false);await perspective.selectOption('compare');assert.ok(await counts.isVisible());report.assertions.push('Historical HRM point-in-time counts, dated scope and perspective isolation '+width);
   await page.locator('#department-operation').selectOption('culture');assert.match(await page.locator('#content').innerText(),/Historical library service activity/);assert.match(await page.locator('#content').innerText(),/2,824,502/);
   report.assertions.push('Historical library source counts and distinct actual/synthetic scope in Culture department');
   await page.locator('#department-operation').selectOption('treasury');assert.ok(await page.getByText('Annual assumed envelope',{exact:true}).isVisible());
   await page.locator('#department-operation').selectOption('audit');assert.ok(await page.getByText('Budget and resources conserved',{exact:true}).isVisible());
   await page.locator('#department-operation').selectOption('planning');
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   if(width===1440){const cutoff=page.locator('#cutoff'),original=await cutoff.inputValue();
    await cutoff.fill('2026-11-30');await page.getByText('Executed synthetic department history unavailable at selected cutoff.',{exact:true}).waitFor();
    assert.equal(await page.locator('#department-period').isDisabled(),true);
    await cutoff.fill(original);await page.getByText('Executed synthetic program',{exact:true}).waitFor();
   }
   await page.screenshot({path:out+'/published-cityos-departments-'+width+'.png',fullPage:true});
   report.assertions.push('Published department operations '+width+': 14 functions, period filter, conserved allocations, historical cutoff and actual/synthetic separation');
   await nav('assurance');assert.match(await page.locator('#content').innerText(),/action_specific_review_required/);assert.match(await page.locator('#content').innerText(),/Qualified Statistics Canada capture: 5 annual estimates/);assert.match(await page.locator('#content').innerText(),/legacy holds preserved/);assert.match(await page.locator('#content').innerText(),/Held after 1 request; 0 admitted observations/);assert.match(await page.locator('#content').innerText(),/Exact cause unknown. No automatic retry/);assert.match(await page.locator('#content').innerText(),/Held after HTTP 200; 351,878 response bytes; 0 admitted observations/);assert.match(await page.locator('#content').innerText(),/Qualified Bank of Canada capture: 258/);assert.match(await page.locator('#content').innerText(),/Held after HTTP 403 on the Census Profile landing page; archive not requested; 0 admitted housing observations/);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   const oversight=page.locator('#municipal-audit-followup');await oversight.getByText('October 2026 follow-up of three 2024 HRM audits: 14 of 32 recommendations reported completed (44%).',{exact:true}).waitFor();
   assert.match(await oversight.innerText(),/Diversity and Inclusion\s+8\s+7\s+1\s+88%/);assert.match(await oversight.innerText(),/Enterprise Risk Management\s+14\s+4\s+10\s+29%/);assert.match(await oversight.innerText(),/Management of Business Continuity\s+10\s+3\s+7\s+30%/);assert.match(await oversight.innerText(),/70% implemented after 18 months; reported target 80%/);assert.match(await oversight.innerText(),/different cohort/);
   report.assertions.push('Historical municipal oversight separates selected audit cohorts from annual target '+width);
   await page.screenshot({path:out+'/published-cityos-assurance-'+width+'.png',fullPage:true});
   await page.locator('#evidence-checkin').waitFor();
   await page.locator('#evidence-checkin').selectOption('8');assert.match(await page.locator('#evidence-checkin-detail').innerText(),/707/);assert.match(await page.locator('#evidence-checkin-detail').innerText(),/Retained evidence changed/i);
   await page.locator('#evidence-checkin').selectOption('7');assert.match(await page.locator('#evidence-checkin-detail').innerText(),/701/);assert.match(await page.locator('#evidence-checkin-detail').innerText(),/Retained evidence changed/i);
   await page.locator('#evidence-checkin').selectOption('6');assert.match(await page.locator('#evidence-checkin-detail').innerText(),/694/);assert.match(await page.locator('#evidence-checkin-detail').innerText(),/No retained evidence or source status change/i);
   await page.locator('#evidence-checkin').selectOption('4');assert.match(await page.locator('#evidence-checkin-detail').innerText(),/Retained evidence changed/i);
    await page.locator('#evidence-checkin').selectOption('2');assert.match(await page.locator('#evidence-checkin-detail').innerText(),/No retained evidence or source status change/i);
   await page.locator('#evidence-checkin').selectOption('1');
   assert.match(await page.locator('#evidence-checkin-detail').innerText(),/Initial retained evidence checkpoint/);
   assert.match(await page.locator('#evidence-checkin-detail').innerText(),/673/);
   assert.match(await page.locator('#evidence-checkin-detail').innerText(),/push/);
   const receipt=page.locator('#evidence-checkin-detail details');await receipt.locator('summary').click();
   assert.match(await receipt.innerText(),/46909061350/);await receipt.locator('summary').click();
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await page.screenshot({path:out+'/published-cityos-evidence-checkins-'+width+'.png',fullPage:true});
   report.assertions.push('Published evidence check-ins '+width+': actual archived workflow identity and operation boundary');
   report.assertions.push('Published Assurance '+width+': qualified population, retained labour hold and responsive layout');
   if(width===1440){
    const cutoff=page.locator('#cutoff'),original=await cutoff.inputValue();
    await cutoff.fill('2026-12-01');
    await page.getByText('Retained ECCC station source status unavailable at selected cutoff.',{exact:true}).waitFor();
    await page.getByText('No archived evidence check-ins available at selected cutoff.',{exact:true}).waitFor();assert.equal(await page.locator('#evidence-checkin').count(),0);
    assert.equal(await page.getByText('Exact held ECCC station attempt and provenance',{exact:true}).count(),0);
    assert.equal(await page.getByText('Exact held Census housing attempt and provenance',{exact:true}).count(),0);
    assert.equal(await page.getByText('Exact held federal HRM grant attempt and provenance',{exact:true}).count(),0);
    assert.equal(await page.getByText('Retained 2021 Census housing source status unavailable at selected cutoff.',{exact:true}).count(),1);
    assert.equal(await page.getByText('Qualified Bank of Canada history unavailable at selected cutoff.',{exact:true}).count(),1);
    assert.equal(await page.getByText('Qualified Bank of Canada attempt and provenance',{exact:true}).count(),0);
    assert.equal(await page.getByText('Exact held labour attempt and provenance',{exact:true}).count(),1);
    await cutoff.fill('2026-11-30');
    await page.getByText('Retained labour source status unavailable at selected cutoff.',{exact:true}).waitFor();
    assert.match(await page.locator('#content').innerText(),/Qualified population evidence unavailable at selected cutoff/);
    assert.equal(await page.getByText('Exact held labour attempt and provenance',{exact:true}).count(),0);
    assert.equal(await page.getByText('Ordered source dependency backlog and limits',{exact:true}).count(),0);
    assert.match(await page.locator('#content').innerText(),/legacy holds preserved/);
    await cutoff.fill(original);
    await page.getByText('Held after 1 request; 0 admitted observations. Exact cause unknown. No automatic retry.',{exact:true}).waitFor();
    await page.getByText('Exact held labour attempt and provenance',{exact:true}).waitFor();
    await page.getByText('Exact held ECCC station attempt and provenance',{exact:true}).waitFor();
    await page.getByText('Exact held Census housing attempt and provenance',{exact:true}).waitFor();
    await page.getByText('Exact held federal HRM grant attempt and provenance',{exact:true}).waitFor();
    await page.locator('#evidence-checkin').waitFor();
    report.assertions.push('Published evidence check-ins withheld before actual execution date and restored at retained cutoff');
    report.assertions.push('Published Assurance withholds later source-operation evidence at historical cutoff and restores exact hold after return; no clearance inferred');
   }
   await nav('territory');await page.locator('#reported-entity').waitFor();await page.locator('#reported-entity').selectOption('halifax-stanfield-airport');assert.match(await page.locator('#reported-entity-detail').innerText(),/4,140,668/);assert.match(await page.locator('#reported-entity-detail').innerText(),/2026-12-02/);assert.equal(await page.locator('#reported-entity-detail tbody tr').count(),12);assert.equal(await page.locator('.districts button').count(),16);assert.match(await page.locator('#content').innerText(),/Qualified Statistics Canada annual estimates/);assert.match(await page.locator('#content').innerText(),/Unadmitted district source research is not published/);await page.getByText('Qualified historical evidence',{exact:true}).waitFor();assert.match(await page.locator('#content').innerText(),/Estimated persons/);assert.match(await page.locator('#content').innerText(),/Population model benchmark/);assert.match(await page.locator('#content').innerText(),/Historical benchmark only/i);assert.match(await page.locator('#content').innerText(),/No defensible 30-day population estimate/);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));await page.screenshot({path:out+'/published-cityos-territory-'+width+'.png',fullPage:true});
   if(width===1440){const cutoff=page.locator('#cutoff'),original=await cutoff.inputValue();await cutoff.fill('2026-11-30');await page.getByText('Qualified population evidence unavailable at selected cutoff. No estimate inferred.',{exact:true}).waitFor();assert.equal(await page.getByText('Qualified historical evidence',{exact:true}).count(),0);await cutoff.fill(original);await page.getByText('Qualified historical evidence',{exact:true}).waitFor();report.assertions.push('Population evidence withheld before acquisition and restored at qualified cutoff');}
   await nav('money');await page.locator('#treasury-sim-period').waitFor();
   const simBudget=page.locator('#experimental-treasury'),simDetail=page.locator('#treasury-sim-detail');
   await page.locator('#finance-year').waitFor();assert.equal(await perspective.inputValue(),'compare');
   const approval=page.locator('#hrm-budget-approval');assert.ok(await approval.isVisible());assert.match(await approval.innerText(),/1\.45 billion/);assert.match(await approval.innerText(),/316\.7 million/);assert.match(await approval.innerText(),/9\.5%/);assert.match(await approval.innerText(),/14 votes/);assert.match(await approval.innerText(),/3 votes/);assert.match(await approval.innerText(),/not the current amended budget, actual expenditure/);
   await perspective.selectOption('real');assert.equal(await simBudget.isVisible(),false);assert.ok(await page.locator('#finance-year').isVisible());
   await perspective.selectOption('ai');assert.ok(await simBudget.isVisible());assert.equal(await page.locator('#finance-year').isVisible(),false);assert.equal(await approval.isVisible(),false);
   await perspective.selectOption('compare');assert.ok(await simBudget.isVisible());assert.ok(await page.locator('#finance-year').isVisible());assert.ok(await approval.isVisible());report.assertions.push('Shared perspective persists through navigation and filters Treasury '+width);
   assert.match(await simDetail.innerText(),/7,715,000\.00 modeled allocations/);assert.match(await simDetail.innerText(),/10,500,000\.00 assumed capacity/);
   assert.equal(await simDetail.locator('table').first().locator('tbody tr').count(),10);
   await page.locator('#treasury-sim-period').selectOption('2');assert.match(await simDetail.innerText(),/2,633,500\.00 modeled allocations/);assert.match(await simDetail.innerText(),/Policy budget alternatives/);
   assert.ok(await simDetail.getByText('Adopted in simulation',{exact:true}).isVisible());assert.equal(await simDetail.getByText('Comparator',{exact:true}).count(),2);
   assert.match(await simDetail.innerText(),/no current comparable audited balance or appropriation baseline/);
   await page.locator('#treasury-sim-period').selectOption('3');assert.match(await simDetail.innerText(),/1,946,500\.00 modeled allocations/);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await simBudget.screenshot({path:out+'/published-cityos-experimental-treasury-'+width+'.png'});
   if(width===1440){const cutoff=page.locator('#cutoff'),original=await cutoff.inputValue();await cutoff.fill('2026-12-01');await page.getByText('Reported budget approval unavailable at selected cutoff. No actual amount inferred.',{exact:true}).waitFor();await page.getByText('Executed synthetic budgets unavailable at selected cutoff or archive verification failed. No actual amounts inferred.',{exact:true}).waitFor();assert.equal(await page.locator('#treasury-sim-period').count(),0);await cutoff.fill(original);await page.locator('#treasury-sim-period').waitFor();}
   report.assertions.push('Published experimental Treasury '+width+': conserved period and cumulative budget, policy comparators and actual accounting boundary');
   await page.getByText('Qualified national historical evidence',{exact:true}).waitFor();
   const macro=page.locator('#boc-context');assert.match(await macro.innerText(),/258 reported business-day observations/);assert.match(await macro.innerText(),/3.25% on 2025-01-01/);assert.match(await macro.innerText(),/2.25% on 2025-12-31/);assert.match(await macro.innerText(),/current rate and HRM borrowing rate remain unknown/);
   assert.equal(await macro.locator('table').last().getByText('2025-12-31',{exact:true}).count(),1);
   await page.locator('#boc-month').selectOption('2025-01');assert.equal(await macro.locator('table').last().getByText('2025-01-01',{exact:true}).count(),1);assert.equal(await macro.locator('table').last().getByText('2025-12-31',{exact:true}).count(),0);
   await page.locator('#boc-month').selectOption('2025-12');assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await macro.screenshot({path:out+'/published-cityos-monetary-'+width+'.png'});
   report.assertions.push('Published Treasury '+width+': qualified national monetary series, reported dates, functional month selector and municipal boundary');
   if(width===1440){const cutoff=page.locator('#cutoff'),original=await cutoff.inputValue();await cutoff.fill('2026-12-01');await page.getByText('Qualified Bank of Canada history unavailable at selected cutoff. No rate inferred.',{exact:true}).waitFor();assert.equal(await page.locator('#boc-month').count(),0);await cutoff.fill(original);await page.getByText('Qualified national historical evidence',{exact:true}).waitFor();report.assertions.push('Monetary series withheld before acquisition and restored at qualified cutoff');}
   const historicalAssets=page.locator('#historical-capital-assets'),historicalAudit=page.locator('#historical-capital-audit');
   await historicalAssets.getByText('3 of 3 capital-accounting identities reconcile exactly in the retained row.',{exact:true}).waitFor();await historicalAudit.getByText('Workplan documentation tests',{exact:true}).waitFor();
   assert.match(await historicalAssets.innerText(),/1,877,303,000/);assert.match(await historicalAssets.innerText(),/4,095,445,000/);assert.match(await historicalAssets.innerText(),/Currency and monetary multiplier are unknown/);assert.doesNotMatch(await historicalAssets.innerText(),/\$1,877,303,000/);
   assert.match(await historicalAudit.innerText(),/\$148,921,000/);assert.match(await historicalAudit.innerText(),/2025-26 Workplan\s+6\s+6\s+12\s+50%/);assert.match(await historicalAudit.innerText(),/Carryover Workplan from 2024-25\s+3\s+6\s+9\s+67%/);assert.match(await historicalAudit.innerText(),/populations overlap/);
   await perspective.selectOption('ai');assert.equal(await historicalAssets.isVisible(),false);assert.equal(await historicalAudit.isVisible(),false);await perspective.selectOption('compare');assert.ok(await historicalAssets.isVisible());assert.ok(await historicalAudit.isVisible());
   report.assertions.push('Historical capital asset identities and sampled workplan budgets retain accounting scope '+width);
   await nav('delivery');await page.locator('#delivery-period').waitFor();
   const implementation=page.locator('#delivery-implementation'),actualDelivery=page.locator('#delivery-actual-procurement'),deliveryComparison=page.locator('#delivery-comparison'),deliveryDetail=page.locator('#delivery-period-detail');
   await page.locator('#historical-capital-audit').getByText('Workplan documentation tests',{exact:true}).waitFor();assert.match(await page.locator('#historical-capital-audit').innerText(),/\$148,921,000/);
   assert.equal(await perspective.inputValue(),'compare');assert.ok(await actualDelivery.isVisible());assert.ok(await implementation.isVisible());assert.ok(await deliveryComparison.isVisible());
   assert.match(await deliveryDetail.innerText(),/1,946,500/);assert.match(await deliveryDetail.innerText(),/Actual project outcomes/);assert.equal(await deliveryDetail.locator('table').first().locator('tbody tr').count(),10);
   assert.match(await deliveryComparison.innerText(),/No actual-versus-simulated completion/);
   await perspective.selectOption('real');assert.ok(await actualDelivery.isVisible());assert.equal(await implementation.isVisible(),false);assert.equal(await deliveryComparison.isVisible(),false);
   await perspective.selectOption('ai');assert.equal(await actualDelivery.isVisible(),false);assert.ok(await implementation.isVisible());assert.equal(await deliveryComparison.isVisible(),false);
   await perspective.selectOption('compare');assert.ok(await actualDelivery.isVisible());assert.ok(await implementation.isVisible());
   await page.locator('#delivery-period').selectOption('1');assert.match(await deliveryDetail.innerText(),/3,135,000/);assert.match(await deliveryDetail.innerText(),/Simulated period 1/);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));await page.screenshot({path:out+'/published-cityos-delivery-'+width+'.png',fullPage:true});
   if(width===1440){const cutoff=page.locator('#cutoff'),original=await cutoff.inputValue();await cutoff.fill('2026-12-01');await page.getByText('Executed implementation history unavailable at selected cutoff or archive verification failed.',{exact:true}).waitFor();assert.equal(await page.locator('#delivery-period').count(),0);await cutoff.fill(original);await page.locator('#delivery-period').waitFor();await page.locator('#delivery-period').selectOption('1');}
   await deliveryDetail.getByRole('link',{name:'Inspect this government decision',exact:true}).click();await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='policy');await page.getByText('Executed government history: 3 linked periods verified',{exact:true}).waitFor({timeout:60000});
   assert.equal(await page.locator('#operating-period').inputValue(),'1');report.assertions.push('Delivery actual / simulated / compare filters, period implementation outcomes and linked decision '+width);
   const realDecision=page.locator('#government-real-decision'),aiDecision=page.locator('#government-ai-decision'),decisionCompare=page.locator('#government-comparison');
   await realDecision.getByRole('heading',{name:'Original 2026/27 municipal budget approval',exact:true}).waitFor();assert.ok(await realDecision.isVisible());assert.ok(await aiDecision.isVisible());assert.match(await realDecision.innerText(),/316\.7 million/);assert.match(await decisionCompare.innerText(),/No actual-versus-simulated voting/);
   await perspective.selectOption('real');assert.ok(await realDecision.isVisible());assert.equal(await aiDecision.isVisible(),false);assert.equal(await decisionCompare.isVisible(),false);
   await realDecision.getByRole('button',{name:'Explore AI Halifax decisions',exact:true}).click();assert.equal(await perspective.inputValue(),'ai');assert.ok(await aiDecision.isVisible());assert.equal(await realDecision.isVisible(),false);
   await perspective.selectOption('compare');assert.ok(await realDecision.isVisible());assert.ok(await aiDecision.isVisible());assert.match(await page.locator('#operating-period-detail').innerText(),/Why this policy was selected/);assert.match(await page.locator('#operating-period-detail').innerText(),/Not claimed/);
   await page.locator('#operating-period-detail').getByRole('link',{name:'Inspect this period’s budget',exact:true}).click();await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='money');await page.locator('#treasury-sim-period').waitFor();assert.equal(await page.locator('#treasury-sim-period').inputValue(),'1');
   await page.locator('#treasury-sim-detail').getByRole('link',{name:'Inspect executed policy decisions',exact:true}).click();await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='policy');await page.locator('#operating-period').waitFor();assert.equal(await page.locator('#operating-period').inputValue(),'1');
   await page.locator('#operating-period-detail').getByRole('link',{name:'Inspect this period’s implementation',exact:true}).click();await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='delivery');await page.locator('#delivery-period').waitFor();assert.equal(await page.locator('#delivery-period').inputValue(),'1');
   await page.locator('#delivery-period-detail').getByRole('link',{name:'Inspect this government decision',exact:true}).click();await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='policy');await page.locator('#operating-period').waitFor();assert.equal(await page.locator('#operating-period').inputValue(),'1');
   report.assertions.push('Government real and AI decision scopes, rationale, audit and bidirectional same-period Treasury/delivery links '+width);
   await page.locator('#operating-period').selectOption('1');assert.match(await page.locator('#operating-period-detail').innerText(),/Simulated period 1/);assert.match(await page.locator('#operating-period-detail').innerText(),/3,135,000/);await page.locator('#operating-period').selectOption('3');assert.match(await page.locator('#operating-period-detail').innerText(),/Simulated period 3/);assert.match(await page.locator('#operating-period-detail').innerText(),/1,946,500/);
   if(width===1440){const cutoff=page.locator('#cutoff'),original=await cutoff.inputValue();await cutoff.fill('2026-12-01');await page.getByText('Executed government history unavailable at selected cutoff or archive verification failed.',{exact:true}).waitFor();assert.equal(await page.locator('#operating-period').count(),0);await cutoff.fill(original);await page.locator('#operating-period').waitFor();}
   if(width===1440){
    // Force the observed hosted race: the obsolete policy render's facility
    // fetch rejects on abort, after the next render has taken over.
    const cutoff=page.locator('#cutoff'),original=await cutoff.inputValue();
    await page.evaluate(()=>{
     const native=window.fetch;
     const race={hold:true,pending:0,rejected:0,restore:()=>{window.fetch=native;}};
     window.__policyCutoffRace=race;
     window.fetch=(url,options)=>{
      if(race.hold&&new URL(String(url),document.baseURI).pathname.endsWith('/data/hrm-facilities/publication-review.json')&&options?.signal){
       race.pending++;
       return new Promise((resolve,reject)=>{
        const cancelled=()=>{race.rejected++;reject(new DOMException('Controlled obsolete render cancellation','AbortError'));};
        if(options.signal.aborted)cancelled();else options.signal.addEventListener('abort',cancelled,{once:true});
       });
      }
      return native.call(window,url,options);
     };
    });
    try{
     await cutoff.fill('2026-12-01');
     await page.waitForFunction(()=>window.__policyCutoffRace.pending>0);
     await page.evaluate(()=>{window.__policyCutoffRace.hold=false;});
     await cutoff.fill(original);
     await page.waitForFunction(()=>window.__policyCutoffRace.rejected>0);
     await page.getByText('Browser scenario engine available; exact retained context checked.',{exact:true}).waitFor();
     assert.equal(await page.getByRole('button',{name:'Load explicit synthetic assumptions',exact:true}).count(),1,'Obsolete policy render must not append a second cycle panel');
     assert.equal(await page.getByRole('heading',{name:'Decision review boundary',exact:true}).count(),1,'Obsolete policy render must not append a second review boundary');
    }finally{await page.evaluate(()=>{window.__policyCutoffRace.restore();delete window.__policyCutoffRace;});}
    report.assertions.push('Published policy cutoff cancellation: aborted obsolete render cannot append duplicate panels');
   }
   report.assertions.push('Published executed government history '+width+': retained periods, selected outcomes and cutoff boundary');await page.getByText('Autonomous experiment: simulated portfolio adopted',{exact:true}).waitFor({timeout:60000});await page.getByText('Longitudinal experiment: 5 modeled periods verified',{exact:true}).waitFor({timeout:60000});await page.getByText('City-wide experiment: 59,049 portfolios per mode verified',{exact:true}).waitFor({timeout:60000});await page.getByText('Balanced policy comparison: exact portfolio trade-offs verified',{exact:true}).waitFor({timeout:60000});await page.getByText('Ten-program trajectories: 5 annual periods verified',{exact:true}).waitFor({timeout:60000});assert.match(await page.locator('#content').innerText(),/Ten-program multi-year experiment/);assert.match(await page.locator('#content').innerText(),/Housing workload remaining/);assert.match(await page.locator('#content').innerText(),/Balanced max-min/);assert.match(await page.locator('#content').innerText(),/Minimum housing completions/);assert.match(await page.locator('#content').innerText(),/Ten program domains and four automatic oversight functions/);assert.match(await page.locator('#content').innerText(),/Municipal constraints/);assert.match(await page.locator('#content').innerText(),/Integrated experimental capacity/);assert.match(await page.locator('#content').innerText(),/Adaptive priorities/);
   assert.match(await page.locator('#content').innerText(),/Synthetic experiment only/);assert.match(await page.locator('#content').innerText(),/Supported housing completions/);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   assert.match(await page.locator('#content').innerText(),/Canonical Python snapshot and history replay remains local/);
   await page.getByText('Browser scenario engine available; exact retained context checked.').waitFor();
   await page.getByRole('button',{name:'Load synthetic example',exact:true}).click();await page.getByRole('button',{name:'Compare alternatives',exact:true}).click();assert.match(await page.locator('#content').innerText(),/50/);
   if(width===1440){
    await page.getByRole('button',{name:'Load explicit synthetic assumptions'}).click();await page.getByRole('button',{name:'Evaluate government cycle'}).click();await page.getByText('Browser scenario arithmetic completed. No canonical history or adoption.').waitFor();assert.match(await page.locator('#content').innerText(),/Prospective evaluation protocol/);assert.match(await page.locator('#content').innerText(),/Unknown/);
    await nav('money');await page.getByText('Historical operating-fund bridge',{exact:true}).waitFor();assert.match(await page.locator('#content').innerText(),/15 of 15 testable identities match exactly; 7 are untestable/);await page.getByRole('button',{name:'Verify matched funding windows'}).click();await page.getByText('Historical evidence dossier checked. No actual payment or action established.').waitFor();assert.match(await page.locator('#content').innerText(),/Difference from prior window/);
    await nav('investigate?scope=tenders');await page.locator('#ask-halifax-question').selectOption('libraries');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Historical library service counts',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/2,824,502/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/5,677,196/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/Original source binaries were not retained/);await page.locator('#ask-halifax-question').selectOption('airport');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Historical airport passenger traffic',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/4,140,668/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/19\.3% international growth/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/19\.8%/);await page.locator('#ask-halifax-question').selectOption('facilities');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Historical facility assessment evidence',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/Never assessed\s+96/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/Not reassessed for over ten years\s+91/);await page.locator('#ask-halifax-question').selectOption('winter');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Historical winter operations',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/30\.4 million/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/Current winter conditions/);assert.equal(await page.locator('#ask-halifax-answer').getByRole('link',{name:'Inspect Public Works department'}).getAttribute('href'),'#/services?department=works');await page.locator('#ask-halifax-question').selectOption('affordability');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Reported rental affordability',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/30\.6%/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/31\.4%/);await page.locator('#ask-halifax-question').selectOption('wellbeing');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Reported community well-being',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/19\.9%/);await page.locator('#ask-halifax-question').selectOption('homelessness');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Historical homelessness counts',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/2026-10-14\s+1,078/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/Hidden homelessness is incompletely measured/);await page.locator('#ask-halifax-question').selectOption('capital');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Historical municipal capital intelligence',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/1,877,303,000/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/\$148,921,000/);await page.locator('#ask-halifax-question').selectOption('transit-finance');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Historical transit financial context',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/\$36,814,993/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/1 source dollar above/);await page.locator('#ask-halifax-question').selectOption('oversight');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Historical municipal audit implementation',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/14 of 32 recommendations reported completed/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/different cohort/);await page.locator('#ask-halifax-question').selectOption('finance');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Current actual municipal financial position is unknown',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/11 retained HRM operating rows/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/2023-24/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/1003070000/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/877603000/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/Currency and multiplier are unverified/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/Original 2026\/27 municipal budget approval/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/316\.7 million/);await page.locator('#ask-halifax-question').selectOption('decisions');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Latest retained experimental government decision',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/simulated_implemented/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/1,946,500/);await page.locator('#ask-halifax-question').selectOption('operations');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Retained evidence operations',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/8 retained execution receipt\(s\)/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/0 recorded schedule-triggered check-in\(s\)/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/retained_evidence_changed/);await page.locator('#ask-halifax-question').selectOption('population');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Qualified annual population estimates',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/516,822 estimated persons on 2025-07-01/);await page.locator('#ask-halifax-question').selectOption('transit');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Historical transit reliability',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/14 percentage-point historical gap/);await page.locator('#ask-halifax-question').selectOption('housing');await page.getByRole('button',{name:'Show evidence answer',exact:true}).click();await page.locator('#ask-halifax-answer').getByRole('heading',{name:'Executed hypothetical housing programme',exact:true}).waitFor();assert.match(await page.locator('#ask-halifax-answer').innerText(),/Remaining eligible workload\s+45/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/No current actual housing need/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/10,716/);assert.match(await page.locator('#ask-halifax-answer').innerText(),/At least 2,630/);report.assertions.push('Ask Halifax reconstructs qualified population, actual historical transit and executed synthetic housing answers with distinct boundaries');await page.locator('#investigation-publisher').selectOption('Halifax Water');await page.getByRole('button',{name:'Search retained records'}).click();await page.getByText(/661 matching record-section occurrences across 33,670/).waitFor({timeout:60000});
    await page.getByRole('button',{name:'Next result block'}).click();await page.getByText(/Showing 251–500/).waitFor({timeout:60000});
   }
   assert.ok(!requested.some(p=>p.includes('/cityos/api/')),'Static workbench must not call local API');
   await page.getByRole('link',{name:'Original public evidence desk'}).click();
   await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='#/');
   assert.ok(page.url().includes('/watchdog.html#/'));
   await page.goto(base+'#/money');await page.waitForFunction(()=>document.querySelector('main')?.dataset.route==='#/money');assert.ok(!page.url().includes('/cityos/'));
   report.assertions.push('Published CityOS '+width+': default entry, exact static assets, native evidence, offline boundary and legacy bookmark preserved');
  }finally{await c.close();}
 }
}
