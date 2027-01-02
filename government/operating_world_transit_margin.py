"""Registered v2 feedback alternatives; preserves all v1 history."""
import json
from government import city_state as state
from government import operating_world_transit_feedback as v1
from government import operating_world_transit_feedback_public as authenticated
from government import operating_world_transit_margin_policy as policy

VERSION = "matched-transit-feedback-margin-v2"
MARGINS = (0, 25, 50, 75, 150)
FIXTURES = ((2000, 2000, 0), (3000, 1000, 0), (4000, 10000, 0),
            (2000, 2000, 1), (2000, 2000, 2), (0, 0, 0))
need = state.require


def observe(w, initial_bp, delay):
    need(type(initial_bp) is int and 0 <= initial_bp <= policy.BASIS
         and type(delay) is int and 0 <= delay <= v1.SLOTS, "Invalid feedback fixture")
    t = w["alternatives"]["targeted"]
    opening = w["openingState"]["core"]["transitOnTime"]
    need(w["denominator"] == policy.BASIS and t["attempts"] == 150,
         "Exact synthetic denominator and initial envelope required")
    return {"initialAttempts": t["attempts"], "initialRealizationBp": initial_bp,
            "onTime": opening + t["attempts"]*initial_bp//policy.BASIS, "lostSlots": delay}


def decide(w, observation, margin):
    need(observation == observe(w, observation["initialRealizationBp"], observation["lostSlots"]),
         "Altered margin feedback observation")
    need(type(margin) is int and margin in MARGINS, "Registered margin required")
    t, r = (w["alternatives"][k] for k in ("targeted", "retained"))
    opening = w["openingState"]["core"]["transitOnTime"]
    cap = min((v1.SLOTS-observation["lostSlots"])*v1.SLOT_ATTEMPTS,
              r["attempts"]-t["attempts"], w["denominator"]-opening-t["attempts"])
    return policy.choose_attempts(observation["onTime"], w["targetOnTime"], cap, margin)


def scenario(w, initial_bp, later_bp, delay, margin):
    need(type(later_bp) is int and 0 <= later_bp <= policy.BASIS, "Invalid subsequent realization")
    observation = observe(w, initial_bp, delay)
    decision = decide(w, observation, margin)
    result = v1.apply_decision(w, observation, decision, initial_bp, later_bp, delay)
    maximum = observation["onTime"] + decision["remainingAttemptCapacity"]*later_bp//policy.BASIS
    actual = result["result"]["closingOnTime"]
    need((actual >= w["targetOnTime"]) == (maximum >= w["targetOnTime"])
         and 0 <= maximum-actual <= margin, "Margin policy constraint violated")
    return {**result, "benchmark": {"maximumClosingOnTime": maximum,
            "serviceMarginLoss": maximum-actual,
            "unusedRemainingAttempts": decision["remainingAttemptCapacity"]-decision["additionalAttempts"]}}


def evaluate(wrapper, baseline, executed, prior_feedback):
    expected = v1.evaluate(wrapper, baseline, executed)
    need(expected == prior_feedback and expected["id"] == authenticated.RECORD,
         "Exact authenticated v1 feedback required")
    p = executed["proposal"]
    worlds = {}
    for mode in v1.alternative.MODES:
        w = p["worlds"][mode]
        alternatives = {}
        for margin in MARGINS:
            cases = [scenario(w, *fixture, margin) for fixture in FIXTURES]
            alternatives[str(margin)] = {"cases": cases, "caseSetId": state.identity(cases)}
        worlds[mode] = {"marginAlternatives": alternatives,
                        "fixedPrograms": expected["proposal"]["worlds"][mode]["fixedPrograms"]}
    body = {"schemaVersion": VERSION, "classification": "synthetic_margin_feedback_alternatives_not_new_period",
            "snapshotId": wrapper["id"], "cutoff": p["cutoff"], "period": p["period"], "mode": None,
            "assumptions": {"baseline": baseline, "executed": executed, "priorFeedback": prior_feedback,
                            "marginLimits": list(MARGINS), "fixtures": [list(x) for x in FIXTURES]},
            "worlds": worlds, "selectedMargin": None, "simulatedDecisionAdopted": False,
            "actualDecisionAdopted": False, "actualOutcomes": None, "actualLedgerPostings": [],
            "realWorldActionAllowed": False, "collectionAuthorized": False,
            "publicationAllowed": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False, "externalIndependentReviewClaimed": False,
            "limitations": ["Separate alternative tail; canonical periods and v1 remain unchanged.",
                            "Scenario allocations are hypothetical; no cross-program transfers or chosen margin.",
                            "No calibrated time, real costs, geographic equity, safety or causal validation."]}
    return {"id": state.identity(body), "proposal": body}


def rebuild(wrapper, p, *, root=state.ROOT):
    a = p["assumptions"]
    return evaluate(wrapper, a["baseline"], a["executed"], a["priorFeedback"])


def require_prior_records(p, prior):
    a = p["assumptions"]
    need(all(prior.get(a[k]["id"]) == a[k] for k in ("baseline", "executed", "priorFeedback")),
         "Exact v1 alternative history required before margin feedback")
    need(not any(x["proposal"]["schemaVersion"] == VERSION and x["id"] != state.identity(p)
                 for x in prior.values()), "Conflicting margin feedback alternative")


def execute(db, *, root=state.ROOT):
    before = state.check_history(db, root=root)
    ids = v1.public.receipt(root)["result"]["originalRecordIds"] + [
        v1.public.PAIR, v1.authenticated.RECORD, authenticated.RECORD]
    known = [x["id"] for x in before["records"]]
    need(known[:len(ids)] == ids and len(known) in (len(ids), len(ids)+1),
         "Recover exact v1 feedback before margin feedback")
    def load(rid):
        row = db.execute("SELECT body FROM records WHERE record_id=?", (rid,)).fetchone()
        need(row is not None, "Missing exact retained record")
        return json.loads(row[0])
    baseline = load(v1.public.PAIR)
    obj = evaluate(load(baseline["proposal"]["snapshotId"]), baseline,
                   load(v1.authenticated.RECORD), load(authenticated.RECORD))
    need(len(known) == len(ids) or known[-1] == obj["id"], "Unrelated alternative tail")
    write = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need([x["id"] for x in after["records"]] == ids+[obj["id"]]
         and write["created"] == (len(known) == len(ids)), "Margin feedback append mismatch")
    return {"record": obj, "created": write["created"], "history": after}
