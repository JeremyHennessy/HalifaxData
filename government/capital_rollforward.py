"""Historical HRM capital roll-forward arithmetic on the retained accepted projection.

Never estimates current assets, cash, infrastructure condition or actual ledger balances.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = "4136b3b3cd3f48c8d6ebf044f5657f5a8825169b6af9983461ff044e8189109f"
RECEIPT = "8b90520786a3a96f82ab9d2dcc406bafae6079d25d4f331d9ae83ac140d27262"
MEASURES = (
    "gross_cost_opening", "additions", "disposals_write_downs", "gross_cost_closing",
    "accumulated_amortization_opening", "annual_amortization",
    "amortization_adjustments_disposals", "accumulated_amortization_second_column",
    "net_book_value",
)

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pinned(raw, expected):
    require(type(raw) is bytes and hashlib.sha256(raw).hexdigest() == expected,
            "Exact retained evidence bytes required")
    return json.loads(raw)

def diagnostic(bundle_bytes, receipt_bytes):
    bundle, receipt = pinned(bundle_bytes, BUNDLE), pinned(receipt_bytes, RECEIPT)
    require(receipt["status"] == "accepted" and receipt["bundleSha256"] == BUNDLE,
            "Receipt mismatch")
    rows = [row for row in bundle["records"] if
            row["sourceMunicipalityLabel"] == "Halifax Regional Municipality"
            and row["rowRole"] == "municipality"]
    require(len(rows) == 1, "Expected exactly one source-local HRM row")
    row = rows[0]
    require(row["id"] == "municipal-capital-2022-p46-r2" and
            row["fiscalYear"] == "2021-2022", "Unexpected capital row")
    values = row["values"]
    require(tuple(v["measure"] for v in values) == MEASURES, "Unexpected measures")
    for i, v in enumerate(values):
        require(v["availability"] == "reported" and v["currency"] is None and
                v["unitMultiplier"] is None and
                v["unit"] == "unlabelled_source_monetary_number" and
                type(v["value"]) is str and re.fullmatch(r"-?[0-9]+", v["value"]) and
                v["sourceColumn"] == i + 1, "Unexpected value, unit or locator")
        if i in (0, 3, 4, 7, 8):
            require(v["measureType"] == "stock" and
                    v["asOf"] == ("2021-03-31" if i in (0, 4) else "2022-03-31"),
                    "Unexpected stock date")
        else:
            require(v["measureType"] == "period_movement" and
                    v["periodStart"] == "2021-04-01" and v["periodEnd"] == "2022-03-31",
                    "Unexpected movement period")
    numbers = [int(v["value"]) for v in values]
    g0, add, disp, g1, a0, amort, adjust, a1, nbv = numbers
    def check(name, inputs, computed, reported_index):
        reported = numbers[reported_index]
        return {"identity": name, "inputIds": [values[i]["id"] for i in inputs],
                "reportedId": values[reported_index]["id"], "calculated": str(computed),
                "reported": str(reported), "residual": str(computed - reported)}
    checks = [
        check("gross_cost_rollforward", (0, 1, 2), g0 + add + disp, 3),
        check("accumulated_amortization_rollforward", (4, 5, 6), a0 + amort + adjust, 7),
        check("closing_net_book_value", (3, 7), g1 - a1, 8),
    ]
    return {
        "classification": "retained_historical_source_number_arithmetic_only",
        "evidence": {"bundleSha256": BUNDLE, "receiptSha256": RECEIPT,
                     "reviewId": receipt["evidenceId"], "reviewedOn": receipt["reviewedOn"],
                     "sourceLocator": row["sourceLocator"], "rowId": row["id"]},
        "fiscalYear": row["fiscalYear"], "unit": "unlabelled_source_monetary_number",
        "currency": None, "unitMultiplier": None, "checks": checks,
        "allDisplayIdentitiesReconcile": all(c["residual"] == "0" for c in checks),
        "assetCondition": None, "currentAssetValue": None, "currentCash": None,
        "actualLedgerBalance": None, "actualLedgerPostings": [],
        "sourceAccountingPolicyVerified": False, "independentAuditOpinionEstablished": False,
        "currentStatusVerified": False, "modelAdmissionAllowed": False,
        "collectionAuthorized": False, "publicationAllowed": False, "realWorldActionAllowed": False,
    }

def run(root=ROOT):
    folder = Path(root) / "data" / "municipal-capital"
    return diagnostic((folder / "records.json").read_bytes(),
                      (folder / "publication-review.json").read_bytes())

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
