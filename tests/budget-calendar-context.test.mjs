import test from 'node:test';
import assert from 'node:assert/strict';
import {budgetCalendarStatus,loadBudgetCalendarContext} from '../cityos/evidence.js';

test('calendar date windows never establish actual events or adoption',()=>{
 const item={startOn:'2027-01-27',endOn:'2027-01-28',outcome:null};
 assert.equal(budgetCalendarStatus(item,'2026-12-04'),'Reported future date; confirm official schedule');
 assert.equal(budgetCalendarStatus(item,'2027-01-28'),'Within reported window; event unverified');
 assert.equal(budgetCalendarStatus(item,'2027-01-29'),'Reported window elapsed; outcome unverified');
 assert.throws(()=>budgetCalendarStatus({...item,outcome:'approved'},'2027-01-29'));
 assert.throws(()=>budgetCalendarStatus({...item,endOn:'2027-01-26'},'2026-12-04'));
 assert.throws(()=>budgetCalendarStatus(item,'2026-02-30'));
});
test('calendar is withheld before the retained observation date',async()=>{
 assert.equal(await loadBudgetCalendarContext({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadBudgetCalendarContext({cutoff:'2026-02-30'}),/Valid evidence date/);
});
