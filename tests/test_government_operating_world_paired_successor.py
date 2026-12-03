import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, operating_world_linked_recovery as recovery
from government import operating_world_paired_successor as pair
from government import operating_world as world, operating_world_paired_execution as execution


class PairedSuccessorTests(unittest.TestCase):
    def test_exact_atomic_pair_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private.sqlite"
            db = state.connect(path)
            try:
                with self.assertRaisesRegex(ValueError, "Complete exact matched archive"):
                    pair.execute(db)
                recovery.restore(db)
                before = state.check_history(db)
                result = pair.execute(db)
                self.assertTrue(result["created"])
                self.assertEqual(result["history"]["records"][:-1], before["records"])
                self.assertEqual(result["history"]["recordCount"], 15)
                p = result["record"]["proposal"]
                self.assertEqual(p["period"], 6)
                for mode, terminal in pair.TERMINALS.items():
                    q = p["worlds"][mode]["proposal"]
                    self.assertEqual(q["priorPeriodId"], terminal)
                    self.assertEqual(q["mode"], mode)
                    self.assertEqual(q["window"]["startInclusive"], "2031-12-03")
                    self.assertEqual(q["window"]["endExclusive"], "2032-12-03")
                    self.assertEqual(q["priorClosingState"], p["assumptions"]["parents"][mode]["proposal"]["closingState"])
                    self.assertEqual(q["actualLedgerPostings"], [])
                    self.assertFalse(q["realWorldActionAllowed"])
                    with self.assertRaises(ValueError):
                        world.configuration(q["assumptions"]["configuration"])
                self.assertFalse(p["scheduledCycleExecutionEstablished"])
                summary = execution.summarize(result["record"])
                self.assertEqual(summary["pairId"], result["record"]["id"])
                self.assertEqual(summary["period"], 6)
                for mode in pair.TERMINALS:
                    q = p["worlds"][mode]["proposal"]
                    self.assertEqual(summary["worlds"][mode]["budget"], q["simulatedBudget"])
                    self.assertEqual(summary["worlds"][mode]["closingState"], q["closingState"])
                    self.assertNotIn("assumptions", summary["worlds"][mode])
                bad = copy.deepcopy(result["record"])
                bad["proposal"]["worlds"]["realistic"]["proposal"]["actualLedgerPostings"] = [{"cents": 1}]
                inner = bad["proposal"]["worlds"]["realistic"]
                inner["id"] = state.identity(inner["proposal"])
                bad["id"] = state.identity(bad["proposal"])
                with self.assertRaises(ValueError):
                    execution.summarize(bad)
            finally:
                db.close()
            db = state.connect(path)
            try:
                again = pair.execute(db)
                self.assertFalse(again["created"])
                self.assertEqual(again["record"], result["record"])
                self.assertEqual(again["history"], result["history"])
            finally:
                db.close()
