"""No network source requests: test exact retained evidence and journal invariants."""
import copy
import unittest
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

    def test_next_day_cutoff_does_not_create_evidence(self):
        tomorrow=journal.checkpoint(state.ROOT,"2026-12-03T00:00:00+00:00")
        a=self.receipt()
        b=self.receipt(run="123456790",event="schedule",when="2026-12-03T00:00:00+00:00",previous=a,checkpoint=tomorrow)
        self.assertNotEqual(a["body"]["checkpoint"]["snapshotId"],b["body"]["checkpoint"]["snapshotId"])
        self.assertEqual(b["body"]["status"],"no_change_in_retained_evidence_or_source_status")
        self.assertEqual(b["body"]["changes"],{"retainedEvidence":False,"agenda":False,"sourceStatus":False})
        self.assertFalse(b["body"]["simulatedDecisionAdopted"])
        self.assertEqual(b["body"]["workflowEvent"],"schedule") # fixture, not an actual run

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
