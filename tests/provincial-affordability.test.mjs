import test from 'node:test';
import assert from 'node:assert/strict';
import {loadProvincialAffordability} from '../cityos/evidence.js';
test('provincial affordability unavailable before retained evidence day',async()=>{
 assert.equal(await loadProvincialAffordability({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadProvincialAffordability({cutoff:'2026-02-30'}),/Valid evidence date/);
});
