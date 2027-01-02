"""Qualification of the registered feedback tail on the exact retained archive."""
import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state
from government import operating_world_linked_recovery as recovery
from government import operating_world_transit_reassessment as alternative
from government import operating_world_transit_feedback as feedback


class MatchedTransitFeedback(unittest.TestCase):
    def test_feedback_append_reopen_replay_and_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"state.sqlite"
            db = state.connect(path)
            try:
                recovery.restore(db, include_progression=True)
                with self.assertRaisesRegex(ValueError, "Recover exact executed"):
                    feedback.execute(db)
                alternative.execute(db)
                before = state.check_history(db)
                result = feedback.execute(db)
                self.assertTrue(result["created"])
                self.assertEqual(result["history"]["records"][:-1], before["records"])
                p = result["record"]["proposal"]
                self.assertFalse(p["realWorldActionAllowed"])
                self.assertFalse(p["publicationAllowed"])
                self.assertEqual(p["actualLedgerPostings"], [])
                self.assertEqual(p["period"], 7)
                for mode, w in p["worlds"].items():
                    self.assertEqual(w["scenarioCount"], 75)
                    primary = w["primary"]
                    self.assertEqual(primary["observation"]["onTime"], 8470)
                    self.assertEqual(primary["decision"]["additionalAttempts"], 150)
                    self.assertEqual(primary["result"]["closingOnTime"], 8500)
                    self.assertEqual(primary["result"]["extraTransitAllocationCents"], 15000000)
                    self.assertEqual(primary["result"]["totalAllocatedCents"], 88500000)
                    self.assertEqual([c["result"]["closingOnTime"] for c in w["cases"]
                                      if c["initialRealizationBp"] == c["laterRealizationBp"] == 2000],
                                     [8500, 8485, 8470])
                    self.assertEqual(len(w["fixedPrograms"]), 9)
                    for i in feedback.LEVELS:
                        for d in range(3):
                            choices = [c["decision"] for c in w["cases"]
                                       if c["initialRealizationBp"] == i and c["lostSlots"] == d]
                            self.assertEqual(len(choices), 5)
                            self.assertTrue(all(c == choices[0] for c in choices))
                    original = p["assumptions"]["executed"]["proposal"]["worlds"][mode]
                    forged = copy.deepcopy(primary["observation"])
                    forged["onTime"] += 1
                    with self.assertRaisesRegex(ValueError, "Altered feedback"):
                        feedback.decide(original, forged)
                forged = copy.deepcopy(result["record"])
                forged["proposal"]["worlds"]["realistic"]["primary"]["result"]["closingOnTime"] += 1
                forged["id"] = state.identity(forged["proposal"])
                with self.assertRaisesRegex(ValueError, "Proposal integrity mismatch"):
                    state.append(db, "proposal", forged)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db), result["history"])
                repeat = feedback.execute(db)
                self.assertFalse(repeat["created"])
                self.assertEqual(repeat["record"], result["record"])
                self.assertEqual(repeat["history"], result["history"])
            finally:
                db.close()
