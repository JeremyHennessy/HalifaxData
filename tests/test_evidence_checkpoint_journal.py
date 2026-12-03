"""No network source requests: test exact retained evidence and journal invariants."""
import copy
import unittest
from unittest.mock import patch
from government import city_state as state, evidence_checkpoint_journal as journal

class EvidenceCheckpointJournalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.now="2026-12-02T23:59:59+00:00"
        cls.checkpoint=journal.checkpoint(state.ROOT,cls.now)

    def receipt(self,run="123456789",event="push",when=None,previous=None,checkpoint=None):
        return journal.make(copy.deepcopy(self.checkpoint if checkpoint is None else checkpoint),
                            "a"*40,run,event,when or self.now,previous)

    def test_exact_current_checkpoint(self):
        c=self.checkpoint
        self.assertEqual(c,journal.checkpoint(state.ROOT,self.now))
        self.assertEqual(c["qualifiedSourceCount"],2)
        self.assertEqual(c["heldSourceCount"],4)
        self.assertEqual(sum(q["observationsAdmitted"] for q in c["sourceStatus"]["scopes"]),263)
        self.assertGreater(c["evidenceComponentCount"],0)
        self.assertGreater(c["agendaComponentCount"],0)
        self.assertNotIn("facts",c)
        self.assertEqual((c["reportedEntityCount"],c["reportedFactCount"]),(2,17))
        self.assertEqual(c["sourceStatus"]["legacyRestrictionURLCount"],19)
        self.assertEqual(c["sourceStatus"]["laterResearchRestrictionCount"],12)

    def test_housing_programme_changes_checkpoint_not_source_or_policy(self):
        old=state.snapshot(state.ROOT,"2026-12-01")
        self.assertEqual(journal.housing_components(state.ROOT,old),{})
        a=journal.housing_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02"))
        b=journal.housing_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03"))
        self.assertEqual(a,b)
        self.assertEqual(len(a),7)
        self.assertEqual(sum(k.startswith("housing-spa:fact:") for k in a),6)
        self.assertIn("housing-spa:context",a)
        self.assertTrue(any(k.endswith(":underway_or_complete") for k in a))
        with patch.object(journal,"housing_components",return_value={}):
            prior=journal.checkpoint(state.ROOT,self.now)
        self.assertEqual(self.checkpoint["evidenceComponentCount"],prior["evidenceComponentCount"]+7)
        self.assertNotEqual(self.checkpoint["evidenceIdentity"],prior["evidenceIdentity"])
        for key in ("reportedContextIdentity","reportedEntityCount","reportedFactCount","agendaIdentity","sourceStatusIdentity"):
            self.assertEqual(self.checkpoint[key],prior[key])
        before=self.receipt(checkpoint=prior)
        after=self.receipt(run="123456790",previous=before)
        self.assertEqual(after["body"]["status"],"retained_evidence_changed")
        self.assertEqual(after["body"]["changes"],{"retainedEvidence":True,"agenda":False,"sourceStatus":False})
        self.assertFalse(after["body"]["simulatedDecisionAdopted"])
        self.assertEqual(after["body"]["observationsAdmittedDuringCheck"],0)

    def test_budget_approval_changes_checkpoint_not_policy(self):
        self.assertEqual(journal.budget_approval_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-01")),{})
        a=journal.budget_approval_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02"))
        self.assertEqual(a,journal.budget_approval_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03")))
        self.assertEqual(len(a),6)
        self.assertEqual(sum(k.startswith("budget-approval:fact:") for k in a),5)
        with patch.object(journal,"budget_approval_components",return_value={}):
            prior=journal.checkpoint(state.ROOT,self.now)
        self.assertEqual(self.checkpoint["evidenceComponentCount"],prior["evidenceComponentCount"]+6)
        self.assertNotEqual(self.checkpoint["evidenceIdentity"],prior["evidenceIdentity"])
        self.assertEqual(self.checkpoint["agendaIdentity"],prior["agendaIdentity"])
        self.assertEqual(self.checkpoint["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        after=self.receipt(run="123456790",previous=self.receipt(checkpoint=prior))
        self.assertEqual(after["body"]["changes"],{"retainedEvidence":True,"agenda":False,"sourceStatus":False})
        self.assertFalse(after["body"]["simulatedDecisionAdopted"])
        self.assertEqual(after["body"]["observationsAdmittedDuringCheck"],0)

    def test_next_day_cutoff_adds_research_holds_and_planning_context(self):
        tomorrow=journal.checkpoint(state.ROOT,"2026-12-03T00:00:00+00:00")
        a=self.receipt()
        b=self.receipt(run="123456790",event="schedule",when="2026-12-03T00:00:00+00:00",previous=a,checkpoint=tomorrow)
        self.assertNotEqual(a["body"]["checkpoint"]["snapshotId"],b["body"]["checkpoint"]["snapshotId"])
        self.assertEqual(tomorrow["sourceStatus"]["laterResearchRestrictionCount"],18)
        self.assertEqual(b["body"]["status"],"retained_evidence_changed")
        self.assertEqual(tomorrow["evidenceComponentCount"],self.checkpoint["evidenceComponentCount"]+8+11+7+5+5+9+7+6)
        self.assertEqual(b["body"]["changes"],{"retainedEvidence":True,"agenda":True,"sourceStatus":True})
        self.assertFalse(b["body"]["simulatedDecisionAdopted"])
        self.assertEqual(b["body"]["observationsAdmittedDuringCheck"],0)
        self.assertEqual(b["body"]["workflowEvent"],"schedule") # fixture, not an actual run
        later=journal.checkpoint(state.ROOT,"2026-12-04T00:00:00+00:00")
        third=self.receipt(run="123456791",when="2026-12-04T00:00:00+00:00",previous=b,checkpoint=later)
        self.assertEqual(third["body"]["status"],"no_change_in_retained_evidence_or_source_status")
        self.assertEqual(third["body"]["changes"],{"retainedEvidence":False,"agenda":False,"sourceStatus":False})

    def test_actual_evidence_and_hold_changes_are_separate(self):
        a=self.receipt();c=copy.deepcopy(self.checkpoint)
        c["sourceStatus"]["legacyRestrictionURLCount"]+=1
        c["sourceStatusIdentity"]=journal.digest(c["sourceStatus"])
        b=self.receipt(run="123456790",previous=a,checkpoint=c)
        self.assertEqual(b["body"]["status"],"source_or_agenda_changed")
        self.assertFalse(b["body"]["changes"]["retainedEvidence"])
        c["evidenceIdentity"]="b"*64
        d=self.receipt(run="123456791",previous=b,checkpoint=c)
        self.assertEqual(d["body"]["status"],"retained_evidence_changed")

    def test_observed_v1_prefix_and_v2_checkpoint_compatibility(self):
        from government import evidence_checkpoint_public as public
        rows=journal.inspect(public.archive())
        self.assertEqual(len(rows),22)
        self.assertEqual(rows[19]["receiptId"],"94cc778b8a128604a44332f827a5bcaca976bd9c6672e8bf769ef89a0bfe7b07")
        self.assertEqual([x["receiptId"] for x in rows[20:]],["52ab4b7a9b5281e3dc736d8aa5cffdf4eb73ed1fa61088907b3716b965f89366","3f58042a9ff74ac066d7d7647a042fb187d82253f4ab79ca30b562d207d5895d"])
        self.assertEqual([x["receiptId"] for x in rows[8:10]],[
            "49f82acc4b25f3b2c39abac914f541935c00606f962cdbbe02c63b412c83aa0e",
            "cc35d924b04fe44276be6b381ae2da9978b25e31322dde34250f3c7676b44752"])
        self.assertEqual([x["body"]["checkpoint"]["evidenceComponentCount"] for x in rows[7:10]],[707,724,727])
        self.assertTrue(all(x["body"]["workflowEvent"]=="push" for x in rows[8:16]))
        self.assertEqual(rows[16]["body"]["workflowEvent"],"schedule")
        self.assertTrue(all(x["body"]["schemaVersion"]==journal.VERSION_V2 for x in rows[3:]))
        self.assertTrue(all(x["body"]["schemaVersion"]==journal.VERSION for x in rows[:3]))
        self.assertEqual(rows[3]["body"]["schemaVersion"],journal.VERSION_V2)
        self.assertTrue(rows[3]["body"]["changes"]["retainedEvidence"])
        self.assertTrue(rows[3]["body"]["changes"]["sourceStatus"])
        rows=rows[:3]
        self.assertEqual(rows[-1]["body"]["workflowEvent"],"push")
        v2=self.receipt(run="123456790",previous=rows[-1])
        self.assertEqual(v2["body"]["schemaVersion"],journal.VERSION_V2)
        self.assertTrue(v2["body"]["changes"]["retainedEvidence"])
        self.assertTrue(v2["body"]["changes"]["sourceStatus"])
        self.assertFalse(v2["body"]["changes"]["agenda"])
        self.assertFalse(v2["body"]["simulatedDecisionAdopted"])
        self.assertEqual(v2["body"]["observationsAdmittedDuringCheck"],0)
        with self.assertRaisesRegex(ValueError,"cannot downgrade"):
            journal.make(copy.deepcopy(rows[-1]["body"]["checkpoint"]),"a"*40,"123456791","push",self.now,v2)

    def test_replay_and_duplicate_run_rejected(self):
        a=self.receipt();b=self.receipt(run="123456790",previous=a)
        files={"scope.json":journal.encode(journal.SCOPE),"receipts/000001.json":journal.encode(a),"receipts/000002.json":journal.encode(b)}
        self.assertEqual(journal.inspect(files),[a,b])
        duplicate=self.receipt(previous=a)
        with self.assertRaises(ValueError):
            journal.inspect({**files,"receipts/000002.json":journal.encode(duplicate)})
        with self.assertRaises(ValueError):
            journal.inspect({"scope.json":journal.encode(journal.SCOPE),"receipts/000002.json":journal.encode(b)})

    def test_forged_policy_and_changed_status_fail_even_rehashed(self):
        a=self.receipt();bad=copy.deepcopy(a)
        bad["body"]["simulatedDecisionAdopted"]=True
        bad["receiptId"]=journal.digest(bad["body"])
        with self.assertRaises(ValueError):journal.validate(bad,None)
        bad=copy.deepcopy(a);bad["body"]["status"]="retained_evidence_changed"
        bad["receiptId"]=journal.digest(bad["body"])
        with self.assertRaises(ValueError):journal.validate(bad,None)

    def test_missing_scope_and_future_source_fail(self):
        with self.assertRaises(ValueError):journal.inspect({})
        with self.assertRaises(ValueError):
            journal.checkpoint(state.ROOT,"2026-12-02T00:00:00+00:00")

    def test_source_scope_count_mismatch(self):
        c=copy.deepcopy(self.checkpoint);c["heldSourceCount"]=0
        with self.assertRaises(ValueError):self.receipt(checkpoint=c)

if __name__=="__main__":unittest.main()
