import tempfile
import unittest
from pathlib import Path
from government import adaptive_signal_context as c, city_state as state

class AdaptiveSignalContextTests(unittest.TestCase):
    def test_exact_project_scope(self):
        d, raw = c.transcription()
        r = c.public_projection()
        self.assertEqual(len(raw), c.SIZE)
        self.assertEqual(r["sourceRecordSha256"], state.digest(raw))
        self.assertEqual(tuple(x["id"] for x in d["sites"]), c.SITES)
        self.assertEqual([x["amountSourceDollars"] for x in d["funding"]], [700000, 1000000])
        self.assertEqual(d["funding"][1]["stage"], "separate_reported_budget_not_this_project")
        self.assertTrue(all(d[k] is None for k in c.UNKNOWN))
        self.assertTrue(all(d[k] is False for k in c.FLAGS))
        self.assertFalse(d["accessObservation"]["retryAllowed"])
        self.assertFalse(r["empiricalValidationEstablished"])
        self.assertEqual(r["actualLedgerPostings"], [])
        self.assertEqual(r.pop("projectionId"), state.identity(r))

    def test_reject_tamper(self):
        _, raw = c.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.PATH
            p.parent.mkdir(parents=True)
            p.write_bytes(raw.replace(b'"amountSourceDollars":700000', b'"amountSourceDollars":700001', 1))
            with self.assertRaises(ValueError):
                c.public_projection(Path(tmp))
