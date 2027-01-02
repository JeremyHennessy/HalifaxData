import tempfile
import unittest
from pathlib import Path
from government import transit_draft_budget as budget, city_state as state

class TransitDraftBudgetTests(unittest.TestCase):
    def test_exact_stage_and_reconciliation(self):
        d,raw=budget.transcription()
        p=budget.public_projection()
        self.assertEqual(p["sourceRecordSha256"],state.digest(raw))
        self.assertEqual(p["record"],d)
        self.assertEqual(p["derived"]["netResiduals"],[1,0,0,0])
        self.assertEqual(p["derived"]["operatingChangesSum"],3101500)
        self.assertEqual(p["derived"]["draftGrossExpenditureIncrease"]-p["derived"]["draftRevenueIncrease"],3101500)
        self.assertEqual(p["derived"]["draftServiceNetSum"],66564100)
        self.assertEqual(p["derived"]["draftRevenueSum"],91448600)
        self.assertIsNone(d["recommendedReductionPackage"]["includedInDisplayedDraft"])
        self.assertIsNone(d["verifiedSavings"])
        self.assertTrue(all(d[k] is False for k in budget.FALSE_FLAGS))
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertEqual(p.pop("projectionId"),state.identity(p))

    def test_byte_and_adoption_tamper_fail_closed(self):
        _,raw=budget.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/budget.PATH
            p.parent.mkdir(parents=True)
            for changed in (raw.replace(b'66564100',b'66564101',1),
                            raw.replace(b'"adoptedBudgetAuthenticated":false',b'"adoptedBudgetAuthenticated":true',1)):
                self.assertNotEqual(changed,raw)
                p.write_bytes(changed)
                with self.assertRaises(ValueError):
                    budget.public_projection(Path(tmp))
