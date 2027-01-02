import hashlib
import itertools
import json
import unittest

from government import fiscal_reconciliation as fiscal


def candidate(kind="operating_result", values=(100, 60, 40), **overrides):
    doc = {
        "perimeter": "hrm", "statement": kind, "stage": "audited_actual_candidate",
        "scope": "consolidated_candidate", "currency": "CAD", "unit": "integer_cad_cents",
        "periodStart": "2025-04-01", "periodEndExclusive": "2026-04-01",
        "sourceArtifactSha256": "a"*64,
        "rows": {k: {"cents": v, "locator": None if v is None else "synthetic page 1"}
                 for k, v in zip(fiscal.CONTRACTS[kind], values)},
    }
    doc.update(overrides)
    return doc


def run(doc):
    raw = json.dumps(doc).encode()
    return fiscal.reconcile(raw, expected_sha256=hashlib.sha256(raw).hexdigest())


class FiscalReconciliationTests(unittest.TestCase):
    def test_exhaustive_arithmetic_and_unknowns(self):
        for kind in fiscal.CONTRACTS:
            for perimeter in fiscal.PERIMETERS:
                for a, b, c in itertools.product((None, -1, 0, 1), repeat=3):
                    result = run(candidate(kind, (a, b, c), perimeter=perimeter))
                    # Independent balance equation: left equals right plus stated difference.
                    expected = ("unknown" if None in (a, b, c) else
                                "balances_exactly" if a == b+c else "nonzero_residual")
                    self.assertEqual(result["status"], expected)
                    self.assertEqual(result["perimeter"], perimeter)
                    self.assertIsNone(result["actualLedgerBalance"])
                    self.assertEqual(result["actualLedgerPostings"], [])
                    for gate in ("sourceArtifactVerified", "stageVerified", "scopeVerified",
                                 "monetaryScaleVerified", "independentReviewCompleted",
                                 "modelAdmissionAllowed", "publicationAllowed", "realWorldActionAllowed"):
                        self.assertIs(result[gate], False)

    def test_deficit_and_residual_sign(self):
        result = run(candidate(values=(100, 130, -20)))
        self.assertEqual(result["calculatedDifferenceCents"], -30)
        self.assertEqual(result["residualCents"], -10)
        self.assertEqual(run(candidate(values=(100, 130, -30)))["status"], "balances_exactly")

    def test_scope_and_stage(self):
        for overrides in ({"perimeter": "all"}, {"stage": "unknown"}, {"scope": "unknown"},
                          {"currency": "USD"}, {"unit": "dollars"}, {"periodStart": "2025-4-1"},
                          {"periodEndExclusive": "2027-04-01"}, {"sourceArtifactSha256": "x"*64},
                          {"periodEndExclusive": "2025-04-01"}, {"rows": {}}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                run(candidate(**overrides))
        with self.assertRaises(ValueError):
            run(candidate("financial_position", stage="forecast_candidate"))
        self.assertEqual(run(candidate(stage="approved_budget_candidate"))["stage"], "approved_budget_candidate")

    def test_amount_and_locator_contract(self):
        for value in (True, 1.0, "1", fiscal.MAX_CENTS+1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                run(candidate(values=(value, 0, 0)))
        for value, locator in ((None, "page"), (0, None), (0, ""), (0, " page"), (0, "a\nb")):
            doc = candidate()
            doc["rows"]["total_revenue"] = {"cents": value, "locator": locator}
            with self.subTest(value=value, locator=locator), self.assertRaises(ValueError):
                run(doc)

    def test_candidate_hash_and_duplicate_key(self):
        raw = json.dumps(candidate()).encode()
        with self.assertRaises(ValueError):
            fiscal.reconcile(raw, expected_sha256="0"*64)
        duplicate = raw[:-1]+b', "perimeter": "canada"}'
        with self.assertRaises(ValueError):
            fiscal.reconcile(duplicate, expected_sha256=hashlib.sha256(duplicate).hexdigest())
        with self.assertRaises(ValueError):
            fiscal.reconcile(b" "*65537, expected_sha256="0"*64)
