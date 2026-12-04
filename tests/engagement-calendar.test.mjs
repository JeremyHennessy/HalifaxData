import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {engagementNoticeStatus,loadEngagementCalendar,loadClimateEngagement} from '../cityos/evidence.js';

const d=JSON.parse(await readFile(new URL('../government/research/20261203/engagement-calendar.json',import.meta.url),'utf8'));
test('calendar does not infer closure or attendance from elapsed notice dates',()=>{
 const cases=[
  [0,'2026-12-03','Indexed deadline; confirm with publisher'],
  [0,'2026-12-18','Indexed deadline; confirm with publisher'],
  [0,'2026-12-19','Indexed deadline passed; closure unverified'],
  [1,'2026-10-06','Announced upcoming date'],
  [1,'2026-10-07','Within announced date window; current status unverified'],
  [1,'2026-12-03','Announced date passed; outcome unverified'],
  [4,'2026-12-03','Closure reported by publisher'],
  [5,'2026-12-03','Council step reported by project page'],
  [6,'2028-01-01','Expected window; no exact date']
 ];
 for(const [index,cutoff,expected] of cases)assert.equal(engagementNoticeStatus(d.items[index],cutoff),expected);
});
test('calendar is withheld before the research observation date',async()=>{
 assert.equal(await loadEngagementCalendar({cutoff:'2026-12-02'}),null);
 await assert.rejects(loadEngagementCalendar({cutoff:'2026-02-30'}),/Valid evidence date required/);
});

test('climate notice dates do not imply outcomes and later knowledge is withheld',async()=>{
 const n=JSON.parse(await readFile(new URL('../government/research/20261204/climate-engagement-notice.json',import.meta.url),'utf8'));
 assert.equal(engagementNoticeStatus(n.items[0],'2027-01-06'),'Within announced date window; current status unverified');
 assert.equal(engagementNoticeStatus(n.items[0],'2027-01-07'),'Announced date passed; outcome unverified');
 assert.equal(engagementNoticeStatus(n.items[1],'2028-01-01'),'Expected window; no exact date');
 assert.equal(await loadClimateEngagement({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadClimateEngagement({cutoff:'2026-02-30'}),/Valid evidence date required/);
});
