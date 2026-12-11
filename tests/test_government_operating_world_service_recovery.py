"""Exact private recovery alternative qualification."""
import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state
from government import operating_world_linked_recovery as restore
from government import operating_world_service_recovery as recovery


class ServiceRecovery(unittest.TestCase):
    def test_minimum(self):
        for failed in range(21):
            for cap in range(21):
                for floor in (1, 2500, 5000, 7500, 10000):
                    options = [n for n in range(min(failed, cap)+1) if n*floor//10000 >= 1]
                    self.assertEqual(recovery.plan(failed, cap, floor), min(options) if options else 0)
        for args in ((True, 2, 5000), (3, -1, 5000), (3, 2, 0)):
            with self.assertRaises(ValueError):
                recovery.plan(*args)

    def test_public_aggregate_reuses_exact_progression_replay(self):
        from unittest.mock import patch
        from government import operating_world_progression_public as progression
        from government import operating_world_service_recovery_public as public
        records, _, projection = progression.canonical_records()
        with patch.object(progression, 'public_projection', side_effect=AssertionError('redundant replay')):
            result = public.public_projection(expected=records, progression_projection=projection)
            self.assertEqual(result['resultId'], public.RESULT)
            self.assertEqual(result['projectionId'], state.identity({k: v for k, v in result.items()
                                                                     if k != 'projectionId'}))
            self.assertFalse(result['canonicalAdoption'])
            self.assertEqual(result['actualLedgerPostings'], [])
            forged = copy.deepcopy(projection)
            forged['resultId'] = '0' * 64
            forged['projectionId'] = state.identity({k: v for k, v in forged.items() if k != 'projectionId'})
            with self.assertRaisesRegex(ValueError, 'Exact reused progression projection required'):
                public.public_projection(expected=records, progression_projection=forged)

    def test_append_reopen_and_forgery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"state.sqlite"
            db = state.connect(path)
            try:
                restore.restore(db, include_progression=True)
                before = state.check_history(db)
                old_rows = restore.rows(db)
                result = recovery.execute(db)
                self.assertTrue(result["created"])
                self.assertEqual(result["history"]["records"][:-1], before["records"])
                self.assertEqual(restore.rows(db)[:-1], old_rows)
                p = result["record"]["proposal"]
                self.assertFalse(p["publicationAllowed"])
                self.assertFalse(p["actualDecisionAdopted"])
                self.assertEqual(p["actualLedgerPostings"], [])
                for w in p["worlds"].values():
                    self.assertEqual(len(w["fixtures"]), 20)
                    for fixture in w["fixtures"]:
                        a = fixture["alternatives"]
                        self.assertEqual(a["no_retry"]["additionalAllocationCents"], 0)
                        self.assertLessEqual(a["targeted"]["additionalAllocationCents"], a["full_retry"]["additionalAllocationCents"])
                        for case in a.values():
                            self.assertEqual(case["transferCents"], 0)
                            self.assertEqual(case["simulatedBudget"]["annualEnvelopeCents"], 350000000)
                            self.assertEqual(case["simulatedBudget"]["unassignedCents"], 157500000)
                            for row in case["programRecovery"].values():
                                self.assertLessEqual(row["additionalCompleted"], row["attempts"])
                                if not fixture["realizationBp"]:
                                    self.assertEqual(row["additionalCompleted"], 0)
                        if fixture["timeCap"] == 20:
                            self.assertEqual(a["full_retry"]["additionalAllocationCents"], 12000000)
                    primary = next(f for f in w["fixtures"] if f["timeCap"] == 20 and f["realizationBp"] == 5000)
                    self.assertEqual(state.identity(primary), w["primaryFixtureId"])
                forged = copy.deepcopy(result["record"])
                forged["proposal"]["actualDecisionAdopted"] = True
                forged["id"] = state.identity(forged["proposal"])
                with self.assertRaisesRegex(ValueError, "Proposal integrity mismatch"):
                    state.append(db, "proposal", forged)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db), result["history"])
                rows = restore.rows(db)
                repeat = recovery.execute(db)
                self.assertFalse(repeat["created"])
                self.assertEqual(repeat["record"], result["record"])
                self.assertEqual(restore.rows(db), rows)
            finally:
                db.close()
