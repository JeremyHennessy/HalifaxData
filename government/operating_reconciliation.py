"""Offline arithmetic diagnostics of retained HRM operating-fund observations."""
import hashlib
import json
import re
from decimal import Decimal, localcontext
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = "11e06c5f27b27eeb0f64075d94fa082ca2b9a7fb366b2385397ec81ceba6e628"
RECEIPT = "37cb0da41bb386099046454475af3e88d1530bd29ae33fd00628eb11707083de"
KEYS = ("total_revenues", "total_expenditures",
        "operating_surplus_deficit_before_financing_and_transfers",
        "total_financing_and_transfers", "annual_surplus_deficit_")

def pinned(raw, digest):
    if type(raw) is not bytes or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Exact retained bytes required")
    return json.loads(raw)

def value(slot):
    raw = slot["rawValue"]
    if slot["presence"] == "missing" and raw is None:
        return None
    if (slot["presence"] != "present" or type(raw) is not str
            or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw)):
        raise ValueError("Unexpected monetary slot")
    return Decimal(raw)

def identity(name, values, keys, sign):
    a, b, c = (values[k] for k in keys)
    with localcontext() as ctx:
        ctx.prec = 48
        residual = None if None in (a, b, c) else a + sign * b - c
    return {"identity": name, "fields": list(keys),
            "residual": None if residual is None else str(residual),
            "status": "missing" if residual is None else
            ("reconciles" if residual == 0 else "requires_review")}

def diagnostic(bundle_bytes, receipt_bytes):
    bundle, receipt = pinned(bundle_bytes, BUNDLE), pinned(receipt_bytes, RECEIPT)
    if receipt["status"] != "accepted" or receipt["bundleSha256"] != BUNDLE:
        raise ValueError("Receipt mismatch")
    rows = [r for r in bundle["records"] if r["municipalityLabel"] == "HRM"
            and r["municipalityType"] == "Regional Municipality"]
    expected = {f"{y}-{(y+1)%100:02d}" for y in range(2013, 2024)}
    if len(rows) != len(expected) or {r["fiscalYearLabel"] for r in rows} != expected:
        raise ValueError("Unexpected HRM fiscal coverage")
    years = []
    for r in sorted(rows, key=lambda x: x["fiscalYearLabel"]):
        if (r["currency"] is not None or r["multiplier"] is not None
                or r["exactAccountingPolicyVerified"] is not False
                or r["stage"] != "reported_fir_observation"
                or r["unit"] != "source_reported_monetary_unit"):
            raise ValueError("Unexpected accounting scope or unit")
        v = {k: value(r["measures"][k]) for k in KEYS}
        checks = [identity("revenue_less_expenditure", v, KEYS[:3], -1),
                  identity("operating_result_plus_financing", v, KEYS[2:], 1)]
        years.append({"year": r["fiscalYearLabel"], "recordId": r["id"],
                      "sourceLocator": r["provenance"]["sourceLocator"], "checks": checks})
    statuses = [c["status"] for y in years for c in y["checks"]]
    return {"classification": "private_retained_operating_fund_arithmetic_only",
            "bundleSha256": BUNDLE, "receiptSha256": RECEIPT,
            "reviewId": receipt["evidenceId"], "reviewedOn": receipt["reviewedOn"],
            "years": years, "counts": {s: statuses.count(s) for s in
                                      ("reconciles", "missing", "requires_review")},
            "currency": None, "multiplier": None, "actualLedgerBalance": None,
            "actualLedgerPostings": [], "currentFinancesVerified": False,
            "accountingPolicyVerified": False, "modelAdmissionAllowed": False,
            "collectionAuthorized": False, "publicationAllowed": False,
            "realWorldActionAllowed": False}

def run(root=ROOT):
    p = Path(root) / "data" / "municipal"
    return diagnostic((p / "records.json").read_bytes(),
                      (p / "publication-review.json").read_bytes())

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
