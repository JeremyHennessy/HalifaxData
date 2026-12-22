import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {loadEvidence,provincialFiscalStress,provincialRepeatedPressure,provincialBudgetProtection,provincialStressedBudgetProtection,provincialBudgetResponseLimits,provincialBudgetFirstYearResponse} from '../cityos/evidence.js';

test('provincial stress reuses exact reviewed table, preserves scope and matches independent integer oracle',async()=>{
 const fetcher=async path=>new Response(await readFile(new URL('../'+path,import.meta.url)));
 const doc=await loadEvidence('province-budget',{cutoff:'2026-12-15',fetcher});
 const bases=[8581323000n,5516727000n,8321303000n,1030107000n];
 for(const a of [0,-100,-300])for(const b of [0,-100,-300])for(const c of [0,200,500])for(const d of [0,500,1000]){
  const rates=[a,b,c,d],r=provincialFiscalStress(doc,rates);
  const expected=-129454200000n+bases.reduce((s,x,i)=>s+x*BigInt(rates[i])*BigInt(i<2?1:-1)/100n,0n);
  assert.equal(BigInt(r.balanceCents),expected);assert.equal(r.actualOutcome,null);assert.equal(r.forecast,false);
 }
 assert.equal(provincialFiscalStress(doc,[-100,-100,200,500]).balanceCents,-165345391000);
 assert.equal(provincialFiscalStress(doc,[-300,-300,500,1000]).balanceCents,-223655935000);
 for(const rates of [[1,0,0,0],[0,100,0,0],[0,0,-1,0],[0,0,0,1001],[false,0,0,0],[0,0,0]])assert.throws(()=>provincialFiscalStress(doc,rates));
 for(const key of ['artifactSha256','receiptSha256'])assert.throws(()=>provincialFiscalStress({...doc,[key]:'0'.repeat(64)},[0,0,0,0]));
 let requests=0;await assert.rejects(loadEvidence('province-budget',{cutoff:'2026-10-28',fetcher:async()=>{requests++;throw Error('must not fetch');}}),/unavailable at selected cutoff/);assert.equal(requests,0);
});

test('four-year incremental financing preserves native pressure and explicitly distinguishes one-time and repeat assumptions',async()=>{
 const fetcher=async path=>new Response(await readFile(new URL('../'+path,import.meta.url)));
 const doc=await loadEvidence('province-budget',{cutoff:'2026-12-16',fetcher});
 const base=[858132300000n,551672700000n,832130300000n,103010700000n];
 for(const a of [0,-100,-300])for(const b of [0,-100,-300])for(const c of [0,200,500])for(const d of [0,500,1000])for(const mode of ['one_year_only','repeat_nominal'])for(const rate of [0,200,400,600]){
  const rates=[a,b,c,d],pressure=base.reduce((s,x,i)=>s+x*BigInt(rates[i])*BigInt(i<2?-1:1)/10000n,0n);
  const p=provincialRepeatedPressure(doc,rates,mode,rate);
  let total=0n;assert.equal(p.actualDebt,null);assert.equal(p.forecast,false);
  for(const [i,row] of p.rows.entries()){
   assert.equal(BigInt(row.openingCents),total);
   const principal=i===0||mode==='repeat_nominal'?pressure:0n;
   const numerator=total*BigInt(rate),interest=numerator/10000n+(numerator%10000n>=5000n?1n:0n);
   total+=principal+interest;
   assert.equal(BigInt(row.primaryPressureCents),principal);assert.equal(BigInt(row.illustrativeInterestCents),interest);assert.equal(BigInt(row.closingCents),total);
  }
 }
 for(const [mode,rate] of [['bad',0],['repeat_nominal',-1],['one_year_only',true],['one_year_only',601]])assert.throws(()=>provincialRepeatedPressure(doc,[0,0,0,0],mode,rate));
 assert.throws(()=>provincialRepeatedPressure(doc,[1,0,0,0],'repeat_nominal',0));
});

test('historical budget protection options reconcile exact reviewed scope and independent integer oracle',async()=>{
 const fetcher=async path=>new Response(await readFile(new URL('../'+path,import.meta.url)));
 const doc=await loadEvidence('province-budget',{cutoff:'2026-12-16',fetcher});
 for(let t=0;t<4;t++)for(const s of [0,25,50,75,100]){
  const q=provincialBudgetProtection(doc,t,s),base=[1729626100000n,897495800000n,608697700000n,428740100000n][t],rev=1294542000n*BigInt(s),cut=129454200000n-rev;
  assert.equal(BigInt(q.remainingDepartmentBaseCents),base);assert.equal(BigInt(q.extraRevenueCents),rev);assert.equal(BigInt(q.expenseReductionCents),cut);assert.equal(q.conditionalBalanceCents,0);
  assert.equal(BigInt(q.expenseBurdenBpCeil),(cut*10000n+base-1n)/base);assert.equal(BigInt(q.revenueBurdenBpCeil),(rev*10000n+858132300000n-1n)/858132300000n);
  assert.equal(q.lines.length,25);assert.equal(q.actualOutcome,null);assert.equal(q.forecast,false);
 }
 for(const [t,s] of [[4,50],[-1,50],[0,1],[true,50],[0,'50']])assert.throws(()=>provincialBudgetProtection(doc,t,s));
});

test('stressed protection composes disjoint pressure once and balances on stressed envelopes',async()=>{
 const fetcher=async path=>new Response(await readFile(new URL('../'+path,import.meta.url)));
 const doc=await loadEvidence('province-budget',{cutoff:'2026-12-20',fetcher});
 const bases=[858132300000n,551672700000n,832130300000n,103010700000n],eligible=[1729626100000n,897495800000n,608697700000n,428740100000n];
 for(const a of [0,-100,-300])for(const b of [0,-100,-300])for(const c of [0,200,500])for(const d of [0,500,1000])for(let t=0;t<4;t++)for(const s of [0,25,50,75,100]){
  const rates=[a,b,c,d],q=provincialStressedBudgetProtection(doc,rates,t,s);
  const gap=129454200000n+(-bases[0]*BigInt(a)-bases[1]*BigInt(b)+bases[2]*BigInt(c)+bases[3]*BigInt(d))/10000n;
  const revenue=(gap*BigInt(s)+50n)/100n,cut=gap-revenue,remaining=eligible[t]+(t===0?bases[2]*BigInt(c)/10000n:0n),tax=bases[0]*(10000n+BigInt(a))/10000n;
  assert.equal(BigInt(q.baseDeficitCents),gap);assert.equal(BigInt(q.noActionBalanceCents),-gap);assert.equal(BigInt(q.extraRevenueCents),revenue);assert.equal(BigInt(q.expenseReductionCents),cut);
  assert.equal(BigInt(q.remainingDepartmentBaseCents),remaining);assert.equal(BigInt(q.majorTaxReceiptBaseCents),tax);
  assert.equal(BigInt(q.protectedDepartmentBaseCents)+remaining,eligible[0]+bases[2]*BigInt(c)/10000n);
  assert.equal(BigInt(q.expenseBurdenBpCeil),(cut*10000n+remaining-1n)/remaining);assert.equal(BigInt(q.revenueBurdenBpCeil),(revenue*10000n+tax-1n)/tax);
  assert.equal(q.conditionalBalanceCents,0);assert.equal(q.actualOutcome,null);assert.equal(q.forecast,false);
 }
 for(const [rates,t,s] of [[[1,0,0,0],0,50],[[0,0,0,0],4,50],[[0,0,0,0],0,1]])assert.throws(()=>provincialStressedBudgetProtection(doc,rates,t,s));
});


test('explicit response ceilings distinguish unknown, insufficient and possible arithmetic mixes',async()=>{
 const fetcher=async path=>new Response(await readFile(new URL('../'+path,import.meta.url)));
 const doc=await loadEvidence('province-budget',{cutoff:'2026-12-20',fetcher});
 for(const rates of [[0,0,0,0],[-100,-100,200,500],[-300,-300,500,1000]])for(let tier=0;tier<4;tier++)for(const share of [0,25,50,75,100])for(const rc of [0,100,300,500,1000,2000,3000])for(const cc of [0,100,300,500,1000,2000,3000]){
  const q=provincialStressedBudgetProtection(doc,rates,tier,share),r=provincialBudgetResponseLimits(doc,rates,tier,share,rc,cc);
  const gap=BigInt(q.baseDeficitCents),rev=BigInt(q.majorTaxReceiptBaseCents)*BigInt(rc)/10000n,cut=BigInt(q.remainingDepartmentBaseCents)*BigInt(cc)/10000n;
  assert.equal(r.maxRevenueCents,Number(rev));assert.equal(r.maxReductionCents,Number(cut));assert.equal(r.actualOutcome,null);assert.equal(r.actualSavings,null);
  if(rev+cut<gap){assert.equal(r.status,'insufficient_arithmetic_limits');assert.equal(r.unclosedGapCents,Number(gap-rev-cut));assert.equal(r.balancingRevenueRangeCents,null);assert.equal(r.selectedMixWithinLimits,false);assert.equal(r.nearestBalancingMix,null);}
  else {assert.equal(r.status,'within_arithmetic_limits');assert.equal(r.unclosedGapCents,0);const [l,h]=r.balancingRevenueRangeCents.map(BigInt);assert.ok(l<=h&&l>=0n&&h<=gap&&h<=rev&&gap-l<=cut);assert.ok(l===0n||gap-(l-1n)>cut);assert.ok(h===gap||h+1n>rev);assert.equal(r.selectedMixWithinLimits,BigInt(q.extraRevenueCents)>=l&&BigInt(q.extraRevenueCents)<=h);const m=r.nearestBalancingMix;assert.equal(m.extraRevenueCents,Math.min(Number(h),Math.max(Number(l),q.extraRevenueCents)));assert.equal(m.extraRevenueCents+m.expenseReductionCents,r.deficitCents);assert.ok(m.extraRevenueCents<=r.maxRevenueCents&&m.expenseReductionCents<=r.maxReductionCents);assert.equal(m.conditionalBalanceCents,0);}
 }
 for(const [a,b] of [[null,0],[0,null],[null,null]]){const q=provincialBudgetResponseLimits(doc,[0,0,0,0],0,50,a,b);assert.equal(q.status,'unknown');assert.equal(q.unclosedGapCents,null);assert.equal(q.selectedMixWithinLimits,null);assert.equal(q.nearestBalancingMix,null);}
 for(const [a,b] of [[true,0],[0,-1],[10001,0],[0,1.5],['0',0],[undefined,0]])assert.throws(()=>provincialBudgetResponseLimits(doc,[0,0,0,0],0,50,a,b));
});

test('response example exists even when no discrete revenue-share preset is within both ceilings',async()=>{
 const fetcher=async path=>new Response(await readFile(new URL('../'+path,import.meta.url)));
 const doc=await loadEvidence('province-budget',{cutoff:'2026-12-21',fetcher});
 for(const share of [0,25,50,75,100]){const q=provincialBudgetResponseLimits(doc,[0,0,0,0],3,share,100,3000);assert.equal(q.status,'within_arithmetic_limits');assert.equal(q.selectedMixWithinLimits,false);assert.equal(q.nearestBalancingMix.extraRevenueCents+q.nearestBalancingMix.expenseReductionCents,129454200000);assert.ok(q.nearestBalancingMix.extraRevenueCents>=832170000&&q.nearestBalancingMix.extraRevenueCents<=8581323000);}
});

test('first-year response requires explicit realized contribution and expense assumptions',async()=>{
 const fetcher=async path=>new Response(await readFile(new URL('../'+path,import.meta.url)));
 const doc=await loadEvidence('province-budget',{cutoff:'2026-12-21',fetcher});
 for(const rates of [[0,0,0,0],[-100,-100,200,500],[-300,-300,500,1000]])for(let t=0;t<4;t++)for(const rc of [0,300,3000])for(const cc of [0,500,3000])for(const pct of [0,5000,10000])for(const cost of [0,5000000000]){
  const q=provincialBudgetResponseLimits(doc,rates,t,50,rc,cc),r=provincialBudgetFirstYearResponse(doc,rates,t,50,rc,cc,pct,cost);
  const a=BigInt(q.maxRevenueCents),b=BigInt(q.maxReductionCents),need=BigInt(q.deficitCents)+BigInt(cost);
  const at=p=>a*BigInt(p)/10000n+b*BigInt(p)/10000n;
  assert.equal(BigInt(r.requiredResponseCents),need);assert.equal(BigInt(r.maximumNetResponseCents),at(pct)-BigInt(cost));assert.equal(BigInt(r.minimumRemainingDeficitCents),need>at(pct)?need-at(pct):0n);
  assert.equal(r.status,need>at(pct)?'insufficient_arithmetic_limits':'within_arithmetic_limits');
  if(at(10000)<need)assert.equal(r.minimumCommonRealizationBp,null);
  else {assert.ok(at(r.minimumCommonRealizationBp)>=need);assert.ok(r.minimumCommonRealizationBp===0||at(r.minimumCommonRealizationBp-1)<need);}
  assert.equal(r.actualOutcome,null);assert.equal(r.actualSavings,null);assert.equal(r.forecast,false);
 }
 for(const [a,b,p,c] of [[null,500,5000,0],[300,null,5000,0],[300,500,null,0],[300,500,5000,null]]){const r=provincialBudgetFirstYearResponse(doc,[0,0,0,0],3,50,a,b,p,c);assert.equal(r.status,'unknown');assert.equal(r.minimumRemainingDeficitCents,null);}
 for(const [p,c] of [[-1,0],[10001,0],[true,0],[0,-1],[0,1.1],[0,100000000001]])assert.throws(()=>provincialBudgetFirstYearResponse(doc,[0,0,0,0],3,50,300,500,p,c));
});
