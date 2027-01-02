import tempfile
from pathlib import Path
import unittest
from government import city_state as state, operating_world_linked_recovery as recovery
from government import operating_world_progression_public as public
from government import operating_world_transit_reassessment as reassess


class MatchedTransitCounterfactual(unittest.TestCase):
    def test_exact_archive_append_reopen_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"state.sqlite"
            db = state.connect(path)
            try:
                with self.assertRaisesRegex(ValueError, "Recover the exact"):
                    reassess.execute(db)
                recovery.restore(db, include_progression=True)
                before = state.check_history(db)
                result = reassess.execute(db)
                self.assertTrue(result["created"])
                p = result["record"]["proposal"]
                self.assertEqual(p["period"], 7)
                self.assertEqual(p["baselinePairId"], public.PAIR)
                self.assertEqual(result["history"]["records"][:-1], before["records"])
                self.assertFalse(p["realWorldActionAllowed"])
                self.assertFalse(p["empiricalModelValidated"])
                self.assertEqual(p["actualLedgerPostings"], [])
                for mode, w in p["worlds"].items():
                    original = p["assumptions"]["baseline"]["proposal"]["worlds"][mode]["proposal"]
                    self.assertEqual(w["alternatives"]["no_additional_transit"]["onTimeNominal"], 8440)
                    self.assertEqual(w["alternatives"]["retained"]["onTimeNominal"], 8680)
                    self.assertEqual(w["alternatives"]["targeted"]["attempts"], 150)
                    self.assertEqual(w["closingState"]["core"]["transitOnTime"], 8560)
                    self.assertEqual(w["stressClosingState"]["core"]["transitOnTime"], 8500)
                    self.assertEqual(w["attemptOptionsEvaluated"], 301)
                    self.assertEqual(w["eligibleTargetOptions"], 151)
                    self.assertEqual(w["simulatedBudget"]["allocatedCents"], 73500000)
                    self.assertEqual(w["simulatedBudget"]["reservedCents"], 177500000)
                    self.assertEqual(w["resources"]["shared_staff_hours"]["demand"], 2004)
                    self.assertEqual(w["resources"]["shared_equipment_hours"]["demand"], 314)
                    self.assertEqual(w["resources"]["shared_servicing_review_slots"]["demand"], 24)
                    self.assertEqual(w["sensitivity"][1]["onTime"], 8470)
                    self.assertFalse(w["sensitivity"][1]["targetMet"])
                    for domain in original["programs"]:
                        if domain != "mobility":
                            self.assertEqual(w["programs"][domain], original["programs"][domain])
                    self.assertEqual(w["closingState"]["supplemental"], original["closingState"]["supplemental"])
                    self.assertEqual(w["closingState"]["core"]["housingEligible"], original["closingState"]["core"]["housingEligible"])
                tampered = __import__("copy").deepcopy(result["record"])
                tampered["proposal"]["worlds"]["realistic"]["closingState"]["core"]["transitOnTime"] += 1
                tampered["id"] = state.identity(tampered["proposal"])
                with self.assertRaisesRegex(ValueError, "Proposal integrity mismatch"):
                    state.append(db, "proposal", tampered)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db), result["history"])
                again = reassess.execute(db)
                self.assertFalse(again["created"])
                self.assertEqual(again["record"], result["record"])
                self.assertEqual(again["history"], result["history"])
            finally:
                db.close()
