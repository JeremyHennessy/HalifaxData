"""Registered private coordinated-recovery experiment on the exact period-seven alternative.

Two append-only proposal records: a predeclared conditional scheduling decision
and a later settlement. The synthetic tape is fixed before execution. Neither
record is a canonical period, a real municipal action or a public projection.
"""
import json
from government import city_state as state
from government import operating_world_service_recovery_public as public
from government import operating_world_progression_public as progression
from government import coordinated_recovery as coordination
from government import coordinated_reassessment as settlement

VERSION = "matched-coordinated-recovery-v1"
MODES = ("realistic", "integrated")
DOMAINS = ("culture", "economy", "environment", "planning", "wellbeing")
POLICIES = ("none", "fixed", "isolate")
DEADLINE = 12
LAUNCH = {"shared_staff_hours": 20, "shared_equipment_hours": 3,
          "shared_servicing_review_slots": 1}
HOLD = {"shared_staff_hours": 2, "shared_equipment_hours": 0,
        "shared_servicing_review_slots": 0}
UNIT = {"shared_staff_hours": 1, "shared_equipment_hours": 0,
        "shared_servicing_review_slots": 0}
need = state.require


def _normal(value):
    # JSON round-trip is required: the scheduler's calendar contains tuples.
    return json.loads(state.canonical(value))


def fixtures_from_recovery(record):
    p = record["proposal"]
    need(record["id"] == public.RECORD == state.identity(p)
         and p["baselinePairId"] == progression.PAIR
         and p["period"] == 7 and set(p["worlds"]) == set(MODES),
         "Exact stored service recovery required")
    fixtures = {}
    for mode in MODES:
        w = p["worlds"][mode]
        primary = next(f for f in w["fixtures"] if f["timeCap"] == 20 and
                       f["realizationBp"] == 5000)
        need(state.identity(primary) == w["primaryFixtureId"],
             "Exact retained primary fixture required")
        fixtures[mode] = _normal(primary)
    return fixtures


def _scenario(adverse, policy):
    # These are deliberately synthetic launch and occupancy assumptions,
    # not actual municipal crew shifts or calibrated dependencies.
    outcomes = {d: [[1, True], [1, True]] for d in DOMAINS}
    if adverse:
        outcomes["culture"][0] = [15, True]
    return dict(deadline=DEADLINE, tick_capacity=dict(LAUNCH),
                bounds=dict.fromkeys(DOMAINS, 1), outcomes=outcomes,
                policy=policy, independent_launch_only=False,
                holding_capacity=[dict(HOLD) for _ in range(DEADLINE + 1)],
                holding_demands={d: dict(UNIT) for d in DOMAINS},
                dependencies={d: ["culture"] if d == "planning" else []
                              for d in DOMAINS})


def _pair(fixture):
    need(fixture["timeCap"] == 20 and fixture["realizationBp"] == 5000,
         "Exact primary fixture contract required")
    a = fixture["alternatives"]
    opening, target = a["no_retry"], a["targeted"]
    active = {d: r["attempts"] for d, r in target["programRecovery"].items()
              if r["attempts"] > 0}
    need(active == dict.fromkeys(DOMAINS, 2), "Exact targeted cohort required")
    return opening, target


def _record(wrapper, phase, assumptions, worlds):
    state.verify_snapshot(wrapper)
    body = _normal({"schemaVersion": VERSION, "phase": phase,
        "classification": "private_synthetic_coordinated_alternative_not_new_period",
        "snapshotId": wrapper["id"], "cutoff": wrapper["state"]["cutoff"],
        "period": 7, "mode": None, "baselinePairId": progression.PAIR,
        "recoveryRecordId": public.RECORD, "assumptions": assumptions,
        "worlds": worlds, "simulatedDecisionAdopted": phase == "schedule",
        "canonicalAdoption": False, "actualDecisionAdopted": False,
        "actualOutcomes": None, "actualLedgerPostings": [],
        "realWorldActionAllowed": False, "collectionAuthorized": False,
        "publicationAllowed": False, "empiricalModelValidated": False,
        "externalIndependentReviewClaimed": False,
        "scheduledCycleExecutionEstablished": False,
        "limitations": ["Only retained eligible recovery cohorts; no works or mobility intervention.",
                        "First completion per active program is a minimum modeled service objective, not welfare or equity.",
                        "Conditional selection on declared all-success case; adverse tape is a fixed stress fixture.",
                        "Shared occupancy and dependencies are assumptions, not observed Halifax capacity.",
                        "Private alternative, not a new canonical period or actual decision."]})
    return {"id": state.identity(body), "proposal": body}


def build_schedule(wrapper, fixtures):
    need(set(fixtures) == set(MODES), "Separate world fixtures required")
    worlds = {}
    for mode in MODES:
        opening, target = _pair(fixtures[mode])
        declared = {p: coordination.schedule(opening, target, **_scenario(False, p))
                    for p in POLICIES}
        feasible = [p for p in POLICIES if declared[p]["admitted"]
                    and declared[p]["inFlightCapacityVerified"]
                    and all(declared[p]["programs"][d]["completed"] >= 1 for d in DOMAINS)]
        need(bool(feasible), "No declared minimum-service alternative")
        # Choose on the declared contract only, before the adverse realization.
        selected = min(feasible, key=lambda p: (
            declared[p]["simulatedBudget"]["allocatedCents"], POLICIES.index(p)))
        stress = {p: coordination.schedule(opening, target, **_scenario(True, p))
                  for p in POLICIES}
        need(all(x["admitted"] for x in stress.values()), "Unadmitted stress alternative")
        checkpoint = settlement.bind_checkpoint(opening, target,
                                                scenario=_scenario(True, selected))
        need(_normal(checkpoint["body"]["prior"]) == _normal(stress[selected]),
             "Schedule checkpoint mismatch")
        worlds[mode] = {"declaredAlternatives": declared,
                        "selectedPolicy": selected, "stressAlternatives": stress,
                        "checkpoint": checkpoint}
    return _record(wrapper, "schedule", {"fixtures": fixtures}, worlds)


def build_reassessment(wrapper, earlier):
    p = earlier["proposal"]
    need(p["schemaVersion"] == VERSION and p["phase"] == "schedule"
         and earlier == build_schedule(wrapper, p["assumptions"]["fixtures"]),
         "Exact previous coordinated schedule required")
    worlds = {}
    for mode in MODES:
        opening, target = _pair(p["assumptions"]["fixtures"][mode])
        w = p["worlds"][mode]
        checkpoint = w["checkpoint"]
        result = settlement.reassess(opening, target, checkpoint=checkpoint,
            expected_checkpoint_id=checkpoint["id"], scenario=_scenario(True, w["selectedPolicy"]),
            later_capacity=[dict(HOLD) for _ in range(3)])
        need(result["newAllocationCents"] == 0 and result["newSimulatedLedger"] == []
             and result["simulatedBudget"] == checkpoint["body"]["prior"]["simulatedBudget"]
             and result["resources"] == checkpoint["body"]["prior"]["resources"],
             "Duplicate recovery allocation")
        worlds[mode] = result
    return _record(wrapper, "reassessment", {"schedule": earlier}, worlds)


def rebuild(wrapper, p, *, root=state.ROOT):
    if p["phase"] == "schedule":
        return build_schedule(wrapper, p["assumptions"]["fixtures"])
    need(p["phase"] == "reassessment", "Unknown coordinated phase")
    return build_reassessment(wrapper, p["assumptions"]["schedule"])


def require_prior_records(p, prior):
    recovery = prior.get(public.RECORD)
    need(recovery is not None and recovery["proposal"]["snapshotId"] == p["snapshotId"],
         "Exact previous recovery record required")
    if p["phase"] == "schedule":
        need(p["assumptions"]["fixtures"] == fixtures_from_recovery(recovery),
             "Schedule fixture not from exact prior recovery")
    else:
        earlier = p["assumptions"]["schedule"]
        need(prior.get(earlier["id"]) == earlier,
             "Previous coordinated schedule not yet stored")
    need(not any(obj["proposal"]["schemaVersion"] == VERSION
                 and obj["proposal"]["phase"] == p["phase"]
                 and obj["id"] != state.identity(p) for obj in prior.values()),
         "Conflicting coordinated alternative phase")


def execute(db, *, root=state.ROOT):
    """Resume the exact isolated alternative, never replace the retained prefix."""
    history = state.check_history(db, root=root)
    prefix = progression.receipt(root)["result"]["originalRecordIds"] + [progression.PAIR, public.RECORD]
    ids = [row["id"] for row in history["records"]]
    need(ids[:len(prefix)] == prefix and len(ids) in
         (len(prefix), len(prefix)+1, len(prefix)+2), "Exact prior alternative prefix required")
    def load(rid):
        row = db.execute("SELECT body FROM records WHERE record_id=?", (rid,)).fetchone()
        need(row is not None, "Missing prior record")
        return json.loads(row[0])
    recovery = load(public.RECORD)
    wrapper = load(recovery["proposal"]["snapshotId"])
    first = build_schedule(wrapper, fixtures_from_recovery(recovery))
    later = build_reassessment(wrapper, first)
    wanted = prefix + [first["id"], later["id"]]
    need(ids == wanted[:len(ids)], "Unrelated coordinated tail")
    # Each phase is an atomic append. An interruption after the first is resumable.
    a = state.append(db, "proposal", first, root=root)
    b = state.append(db, "proposal", later, root=root)
    after = state.check_history(db, root=root)
    need([row["id"] for row in after["records"]] == wanted
         and a["created"] == (len(ids) == len(prefix))
         and b["created"] == (len(ids) < len(wanted)), "Coordinated append mismatch")
    return {"schedule": first, "reassessment": later,
            "created": [a["created"], b["created"]], "history": after}
