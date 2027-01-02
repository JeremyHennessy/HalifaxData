import json
import unittest
from pathlib import Path

from government import capital_rollforward as model

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "data" / "municipal-capital"

class CapitalRollforwardTests(unittest.TestCase):
    def test_retained_row_arithmetic(self):
        result = model.run(ROOT)
        self.assertEqual(result["evidence"]["rowId"], "municipal-capital-2022-p46-r2")
        self.assertEqual(result["fiscalYear"], "2021-2022")
        self.assertEqual([(c["calculated"], c["reported"], c["residual"])
                          for c in result["checks"]],
                         [("4095445000", "4095445000", "0"),
                          ("2218142000", "2218142000", "0"),
                          ("1877303000", "1877303000", "0")])
        self.assertTrue(result["allDisplayIdentitiesReconcile"])
        for key in ("currency", "unitMultiplier", "assetCondition", "currentAssetValue",
                    "currentCash", "actualLedgerBalance"):
            self.assertIsNone(result[key])
        self.assertEqual(result["actualLedgerPostings"], [])
        for key in ("sourceAccountingPolicyVerified", "independentAuditOpinionEstablished",
                    "currentStatusVerified", "modelAdmissionAllowed", "collectionAuthorized",
                    "publicationAllowed", "realWorldActionAllowed"):
            self.assertIs(result[key], False)

    def test_exact_bytes_required(self):
        bundle = (FOLDER / "records.json").read_bytes()
        receipt = (FOLDER / "publication-review.json").read_bytes()
        for b, r in ((bundle+b" ", receipt), (bundle, receipt+b" "),
                     (b"", receipt), (bundle, b""), (bytearray(bundle), receipt)):
            with self.subTest(bundle_type=type(b), receipt_length=len(r)):
                with self.assertRaises(ValueError):
                    model.diagnostic(b, r)
        doc = json.loads(bundle)
        row = next(r for r in doc["records"] if r["id"] == "municipal-capital-2022-p46-r2")
        row["values"][0]["value"] = "0"
        with self.assertRaises(ValueError):
            model.diagnostic(json.dumps(doc).encode(), receipt)
