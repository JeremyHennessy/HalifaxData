"""Offline shared resource accounting for a draft evaluation window."""
import json
from government import city_state as state, prospective

VERSION = "shared-resource-diagnostic-v1"
POOLS = {
    "shared_staff_hours": "staff_hours",
    "shared_equipment_hours": "equipment_hours",
    "shared_servicing_review_slots": "review_slots",
}
MAX_QUANTITY = 100_000_000

def quantity(value):
    return None if value is None else state.integer(value, 0, MAX_QUANTITY)

def diagnostic(wrapper, *, protocol, capacities, demands, root=state.ROOT):
    s = state.verify_snapshot(wrapper)
    state.require(isinstance(protocol, dict) and set(protocol) == {"id", "proposal"}, "Exact protocol required")
    p = protocol["proposal"]
    state.require(p["schemaVersion"] == prospective.VERSION and p["snapshotId"] == wrapper["id"], "Protocol context mismatch")
    state.require(protocol == state.rebuild_proposal(wrapper, p, root=root), "Protocol cannot reproduce")
    portfolio = p["assumptions"]["portfolio"]["proposal"]
    departments = sorted(x["authorityId"] for x in portfolio["departmentComparisons"])
    state.require(isinstance(capacities, dict) and set(capacities) == set(POOLS), "Declare every shared pool or null")
    state.require(isinstance(demands, dict) and set(demands) == set(departments), "Declare every portfolio department")
    caps = {k: quantity(v) for k, v in capacities.items()}
    for row in demands.values():
        state.require(isinstance(row, dict) and set(row) == set(POOLS), "Declare every department/pool demand or null")
    ds = {d: {k: quantity(v) for k, v in demands[d].items()} for d in departments}
    rows = []
    for pool, unit in sorted(POOLS.items()):
        cap = caps[pool]
        unknown = [d for d in departments if ds[d][pool] is None]
        lower = sum(ds[d][pool] for d in departments if ds[d][pool] is not None)
        exact = lower if not unknown else None
        if cap is not None and lower > cap:
            status = "assumed_shortfall"
        elif cap is None or unknown:
            status = "unknown"
        else:
            status = "fits_assumed_pool"
        rows.append({"poolId": pool, "unit": unit, "assumedCapacity": cap,
                     "knownAssumedDemandLowerBound": lower,
                     "exactAssumedDemand": exact, "unknownDemandDepartments": unknown,
                     "minimumAssumedShortfall": None if cap is None else max(0, lower-cap),
                     "exactAssumedSpareCapacity": None if cap is None or exact is None else max(0, cap-exact),
                     "status": status})
    statuses = {r["status"] for r in rows}
    overall = "assumed_shortfall" if "assumed_shortfall" in statuses else (
        "unknown" if "unknown" in statuses else "fits_assumed_pools")
    body = {"schemaVersion": VERSION, "snapshotId": wrapper["id"], "cutoff": s["cutoff"], "mode": p["mode"],
            "classification": "synthetic_shared_pool_arithmetic_not_joint_feasibility",
            "assumptions": {"protocol": protocol, "capacities": caps, "demands": ds},
            "window": {"startInclusive": p["assumptions"]["startInclusive"],
                       "endExclusive": p["assumptions"]["endExclusive"]},
            "poolChecks": rows, "assumedPoolStatus": overall,
            "assumedBudgetFits": portfolio["budgetCheck"]["fitsAssumedEnvelope"],
            "commonModelHorizonVerified": False, "actualResourceCapacity": None,
            "jointServiceFeasibility": None, "selectedAlternative": None,
            "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "independentReview": {k: "not_completed" for k in ("legal", "finance", "science", "audit")},
            "decision": {"status": "blocked_pending_joint_feasibility_and_independent_review"},
            "limitations": ["Each pool is a distinct shared synthetic resource, not the department's total resources.",
                            "All capacities and demands are explicit assumptions for the draft window; no relation to departmental output is inferred.",
                            "Null is unknown; a declared zero is a synthetic assumption, not an observation.",
                            "Annual totals do not establish concurrent availability, skill/equipment compatibility or geographic constraints.",
                            "A fit is necessary under these assumptions only, not approval, staffing, scheduling or actual feasibility."]}
    body = json.loads(state.canonical(body))
    return {"id": state.identity(body), "proposal": body}

def rebuild(wrapper, p, *, root=state.ROOT):
    a = p["assumptions"]
    return diagnostic(wrapper, protocol=a["protocol"], capacities=a["capacities"], demands=a["demands"], root=root)

def require_prior_records(p, prior):
    if p["schemaVersion"] == VERSION:
        obj = p["assumptions"]["protocol"]
        state.require(prior.get(obj["id"]) == obj, "Exact prior protocol must already be stored")
