"""Offline comparison protocol. No observations, causal claims or actual approval."""
import datetime as dt
import json
from government import city_state as state, council

VERSION = "prospective-protocol-v1"
# Fixed metric registry: distinct quantities, never summed across departments.
METRICS = {
    "assessment-proposal-v1": ("historical_cohort_assessments_completed", "completed", "completed", "facility_assessments", "exact historical cohort identity and completed assessment records"),
    "mobility-feasibility-v1": ("on_time_timepoint_observations", "conditionalOnTimeCountLower", "conditionalOnTimeCountUpper", "timepoint_observations", "same timepoint definition, denominator, service period and observation method"),
    "housing-capacity-v1": ("supported_cohort_completions", "conditionalSupportedCompletionLower", "conditionalSupportedCompletionUpper", "housing_units", "same eligible supported cohort and verified completions, not permits or net additions"),
}

def day(value):
    state.require(type(value) is str, "Canonical ISO date required")
    try:
        parsed = dt.date.fromisoformat(value)
    except ValueError:
        raise ValueError("Canonical ISO date required") from None
    state.require(parsed.isoformat() == value, "Canonical ISO date required")
    return parsed

def protocol(wrapper, *, portfolio, start, end, root=state.ROOT):
    s = state.verify_snapshot(wrapper)
    state.require(isinstance(portfolio, dict) and set(portfolio) == {"id", "proposal"}, "Exact portfolio required")
    p = portfolio["proposal"]
    state.require(p["schemaVersion"] == council.VERSION and p["snapshotId"] == wrapper["id"], "Portfolio context mismatch")
    state.require(portfolio == state.rebuild_proposal(wrapper, p, root=root), "Portfolio cannot reproduce")
    first, last = day(start), day(end)
    state.require(first > day(s["cutoff"]) and 365 <= (last-first).days <= 366, "Use a one-year window after baseline cutoff")
    rows = []
    for line in p["departmentComparisons"]:
        version = line["schemaVersion"]
        metric, lo, hi, unit, scope = METRICS[version]
        a, b = line["consideredAlternative"], line["noAdditionalProgramComparator"]
        rows.append({"metricId": metric, "unit": unit, "department": line["authorityId"],
                     "requiredScope": scope, "direction": "higher",
                     "aiHalifaxConditional": {"lower": a[lo], "upper": a[hi]},
                     "noAdditionalProgramConditional": {"lower": b[lo], "upper": b[hi]},
                     "realHalifaxObserved": None, "comparisonResult": None,
                     "denominatorAssumption": a["conditionalShareLower"]["denominator"] if version == "mobility-feasibility-v1" else None,
                     "periodCompatibilityVerified": False,
                     "requiredEvidence": ["qualified_source_and_receipt", "valid_period_and_known_at", "matching_scope_and_unit", "independent_measurement_review"]})
    body = {"schemaVersion": VERSION, "snapshotId": wrapper["id"], "cutoff": s["cutoff"], "mode": p["mode"],
            "classification": "draft_evaluation_protocol_not_certified_preregistration",
            "assumptions": {"portfolio": portfolio, "startInclusive": start, "endExclusive": end},
            "metrics": rows, "actualObservationAdmissionEnabled": False,
            "independentTimestampVerified": False, "commonModelHorizonVerified": False,
            "actualPolicyEffect": None, "selectedAlternative": None, "actualLedgerPostings": [],
            "realWorldActionAllowed": False,
            "independentReview": {k: "not_completed" for k in ("legal", "finance", "science", "audit")},
            "decision": {"status": "blocked_pending_evidence_scope_and_independent_review"},
            "limitations": ["The window is proposed, not a certified registration date or verified model horizon.",
                            "Mobility assumptions do not specify an annual horizon; all period compatibility remains unverified.",
                            "Conditional model outputs are not predictive intervals; no-additional-program is not Real Halifax.",
                            "Observed differences would not establish causal effects. Missing values remain null."]}
    body = json.loads(state.canonical(body))
    return {"id": state.identity(body), "proposal": body}

def rebuild(wrapper, p, *, root=state.ROOT):
    a = p["assumptions"]
    return protocol(wrapper, portfolio=a["portfolio"], start=a["startInclusive"], end=a["endExclusive"], root=root)

def require_prior_records(p, prior):
    if p["schemaVersion"] == VERSION:
        obj = p["assumptions"]["portfolio"]
        state.require(prior.get(obj["id"]) == obj, "Exact prior portfolio must already be stored")
