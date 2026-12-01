import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import catalog_coverage as coverage, city_state as state

class CatalogueCoverage(unittest.TestCase):
    def test_exact_catalogue_and_temporal_coverage(self):
        for day, expected in [
            ("2026-10-28",(0,0,0,10,16)),
            ("2026-10-29",(2,2,1,5,16)),
            ("2026-11-30",(6,3,1,0,16)),
        ]:
            with self.subTest(day=day):
                result=coverage.reconcile(cutoff=day)
                self.assertEqual(tuple(result["counts"].values()),expected)
                self.assertEqual(len(result["catalogueEntries"]),26)
                self.assertEqual(len(result["departmentRouting"]),14)
                self.assertFalse(result["currentStateVerified"])
                self.assertFalse(result["publicationAllowed"])
                self.assertTrue(all(not row["actualLedgerEligible"] and
                                    not row["currentStateEligible"] and
                                    not row["collectionAuthorized"]
                                    for row in result["catalogueEntries"]))
        self.assertEqual(result["additionalBaseDependencies"],["transit-finance"])
        self.assertEqual(result["additionalSupplementalDependencies"],["hrm-audit-context"])
        rows={row["id"]:row for row in result["catalogueEntries"]}
        self.assertEqual(rows["audits"]["modelUse"],"dependency_only")
        self.assertEqual(rows["tenders"]["modelUse"],"catalogue_only")
        self.assertEqual(rows["nshealth"]["modelUse"],"catalogue_only")
        self.assertEqual(result["departmentRouting"]["environment"]["directHistoricalEntries"],0)

    def test_tamper_and_missing_receipt_fail_closed(self):
        real=coverage.read
        def altered(root, path):
            raw=real(root,path)
            return raw+b" " if path=="data/nshealth/publication-review.json" else raw
        with patch.object(coverage,"read",side_effect=altered):
            with self.assertRaisesRegex(ValueError,"Exact catalogue artifact or receipt mismatch: nshealth"):
                coverage.reconcile()
        def missing(root,path):
            if path=="data/tenders/tender-index.json":
                raise ValueError("Missing artifact")
            return real(root,path)
        with patch.object(coverage,"read",side_effect=missing):
            with self.assertRaisesRegex(ValueError,"Missing artifact"):
                coverage.reconcile()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"government").mkdir()
            (root/"government/source-map.json").write_text("{}")
            with self.assertRaisesRegex(ValueError,"Exact catalogue map required"):
                coverage.reconcile(root)

if __name__=="__main__":
    unittest.main()
