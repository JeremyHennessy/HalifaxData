import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {compareWithinFiscalYears} from '../scripts/municipal_financing_diagnostic.mjs';
const bytes=readFileSync('data/municipal/records.json');
const rows=JSON.parse(bytes).records;
test('same-year diagnostic retains the exact accepted input, tests like-for-like cohorts, and never authorizes correction',()=>{
 assert.equal(createHash('sha256').update(bytes).digest('hex'),'11e06c5f27b27eeb0f64075d94fa082ca2b9a7fb366b2385397ec81ceba6e628');
 const report=compareWithinFiscalYears(rows),y=report.years.find(x=>x.year==='2019-20'),zero=y.offsets.find(x=>x.offset===0),shift=y.offsets.find(x=>x.offset===12);
 assert.equal(report.correctionAuthorized,false);assert.equal(report.publicationAuthorized,false);
 assert.equal(report.years.length,11);assert.equal(y.rows,50);assert.equal(zero.pairs,38);assert.equal(zero.exact,16);assert.equal(shift.pairs,38);assert.equal(shift.exact,34);assert.equal(shift.withinOne,35);assert.equal(shift.nonzeroExact,10);
 assert.deepEqual(shift.matchedCohort,{pairs:26,originalExact:10,shiftedExact:22,nonzeroExpected:12,originalNonzeroExact:0,shiftedNonzeroExact:8});
 assert.deepEqual(y.offsets.filter(x=>x.nonzeroExact>0).map(x=>x.offset),[12]);
 const eligible=report.years.filter(x=>x.offsets.length);assert.equal(eligible.length,8);
 for(const yr of eligible.filter(x=>x.year!=='2019-20'))assert.ok(yr.offsets.find(x=>x.offset===0).nonzeroExact>Math.max(...yr.offsets.filter(x=>x.offset!==0).map(x=>x.nonzeroExact)));
 assert.deepEqual(compareWithinFiscalYears([...rows].reverse()),report);
});
test('diagnostic rejects duplicate and gapped source rows instead of compressing offsets',()=>{
 assert.throws(()=>compareWithinFiscalYears([...rows,rows[0]]),/duplicate/);
 assert.throws(()=>compareWithinFiscalYears(rows.filter(r=>r.provenance.rowIndex!==210)),/Noncontiguous/);
});
