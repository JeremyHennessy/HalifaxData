import test from 'node:test';
import assert from 'node:assert/strict';
import {loadWindsorExchangeContext} from '../cityos/evidence.js';
test('Windsor research respects known-at cutoff',async()=>{
 assert.equal(await loadWindsorExchangeContext({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadWindsorExchangeContext({cutoff:'2026-02-30'}),/Valid evidence date/);
});
