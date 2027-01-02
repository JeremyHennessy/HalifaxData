import tempfile
import unittest
from pathlib import Path
from government import budget_direction_context as b, city_state as state

class BudgetDirectionContext(unittest.TestCase):
    def test_pinned_scope_and_arithmetic(self):
        d, raw = b.transcription()
        self.assertEqual(len(raw), b.SIZE)
        r = b.public_projection()
        self.assertEqual(r["record"], d)
        self.assertEqual(r["sourceRecordSha256"], state.digest(raw))
        self.assertEqual(r["derived"], {"unroundedRequestedIncreaseBp": 544, "reportedDisplayedGapBp": 140})
        self.assertIsNone(d["finalTaxRate"])
        self.assertIsNone(d["verifiedSavings"])
        self.assertEqual(d["facts"][-1]["stage"], "reported_strict_lower_bound")
        self.assertEqual(r["actualLedgerPostings"], [])
        self.assertTrue(all(d[k] is False for k in b.FLAGS))
        self.assertEqual(r.pop("projectionId"), state.identity(r))

    def test_tamper_rejected(self):
        _, raw = b.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / b.PATH
            p.parent.mkdir(parents=True)
            p.write_bytes(raw.replace(b'"value":680', b'"value":670', 1))
            with self.assertRaises(ValueError):
                b.public_projection(Path(tmp))
