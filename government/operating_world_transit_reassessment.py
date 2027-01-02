"""One bounded alternative to retained synthetic period seven, not a time advance.

Preserve both authority worlds and the complete original history. Only the
transit allocation is varied, holding all other programs and the opening
state fixed. The additional 40% realization stress floor is a declared
experimental requirement, not an estimate or empirical confidence bound.
No actual authority, collection, public projection or scheduler.
"""
import json
from government import city_state as state, citywide_policy as city
from government import operating_world_progression_public as public

VERSION = "matched-transit-target-counterfactual-v1"
STRESS_BP = 4000
MODES = ("realistic", "integrated")
need = state.require


def compare_world(q):
    cfg = q["assumptions"]["configuration"]
    core, profile = cfg["coreProfile"], cfg["citywideProfile"]
    m = core["mobility"]
    opening = q["openingState"]["core"]["transitOnTime"]
    target = (m["observations"] * m["targetBasisPoints"] + 9999) // 10000
    nominal = core["realizationBasisPoints"]["hrm-transit"]
    old = q["programs"]["mobility"]
    coefficients = core["resourcePerUnit"]["hrm-transit"]
    fixed = {d: x for d, x in q["programs"].items() if d != "mobility"}
    need(set(q["programs"]) == set(city.DOMAINS) and all(x["eligible"] for x in q["programs"].values())
         and 0 < STRESS_BP <= nominal <= 10000
         and old["modeledNeed"] == max(0, target-opening)
         and old["attempts"] <= min(m["attemptCapacity"], m["observations"]-opening)
         and old["attempts"] * m["costPerAttemptCents"] == old["allocatedCents"]
         and old["completed"] == old["attempts"] * nominal // 10000
         and all(type(coefficients[k]) is int and coefficients[k] >= 0 for k in city.POOLS),
         "Exact registered transit parameters required")
    fixed_alloc = sum(x["allocatedCents"] for x in fixed.values())
    fixed_reserve = sum(x["reservedCents"] for x in fixed.values())
    need(all(type(x["resourceDemands"][k]) is int and x["resourceDemands"][k] >= 0
             for x in fixed.values() for k in city.POOLS),
         "Known fixed resource demands required")
    fixed_demands = {k: sum(x["resourceDemands"][k] for x in fixed.values()) for k in city.POOLS}
    caps = profile["resourceCapacities"]
    need(all(type(caps[k]) is int and caps[k] >= 0 for k in city.POOLS),
         "Known shared capacities required")
    envelope = profile["budgetCents"]

    def option(attempts, reserved):
        allocated = attempts * m["costPerAttemptCents"]
        corrected = attempts * nominal // 10000
        return {
            "attempts": attempts,
            "corrected": corrected,
            "onTimeNominal": opening + corrected,
            "onTimeAtStress": opening + attempts * STRESS_BP // 10000,
            "allocatedCents": allocated,
            "reservedCents": reserved,
            "totalAllocatedCents": fixed_alloc + allocated,
            "totalReservedCents": fixed_reserve + reserved,
            "resourceDemands": {k: fixed_demands[k]+attempts*coefficients[k] for k in city.POOLS},
        }

    def fits(x):
        return (0 <= x["attempts"] <= old["attempts"]
                and 0 <= x["allocatedCents"] <= x["reservedCents"] <= old["reservedCents"]
                and x["totalAllocatedCents"] <= x["totalReservedCents"] <= envelope
                and all(0 <= x["resourceDemands"][k] <= caps[k] for k in city.POOLS))

    retained = option(old["attempts"], old["reservedCents"])
    need(fits(retained)
         and retained["totalAllocatedCents"] == q["simulatedBudget"]["allocatedCents"]
         and retained["totalReservedCents"] == q["simulatedBudget"]["reservedCents"]
         and retained["onTimeNominal"] == q["closingState"]["core"]["transitOnTime"]
         and all(q["resources"][k] == {"capacity": caps[k], "demand": retained["resourceDemands"][k]}
                 for k in city.POOLS), "Retained allocation parity required")
    no_transit = option(0, 0)
    eligible = []
    for attempts in range(old["attempts"]+1):
        x = option(attempts, attempts*m["costPerAttemptCents"])
        if fits(x) and x["onTimeAtStress"] >= target:
            eligible.append(x)
    need(eligible, "Target cannot be met within retained resource limits")
    chosen = min(eligible, key=lambda x: (x["allocatedCents"], x["attempts"]))
    need(chosen["attempts"] < old["attempts"] and chosen["onTimeNominal"] >= target,
         "No material lower-cost alternative under declared floor")

    programs = json.loads(state.canonical(q["programs"]))
    programs["mobility"] = city.entry(
        "mobility", "target_at_declared_stress_floor", old["modeledNeed"],
        chosen["attempts"], chosen["corrected"], chosen["reservedCents"], chosen["allocatedCents"],
        {k: chosen["attempts"]*coefficients[k] for k in city.POOLS})
    need(all(programs[d] == q["programs"][d] for d in fixed)
         and programs["mobility"]["attainmentBp"] == old["attainmentBp"],
         "Other programs and registered capped transit attainment must be preserved")

    ledger = json.loads(state.canonical(q["simulatedLedger"]))
    need(sum(1 for x in ledger if x["domain"] == "mobility") == 1,
         "One retained transit ledger posting required")
    for x in ledger:
        if x["domain"] == "mobility":
            x["cents"] = chosen["allocatedCents"]
    budget = {"annualEnvelopeCents": envelope, "allocatedCents": chosen["totalAllocatedCents"],
              "reservedCents": chosen["totalReservedCents"],
              "unassignedCents": envelope-chosen["totalReservedCents"],
              "unallocatedReservedCents": chosen["totalReservedCents"]-chosen["totalAllocatedCents"]}
    need(sum(x["cents"] for x in ledger) == budget["allocatedCents"]
         and sum(x["allocatedCents"] for x in programs.values()) == budget["allocatedCents"]
         and sum(x["reservedCents"] for x in programs.values()) == budget["reservedCents"]
         and all(sum(x["resourceDemands"][k] for x in programs.values()) == chosen["resourceDemands"][k]
                 for k in city.POOLS), "Alternative budget and resource conservation")
    closed = json.loads(state.canonical(q["closingState"]))
    closed["core"]["transitOnTime"] = chosen["onTimeNominal"]
    stress_closed = json.loads(state.canonical(closed))
    stress_closed["core"]["transitOnTime"] = chosen["onTimeAtStress"]
    need(opening <= stress_closed["core"]["transitOnTime"] <= closed["core"]["transitOnTime"]
         <= m["observations"], "Transit stock conservation")
    return {
        "mode": q["mode"], "openingState": q["openingState"], "window": q["window"],
        "priorPeriodId": q["priorPeriodId"], "alternatives": {
            "no_additional_transit": no_transit, "retained": retained, "targeted": chosen},
        "objective": "minimize transit allocation while meeting the registered reliability target at the declared stress floor",
        "targetOnTime": target, "denominator": m["observations"], "nominalRealizationBp": nominal,
        "stressRealizationBp": STRESS_BP, "attemptOptionsEvaluated": old["attempts"]+1,
        "eligibleTargetOptions": len(eligible),
        "simulatedBudget": budget, "simulatedLedger": ledger, "programs": programs,
        "resources": {k: {"capacity": caps[k], "demand": chosen["resourceDemands"][k]} for k in city.POOLS},
        "closingState": closed, "stressClosingState": stress_closed,
        "sensitivity": [{"realizationBp": bp, "onTime": opening+chosen["attempts"]*bp//10000,
                         "targetMet": opening+chosen["attempts"]*bp//10000 >= target}
                        for bp in (0, 2000, STRESS_BP, nominal, 10000)],
        "reassessAtSimulatedDate": q["reassessAtSimulatedDate"],
        "decision": {"status": "simulated_counterfactual_implemented", "simulatedDecisionAdopted": True,
                     "actualDecisionAdopted": False, "selected": "targeted"},
        "actualOutcomes": None, "actualLedgerPostings": [],
        "realWorldActionAllowed": False, "empiricalModelValidated": False,
        "limitations": ["Only this alternative branch is changed; retained period seven remains immutable.",
                        "Less nominal reliability than the retained program and failure below the declared stress floor are real modeled tradeoffs.",
                        "No route-level equity, safety, staffing availability or empirical causal validation is established.",
                        "Unassigned synthetic resources are not actual savings or carried-over funding."]
    }


def evaluate(wrapper, baseline):
    state.verify_snapshot(wrapper)
    p = baseline["proposal"]
    need(baseline["id"] == state.identity(p) == public.PAIR and p["period"] == 7
         and p["snapshotId"] == wrapper["id"] and p["cutoff"] == wrapper["state"]["cutoff"]
         and set(p["worlds"]) == set(MODES) and p["actualOutcomes"] is None
         and p["actualLedgerPostings"] == [] and not p["realWorldActionAllowed"],
         "Exact immutable seventh-period pair required")
    worlds = {}
    for mode in MODES:
        row = p["worlds"][mode]
        q = row["proposal"]
        need(row["id"] == state.identity(q) and q["mode"] == mode and q["period"] == 7
             and q["snapshotId"] == wrapper["id"] and q["actualLedgerPostings"] == []
             and q["actualOutcomes"] is None and not q["realWorldActionAllowed"],
             "Exact matched world required")
        worlds[mode] = {"baselineRecordId": row["id"], **compare_world(q)}
    body = {"schemaVersion": VERSION, "classification": "explicit_synthetic_alternative_transition_not_actual_outcome",
            "mode": None, "period": 7, "cutoff": p["cutoff"], "snapshotId": wrapper["id"],
            "baselinePairId": public.PAIR, "parentPairId": p["parentPairId"], "agendaId": p["agendaId"],
            "assumptions": {"baseline": baseline, "stressRealizationBp": STRESS_BP},
            "worlds": worlds, "simulatedDecisionAdopted": True, "actualDecisionAdopted": False,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "collectionAuthorized": False, "publicationAllowed": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False, "externalIndependentReviewClaimed": False}
    return {"id": state.identity(body), "proposal": body}


def rebuild(wrapper, p, *, root=state.ROOT):
    need(p["assumptions"]["stressRealizationBp"] == STRESS_BP, "Registered stress floor required")
    return evaluate(wrapper, p["assumptions"]["baseline"])


def require_prior_records(p, prior):
    need(prior.get(public.PAIR) == p["assumptions"]["baseline"],
         "Exact retained baseline must precede counterfactual")
    rid = state.identity(p)
    need(not any(x["proposal"]["schemaVersion"] == VERSION and x["id"] != rid for x in prior.values()),
         "Conflicting bounded counterfactual")


def execute(db, *, root=state.ROOT):
    """Explicit alternative append; never advances or rewrites canonical time."""
    before = state.check_history(db, root=root)
    ids = public.receipt(root)["result"]["originalRecordIds"] + [public.PAIR]
    known = [x["id"] for x in before["records"]]
    need(known[:len(ids)] == ids and len(known) in (len(ids), len(ids)+1),
         "Recover the exact seven-period archive before counterfactual")
    def load(rid):
        row = db.execute("SELECT body FROM records WHERE record_id=?", (rid,)).fetchone()
        need(row is not None, "Missing exact retained record")
        return json.loads(row[0])
    baseline = load(public.PAIR)
    obj = evaluate(load(baseline["proposal"]["snapshotId"]), baseline)
    need(len(known) == len(ids) or known[-1] == obj["id"], "Unrelated alternative tail")
    written = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need([x["id"] for x in after["records"]] == ids+[obj["id"]]
         and written["created"] == (len(known) == len(ids)), "Counterfactual append mismatch")
    return {"record": obj, "created": written["created"], "history": after}
