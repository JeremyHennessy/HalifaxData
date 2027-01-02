import test from 'node:test';
import assert from 'node:assert/strict';
import {loadNovemberLabourRelease} from '../cityos/evidence.js';
test('November release is unavailable before its retained date',async()=>{
 assert.equal(await loadNovemberLabourRelease({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadNovemberLabourRelease({cutoff:'2026-02-30'}),/Valid evidence date/);
});
