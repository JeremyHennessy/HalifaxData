import json
from pathlib import Path
import tempfile
import unittest
from government import city_state as state, operating_world_recovery as recovery
from government import operating_world_alternative as alternative
from government import operating_world_successor as successor


class LinkedGovernmentPeriods(unittest.TestCase):
    def test_matched_successors_preserve_terminal_state_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private.sqlite"
            db = state.connect(path)
            try:
                recovery.restore(db)
                for i in range(1, 4):
                    alternative.advance(db, i)
                before = state.check_history(db)
                self.assertEqual(before["recordCount"], 8)
                with self.assertRaisesRegex(ValueError, "Linked predecessor missing"):
                    successor.execute(db, "realistic", 5, "2026-12-03")
                self.assertEqual(state.check_history(db), before)
                results = {}
                for mode in successor.TERMINALS:
                    r = successor.execute(db, mode, 4, "2026-12-03")
                    self.assertTrue(r["created"])
                    p = r["record"]["proposal"]
                    self.assertEqual(p["priorPeriodId"], successor.TERMINALS[mode])
                    self.assertEqual(p["originCampaignId"], successor.ORIGINS[mode])
                    self.assertEqual(p["window"]["startInclusive"], "2029-12-03")
                    self.assertEqual(p["window"]["endExclusive"], "2030-12-03")
                    parent = json.loads(db.execute("SELECT body FROM records WHERE record_id=?",
                                                  (p["priorPeriodId"],)).fetchone()[0])
                    self.assertEqual(p["priorClosingState"], parent["proposal"]["closingState"])
                    self.assertEqual(p["actualLedgerPostings"], [])
                    self.assertIsNone(p["actualOutcomes"])
                    self.assertFalse(p["realWorldActionAllowed"])
                    self.assertFalse(p["empiricalModelValidated"])
                    self.assertGreater(p["exogenousChanges"]["housingEntrants"], 0)
                    results[mode] = r["record"]
                self.assertNotEqual(results["realistic"]["id"], results["integrated"]["id"])
                final = state.check_history(db)
                self.assertEqual(final["records"][:8], before["records"])
                self.assertEqual(final["recordCount"], 12)
                prior = {rid: json.loads(body) for rid, body in
                         db.execute("SELECT record_id,body FROM records WHERE kind='proposal'")}
                bad = json.loads(state.canonical(results["integrated"]["proposal"]))
                bad["priorPeriodId"] = successor.TERMINALS["realistic"]
                bad["assumptions"]["previousRecordId"] = bad["priorPeriodId"]
                with self.assertRaisesRegex(ValueError, "Linked predecessor state, mode or time mismatch"):
                    successor.require_prior_records(bad, prior)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db), final)
                for mode, expected in results.items():
                    again = successor.execute(db, mode, 4, "2026-12-03")
                    self.assertFalse(again["created"])
                    self.assertEqual(again["record"], expected)
                    with self.assertRaisesRegex(ValueError, "cannot be rewritten"):
                        successor.execute(db, mode, 4, "2026-12-04")
                self.assertEqual(state.check_history(db), final)
            finally:
                db.close()
