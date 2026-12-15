import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {loadEvidence,provincialFiscalStress} from '../cityos/evidence.js';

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
