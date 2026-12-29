"""Private funded feedback alternative on exact synthetic period seven.

No public projection, time advance, empirical validation or actual authority.
The funding restriction is an explicit experimental assumption, not revenue.
"""
import json
from government import city_state as state, citywide_policy as city
from government import operating_world_transit_margin as margin
from government import operating_world_transit_feedback as v1

VERSION = "matched-transit-funded-feedback-v1"
FUNDING_CENTS = 10_000_000
LIMITS = {"shared_staff_hours": 400, "shared_equipment_hours": 100,
          "shared_servicing_review_slots": 0}
MARGIN = 50
need = state.require


def decide(w, observation, loss, funding_cents, limits):
    need(type(funding_cents) is int and funding_cents >= 0
         and set(limits) == set(city.POOLS)
         and all(type(v) is int and v >= 0 for v in limits.values()),
         "Invalid incremental synthetic resource restriction")
    original = margin.decide(w, observation, loss)
    t, r = (w["alternatives"][k] for k in ("targeted", "retained"))
    delta = r["attempts"] - t["attempts"]
    need(delta == 150, "Exact registered attempt envelope required")
    cost, remainder = divmod(r["allocatedCents"] - t["allocatedCents"], delta)
    need(cost > 0 and remainder == 0, "Integral positive attempt cost required")
    budget = w["simulatedBudget"]
    need(budget["allocatedCents"] == t["totalAllocatedCents"]
         and budget["reservedCents"] == t["totalReservedCents"]
         and 0 <= budget["allocatedCents"] <= budget["reservedCents"] <= budget["annualEnvelopeCents"],
         "Targeted opening budget mismatch")
    cap = min(original["remainingAttemptCapacity"], funding_cents // cost,
              (budget["annualEnvelopeCents"] - budget["reservedCents"]) // cost)
    coeff = {}
    for k in city.POOLS:
        q, rem = divmod(r["resourceDemands"][k] - t["resourceDemands"][k], delta)
        need(q >= 0 and rem == 0 and
             0 <= t["resourceDemands"][k] <= r["resourceDemands"][k] <= w["resources"][k]["capacity"],
             "Exact incremental resource coefficients required")
        coeff[k] = q
        if q:
            cap = min(cap, limits[k] // q,
                      (w["resources"][k]["capacity"] - t["resourceDemands"][k]) // q)
    required = original["additionalAttempts"]
    return {"originalComparator": original, "fundedAttemptCapacity": cap,
            "requiredAttempts": required, "selectedAttempts": required if required <= cap else None,
            "feasible": required <= cap, "attemptShortfall": max(0, required-cap),
            "extraFundingCents": funding_cents, "resourceLimits": dict(limits),
            "costPerAttemptCents": cost, "resourcePerAttempt": coeff}


def settle(w, observation, decision, later_bp, *, no_action=False):
    need(type(later_bp) is int and 0 <= later_bp <= 10000, "Invalid later realization")
    n = 0 if no_action else decision["selectedAttempts"]
    need(type(n) is int and 0 <= n <= decision["fundedAttemptCapacity"],
         "Infeasible correction cannot be implemented")
    t = w["alternatives"]["targeted"]
    result = v1.apply_decision(w, observation, {"additionalAttempts": n},
                               observation["initialRealizationBp"], later_bp,
                               observation["lostSlots"])["result"]
    extra = result["extraTransitAllocationCents"]
    need(extra == n*decision["costPerAttemptCents"] <= decision["extraFundingCents"]
         and all(n*decision["resourcePerAttempt"][k] <= decision["resourceLimits"][k]
                 for k in city.POOLS), "Incremental restriction exceeded")
    programs = json.loads(state.canonical(w["programs"]))
    original = programs["mobility"]
    opening = w["openingState"]["core"]["transitOnTime"]
    programs["mobility"] = city.entry(
        "mobility", "funded_feedback_no_further_action" if no_action else "funded_feedback",
        original["modeledNeed"], t["attempts"]+n, result["closingOnTime"]-opening,
        original["reservedCents"]+extra, original["allocatedCents"]+extra,
        {k: original["resourceDemands"][k]+n*decision["resourcePerAttempt"][k] for k in city.POOLS})
    ledger = json.loads(state.canonical(w["simulatedLedger"]))
    need(sum(x["domain"] == "mobility" for x in ledger) == 1, "One mobility posting required")
    for posting in ledger:
        if posting["domain"] == "mobility":
            need(posting["cents"] == original["allocatedCents"], "Opening posting mismatch")
            posting["cents"] += extra
    budget = {"annualEnvelopeCents": w["simulatedBudget"]["annualEnvelopeCents"],
              "allocatedCents": result["totalAllocatedCents"], "reservedCents": result["totalReservedCents"],
              "unassignedCents": result["unassignedCents"], "unallocatedReservedCents": result["unallocatedReservedCents"]}
    need(sum(x["cents"] for x in ledger) == budget["allocatedCents"]
         and sum(x["allocatedCents"] for x in programs.values()) == budget["allocatedCents"]
         and sum(x["reservedCents"] for x in programs.values()) == budget["reservedCents"]
         and budget["reservedCents"] + budget["unassignedCents"] == budget["annualEnvelopeCents"]
         and budget["allocatedCents"] + budget["unallocatedReservedCents"] == budget["reservedCents"]
         and all(sum(x["resourceDemands"][k] for x in programs.values()) == result["resourceDemands"][k]
                 <= w["resources"][k]["capacity"] for k in city.POOLS)
         and all(programs[k] == w["programs"][k] for k in programs if k != "mobility"),
         "Funded state conservation failed")
    closed = json.loads(state.canonical(w["closingState"]))
    closed["core"]["transitOnTime"] = result["closingOnTime"]
    benchmark = observation["onTime"] + decision["originalComparator"]["remainingAttemptCapacity"]*later_bp//10000
    if not no_action:
        need((benchmark >= w["targetOnTime"]) == result["targetMet"]
             and 0 <= benchmark-result["closingOnTime"] <= decision["originalComparator"]["marginLossLimit"],
             "Original service comparator weakened")
    return {"additionalAttempts": n, "result": result, "closingState": closed,
            "simulatedBudget": budget, "simulatedLedger": ledger, "programs": programs,
            "benchmarkClosingOnTime": benchmark, "reassessAtSimulatedDate": w["reassessAtSimulatedDate"]}


def evaluate(wrapper, baseline, executed, prior_feedback):
    predecessor = margin.evaluate(wrapper, baseline, executed, prior_feedback)
    p = executed["proposal"]
    worlds = {}
    for mode in v1.alternative.MODES:
        w = p["worlds"][mode]
        observation = margin.observe(w, 4000, 0)
        decision = decide(w, observation, MARGIN, FUNDING_CENTS, LIMITS)
        need(decision["feasible"], "Registered feasible fixture must remain feasible")
        blocked_observation = margin.observe(w, 2000, 0)
        blocked = decide(w, blocked_observation, MARGIN, FUNDING_CENTS, LIMITS)
        need(not blocked["feasible"], "Registered adverse funding fixture must remain infeasible")
        chosen = settle(w, observation, decision, 2000)
        no_action = settle(w, observation, decision, 2000, no_action=True)
        adverse = settle(w, observation, decision, 0)
        worlds[mode] = {"baselineRecordId": w["baselineRecordId"], "observation": observation,
                        "decision": decision, "noFurtherAction": no_action,
                        "implemented": chosen, "zeroEffectReassessment": adverse,
                        "blockedObservation": blocked_observation, "blockedDecision": blocked,
                        "blockedNoFurtherAction": settle(w, blocked_observation, blocked, 2000, no_action=True)}
    body = {"schemaVersion": VERSION, "classification": "private_synthetic_funded_feedback_alternative_not_new_period",
            "snapshotId": wrapper["id"], "cutoff": p["cutoff"], "period": p["period"], "mode": None,
            "marginPredecessorId": predecessor["id"],
            "assumptions": {"baseline": baseline, "executed": executed, "priorFeedback": prior_feedback,
                            "fundingCents": FUNDING_CENTS, "resourceLimits": LIMITS, "marginLimit": MARGIN,
                            "initialRealizationBp": 4000, "laterRealizationBp": 2000,
                            "adverseLaterRealizationBp": 0, "blockedInitialRealizationBp": 2000},
            "worlds": worlds, "simulatedDecisionAdopted": True, "actualDecisionAdopted": False,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "publicationAllowed": False, "collectionAuthorized": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False, "externalIndependentReviewClaimed": False,
            "limitations": ["Explicit synthetic caps and predetermined realization fixtures only.",
                            "No calibrated time, actual staffing, funding, route equity, safety or causal benefit.",
                            "Separate alternative tail; all seven canonical periods remain immutable."]}
    return {"id": state.identity(body), "proposal": body}


def rebuild(wrapper, p, *, root=state.ROOT):
    a = p["assumptions"]
    return evaluate(wrapper, a["baseline"], a["executed"], a["priorFeedback"])


def require_prior_records(p, prior):
    a = p["assumptions"]
    need(all(prior.get(a[k]["id"]) == a[k] for k in ("baseline", "executed", "priorFeedback"))
         and p["marginPredecessorId"] in prior
         and prior[p["marginPredecessorId"]]["proposal"]["schemaVersion"] == margin.VERSION,
         "Exact margin predecessor required")
    need(not any(x["proposal"]["schemaVersion"] == VERSION and x["id"] != state.identity(p)
                 for x in prior.values()), "Conflicting funded feedback alternative")


def execute(db, *, root=state.ROOT):
    before = state.check_history(db, root=root)
    ids = v1.public.receipt(root)["result"]["originalRecordIds"] + [
        v1.public.PAIR, v1.authenticated.RECORD, margin.authenticated.RECORD]
    known = [x["id"] for x in before["records"]]
    need(known[:len(ids)] == ids and len(known) in (len(ids)+1, len(ids)+2),
         "Recover exact margin alternative before funded feedback")
    def load(rid):
        row = db.execute("SELECT body FROM records WHERE record_id=?", (rid,)).fetchone()
        need(row is not None, "Missing exact retained record")
        return json.loads(row[0])
    baseline = load(v1.public.PAIR)
    obj = evaluate(load(baseline["proposal"]["snapshotId"]), baseline,
                   load(v1.authenticated.RECORD), load(margin.authenticated.RECORD))
    need(known[len(ids)] == obj["proposal"]["marginPredecessorId"]
         and (len(known) == len(ids)+1 or known[-1] == obj["id"]), "Unrelated alternative tail")
    write = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need([x["id"] for x in after["records"]] == ids+[obj["proposal"]["marginPredecessorId"], obj["id"]]
         and write["created"] == (len(known) == len(ids)+1), "Funded feedback append mismatch")
    return {"record": obj, "created": write["created"], "history": after}
