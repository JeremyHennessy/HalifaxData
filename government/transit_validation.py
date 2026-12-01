"""Retrospective diagnostic of a constant percentage comparator, not a forecast."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = "bf72517583e3f9bec89fe5a776046df268b877d35a0bae6791f0bc0fcad72fb9"
RECEIPT = "fe25249bb223ba7a22cd3997ba0136b28a2088dce98a0c80f849e55c34e263b4"
YEARS = tuple(f"{y}/{(y+1)%100:02}" for y in range(2018, 2025))

def pinned(raw, expected):
    if type(raw) is not bytes or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Exact accepted projection or receipt required")
    return json.loads(raw)

def diagnostic(bundle_bytes, receipt_bytes):
    b, r = pinned(bundle_bytes, BUNDLE), pinned(receipt_bytes, RECEIPT)
    if r["status"] != "accepted" or r["bundleSha256"] != BUNDLE:
        raise ValueError("Receipt mismatch")
    rows = [row for row in b["records"] if row["groupId"] == "reliability"]
    if tuple(row["yearAsReported"] for row in rows) != YEARS:
        raise ValueError("Unexpected fiscal label sequence")
    if any(row["unit"] != "percent" or type(row["value"]) is not int
           or not 0 <= row["value"] <= 100 for row in rows):
        raise ValueError("Unexpected reported percentage")
    transitions = []
    for earlier, later in zip(rows, rows[1:]):
        delta = later["value"] - earlier["value"]
        transitions.append({
            "earlierId": earlier["id"], "laterId": later["id"],
            "earlierLabel": earlier["yearAsReported"], "laterLabel": later["yearAsReported"],
            "constantComparatorPercent": earlier["value"],
            "laterReportedPercent": later["value"], "signedDifferencePercentagePoints": delta,
            "absoluteDifferencePercentagePoints": abs(delta)})
    differences = [t["signedDifferencePercentagePoints"] for t in transitions]
    return {
        "classification": "retrospective_reported_label_diagnostic_not_as_of_backtest",
        "evidence": {"bundleSha256": BUNDLE, "receiptSha256": RECEIPT,
                     "reviewedOn": r["reviewedOn"], "reviewId": r["evidenceId"]},
        "transitions": transitions,
        "summary": {"transitionCount": len(differences),
                    "equal": sum(d == 0 for d in differences),
                    "higher": sum(d > 0 for d in differences),
                    "lower": sum(d < 0 for d in differences),
                    "meanAbsoluteDifferencePercentagePoints": {
                        "numerator": sum(abs(d) for d in differences),
                        "denominator": len(differences)},
                    "maximumAbsoluteDifferencePercentagePoints": max(map(abs, differences))},
        "historicalAsOfAvailabilityVerified": False,
        "historicalMethodComparabilityVerified": False,
        "observationDenominatorsKnown": False,
        "currentPerformance": None,
        "causalEffect": None,
        "calibratedPredictionInterval": None,
        "mobilityModelPredictiveValidation": False,
        "commonModelHorizonVerified": False,
        "collectionAuthorized": False, "publicationAllowed": False,
        "realWorldActionAllowed": False,
        "limitations": [
            "All seven rounded percentages were reviewed together in 2026; earlier-year information availability is not established.",
            "Fiscal labels are not exact dates; no year-specific historical targets, counts, weights or methods are inferred.",
            "The adjacent-label constant comparator is descriptive and is not the no-additional-program causal counterfactual.",
            "Variation does not identify intervention effects, validate the conditional mobility model, or establish future uncertainty bounds."]}

def run(root=ROOT):
    return diagnostic((root / "data/transit/records.json").read_bytes(),
                      (root / "data/transit/publication-review.json").read_bytes())

if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
