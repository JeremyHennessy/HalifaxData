"""Bounded period-eight housing follow-up on an authenticated private archive.

Separate same-period synthetic alternative, not canonical carry-forward. No
source access, actual construction, authority, publication or elapsed time.
"""
import json

from government import city_state as state
from government import citywide_policy as city
from government import operating_world_eighth_archive as eighth
from government import operating_world_linked_recovery as linked

VERSION = "matched-eighth-housing-recovery-v1"
MODES = ("realistic", "integrated")
RATES = (0, 2500, 5000, 7500, 10000)
FLOOR = 5000
need = state.require


def clone(value):
    return json.loads(state.canonical(value))


def alternatives(q):
    """Use only the failed modeled cohort and unused same-program resources."""
    cfg = q["assumptions"]["configuration"]
    housing = cfg["coreProfile"]["housing"]
    coeff = cfg["coreProfile"]["resourcePerUnit"]["hrm-planning"]
    row = q["programs"]["planning"]
    budget = q["simulatedBudget"]
    resources = q["resources"]
    stock = q["closingState"]["core"]["housingEligible"]
    cost = housing["supportPerUnitCents"]
    attempts = row["attempts"]
    failed = attempts - row["completed"]
    reserve = row["reservedCents"] - row["allocatedCents"]
    need(q["period"] == 8 and row["eligible"] and
         type(cost) is int and cost > 0 and
         0 <= failed <= stock and attempts <= row["modeledNeed"] and
         q["openingState"]["core"]["housingEligible"] - row["completed"] == stock and
         row["allocatedCents"] == attempts * cost and
         set(coeff) == set(resources) == set(city.POOLS) and
         row["resourceDemands"] == {k: attempts * v for k, v in coeff.items()},
         "Housing cohort or attempt basis mismatch")
    need(0 <= reserve <= budget["unallocatedReservedCents"] and
         budget["allocatedCents"] + budget["unallocatedReservedCents"] == budget["reservedCents"] and
         budget["reservedCents"] + budget["unassignedCents"] == budget["annualEnvelopeCents"] and
         sum(x["allocatedCents"] for x in q["programs"].values()) == budget["allocatedCents"] and
         sum(x["reservedCents"] for x in q["programs"].values()) == budget["reservedCents"] and
         sum(x["cents"] for x in q["simulatedLedger"]) == budget["allocatedCents"],
         "Opening budget or ledger mismatch")
    capacity = min(housing[k] for k in ("constructionCapacity", "planningCapacity", "servicingCapacity"))
    need(attempts <= capacity, "Original attempts exceed registered capacity")
    limits = [failed, reserve // cost, capacity - attempts]
    for k, v in resources.items():
        demand = v["demand"]
        cap = v["capacity"]
        n = coeff[k]
        need(type(n) is int and n >= 0 and type(demand) is int and
             demand == sum(x["resourceDemands"][k] for x in q["programs"].values()) and
             (demand == 0 if cap is None else type(cap) is int and 0 <= demand <= cap),
             "Opening shared resource mismatch")
        if n:
            limits.append(0 if cap is None else (cap - demand) // n)
    maximum = min(limits)
    need(maximum >= 0, "Negative recovery capacity")
    target = (10000 + FLOOR - 1) // FLOOR
    # Select without observing any result tape. Only two attempts are needed
    # for one modeled unit at the declared floor; otherwise defer.
    chosen = target if maximum >= target else 0

    def case(n, rate):
        need(0 <= n <= maximum and rate in RATES, "Recovery bound")
        completed = n * rate // 10000
        extra = n * cost
        closed = clone(q["closingState"])
        closed["core"]["housingEligible"] -= completed
        b = clone(budget)
        b["allocatedCents"] += extra
        b["unallocatedReservedCents"] -= extra
        pools = clone(resources)
        for k in pools:
            pools[k]["demand"] += n * coeff[k]
            cap = pools[k]["capacity"]
            need(pools[k]["demand"] == 0 if cap is None else pools[k]["demand"] <= cap,
                 "Closing shared resource bound")
        need(0 <= completed <= n <= failed and closed["core"]["housingEligible"] >= 0 and
             b["unallocatedReservedCents"] >= 0 and
             b["allocatedCents"] + b["unallocatedReservedCents"] == b["reservedCents"] and
             b["reservedCents"] + b["unassignedCents"] == b["annualEnvelopeCents"],
             "Closing stock or Treasury conservation")
        postings = [] if not extra else [{"world": "simulation",
            "perimeter": "hrm_experimental_envelope", "currency": "CAD",
            "stage": "modeled_recovery_allocation", "domain": "planning",
            "debit": "simulated_program_allocation", "credit": "simulated_available_capacity",
            "cents": extra}]
        return {"attempts": n, "additionalCompleted": completed,
                "additionalAllocationCents": extra, "closingState": closed,
                "simulatedBudget": b, "resources": pools, "additionalSimulatedLedger": postings,
                "transferCents": 0, "actualLedgerPostings": []}

    cases = [{"realizationBp": rate, "no_retry": case(0, rate),
              "targeted": case(chosen, rate), "maximum_feasible_retry": case(maximum, rate)}
             for rate in RATES]
    realized = next(c["targeted"] for c in cases if c["realizationBp"] == FLOOR)
    return {"failedCohort": failed, "maximumFeasibleAttempts": maximum,
            "unitCostCents": cost, "selectedAttempts": chosen,
            "selectedPolicy": "targeted" if chosen else "no_retry",
            "selectedOutcome": realized, "alternatives": cases,
            "reassessAtSimulatedDate": q["reassessAtSimulatedDate"]}


def evaluate(wrapper, baseline):
    state.verify_snapshot(wrapper)
    p = baseline["proposal"]
    need(baseline["id"] == eighth.PAIR == state.identity(p) and p["period"] == 8 and
         p["snapshotId"] == wrapper["id"] and p["cutoff"] == wrapper["state"]["cutoff"] and
         set(p["worlds"]) == set(MODES) and p["actualOutcomes"] is None and
         p["actualLedgerPostings"] == [] and p["realWorldActionAllowed"] is False,
         "Exact authenticated eighth predecessor required")
    worlds = {}
    for mode in MODES:
        row = p["worlds"][mode]
        q = row["proposal"]
        need(row["id"] == state.identity(q) and q["mode"] == mode and
             q["snapshotId"] == wrapper["id"] and q["actualOutcomes"] is None and
             q["actualLedgerPostings"] == [] and q["realWorldActionAllowed"] is False,
             "Exact simulated world required")
        worlds[mode] = {"baselineRecordId": row["id"], **alternatives(q)}
    body = {"schemaVersion": VERSION,
            "classification": "implemented_private_synthetic_alternative_not_canonical_carryforward",
            "snapshotId": wrapper["id"], "cutoff": p["cutoff"], "period": 8, "mode": None,
            "baselinePairId": baseline["id"],
            "assumptions": {"baseline": baseline, "realizationFloorBp": FLOOR,
                            "rates": list(RATES), "oneRetryPerFailedUnit": True,
                            "samePeriodRemainingCapacityAssumed": True},
            "worlds": worlds,
            "simulatedDecisionAdopted": any(w["selectedAttempts"] > 0 for w in worlds.values()),
            "canonicalAdoption": False, "carryforwardEstablished": False,
            "actualDecisionAdopted": False, "actualOutcomes": None, "actualLedgerPostings": [],
            "realWorldActionAllowed": False, "collectionAuthorized": False,
            "publicationAllowed": False, "empiricalModelValidated": False,
            "externalIndependentReviewClaimed": False, "scheduledCycleExecutionEstablished": False,
            "limitations": ["Separate alternative to period eight; never rewrites or advances the original pair.",
                            "Retry eligibility and remaining time are hypothetical, not observed.",
                            "Housing support units are not dwellings delivered or a measure of equity or safety.",
                            "Declared floor is a deterministic stress assumption, not a probability."]}
    return {"id": state.identity(body), "proposal": body}


def rebuild(wrapper, p, *, root=state.ROOT):
    return evaluate(wrapper, p["assumptions"]["baseline"])


def require_prior_records(p, prior):
    need(prior.get(eighth.PAIR) == p["assumptions"]["baseline"] and
         not any(x["proposal"]["schemaVersion"] == VERSION and x["id"] != state.identity(p)
                 for x in prior.values()) and
         not any(x["proposal"]["schemaVersion"] == "matched-government-progression-v1" and
                 x["proposal"]["period"] > 8 for x in prior.values()),
         "Exact eighth predecessor and nonconflicting alternative required")


def execute(db, *, root=state.ROOT):
    """Append one branch-local choice to the native private state, idempotently."""
    before = state.check_history(db, root=root)
    rows = linked.rows(db)
    need(len(rows) in (23, 24), "Exact recovered eighth prefix required")
    records = [(kind, json.loads(raw)) for kind, _, raw in rows[:23]]
    eighth.authenticate_records(records[:20], records[20:])
    baseline = records[-1][1]
    snapshot_id = baseline["proposal"]["snapshotId"]
    wrapper = next(x for kind, x in records if kind == "snapshot" and x["id"] == snapshot_id)
    obj = evaluate(wrapper, baseline)
    need(len(rows) == 23 or rows[-1][1] == obj["id"], "Unrelated alternative tail")
    result = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need(linked.rows(db)[:23] == rows[:23] and after["recordCount"] == 24 and
         after["records"][-1]["id"] == obj["id"] and result["created"] == (len(rows) == 23),
         "Housing alternative append or retry mismatch")
    if len(rows) == 24:
        need(before == after, "Duplicate changed history")
    return {"record": obj, "created": result["created"], "history": after}


# Separate immutable disposition: no rewrite of the original pair or alternative.
DISPOSITION_VERSION = "matched-eighth-housing-disposition-v1"


def disposition(wrapper, alternative, choice):
    need(choice in ("adopt", "decline"), "Explicit adopt or decline required")
    a = alternative["proposal"]
    baseline = a["assumptions"]["baseline"]
    need(alternative == evaluate(wrapper, baseline), "Exact housing alternative required")
    worlds = {}
    for mode in MODES:
        q = baseline["proposal"]["worlds"][mode]["proposal"]
        w = a["worlds"][mode]
        outcome = (w["selectedOutcome"] if choice == "adopt" else
                   next(c["no_retry"] for c in w["alternatives"] if c["realizationBp"] == FLOOR))
        if choice == "adopt":
            need(w["selectedAttempts"] > 0 and outcome["additionalCompleted"] >= 1,
                 "Adoption must meet the declared synthetic objective in both worlds")
        b0, b1 = q["simulatedBudget"], outcome["simulatedBudget"]
        extra = outcome["additionalAllocationCents"]
        need(b1["allocatedCents"] == b0["allocatedCents"] + extra and
             b1["unallocatedReservedCents"] == b0["unallocatedReservedCents"] - extra and
             all(b1[k] == b0[k] for k in ("annualEnvelopeCents", "reservedCents", "unassignedCents")) and
             sum(e["cents"] for e in outcome["additionalSimulatedLedger"]) == extra and
             outcome["transferCents"] == 0 and outcome["actualLedgerPostings"] == [],
             "Disposition allocation conservation")
        worlds[mode] = {"baselineRecordId": w["baselineRecordId"],
                        "originalClosingState": q["closingState"],
                        "originalBudget": b0, "originalResources": q["resources"],
                        "outcome": outcome, "reassessAtSimulatedDate": w["reassessAtSimulatedDate"]}
    body = {"schemaVersion": DISPOSITION_VERSION,
            "classification": "explicit_private_synthetic_disposition",
            "snapshotId": wrapper["id"], "cutoff": a["cutoff"], "period": 8, "mode": None,
            "baselinePairId": baseline["id"], "alternativeId": alternative["id"],
            "choice": choice, "assumptions": {"alternative": alternative},
            "worlds": worlds, "simulatedDecisionAdopted": choice == "adopt",
            "actualDecisionAdopted": False, "actualOutcomes": None, "actualLedgerPostings": [],
            "realWorldActionAllowed": False, "collectionAuthorized": False,
            "publicationAllowed": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False,
            "limitations": ["Explicit branch disposition, not observed housing delivery.",
                            "Adoption relies on the declared synthetic 50% floor; zero completions remain possible.",
                            "Historical allocations remain period eight; only closing stocks carry to period nine."]}
    return {"id": state.identity(body), "proposal": body}


def rebuild_disposition(wrapper, p, *, root=state.ROOT):
    return disposition(wrapper, p["assumptions"]["alternative"], p["choice"])


def require_disposition_prior(p, prior):
    a = p["assumptions"]["alternative"]
    need(prior.get(p["alternativeId"]) == a and
         prior.get(p["baselinePairId"]) == a["proposal"]["assumptions"]["baseline"] and
         p["baselinePairId"] == eighth.PAIR and
         not any(x["proposal"]["schemaVersion"] == DISPOSITION_VERSION and
                 x["id"] != state.identity(p) for x in prior.values()) and
         not any(x["proposal"]["schemaVersion"] == "matched-government-progression-v1" and
                 x["proposal"]["period"] > 8 for x in prior.values()),
         "Stale, conflicting or late eighth-housing disposition")


def execute_disposition(db, *, expected_alternative, choice, root=state.ROOT):
    """Explicitly resolve the exact stored alternative, with idempotent retries."""
    before = state.check_history(db, root=root)
    prior = {rid: json.loads(raw) for rid, raw in
             db.execute("SELECT record_id,body FROM records WHERE kind='proposal'")}
    a = prior.get(expected_alternative)
    need(a is not None and a["proposal"]["schemaVersion"] == VERSION,
         "Exact stored housing alternative required")
    row = db.execute("SELECT body FROM records WHERE kind='snapshot' AND record_id=?",
                     (a["proposal"]["snapshotId"],)).fetchone()
    need(row is not None, "Exact stored snapshot required")
    obj = disposition(json.loads(row[0]), a, choice)
    if obj["id"] in prior:
        need(prior[obj["id"]] == obj, "Disposition identity collision")
        return {"record": obj, "created": False, "history": before}
    require_disposition_prior(obj["proposal"], prior)
    result = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need(result["created"] and after["records"][:-1] == before["records"] and
         after["records"][-1]["id"] == obj["id"], "Disposition append mismatch")
    return {"record": obj, "created": True, "history": after}
