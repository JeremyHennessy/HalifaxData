import unittest
from decimal import Decimal
from pathlib import Path

from government import operating_reconciliation as op

class OperatingReconciliationTests(unittest.TestCase):
    def test_retained_coverage(self):
        result = op.run()
        self.assertEqual(len(result["years"]), 11)
        self.assertEqual(result["counts"], {"reconciles": 15, "missing": 7, "requires_review": 0})
        self.assertIsNone(result["currency"])
        self.assertIsNone(result["actualLedgerBalance"])
        self.assertEqual(result["actualLedgerPostings"], [])
        for k in ("modelAdmissionAllowed", "collectionAuthorized", "publicationAllowed",
                  "realWorldActionAllowed", "currentFinancesVerified"):
            self.assertIs(result[k], False)

    def test_missing_and_zero(self):
        self.assertIsNone(op.value({"presence": "missing", "rawValue": None}))
        self.assertEqual(op.value({"presence": "present", "rawValue": "0"}), Decimal(0))
        with self.assertRaises(ValueError):
            op.value({"presence": "missing", "rawValue": "0"})
        with self.assertRaises(ValueError):
            op.value({"presence": "present", "rawValue": "NaN"})
        v = dict(a=Decimal(5), b=Decimal(2), c=Decimal(3))
        self.assertEqual(op.identity("test", v, ("a","b","c"), -1)["status"], "reconciles")
        v["c"] = Decimal(4)
        self.assertEqual(op.identity("test", v, ("a","b","c"), -1)["status"], "requires_review")
        v["c"] = None
        self.assertIsNone(op.identity("test", v, ("a","b","c"), -1)["residual"])

    def test_exact_byte_pins(self):
        p = Path(op.ROOT) / "data" / "municipal"
        b = (p / "records.json").read_bytes()
        r = (p / "publication-review.json").read_bytes()
        for altered in ((b+b" ",r), (b,r+b" ")):
            with self.assertRaises(ValueError):
                op.diagnostic(*altered)

if __name__ == "__main__":
    unittest.main()
