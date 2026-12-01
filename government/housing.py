"""Offline housing program capacity bounds, not a housing forecast or approval."""
from government import city_state as state

VERSION = "housing-capacity-v1"
MAX_UNITS = 1_000_000

def proposal(wrapper, *, mode, eligible_units, planning_capacity, servicing_capacity,
             construction_capacity, budget_cents, support_per_unit_cents, root=state.ROOT):
    s = state.verify_snapshot(wrapper)
    state.require(wrapper == state.snapshot(root, s["cutoff"]), "Snapshot does not reproduce from pinned evidence")
    state.require(mode in ("realistic", "integrated"), "Unknown authority mode")
    eligible, planning, servicing, construction = (
        state.integer(v, 0, MAX_UNITS) for v in
        (eligible_units, planning_capacity, servicing_capacity, construction_capacity))
    budget = state.integer(budget_cents, 0, state.MAX_CENTS)
    support = state.integer(support_per_unit_cents, 1, state.MAX_CENTS)
    alternatives = []
    for key, envelope in (("no_additional_program", 0), ("half_envelope", budget // 2),
                          ("full_envelope", budget)):
        limits = {"eligible_cohort": eligible, "planning": planning,
                  "servicing": servicing, "construction": construction,
                  "municipal_support_envelope": envelope // support}
        upper = min(limits.values())
        reserved = upper * support
        journal = []
        if envelope:
            journal.append({"stage": "assumed_budget_capacity", "debit": "available_capacity",
                            "credit": "assumed_capacity_offset", "cents": envelope})
        if reserved:
            journal.append({"stage": "hypothetical_allocation", "debit": "planned_support_allocation",
                            "credit": "available_capacity", "cents": reserved})
        alternatives.append({"id": key, "limitsUnits": limits,
            "bindingConstraints": sorted(k for k, v in limits.items() if v == upper),
            "conditionalSupportedCompletionLower": 0, "conditionalSupportedCompletionUpper": upper,
            "assumedEnvelopeCents": envelope, "hypotheticalReservationCents": reserved,
            "unallocatedCents": envelope - reserved, "predictedCompletions": None,
            "actualNetNewUnits": None, "actualAffordableUnits": None,
            "ledger": {"world": "alternative", "perimeter": "hrm", "currency": "CAD",
                       "kind": "hypothetical_budgetary_memo", "entries": journal}})
    body = {"schemaVersion": VERSION, "snapshotId": wrapper["id"], "cutoff": s["cutoff"],
            "mode": mode, "authorityId": "hrm-planning",
            "classification": "synthetic_program_capacity_not_predictive",
            "historicalContext": {"housingEvidenceIds": [], "currentHousingNeed": None,
                                  "currentHousingPipeline": None, "currentAffordability": None},
            "assumptions": {"eligibleUnits": eligible, "planningCapacity": planning,
                "servicingCapacity": servicing, "constructionCapacity": construction,
                "budgetCents": budget, "supportPerUnitCents": support,
                "sameCohortAndHorizon": True, "horizon": "one hypothetical year",
                "eachCompletionRequiresAllStagesAndSupport": True,
                "actualFundingVerified": False},
            "alternatives": alternatives, "selectedAlternative": None,
            "independentReview": {k: "not_completed" for k in ("legal", "finance", "science", "audit")},
            "decision": {"status": "blocked_pending_review",
                         "reason": "No admitted housing baseline, delivery evidence, program authority or actual funding."},
            "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "limitations": ["All counts are synthetic capacity assumptions, not municipal observations.",
              "Stage capacities must refer to the same eligible cohort and horizon; overlap is unverified.",
              "Upper bound assumes every supported unit clears all stages within the horizon; zero is possible.",
              "Municipal support is not total construction cost or a commitment; no other funding is inferred.",
              "No affordability, displacement, net additions, zoning approval or causal outcome is inferred.",
              "Integrated mode confers no powers or transfers; utility, provincial and federal ledgers remain separate."]}
    return {"id": state.identity(body), "proposal": body}
