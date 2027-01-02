import test from 'node:test';
import assert from 'node:assert/strict';
import {loadProvincialBudgetEngagement} from '../cityos/evidence.js';
test('provincial budget engagement respects knowledge date',async()=>{
 assert.equal(await loadProvincialBudgetEngagement({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadProvincialBudgetEngagement({cutoff:'2026-02-30'}),/Valid evidence date/);
});
