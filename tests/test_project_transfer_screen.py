import hashlib
import itertools
import json
import unittest

from government import project_capital_reconciliation as model


def quarter(project, remainder, **overrides):
    # Synthetic integers only. Expenditure/commitment identities are exact;
    # negative remainder is allowed and must not be hidden.
    values = (10, 0, 0, 10, 10 - remainder, 0, 10 - remainder)
    record = {"projectId": project, "perimeter": "hrm", "fiscalStart": "2026-04-01",
              "asOf": "2026-09-30", "knownOn": "2026-11-25",
              "stage": "quarterly_capital_report_candidate", "unit": "integer_cad_cents",
              "sourceArtifactSha256": "a" * 64,
              "rows": {k: {"value": v, "locator": "synthetic cell " + k}
                       for k, v in zip(model.ROLES, values)}}
    record.update(overrides)
    raw = json.dumps(record).encode()
    return raw, hashlib.sha256(raw).hexdigest()


def screen(**kwargs):
    args = {"donor_id": "DONOR001", "recipient_id": "RECIP001", "amount": 2,
            "unit": "integer_cad_cents", "cutoff": "2026-12-07", "donor_kind": "project_candidate"}
    args.update(kwargs)
    return model.screen_transfer(**args)


class ProjectTransferScreenTests(unittest.TestCase):
    def test_counterfactual_conservation_and_negative_remainders(self):
        for d, r, a in itertools.product(range(-2, 3), range(-2, 3), range(1, 4)):
            result = screen(donor=quarter("DONOR001", d), recipient=quarter("RECIP001", r), amount=a)
            self.assertEqual(result["arithmeticBlockers"], [])
            s = result["scenario"]
            self.assertEqual(s["noTransfer"], {"donorRemainderCents": d, "recipientRemainderCents": r})
            self.assertEqual(s["withTransfer"], {"donorRemainderCents": d - a, "recipientRemainderCents": r + a})
            self.assertEqual(sum(s["noTransfer"].values()), sum(s["withTransfer"].values()))
            self.assertEqual(s["donorBudgetDeltaCents"] + s["recipientBudgetDeltaCents"], 0)
            self.assertEqual(s["pairedBudgetDeltaCents"], 0)
            self.assertEqual(s["donorRemainderNegative"], d < a)
            self.assertEqual(s["recipientRemainderNegative"], r < -a)
            self.assertIsNone(result["currentFundingAvailable"])
            self.assertIsNone(result["actualPayments"])
            self.assertEqual(result["actualLedgerPostings"], [])
            for gate in ("financialAuthorityVerified", "donorServiceObligationsVerified",
                         "recipientProjectCostVerified", "sourceArtifactVerified", "collectionAuthorized",
                         "modelAdmissionAllowed", "publicationAllowed", "realWorldActionAllowed",
                         "actualDecisionAdopted", "simulatedDecisionAdopted"):
                self.assertIs(result[gate], False)

    def test_missing_unreconciled_or_unlabelled_inputs_withhold_scenario(self):
        d, r = quarter("DONOR001", 5), quarter("RECIP001", 1)
        self.assertEqual(screen()["arithmeticBlockers"], ["donor_quarter_missing", "recipient_quarter_missing"])
        self.assertIsNone(screen(donor=d)["scenario"])
        self.assertIsNone(screen(recipient=r)["scenario"])
        self.assertIsNone(screen(donor=d, recipient=r, unit="unlabelled_source_integer")["scenario"])
        self.assertIn("donor_project_scope_unverified", screen(donor=d, recipient=r, donor_kind="unverified")["arithmeticBlockers"])
        self.assertIsNone(screen(donor=d, recipient=r, donor_kind="unverified")["scenario"])
        u = quarter("DONOR001", 5, unit="unlabelled_source_integer")
        self.assertIn("donor_currency_or_scale_unverified", screen(donor=u, recipient=r)["arithmeticBlockers"])
        for value in (None, 9):
            doc = json.loads(d[0]); doc["rows"]["reported_available_budget"]["value"] = value
            raw = json.dumps(doc).encode()
            result = screen(donor=(raw, hashlib.sha256(raw).hexdigest()), recipient=r)
            self.assertIsNone(result["scenario"])
            self.assertIn("donor_quarter_not_reconciled", result["arithmeticBlockers"])

    def test_refuses_nonmatched_inputs_and_lookahead(self):
        d, r = quarter("DONOR001", 5), quarter("RECIP001", 1)
        for patch in ({"recipient_id": "DONOR001"}, {"recipient_id": "WRONG001"},
                      {"amount": True}, {"amount": 0}, {"amount": -1}, {"amount": model.LIMIT + 1},
                      {"unit": "USD"}, {"donor_kind": "pool"}, {"cutoff": "2026-11-24"},
                      {"recipient": quarter("RECIP001", 1, sourceArtifactSha256="b" * 64)},
                      {"recipient": quarter("RECIP001", 1, asOf="2026-06-30")},
                      {"recipient": quarter("RECIP001", 1, knownOn="2026-11-26")},
                      {"recipient": quarter("RECIP001", 1, perimeter="halifax-water")},
                      {"recipient": (r[0], "0" * 64)}):
            args = {"donor": d, "recipient": r}; args.update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                screen(**args)

    def test_reported_fire_transfer_not_funded_without_qualified_quarters(self):
        # Retained secondary agenda proposal is source dollars, not verified CAD.
        result = screen(donor_id="CB000088", recipient_id="CB200014", amount=675000,
                        unit="unlabelled_source_integer")
        self.assertEqual(result["arithmeticBlockers"], ["donor_quarter_missing", "recipient_quarter_missing",
                                                          "transfer_currency_or_scale_unverified"])
        self.assertIsNone(result["scenario"])
        self.assertIsNone(result["currentFundingAvailable"])
        self.assertFalse(result["simulatedDecisionAdopted"])
        pool = screen(donor_id="CAPPOOL", recipient_id="CR000007", amount=250000,
                      donor_kind="unverified", unit="unlabelled_source_integer")
        self.assertIn("donor_project_scope_unverified", pool["arithmeticBlockers"])
        self.assertIsNone(pool["scenario"])
