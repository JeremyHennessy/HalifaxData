"""Funded feedback must conserve exact native ledger and preserve predecessor history."""
import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state
from government import operating_world_linked_recovery as recovery
from government import operating_world_transit_reassessment as alternative
from government import operating_world_transit_feedback as v1
from government import operating_world_transit_margin as margin
from government import operating_world_transit_funding as funding


class TransitFunding(unittest.TestCase):
    def test_native_append_reopen_reject_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"funded.sqlite"
            db = state.connect(path)
            try:
                recovery.restore(db, include_progression=True)
                alternative.execute(db)
                v1.execute(db)
                with self.assertRaisesRegex(ValueError, "Recover exact margin"):
                    funding.execute(db)
                prior = margin.execute(db)
                result = funding.execute(db)
                self.assertTrue(result["created"])
                self.assertEqual(result["history"]["records"][:-1], prior["history"]["records"])
                p = result["record"]["proposal"]
                self.assertEqual(p["period"], 7)
                self.assertTrue(p["simulatedDecisionAdopted"])
                self.assertFalse(p["publicationAllowed"])
                self.assertFalse(p["actualDecisionAdopted"])
                self.assertEqual(p["actualLedgerPostings"], [])
                for mode, w in p["worlds"].items():
                    self.assertEqual(w["decision"]["selectedAttempts"], 100)
                    self.assertEqual(w["implemented"]["result"]["closingOnTime"], 8520)
                    self.assertEqual(w["noFurtherAction"]["result"]["closingOnTime"], 8500)
                    self.assertEqual(w["zeroEffectReassessment"]["result"]["closingOnTime"], 8500)
                    self.assertEqual(w["implemented"]["result"]["extraTransitAllocationCents"], 10000000)
                    self.assertEqual(w["blockedDecision"]["requiredAttempts"], 150)
                    self.assertIsNone(w["blockedDecision"]["selectedAttempts"])
                    self.assertEqual(w["blockedNoFurtherAction"]["result"]["extraTransitAllocationCents"], 0)
                    source = p["assumptions"]["executed"]["proposal"]["worlds"][mode]
                    d = w["decision"]
                    for bp in range(10001):
                        observed = w["observation"]["onTime"]
                        benchmark = observed+d["originalComparator"]["remainingAttemptCapacity"]*bp//10000
                        selected = observed+d["selectedAttempts"]*bp//10000
                        self.assertEqual(benchmark >= source["targetOnTime"], selected >= source["targetOnTime"])
                        self.assertLessEqual(benchmark-selected, funding.MARGIN)
                    with self.assertRaisesRegex(ValueError, "Infeasible correction"):
                        funding.settle(source, w["blockedObservation"], w["blockedDecision"], 2000)
                    with self.assertRaises(ValueError):
                        funding.decide(source, w["observation"], 50, True, funding.LIMITS)
                forged = copy.deepcopy(result["record"])
                forged["proposal"]["worlds"]["realistic"]["implemented"]["simulatedBudget"]["allocatedCents"] += 1
                forged["id"] = state.identity(forged["proposal"])
                with self.assertRaisesRegex(ValueError, "Proposal integrity mismatch"):
                    state.append(db, "proposal", forged)
                self.assertEqual(state.check_history(db), result["history"])
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db), result["history"])
                duplicate = funding.execute(db)
                self.assertFalse(duplicate["created"])
                self.assertEqual(duplicate["record"], result["record"])
                self.assertEqual(duplicate["history"], result["history"])
            finally:
                db.close()
