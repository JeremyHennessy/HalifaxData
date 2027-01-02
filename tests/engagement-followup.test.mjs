import test from 'node:test';
import assert from 'node:assert/strict';
import {engagementFollowupStatus,loadEngagementFollowup} from '../cityos/evidence.js';

test('announced deadline is not proof of current availability or closure',()=>{
 const item={basis:'publisher_stated_survey_deadline',deadlineOn:'2027-01-06'};
 for(const cutoff of ['2026-12-04','2027-01-06'])assert.equal(engagementFollowupStatus(item,cutoff),'Announced deadline; confirm current availability');
 assert.equal(engagementFollowupStatus(item,'2027-01-07'),'Announced deadline passed; closure unverified');
 assert.throws(()=>engagementFollowupStatus({...item,deadlineOn:'2027-02-30'},'2026-12-04'));
 assert.throws(()=>engagementFollowupStatus(item,'2026-02-30'));
});
test('future windows, historical notices and unknown dates remain distinct',()=>{
 const checks=[['publisher_expected_window_not_deadline','Expected window; no scheduled date'],['publisher_reported_past_webinar_and_report_availability','Past webinar and report availability reported; findings not reviewed'],['publisher_solicitation_without_verified_deadline','Feedback requested; deadline unverified']];
 for(const [basis,expected] of checks)assert.equal(engagementFollowupStatus({basis},'2026-12-04'),expected);
 assert.throws(()=>engagementFollowupStatus({basis:'unknown'},'2026-12-04'));
});
test('follow-up evidence is not visible before recorded availability',async()=>{
 assert.equal(await loadEngagementFollowup({cutoff:'2026-12-03'}),null);
 await assert.rejects(loadEngagementFollowup({cutoff:'2026-02-30'}),/Valid evidence date/);
});
