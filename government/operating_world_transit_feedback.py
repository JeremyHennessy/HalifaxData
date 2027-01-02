"""Registered bounded intraperiod feedback experiment, not a new period or actual policy."""
import json
from government import city_state as state
from government import operating_world_transit_reassessment as alternative
from government import operating_world_transit_public as authenticated
from government import operating_world_progression_public as public

VERSION = "matched-transit-feedback-v1"
FLOOR = 2000
SLOT_ATTEMPTS = 75
SLOTS = 2
LEVELS = (0, 2000, 4000, 8000, 10000)
PRIMARY = (2000, 2000, 0)
need = state.require


def observe(w, initial_bp, delay):
    need(type(initial_bp) is int and initial_bp in LEVELS and type(delay) is int
         and 0 <= delay <= SLOTS, "Registered feedback fixture required")
    t = w["alternatives"]["targeted"]
    opening = w["openingState"]["core"]["transitOnTime"]
    return {"initialAttempts": t["attempts"], "initialRealizationBp": initial_bp,
            "onTime": opening + t["attempts"] * initial_bp // 10000,
            "lostSlots": delay}


def decide(w, observation):
    # No subsequent realization is an input to this decision.
    need(observation == observe(w, observation["initialRealizationBp"], observation["lostSlots"]),
         "Altered feedback observation")
    t, r = (w["alternatives"][k] for k in ("targeted", "retained"))
    opening = w["openingState"]["core"]["transitOnTime"]
    cap = min((SLOTS-observation["lostSlots"])*SLOT_ATTEMPTS,
              r["attempts"]-t["attempts"], w["denominator"]-opening-t["attempts"])
    need(cap >= 0, "Invalid disjoint attempt capacity")
    gap = max(0, w["targetOnTime"]-observation["onTime"])
    feasible = [n for n in range(cap+1) if n*FLOOR//10000 >= gap]
    n = min(feasible) if feasible else (cap if cap*FLOOR//10000 > 0 else 0)
    need(n == (min(cap, (gap*10000+FLOOR-1)//FLOOR) if gap and cap*FLOOR//10000 else 0),
         "Independent allocation arithmetic mismatch")
    return {"additionalAttempts": n, "remainingAttemptCapacity": cap, "planningFloorBp": FLOOR,
            "planningTargetMet": observation["onTime"]+n*FLOOR//10000 >= w["targetOnTime"]}


def scenario(w, initial_bp, later_bp, delay):
    need(type(later_bp) is int and later_bp in LEVELS, "Registered later realization required")
    observation = observe(w, initial_bp, delay)
    decision = decide(w, observation)
    return apply_decision(w, observation, decision, initial_bp, later_bp, delay)


def apply_decision(w, observation, decision, initial_bp, later_bp, delay):
    """Shared scenario arithmetic; callers validate their versioned decisions."""
    t, r = (w["alternatives"][k] for k in ("targeted", "retained"))
    n = decision["additionalAttempts"]
    delta = r["attempts"]-t["attempts"]
    need(delta == SLOTS*SLOT_ATTEMPTS and t["attempts"] == 150, "Exact registered attempt envelope")
    cents = r["allocatedCents"]-t["allocatedCents"]
    need(cents >= 0 and cents % delta == 0, "Integral attempt cost")
    extra = n*(cents//delta)
    demand = {}
    for k, initial in t["resourceDemands"].items():
        d = r["resourceDemands"][k]-initial
        need(d >= 0 and d % delta == 0, "Integral shared resource demand")
        demand[k] = initial+n*(d//delta)
        need(demand[k] <= r["resourceDemands"][k] <= w["resources"][k]["capacity"],
             "Shared resource cap exceeded")
    allocated = t["totalAllocatedCents"]+extra
    reserved = t["totalReservedCents"]+extra
    envelope = w["simulatedBudget"]["annualEnvelopeCents"]
    need(allocated <= reserved <= envelope and allocated <= r["totalAllocatedCents"]
         and reserved <= r["totalReservedCents"], "Budget cap exceeded")
    closing = observation["onTime"] + n*later_bp//10000
    need(observation["onTime"] <= closing <= w["denominator"], "Stock cap exceeded")
    result = {"laterRealizationBp": later_bp, "closingOnTime": closing,
              "targetMet": closing >= w["targetOnTime"],
              "totalAllocatedCents": allocated, "totalReservedCents": reserved,
              "unassignedCents": envelope-reserved, "unallocatedReservedCents": reserved-allocated,
              "extraTransitAllocationCents": extra, "resourceDemands": demand}
    # Local ordered event identities; actual external provenance is not implied.
    events = []
    previous = None
    for kind, payload in (("initial_implementation", {"attempts": t["attempts"]}),
                          ("observed_feedback", observation), ("corrective_decision", decision),
                          ("closing_reassessment", result)):
        body = {"kind": kind, "prior": previous, "payload": payload}
        previous = state.identity(body)
        events.append({"id": previous, **body})
    return {"initialRealizationBp": initial_bp, "laterRealizationBp": later_bp, "lostSlots": delay,
            "observation": observation, "decision": decision, "result": result, "eventHead": previous,
            "events": events}


def evaluate(wrapper, baseline, executed):
    expected = alternative.evaluate(wrapper, baseline)
    need(executed == expected and executed["id"] == authenticated.RECORD,
         "Exact previously executed alternative required")
    p = executed["proposal"]
    worlds = {}
    for mode in alternative.MODES:
        w = p["worlds"][mode]
        cases = [scenario(w, i, j, d) for i in LEVELS for j in LEVELS for d in range(SLOTS+1)]
        for i in LEVELS:
            for d in range(SLOTS+1):
                choices = [c["decision"] for c in cases if c["initialRealizationBp"] == i and c["lostSlots"] == d]
                need(len(choices) == len(LEVELS) and all(x == choices[0] for x in choices),
                     "Decision depends on unobserved later realization")
        worlds[mode] = {"primary": scenario(w, *PRIMARY),
                        "scenarioCount": len(cases), "scenarioSetId": state.identity(cases),
                        "cases": [{k: v for k, v in c.items() if k != "events"} for c in cases],
                        "fixedPrograms": {k: v for k, v in w["programs"].items() if k != "mobility"}}
    body = {"schemaVersion": VERSION, "classification": "explicit_synthetic_feedback_alternative_not_new_period",
            "snapshotId": wrapper["id"], "cutoff": p["cutoff"], "period": p["period"], "mode": None,
            "baselinePairId": public.PAIR, "executedAlternativeId": executed["id"],
            "assumptions": {"baseline": baseline, "executed": executed, "slotAttempts": SLOT_ATTEMPTS,
                            "slots": SLOTS, "planningFloorBp": FLOOR, "primary": list(PRIMARY)},
            "worlds": worlds, "simulatedDecisionAdopted": True, "actualDecisionAdopted": False,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "collectionAuthorized": False, "publicationAllowed": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False, "externalIndependentReviewClaimed": False,
            "limitations": ["Abstract slots, not calibrated time; disjoint synthetic attempt batches.",
                            "No actual funding, staffing availability, route equity, safety or causal validation.",
                            "Separate alternative tail; canonical seven periods remain unchanged."]}
    return {"id": state.identity(body), "proposal": body}


def rebuild(wrapper, p, *, root=state.ROOT):
    return evaluate(wrapper, p["assumptions"]["baseline"], p["assumptions"]["executed"])


def require_prior_records(p, prior):
    need(prior.get(public.PAIR) == p["assumptions"]["baseline"]
         and prior.get(authenticated.RECORD) == p["assumptions"]["executed"],
         "Exact immutable pair and executed alternative must precede feedback")
    need(not any(x["proposal"]["schemaVersion"] == VERSION and x["id"] != state.identity(p)
                 for x in prior.values()), "Conflicting feedback alternative")


def execute(db, *, root=state.ROOT):
    before = state.check_history(db, root=root)
    ids = public.receipt(root)["result"]["originalRecordIds"] + [public.PAIR, authenticated.RECORD]
    known = [x["id"] for x in before["records"]]
    need(known[:len(ids)] == ids and len(known) in (len(ids), len(ids)+1),
         "Recover exact executed alternative before feedback")
    def load(rid):
        row = db.execute("SELECT body FROM records WHERE record_id=?", (rid,)).fetchone()
        need(row is not None, "Missing exact retained record")
        return json.loads(row[0])
    baseline = load(public.PAIR)
    obj = evaluate(load(baseline["proposal"]["snapshotId"]), baseline, load(authenticated.RECORD))
    need(len(known) == len(ids) or known[-1] == obj["id"], "Unrelated alternative tail")
    write = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need([x["id"] for x in after["records"]] == ids+[obj["id"]]
         and write["created"] == (len(known) == len(ids)), "Feedback append mismatch")
    return {"record": obj, "created": write["created"], "history": after}
