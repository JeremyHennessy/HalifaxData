"""Separate margin policy qualification without altering authenticated v1."""
import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state
from government import operating_world_linked_recovery as recovery
from government import operating_world_transit_reassessment as alternative
from government import operating_world_transit_feedback as v1
from government import operating_world_transit_feedback_public as authenticated
from government import operating_world_transit_margin_policy as policy
from government import operating_world_transit_margin as margin


class TransitMarginPolicy(unittest.TestCase):
    def test_integer_oracle(self):
        for observed in (8440, 8441, 8470, 8485, 8499, 8500, 8501, 8590):
            for capacity in (0, 75, 150):
                for loss in margin.MARGINS:
                    n = policy.choose_attempts(observed, 8500, capacity, loss)["additionalAttempts"]
                    self.assertTrue(0 <= n <= capacity)
                    prior_violates = False
                    for b in range(10001):
                        full = observed + capacity*b//10000
                        selected = observed + n*b//10000
                        self.assertEqual(selected >= 8500, full >= 8500)
                        self.assertLessEqual(full-selected, loss)
                        if n:
                            prior = observed + (n-1)*b//10000
                            prior_violates |= (prior >= 8500) != (full >= 8500) or full-prior > loss
                    self.assertTrue(not n or prior_violates)
        for args in ((True, 8500, 150, 0), (8440, 8500, -1, 0),
                     (9999, 8500, 2, 0), (8440, 8500, 150, -1)):
            with self.assertRaises(ValueError):
                policy.choose_attempts(*args)

    def test_registered_alternative_reopen_and_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"state.sqlite"
            db = state.connect(path)
            try:
                recovery.restore(db, include_progression=True)
                alternative.execute(db)
                with self.assertRaisesRegex(ValueError, "Recover exact v1"):
                    margin.execute(db)
                prior = v1.execute(db)
                self.assertEqual(prior["record"]["id"], authenticated.RECORD)
                result = margin.execute(db)
                self.assertTrue(result["created"])
                self.assertEqual(result["history"]["records"][:-1], prior["history"]["records"])
                p = result["record"]["proposal"]
                self.assertIsNone(p["selectedMargin"])
                self.assertFalse(p["simulatedDecisionAdopted"])
                self.assertFalse(p["publicationAllowed"])
                self.assertEqual(p["actualLedgerPostings"], [])
                self.assertEqual(p["period"], 7)
                for w in p["worlds"].values():
                    self.assertEqual(len(w["fixedPrograms"]), 9)
                    for loss in margin.MARGINS:
                        cases = w["marginAlternatives"][str(loss)]["cases"]
                        self.assertTrue(cases[1]["result"]["targetMet"])
                        self.assertEqual(cases[2]["benchmark"]["serviceMarginLoss"], loss)
                        self.assertEqual(cases[2]["benchmark"]["unusedRemainingAttempts"], loss)
                        self.assertEqual(cases[2]["result"]["extraTransitAllocationCents"], (150-loss)*100000)
                forged = copy.deepcopy(result["record"])
                forged["proposal"]["selectedMargin"] = 25
                forged["id"] = state.identity(forged["proposal"])
                with self.assertRaisesRegex(ValueError, "Proposal integrity mismatch"):
                    state.append(db, "proposal", forged)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db), result["history"])
                repeat = margin.execute(db)
                self.assertFalse(repeat["created"])
                self.assertEqual(repeat["record"], result["record"])
                self.assertEqual(repeat["history"], result["history"])
            finally:
                db.close()
