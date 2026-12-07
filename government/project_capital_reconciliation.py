"""Offline project-quarter candidate arithmetic; never grants financial authority.

The source-local unit can be unknown currency/scale. Dashes must be supplied
as None unless the original table explicitly defines a numeric meaning.
"""
import datetime as dt
import hashlib
import json
import re

ROLES = ("opening_remaining_budget", "new_budget", "signed_budget_adjustments",
         "reported_available_budget", "ytd_expenditures", "outstanding_commitments",
         "reported_expenditures_and_commitments")
LIMIT = 10**15


def require(ok, message):
    if not ok:
        raise ValueError(message)


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def date(value):
    require(type(value) is str, "Date required")
    parsed = dt.date.fromisoformat(value)
    require(parsed.isoformat() == value, "Canonical date required")
    return parsed


def sha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def reconcile(raw, *, expected_sha256):
    require(type(raw) is bytes and 0 < len(raw) <= 65536 and sha(expected_sha256), "Invalid candidate")
    require(hashlib.sha256(raw).hexdigest() == expected_sha256, "Candidate hash mismatch")
    doc = json.loads(raw.decode("utf-8"), object_pairs_hook=strict_object)
    require(type(doc) is dict and set(doc) == {"projectId", "perimeter", "fiscalStart", "asOf", "knownOn",
            "stage", "unit", "sourceArtifactSha256", "rows"}, "Unexpected candidate fields")
    require(doc["perimeter"] == "hrm" and doc["stage"] == "quarterly_capital_report_candidate", "Wrong accounting perimeter or stage")
    require(type(doc["projectId"]) is str and re.fullmatch(r"[A-Z0-9]{3,24}", doc["projectId"]), "Source-local project ID required")
    require(doc["unit"] in ("integer_cad_cents", "unlabelled_source_integer"), "Explicit unit required")
    require(sha(doc["sourceArtifactSha256"]), "Claimed source hash required")
    start, end, known = map(date, (doc["fiscalStart"], doc["asOf"], doc["knownOn"]))
    require((start.month, start.day) == (4, 1) and end in (dt.date(start.year, 6, 30),
            dt.date(start.year, 9, 30), dt.date(start.year, 12, 31), dt.date(start.year + 1, 3, 31))
            and known >= end, "Invalid HRM fiscal quarter or knowledge date")
    rows = doc["rows"]
    require(type(rows) is dict and set(rows) == set(ROLES), "Exact accounting roles required")
    values = {}
    for role in ROLES:
        row = rows[role]
        require(type(row) is dict and set(row) == {"value", "locator"}, "Invalid row")
        value, locator = row["value"], row["locator"]
        require(value is None or (type(value) is int and abs(value) <= LIMIT), "Integer or unknown required")
        require(type(locator) is str and 0 < len(locator) <= 200 and locator == locator.strip()
                and all(ord(c) >= 32 for c in locator), "Original cell locator required, including unknown cells")
        values[role] = value
    opening, new, amendments, available, expenditure, commitments, combined = (values[k] for k in ROLES)
    def total(*parts):
        return None if None in parts else sum(parts)
    def difference(a, b):
        return None if a is None or b is None else a - b
    def check(calculated, reported):
        residual = difference(calculated, reported)
        return {"calculated": calculated, "reported": reported, "residual": residual,
                "status": "unknown" if residual is None else "balances_exactly" if residual == 0 else "nonzero_residual"}
    budget_check = check(total(opening, new, amendments), available)
    combined_check = check(total(expenditure, commitments), combined)
    # Only calculate a remainder when both input identities reconcile. It is
    # never a cash balance, available funding, appropriation or verified savings.
    remainder = difference(available, combined) if all(x["status"] == "balances_exactly" for x in (budget_check, combined_check)) else None
    return {"classification": "unadmitted_project_quarter_arithmetic_only", "candidateSha256": expected_sha256,
            "claimedSourceArtifactSha256": doc["sourceArtifactSha256"], "projectId": doc["projectId"],
            "perimeter": doc["perimeter"], "fiscalStart": doc["fiscalStart"], "asOf": doc["asOf"],
            "knownOn": doc["knownOn"], "stage": doc["stage"], "unit": doc["unit"], "declaredValues": values,
            "budgetIdentity": budget_check, "expenditureCommitmentIdentity": combined_check,
            "arithmeticRemainder": remainder, "cashAvailable": None, "currentFundingAvailable": None,
            "actualPayments": None, "actualLedgerPostings": [], "sourceArtifactVerified": False,
            "scopeVerified": False, "financialAuthorityVerified": False, "collectionAuthorized": False,
            "publicationAllowed": False, "modelAdmissionAllowed": False, "realWorldActionAllowed": False}


def screen_transfer(*, donor_id, recipient_id, amount, unit, cutoff, donor_kind, donor=None, recipient=None):
    """Counterfactual internal budget transfer, not cash or spending authority.

    Each supplied quarter is (candidate_bytes, expected_sha256). Require one
    matched HRM report, explicit CAD cents and a caller-classified project
    donor; do not bridge unknown units or an unverified pool/reserve scope. Both balances remain candidate arithmetic.
    """
    require(all(type(x) is str and re.fullmatch(r"[A-Z0-9]{3,24}", x)
                for x in (donor_id, recipient_id)) and donor_id != recipient_id,
            "Two distinct source-local project IDs required")
    require(type(amount) is int and 0 < amount <= LIMIT, "Positive transfer integer required")
    require(unit in ("integer_cad_cents", "unlabelled_source_integer"), "Explicit transfer unit required")
    require(donor_kind in ("project_candidate", "unverified"), "Explicit donor scope required")
    known_cutoff = date(cutoff)
    results, blockers = {}, []
    if donor_kind != "project_candidate":
        blockers.append("donor_project_scope_unverified")
    for role, project_id, item in (("donor", donor_id, donor), ("recipient", recipient_id, recipient)):
        if item is None:
            blockers.append(role + "_quarter_missing")
            continue
        require(type(item) is tuple and len(item) == 2, "Exact candidate bytes and hash required")
        result = reconcile(item[0], expected_sha256=item[1])
        require(result["projectId"] == project_id, "Project ID mismatch")
        require(date(result["knownOn"]) <= known_cutoff, "Quarter not known at cutoff")
        results[role] = result
        if result["arithmeticRemainder"] is None:
            blockers.append(role + "_quarter_not_reconciled")
        if result["unit"] != "integer_cad_cents":
            blockers.append(role + "_currency_or_scale_unverified")
    if unit != "integer_cad_cents":
        blockers.append("transfer_currency_or_scale_unverified")
    if len(results) == 2:
        match_fields = ("perimeter", "fiscalStart", "asOf", "knownOn", "claimedSourceArtifactSha256")
        require(all(results["donor"][k] == results["recipient"][k] for k in match_fields),
                "Both projects must belong to one matched quarterly report")
    scenario = None
    if not blockers:
        d = results["donor"]["arithmeticRemainder"]
        r = results["recipient"]["arithmeticRemainder"]
        scenario = {"noTransfer": {"donorRemainderCents": d, "recipientRemainderCents": r},
                    "withTransfer": {"donorRemainderCents": d - amount, "recipientRemainderCents": r + amount},
                    "donorBudgetDeltaCents": -amount, "recipientBudgetDeltaCents": amount,
                    "pairedBudgetDeltaCents": 0,
                    "donorRemainderNegative": d - amount < 0,
                    "recipientRemainderNegative": r + amount < 0}
    return {"classification": "conditional_matched_project_transfer_arithmetic_not_authority",
            "donorProjectId": donor_id, "recipientProjectId": recipient_id, "donorKind": donor_kind,
            "proposedAmount": amount, "proposedUnit": unit, "cutoff": cutoff,
            "quarterCandidates": {role: {k: result[k] for k in ("candidateSha256", "claimedSourceArtifactSha256", "fiscalStart", "asOf", "knownOn", "unit")}
                                  for role, result in results.items()},
            "arithmeticBlockers": blockers, "scenario": scenario,
            "financialAuthorityVerified": False, "donorServiceObligationsVerified": False,
            "recipientProjectCostVerified": False, "sourceArtifactVerified": False,
            "currentFundingAvailable": None, "actualPayments": None, "actualLedgerPostings": [],
            "collectionAuthorized": False, "modelAdmissionAllowed": False,
            "publicationAllowed": False, "realWorldActionAllowed": False,
            "actualDecisionAdopted": False, "simulatedDecisionAdopted": False}
