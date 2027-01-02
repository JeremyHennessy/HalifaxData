import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, planning_decision_review as review, evidence_checkpoint_journal as journal

class PlanningDecisionReview(unittest.TestCase):
    def test_calendar_thresholds_and_unknown_compliance(self):
        p=review.public_projection()["record"]["proposal"]
        self.assertEqual(p["taskCount"],5)
        self.assertEqual([x["deadline"] for x in p["tasks"]],["2027-01-15","2027-01-15","2027-06-30","2027-06-30",None])
        self.assertTrue(all(x["currentCompliance"] is None for x in p["tasks"]))
        self.assertEqual(p["tasks"][-1]["reportedWindow"],"Early 2027")
        self.assertFalse(p["newCapitalCommitmentAllowed"])
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertEqual(p["simulatedLedgerPostings"],[])
        self.assertFalse(p["decision"]["actualDecisionAdopted"])
        self.assertFalse(p["decision"]["simulatedDecisionAdopted"])
        for cutoff,status in (("2026-12-15","upcoming"),("2026-12-16","within_review_window"),("2027-01-15","reported_deadline_on_selected_date"),("2027-01-16","reported_deadline_elapsed_compliance_unknown")):
            task=review.review(state.ROOT,cutoff)["tasks"][0]
            self.assertEqual(task["calendarStatus"],status)
            self.assertIsNone(task["currentCompliance"])
        self.assertEqual(review.calendar_status(None,"2028-01-01"),"expected_window_no_exact_deadline")
        with self.assertRaises(ValueError):review.review(state.ROOT,"2026-12-02")

    def test_replay_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                a=review.execute(db,"2026-12-03")
                self.assertTrue(a["created"])
                self.assertFalse(review.execute(db,"2026-12-03")["created"])
                bad=copy.deepcopy(a["record"])
                bad["proposal"]["newCapitalCommitmentAllowed"]=True
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()

    def test_agenda_changes_without_new_observation(self):
        components=lambda d:review.stable_components(state.ROOT,d)
        self.assertEqual(components("2026-12-02"),{})
        self.assertEqual(len(components("2026-12-03")),6)
        self.assertEqual(components("2026-12-03"),components("2026-12-15"))
        a,b=components("2026-12-15"),components("2026-12-16")
        self.assertEqual({k for k in a if a[k]!=b[k]},{"agenda:planning-review:residential-permissions","agenda:planning-review:mass-timber"})
        observed="2026-12-03T23:59:59+00:00"
        current=journal.checkpoint(state.ROOT,observed)
        with patch.object(review,"stable_components",return_value={}):prior=journal.checkpoint(state.ROOT,observed)
        self.assertEqual(current["evidenceIdentity"],prior["evidenceIdentity"])
        self.assertEqual(current["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        self.assertEqual(current["agendaComponentCount"],prior["agendaComponentCount"]+6)
        self.assertNotEqual(current["agendaIdentity"],prior["agendaIdentity"])
