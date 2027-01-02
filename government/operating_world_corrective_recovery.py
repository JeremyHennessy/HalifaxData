"""Registered private post-settlement housing-support correction; no new period."""
import json
from government.coordinated_recovery import schedule
from government.coordinated_reassessment import bind_checkpoint, reassess

VERSION = "matched-corrective-recovery-v1"
MODES = ("realistic", "integrated")
PAIR = "2b8de7bd3439ca682638e251701e887b43ac7728b552f571522c13b1279eb424"
RECOVERY = "d84a0daa1c1f0a0ccbb9e0c490f9867452b95b3bea623ba051404aba28e86215"
SCHEDULE = "28d2b012415fc71b3b19dd2f013e373da6388f21b8f16baabaacf6645db9ba0f"
SETTLEMENT = "5b7686717256b1e0df887731b9d1612e9284b2202ff0ce675b83a190e5a47e8b"
LAUNCH = {"shared_staff_hours": 20, "shared_equipment_hours": 3, "shared_servicing_review_slots": 1}
HOLD = {"shared_staff_hours": 2, "shared_equipment_hours": 0, "shared_servicing_review_slots": 0}
UNIT = {"shared_staff_hours": 1, "shared_equipment_hours": 0, "shared_servicing_review_slots": 0}
TAPES = {"first_success": [(1, True), (1, False)], "second_success": [(1, False), (1, True)],
         "both_fail": [(1, False), (1, False)], "delayed_success": [(4, True), (1, True)]}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def evaluate_world(q, fixture, checkpoint, settled, mode):
    """Choose on declared stress floor, then replay fixed, explicitly synthetic tapes."""
    need(mode in MODES and q["mode"] == mode, "Exact world required")
    old = q["programs"]["planning"]
    target = fixture["alternatives"]["targeted"]["programRecovery"]["planning"]
    cfg = q["assumptions"]["configuration"]["coreProfile"]
    reserve = old["reservedCents"] - old["allocatedCents"]
    cap = min(cfg["housing"][k] for k in ("constructionCapacity", "planningCapacity", "servicingCapacity"))
    cost = cfg["housing"]["supportPerUnitCents"]
    per = cfg["resourcePerUnit"]["hrm-planning"]
    stock = settled["closingState"]["core"]["housingEligible"]
    need(old["eligible"] and old["allocatedCents"] == old["attempts"] * cost and cost > 0
         and target["attempts"] == 2 and target["failedCohort"] == old["attempts"] - old["completed"]
         and 2 <= target["failedCohort"] <= stock and old["attempts"] + 2 <= cap
         and old["completed"] + 1 <= old["modeledNeed"]
         and target["additionalAllocationCents"] == 2 * cost <= reserve
         and target["additionalResourceDemands"] == {k: 2*v for k,v in per.items()}, "Exact funded retry cohort required")
    need(settled["inFlightCapacityVerified"] and not settled["pendingBeyondHorizon"]
         and not settled["holdingViolations"] and not settled["priorHoldingViolations"]
         and settled["programs"]["culture"]["completed"] >= 1
         and settled["programs"]["planning"]["attempts"] == 0
         and any(e["event"] == "dependency_blocked" and e["domain"] == "planning" for e in checkpoint["body"]["prior"]["events"])
         and settled["newAllocationCents"] == 0 and settled["newSimulatedLedger"] == []
         and settled["newLaunches"] == 0 and settled["actualLedgerPostings"] == []
         and settled["realWorldActionAllowed"] is False, "Settled blocked planning predecessor required")
    budget = settled["simulatedBudget"]
    pools = settled["resources"]
    need(set(per) == set(pools) and 2*cost <= budget["unallocatedReservedCents"]
         and all(0 <= v["demand"] <= v["capacity"] - 2*per[k] for k,v in pools.items()), "Shared capacity insufficient")
    base = {"simulatedBudget": budget, "resources": pools, "closingState": settled["closingState"],
            "programRecovery": {"planning": {}}, "additionalAllocationCents": 0}

    def trial(n, tape):
        t = {"programRecovery": {"planning": dict(attempts=n, failedCohort=target["failedCohort"],
             additionalAllocationCents=n*cost, additionalResourceDemands={k:n*v for k,v in per.items()})},
             "additionalAllocationCents": n*cost, "resources": {k:dict(capacity=v["capacity"], demand=v["demand"]+n*per[k]) for k,v in pools.items()}}
        scenario = dict(deadline=3, tick_capacity=dict(LAUNCH), bounds={"planning":1} if n else {},
                        outcomes={"planning":tape[:n]} if n else {}, policy="isolate" if n else "none",
                        independent_launch_only=False, holding_capacity=[dict(HOLD) for _ in range(4)],
                        holding_demands={"planning":dict(UNIT)} if n else {}, dependencies={"planning":[]} if n else {})
        r = schedule(base,t,**scenario)
        need(r["admitted"], "Corrective schedule not admitted")
        row = r["programs"]["planning"]
        used = row["attempts"]*cost
        b = r["simulatedBudget"]
        need(0 <= row["completed"] <= row["attempts"] <= n and used <= reserve
             and sum(e["cents"] for e in r["additionalSimulatedLedger"]) == used
             and b["allocatedCents"] == budget["allocatedCents"]+used
             and b["unallocatedReservedCents"] == budget["unallocatedReservedCents"]-used
             and b["annualEnvelopeCents"] == b["reservedCents"]+b["unassignedCents"]
             and b["reservedCents"] == b["allocatedCents"]+b["unallocatedReservedCents"]
             and all(b[k] == budget[k] for k in ("annualEnvelopeCents","reservedCents","unassignedCents"))
             and all(r["resources"][k]["demand"] == v["demand"]+row["attempts"]*per[k]
                     and r["resources"][k]["capacity"] == v["capacity"] for k,v in pools.items())
             and r["closingState"]["core"]["housingEligible"] == stock-row["completed"]
             and r["closingState"]["supplemental"] == settled["closingState"]["supplemental"]
             and r["actualLedgerPostings"] == [] and r["transferCents"] == 0, "Corrective conservation failed")
        followup = None
        if r["pendingBeyondHorizon"]:
            ck = bind_checkpoint(base,t,scenario=scenario)
            followup = reassess(base,t,checkpoint=ck,expected_checkpoint_id=ck["id"],scenario=scenario,later_capacity=[dict(HOLD) for _ in range(3)])
            need(followup["newAllocationCents"] == 0 and followup["newLaunches"] == 0
                 and followup["simulatedBudget"] == b and followup["resources"] == r["resources"], "Duplicate allocation")
        return {"schedule":r,"followup":followup,"reserveAfterCents":reserve-used}

    declared = {str(n):[trial(n,TAPES[k]) for k in ("first_success","second_success")] for n in (0,1,2)}
    feasible = [int(n) for n,cases in declared.items() if all(c["schedule"]["inFlightCapacityVerified"]
                and c["schedule"]["programs"]["planning"]["completed"] >= 1 for c in cases)]
    selected = min(feasible) if feasible else 0
    cases = {k:trial(selected,tape) for k,tape in TAPES.items()}
    return {"mode":mode,"reserveBeforeCents":reserve,"selectedAttempts":selected,"declared":declared,
            "realizedCase":"second_success","cases":cases,"fromTick":settled["reassessmentTick"],
            "throughTick":settled["reassessmentTick"]+3}


def build(wrapper, baseline, settlement):
    from government import city_state as state
    from government import operating_world_coordinated_recovery as prior
    state.verify_snapshot(wrapper)
    p = baseline["proposal"]
    need(baseline["id"] == PAIR == state.identity(p) and p["period"] == 7 and p["snapshotId"] == wrapper["id"]
         and p["cutoff"] == wrapper["state"]["cutoff"] and set(p["worlds"]) == set(MODES), "Exact baseline required")
    s = settlement["proposal"]["assumptions"]["schedule"]
    need(s["id"] == SCHEDULE and settlement["id"] == SETTLEMENT
         and settlement == prior.build_reassessment(wrapper,s), "Exact prior settlement required")
    fixtures = s["proposal"]["assumptions"]["fixtures"]
    worlds = {}
    for m in MODES:
        row = p["worlds"][m]
        need(row["id"] == state.identity(row["proposal"]), "World identity mismatch")
        worlds[m] = evaluate_world(row["proposal"],fixtures[m],s["proposal"]["worlds"][m]["checkpoint"],settlement["proposal"]["worlds"][m],m)
        worlds[m]["baselinePeriodId"] = row["id"]
    body = json.loads(state.canonical({"schemaVersion":VERSION,"classification":"private_synthetic_corrective_alternative_not_new_period",
        "snapshotId":wrapper["id"],"cutoff":p["cutoff"],"period":7,"mode":None,"baselinePairId":PAIR,
        "assumptions":{"baseline":baseline,"settlement":settlement},"worlds":worlds,
        "simulatedDecisionAdopted":True,"canonicalAdoption":False,"actualDecisionAdopted":False,"actualOutcomes":None,
        "actualLedgerPostings":[],"realWorldActionAllowed":False,"collectionAuthorized":False,"publicationAllowed":False,
        "empiricalModelValidated":False,"externalIndependentReviewClaimed":False,"scheduledCycleExecutionEstablished":False,
        "limitations":["Fixed synthetic response tapes, not observed likelihood or efficacy.","Both worlds remain separate; no new canonical period or actual authority.","One modeled housing-support completion is not a home built or an equity measure."]}))
    return {"id":state.identity(body),"proposal":body}


def rebuild(wrapper,p,*,root=None):
    return build(wrapper,p["assumptions"]["baseline"],p["assumptions"]["settlement"])


def require_prior_records(p, prior):
    from government import city_state as state
    from government import operating_world_coordinated_recovery as coordinated
    a=p["assumptions"]
    r=prior.get(RECOVERY)
    s=a["settlement"]["proposal"]["assumptions"]["schedule"]
    need(prior.get(PAIR) == a["baseline"] and r is not None and prior.get(SCHEDULE) == s
         and prior.get(SETTLEMENT) == a["settlement"] and r["proposal"]["assumptions"]["baseline"] == a["baseline"]
         and coordinated.fixtures_from_recovery(r) == s["proposal"]["assumptions"]["fixtures"], "Exact stored corrective predecessors required")
    need(not any(x["proposal"]["schemaVersion"] == VERSION and x["id"] != state.identity(p) for x in prior.values()), "Conflicting corrective alternative")
    need(state.identity(p) in prior or not any(x["proposal"]["schemaVersion"] == "matched-government-progression-v1"
         and x["proposal"]["period"] >= 8 for x in prior.values()), "Cannot introduce correction after a later period")


def execute(db,*,root=None):
    from government import city_state as state
    from government import operating_world_progression_public as progression
    root = state.ROOT if root is None else root
    before = state.check_history(db,root=root)
    prefix = progression.receipt(root)["result"]["originalRecordIds"]+[PAIR,RECOVERY,SCHEDULE,SETTLEMENT]
    ids = [x["id"] for x in before["records"]]
    need(ids[:len(prefix)] == prefix and len(ids) in (len(prefix),len(prefix)+1), "Exact corrective prefix required")
    def load(rid):
        row=db.execute("SELECT body FROM records WHERE record_id=?",(rid,)).fetchone()
        need(row is not None,"Missing corrective predecessor")
        return json.loads(row[0])
    baseline=load(PAIR)
    obj=build(load(baseline["proposal"]["snapshotId"]),baseline,load(SETTLEMENT))
    need(ids == (prefix+[obj["id"]])[:len(ids)],"Unrelated corrective tail")
    written=state.append(db,"proposal",obj,root=root)
    after=state.check_history(db,root=root)
    need([x["id"] for x in after["records"]] == prefix+[obj["id"]] and written["created"] == (len(ids)==len(prefix)),"Corrective append mismatch")
    return {"record":obj,"created":written["created"],"history":after}
