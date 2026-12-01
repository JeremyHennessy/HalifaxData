"""Replayable, offline council portfolio comparison; never an adopted decision."""
from government import city_state as state

VERSION = "council-portfolio-v1"
# Explicit model contracts; unlike service outcomes, CAD envelope units are comparable.
CONTRACTS = {
    "assessment-proposal-v1": ("hrm-facilities", "allocationCents", "no_additional_work"),
    "mobility-feasibility-v1": ("hrm-transit", "hypotheticalAllocationCents", "no_additional_work"),
    "housing-capacity-v1": ("hrm-planning", "hypotheticalReservationCents", "no_additional_program"),
}

def proposal(wrapper, *, mode, envelope_cents, members, root=state.ROOT):
    s = state.verify_snapshot(wrapper)
    state.require(wrapper == state.snapshot(root, s["cutoff"]), "Snapshot does not reproduce from pinned evidence")
    state.require(mode in ("realistic", "integrated"), "Unknown authority mode")
    cap = state.integer(envelope_cents, 0, state.MAX_CENTS)
    state.require(isinstance(members, list) and 1 <= len(members) <= len(CONTRACTS), "Bounded member list required")
    seen = set()
    inputs, lines = [], []
    for member in members:
        state.require(isinstance(member, dict) and set(member) == {"record", "alternativeId"}, "Explicit proposal and alternative required")
        record = member["record"]
        p = record["proposal"]
        version = p["schemaVersion"]
        state.require(version in CONTRACTS and version not in seen, "One registered proposal per department; no nested portfolios")
        seen.add(version)
        authority, allocation_key, baseline_id = CONTRACTS[version]
        state.require(p["snapshotId"] == wrapper["id"] and p["mode"] == mode and p["authorityId"] == authority, "Incompatible proposal context")
        state.require(record == state.rebuild_proposal(wrapper, p, root=root), "Member proposal cannot be reproduced")
        matches = [a for a in p["alternatives"] if a["id"] == member["alternativeId"]]
        baselines = [a for a in p["alternatives"] if a["id"] == baseline_id]
        state.require(len(matches) == len(baselines) == 1, "Unrecognized alternative")
        a, baseline = matches[0], baselines[0]
        envelope = state.integer(a["assumedEnvelopeCents"], 0, state.MAX_CENTS)
        allocated = state.integer(a[allocation_key], 0, envelope)
        state.require(a["unallocatedCents"] == envelope - allocated and baseline["assumedEnvelopeCents"] == 0, "Envelope conservation failure")
        inputs.append(member)
        lines.append({"proposalId": record["id"], "authorityId": authority, "schemaVersion": version,
                      "consideredAlternativeId": a["id"], "comparatorAlternativeId": baseline_id,
                      "envelopeCents": envelope, "conditionalAllocationCents": allocated,
                      "unusedDepartmentEnvelopeCents": envelope - allocated,
                      "consideredAlternative": a, "noAdditionalProgramComparator": baseline})
    inputs.sort(key=lambda x: x["record"]["proposal"]["schemaVersion"])
    lines.sort(key=lambda x: x["schemaVersion"])
    total = sum(x["envelopeCents"] for x in lines)
    allocation = sum(x["conditionalAllocationCents"] for x in lines)
    body = {"schemaVersion": VERSION, "snapshotId": wrapper["id"], "cutoff": s["cutoff"], "mode": mode,
            "classification": "hypothetical_shared_envelope_comparison_not_adoption",
            "assumptions": {"envelopeCents": cap, "members": inputs, "currency": "CAD", "perimeter": "hrm"},
            "departmentComparisons": lines,
            "budgetCheck": {"assumedSharedEnvelopeCents": cap, "requestedDepartmentEnvelopesCents": total,
                            "conditionalAllocationCents": allocation, "remainingUnassignedCents": max(0, cap-total),
                            "envelopeShortfallCents": max(0, total-cap), "fitsAssumedEnvelope": total<=cap,
                            "actualFundingVerified": False},
            "realHalifax": {"currentFinancialPosition": None, "currentServiceOutcomes": None},
            "jointServiceOutcome": None, "selectedAlternative": None,
            "independentReview": {k: "not_completed" for k in ("legal", "finance", "science", "audit")},
            "decision": {"status": "blocked_pending_review" if total<=cap else "blocked_shared_envelope",
                         "reason": "No actual authority, funding, joint feasibility or independent review."},
            "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "limitations": ["Reserve full department envelopes, not only conditional allocations; no double-use of the shared cap.",
                            "No cross-perimeter transfers; no actual budget or expenditure.",
                            "Separate service quantities are not added or ranked. Cross-department resource conflicts and common horizon remain unverified.",
                            "No-additional-program comparators are hypothetical, not forecasts of Real Halifax."]}
    # Freeze input/output object from caller mutation, using the same canonical serialization.
    import json
    body = json.loads(state.canonical(body))
    return {"id": state.identity(body), "proposal": body}

def require_prior_members(p, prior_proposals):
    """A portfolio can reference only exact proposals already persisted in this history."""
    if p["schemaVersion"] == VERSION:
        for member in p["assumptions"]["members"]:
            obj = member["record"]
            state.require(prior_proposals.get(obj["id"]) == obj, "Council member must be an exact prior stored proposal")
