"""Private bounded same-program recovery alternative to immutable period seven."""
import json
from government import city_state as state, citywide_policy as city
from government import operating_world_progression_public as public
from government import operating_world_paired_public as paired
from government import recipient_recovery_preflight as preflight

VERSION = "matched-service-recovery-v1"
FLOOR = 5000
RATES = (0, 2500, 5000, 7500, 10000)
CAPS = (0, 1, 3, 20)
need = state.require


def plan(failed, time_cap, floor=FLOOR):
    """Minimum attempts to recover one unit at declared floor; otherwise defer."""
    need(all(type(x) is int for x in (failed, time_cap, floor))
         and 0 <= failed <= 1000000 and 0 <= time_cap <= 1000000
         and 1 <= floor <= 10000, "Invalid recovery decision input")
    minimum = (10000 + floor - 1) // floor
    return minimum if min(failed, time_cap) >= minimum else 0


def simulate(q, f, cap, rate, alternative):
    need(type(cap) is int and cap in CAPS and type(rate) is int and rate in RATES
         and alternative in ("no_retry", "targeted", "full_retry"), "Unregistered fixture")
    cfg = q["assumptions"]["configuration"]
    budget = dict(q["simulatedBudget"])
    closed = json.loads(state.canonical(q["closingState"]))
    resources = json.loads(state.canonical(q["resources"]))
    postings, rows = [], {}
    need(sum(x["allocatedCents"] for x in q["programs"].values()) == budget["allocatedCents"]
         and sum(x["reservedCents"] for x in q["programs"].values()) == budget["reservedCents"]
         and sum(x["cents"] for x in q["simulatedLedger"]) == budget["allocatedCents"]
         and all(sum(x["resourceDemands"][k] for x in q["programs"].values()) == resources[k]["demand"]
                 for k in city.POOLS), "Opening resource or ledger mismatch")
    for domain, rec in f["programs"].items():
        old = q["programs"][domain]
        failed = old["attempts"] - old["completed"]
        need(domain not in ("works", "mobility") and old["eligible"] and failed == rec["failedCohort"] > 0,
             "Exact failed cohort required")
        if domain == "planning":
            coeff = cfg["coreProfile"]["resourcePerUnit"]["hrm-planning"]
            stock, key = closed["core"], "housingEligible"
        else:
            coeff = cfg["citywideProfile"]["programs"][domain]["resourcePerAttempt"]
            stock, key = closed["supplemental"], domain
        cost, remainder = divmod(rec["fullRetryCents"], failed)
        n = 0 if alternative == "no_retry" else min(cap, failed) if alternative == "full_retry" else plan(failed, cap)
        completed = n * rate // 10000
        cents = n * cost
        need(not remainder and 0 <= completed <= n <= failed <= stock[key]
             and cents <= rec["reservedUnallocatedCents"] and old["completed"]+completed <= old["modeledNeed"],
             "Recovery stock or budget violation")
        stock[key] -= completed
        budget["allocatedCents"] += cents
        budget["unallocatedReservedCents"] -= cents
        demand = {k: n*coeff[k] for k in city.POOLS}
        for k in demand:
            resources[k]["demand"] += demand[k]
        if cents:
            postings.append({"world": "simulation", "perimeter": "hrm_experimental_envelope",
                             "currency": "CAD", "stage": "modeled_recovery_allocation", "domain": domain,
                             "debit": "simulated_program_allocation", "credit": "simulated_available_capacity",
                             "cents": cents})
        rows[domain] = {"unit": old["unit"], "failedCohort": failed, "attempts": n,
                        "additionalCompleted": completed, "stillUncompleted": failed-completed,
                        "additionalAllocationCents": cents, "additionalResourceDemands": demand,
                        "floorTargetAttainable": min(cap, failed)*FLOOR//10000 >= 1,
                        "targetMet": completed >= 1}
    extra = sum(x["cents"] for x in postings)
    need(budget["annualEnvelopeCents"] == budget["reservedCents"]+budget["unassignedCents"]
         and budget["reservedCents"] == budget["allocatedCents"]+budget["unallocatedReservedCents"]
         and budget["unallocatedReservedCents"] >= 0
         and extra + sum(x["cents"] for x in q["simulatedLedger"]) == budget["allocatedCents"]
         and all(0 <= v["demand"] <= v["capacity"] for v in resources.values()), "Closing conservation failed")
    return {"programRecovery": rows, "additionalAllocationCents": extra, "simulatedBudget": budget,
            "additionalSimulatedLedger": postings, "resources": resources, "closingState": closed,
            "transferCents": 0, "reassessAtSimulatedDate": q["reassessAtSimulatedDate"]}


def evaluate(wrapper, baseline, *, root=state.ROOT):
    return _evaluate(wrapper, baseline, root=root)


def _evaluate(wrapper, baseline, *, root=state.ROOT, projection=None):
    # Only the read-only aggregate reuses the projection from its own exact replay.
    # Private append/rebuild callers still perform the original full replay.
    state.verify_snapshot(wrapper)
    p = baseline["proposal"]
    need(baseline["id"] == state.identity(p) == public.PAIR and p["period"] == 7
         and p["snapshotId"] == wrapper["id"] and p["cutoff"] == wrapper["state"]["cutoff"]
         and set(p["worlds"]) == set(city.MODES) and p["actualOutcomes"] is None
         and p["actualLedgerPostings"] == [] and p["realWorldActionAllowed"] is False, "Exact baseline required")
    if projection is None:
        projection = public.public_projection(root)
    else:
        need(projection["resultId"] == public.RESULT == state.identity(projection["result"])
             and projection["projectionId"] == state.identity({k: v for k, v in projection.items()
                                                               if k != "projectionId"}),
             "Exact reused progression projection required")
    feasibility = preflight.evaluate(projection)
    worlds = {}
    for mode in city.MODES:
        row = p["worlds"][mode]
        q = row["proposal"]
        need(row["id"] == state.identity(q) and q["mode"] == mode
             and {**paired.period_detail(row), "pairedRecordId": baseline["id"]} == projection["periodDetails"][mode],
             "Exact matched world required")
        fixtures = []
        for cap in CAPS:
            for rate in RATES:
                cases = {a: simulate(q, feasibility["worlds"][mode], cap, rate, a)
                         for a in ("no_retry", "targeted", "full_retry")}
                for t in cases["targeted"]["programRecovery"].values():
                    need(t["attempts"] == plan(t["failedCohort"], cap), "Lookahead in decision")
                    need(rate < FLOOR or not t["floorTargetAttainable"] or t["targetMet"], "Floor target missed")
                fixtures.append({"timeCap": cap, "realizationBp": rate, "alternatives": cases})
        primary = next(f for f in fixtures if f["timeCap"] == 20 and f["realizationBp"] == FLOOR)
        worlds[mode] = {"baselineRecordId": row["id"], "fixtures": fixtures,
                        "primaryFixtureId": state.identity(primary), "selectedAlternative": "targeted"}
    body = {"schemaVersion": VERSION, "classification": "synthetic_recovery_alternative_not_new_period",
            "snapshotId": wrapper["id"], "cutoff": p["cutoff"], "period": 7, "mode": None,
            "baselinePairId": public.PAIR, "assumptions": {"baseline": baseline, "floorBp": FLOOR,
                 "timeCaps": list(CAPS), "rates": list(RATES), "oneRetryPerFailedUnit": True},
            "worlds": worlds, "simulatedDecisionAdopted": True, "actualDecisionAdopted": False,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "collectionAuthorized": False, "publicationAllowed": False, "empiricalModelValidated": False,
            "externalIndependentReviewClaimed": False, "scheduledCycleExecutionEstablished": False,
            "limitations": ["Separate alternative; original periods unchanged, no canonical adoption or transfer.",
                            "All failed units are assumed retry eligible at original cost and resource demand.",
                            "Per-program abstract remaining time caps and common rates are experimental, not measured.",
                            "One-unit objective is not a welfare, equity or safety score."]}
    return {"id": state.identity(body), "proposal": body}


def rebuild(wrapper, p, *, root=state.ROOT):
    return evaluate(wrapper, p["assumptions"]["baseline"], root=root)


def require_prior_records(p, prior):
    need(prior.get(public.PAIR) == p["assumptions"]["baseline"], "Exact prior recovery baseline required")
    need(not any(x["proposal"]["schemaVersion"] == VERSION and x["id"] != state.identity(p)
                 for x in prior.values()), "Conflicting recovery alternative")


def execute(db, *, root=state.ROOT):
    before = state.check_history(db, root=root)
    ids = public.receipt(root)["result"]["originalRecordIds"] + [public.PAIR]
    known = [x["id"] for x in before["records"]]
    need(known[:len(ids)] == ids and len(known) in (len(ids), len(ids)+1), "Exact canonical prefix required")
    def load(rid):
        row = db.execute("SELECT body FROM records WHERE record_id=?", (rid,)).fetchone()
        need(row is not None, "Missing recovery baseline")
        return json.loads(row[0])
    baseline = load(public.PAIR)
    obj = evaluate(load(baseline["proposal"]["snapshotId"]), baseline, root=root)
    need(len(known) == len(ids) or known[-1] == obj["id"], "Unrelated alternative tail")
    write = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need([x["id"] for x in after["records"]] == ids+[obj["id"]]
         and write["created"] == (len(known) == len(ids)), "Recovery append mismatch")
    return {"record": obj, "created": write["created"], "history": after}
