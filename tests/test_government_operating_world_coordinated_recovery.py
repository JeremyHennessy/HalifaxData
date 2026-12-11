"""Private exact retained-state schedule and settlement registration."""
import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state
from government import operating_world_linked_recovery as restore
from government import operating_world_service_recovery as recovery
from government import operating_world_coordinated_recovery as coordinated


class PersistentCoordinatedRecovery(unittest.TestCase):
    def test_append_reopen_resume_and_reject_unanchored_settlement(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.sqlite"
            db = state.connect(path)
            try:
                restore.restore(db, include_progression=True)
                retained = recovery.execute(db)["record"]
                prefix = restore.rows(db)
                import json
                wrapper = json.loads(db.execute("SELECT body FROM records WHERE record_id=?",
                    (retained["proposal"]["snapshotId"],)).fetchone()[0])
                first = coordinated.build_schedule(wrapper, coordinated.fixtures_from_recovery(retained))
                later = coordinated.build_reassessment(wrapper, first)
                with self.assertRaisesRegex(ValueError, "Previous coordinated schedule not yet stored"):
                    state.append(db, "proposal", later)
                self.assertEqual(restore.rows(db), prefix)
                self.assertTrue(state.append(db, "proposal", first)["created"])
                for mode in coordinated.MODES:
                    w = first["proposal"]["worlds"][mode]
                    self.assertEqual(w["selectedPolicy"], "isolate")
                    prior = w["checkpoint"]["body"]["prior"]
                    self.assertEqual(prior["programs"]["culture"]["pending"], 1)
                    self.assertEqual(prior["programs"]["culture"]["completed"], 0)
                    self.assertEqual(prior["simulatedBudget"]["annualEnvelopeCents"], 350000000)
                    self.assertEqual(prior["actualLedgerPostings"], [])
                before = restore.rows(db)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(restore.rows(db), before)
                result = coordinated.execute(db)
                self.assertEqual(result["created"], [False, True])
                self.assertEqual(result["schedule"], first)
                self.assertEqual(result["reassessment"], later)
                self.assertEqual(restore.rows(db)[:-1], before)
                for mode in coordinated.MODES:
                    prior = first["proposal"]["worlds"][mode]["checkpoint"]["body"]["prior"]
                    after = later["proposal"]["worlds"][mode]
                    self.assertEqual(after["programs"]["culture"]["completed"], 1)
                    self.assertEqual(after["pendingBeyondHorizon"], [])
                    self.assertEqual(after["simulatedBudget"], prior["simulatedBudget"])
                    self.assertEqual(after["newAllocationCents"], 0)
                    self.assertEqual(after["newSimulatedLedger"], [])
                forged = copy.deepcopy(later)
                forged["proposal"]["actualDecisionAdopted"] = True
                forged["id"] = state.identity(forged["proposal"])
                with self.assertRaisesRegex(ValueError, "Proposal integrity mismatch"):
                    state.append(db, "proposal", forged)
                complete = restore.rows(db)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db), result["history"])
                self.assertEqual(coordinated.execute(db)["created"], [False, False])
                self.assertEqual(restore.rows(db), complete)
                self.assertEqual(complete[:len(prefix)], prefix)
            finally:
                db.close()
