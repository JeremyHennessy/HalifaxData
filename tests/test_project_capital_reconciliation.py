import hashlib
import itertools
import json
import unittest

from government import project_capital_reconciliation as model


def candidate(values=(100, 20, -5, 115, 40, 30, 70), **overrides):
    doc = {"projectId": "TEST0001", "perimeter": "hrm", "fiscalStart": "2025-04-01",
           "asOf": "2025-09-30", "knownOn": "2025-11-25", "stage": "quarterly_capital_report_candidate",
           "unit": "unlabelled_source_integer", "sourceArtifactSha256": "a" * 64,
           "rows": {role: {"value": value, "locator": "synthetic row, " + role}
                    for role, value in zip(model.ROLES, values)}}
    doc.update(overrides)
    return doc


def run(doc):
    raw = json.dumps(doc).encode()
    return model.reconcile(raw, expected_sha256=hashlib.sha256(raw).hexdigest())


class ProjectCapitalReconciliationTests(unittest.TestCase):
    def test_exhaustive_accounting_identities(self):
        for values in itertools.product((None, -1, 0, 1), repeat=7):
            a, b, c, d, e, f, g = values
            result = run(candidate(values))
            budget_ok = None not in (a, b, c, d) and a + b == d - c
            combined_ok = None not in (e, f, g) and e == g - f
            self.assertEqual(result["budgetIdentity"]["status"], "unknown" if None in (a, b, c, d) else "balances_exactly" if budget_ok else "nonzero_residual")
            self.assertEqual(result["expenditureCommitmentIdentity"]["status"], "unknown" if None in (e, f, g) else "balances_exactly" if combined_ok else "nonzero_residual")
            self.assertEqual(result["arithmeticRemainder"], d - g if budget_ok and combined_ok else None)
            self.assertIsNone(result["cashAvailable"])
            self.assertIsNone(result["currentFundingAvailable"])
            self.assertIsNone(result["actualPayments"])
            self.assertEqual(result["actualLedgerPostings"], [])
            for gate in ("sourceArtifactVerified", "scopeVerified", "financialAuthorityVerified", "collectionAuthorized", "publicationAllowed", "modelAdmissionAllowed", "realWorldActionAllowed"):
                self.assertIs(result[gate], False)

    def test_signed_adjustment_and_unknown_commitments(self):
        self.assertEqual(run(candidate())["arithmeticRemainder"], 45)
        self.assertIsNone(run(candidate((100, 20, -5, 115, 40, None, 40)))["arithmeticRemainder"])
        self.assertEqual(run(candidate((100, 20, -5, 115, 120, 0, 120)))["arithmeticRemainder"], -5)

    def test_invalid_scope_stage_dates_units_and_values(self):
        for overrides in ({"perimeter": "halifax-water"}, {"stage": "actual_payments"}, {"unit": "USD"},
                          {"fiscalStart": "2025-01-01"}, {"asOf": "2026-06-30"}, {"knownOn": "2025-09-29"},
                          {"projectId": ""}, {"sourceArtifactSha256": "x" * 64}, {"rows": {}}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                run(candidate(**overrides))
        for value in (True, 1.0, "1", model.LIMIT + 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                run(candidate((value, 20, -5, 115, 40, 30, 70)))
        for locator in (None, "", " page", "page\n"):
            doc = candidate()
            doc["rows"]["outstanding_commitments"] = {"value": None, "locator": locator}
            with self.subTest(locator=locator), self.assertRaises(ValueError):
                run(doc)

    def test_hash_and_duplicate_keys(self):
        raw = json.dumps(candidate()).encode()
        with self.assertRaises(ValueError):
            model.reconcile(raw, expected_sha256="0" * 64)
        duplicate = raw[:-1] + b',"perimeter":"canada"}'
        with self.assertRaises(ValueError):
            model.reconcile(duplicate, expected_sha256=hashlib.sha256(duplicate).hexdigest())
