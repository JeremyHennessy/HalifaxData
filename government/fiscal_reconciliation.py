"""Offline arithmetic diagnostic for a supplied fiscal statement candidate.

No source retrieval, observation admission, actual postings or publication.
A candidate is a transcription, not the underlying source or review receipt.
"""
import datetime as dt
import hashlib
import json
import re

VERSION = "fiscal-reconciliation-v1"
PERIMETERS = ("hrm", "halifax-water", "nova-scotia", "canada")
MAX_CENTS = 10**15
MAX_BYTES = 65536
CONTRACTS = {
    "operating_result": ("total_revenue", "total_expense", "reported_surplus_or_deficit"),
    "financial_position": ("total_assets", "total_liabilities", "reported_net_assets"),
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(value):
    require(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value), "Canonical SHA-256 required")

def day(value):
    require(type(value) is str, "Canonical date required")
    try:
        parsed = dt.date.fromisoformat(value)
    except ValueError:
        raise ValueError("Canonical date required") from None
    require(parsed.isoformat() == value, "Canonical date required")
    return parsed

def strict_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "Duplicate JSON key")
        obj[key] = value
    return obj

def fields(obj, keys):
    require(type(obj) is dict and set(obj) == set(keys), "Unexpected or missing fields")

def reconcile(raw, *, expected_sha256):
    """Compare only like-for-like totals for one declared perimeter and scope."""
    sha(expected_sha256)
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "Invalid candidate bytes")
    require(hashlib.sha256(raw).hexdigest() == expected_sha256, "Candidate hash mismatch")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object)
    fields(doc, ("perimeter", "statement", "stage", "scope", "currency", "unit", "periodStart",
                 "periodEndExclusive", "sourceArtifactSha256", "rows"))
    require(doc["perimeter"] in PERIMETERS, "Unknown perimeter")
    kind = doc["statement"]
    require(type(kind) is str and kind in CONTRACTS, "Unsupported statement")
    require(doc["stage"] in ("audited_actual_candidate", "approved_budget_candidate", "forecast_candidate"),
            "Explicit accounting stage required")
    require(kind != "financial_position" or doc["stage"] == "audited_actual_candidate",
            "Financial position contract is restricted to claimed audited actuals")
    require(doc["scope"] in ("consolidated_candidate", "unconsolidated_candidate"), "Explicit statement scope required")
    require(doc["currency"] == "CAD" and doc["unit"] == "integer_cad_cents", "Explicit CAD cents required")
    first, last = day(doc["periodStart"]), day(doc["periodEndExclusive"])
    require(1 <= (last-first).days <= 366, "Bounded positive reporting period required")
    sha(doc["sourceArtifactSha256"])
    roles = CONTRACTS[kind]
    rows = doc["rows"]
    fields(rows, roles)
    values = {}
    for role in roles:
        row = rows[role]
        fields(row, ("cents", "locator"))
        value, locator = row["cents"], row["locator"]
        require(value is None or (type(value) is int and abs(value) <= MAX_CENTS), "Integer cents or null required")
        require((value is None and locator is None) or
                (value is not None and type(locator) is str and 0 < len(locator) <= 160 and
                 locator == locator.strip() and all(ord(c) >= 32 for c in locator)),
                "Known value requires explicit source locator; unknown requires null")
        values[role] = value
    left, right, stated = (values[k] for k in roles)
    calculated = left-right if left is not None and right is not None else None
    residual = calculated-stated if calculated is not None and stated is not None else None
    return {
        "schemaVersion": VERSION, "classification": "unadmitted_candidate_arithmetic_only",
        "candidateSha256": expected_sha256, "claimedSourceArtifactSha256": doc["sourceArtifactSha256"],
        "perimeter": doc["perimeter"], "statement": kind, "stage": doc["stage"], "scope": doc["scope"],
        "periodStart": doc["periodStart"], "periodEndExclusive": doc["periodEndExclusive"],
        "unit": doc["unit"], "declaredValuesCents": values,
        "calculatedDifferenceCents": calculated, "residualCents": residual,
        "status": "unknown" if residual is None else ("balances_exactly" if residual == 0 else "nonzero_residual"),
        "sourceArtifactVerified": False, "stageVerified": False, "scopeVerified": False,
        "monetaryScaleVerified": False, "independentReviewCompleted": False,
        "actualLedgerPostings": [], "actualLedgerBalance": None,
        "modelAdmissionAllowed": False, "publicationAllowed": False, "realWorldActionAllowed": False,
    }
