"""Explicit, offline, replayable three-department scenario cycle.

Not a scheduler, source collector, independent approval, or government action.
Every scenario input is declared; no actual capacity or funding is invented.
"""
import argparse
import json
import sys
from government import city_state as state, mobility, housing, council
from government import deliberation, prospective, shared_resources

VERSION = "offline-government-cycle-v1"
MAX_INPUT_BYTES = 65536

def exact_keys(value, keys, label):
    state.require(isinstance(value, dict) and set(value) == set(keys),
                  "Unexpected or missing " + label + " fields")
    return value

def parse(raw):
    state.require(type(raw) is bytes and 0 < len(raw) <= MAX_INPUT_BYTES,
                  "Bounded UTF-8 configuration required")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            state.require(key not in result, "Duplicate configuration key")
            result[key] = value
        return result
    def invalid(_):
        raise ValueError("Nonfinite configuration number")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=invalid)

def prepare(config, *, root=state.ROOT):
    """Validate and construct the complete cycle before any history write."""
    c = exact_keys(config, ("schemaVersion", "cutoff", "mode",
                   "assessment", "mobility", "housing", "sharedEnvelopeCents",
                   "opinions", "votes", "window", "resourceCapacities",
                   "resourceDemands"), "cycle")
    state.require(c["schemaVersion"] == VERSION, "Unsupported cycle schema")
    mode = c["mode"]
    state.require(mode in ("realistic", "integrated"), "Unknown authority mode")
    a = exact_keys(c["assessment"], ("budgetCents", "unitCostCents",
                   "staffCapacity", "alternativeId"), "assessment")
    m = exact_keys(c["mobility"], ("observations", "onTime", "targetBasisPoints",
                   "budgetCents", "costPerAttemptCents", "attemptCapacity",
                   "alternativeId"), "mobility")
    h = exact_keys(c["housing"], ("eligibleUnits", "planningCapacity",
                   "servicingCapacity", "constructionCapacity", "budgetCents",
                   "supportPerUnitCents", "alternativeId"), "housing")
    window = exact_keys(c["window"], ("startInclusive", "endExclusive"), "window")
    wrapper = state.snapshot(root, c["cutoff"])
    assessment = state.assessment_proposal(wrapper, mode, a["budgetCents"],
                         a["unitCostCents"], a["staffCapacity"])
    transit = mobility.proposal(wrapper, mode=mode, observations=m["observations"],
                         on_time=m["onTime"], target_basis_points=m["targetBasisPoints"],
                         budget_cents=m["budgetCents"], cost_per_attempt_cents=m["costPerAttemptCents"],
                         attempt_capacity=m["attemptCapacity"], root=root)
    homes = housing.proposal(wrapper, mode=mode, eligible_units=h["eligibleUnits"],
                         planning_capacity=h["planningCapacity"], servicing_capacity=h["servicingCapacity"],
                         construction_capacity=h["constructionCapacity"], budget_cents=h["budgetCents"],
                         support_per_unit_cents=h["supportPerUnitCents"], root=root)
    portfolio = council.proposal(wrapper, mode=mode, envelope_cents=c["sharedEnvelopeCents"],
                  members=[{"record": record, "alternativeId": v["alternativeId"]}
                           for record, v in ((assessment,a),(transit,m),(homes,h))], root=root)
    review = deliberation.review(wrapper, portfolio=portfolio, opinions=c["opinions"], root=root)
    records = [("snapshot",wrapper), ("proposal",assessment), ("proposal",transit),
               ("proposal",homes), ("proposal",portfolio), ("proposal",review)]
    ballot = None
    if c["votes"] is not None:
        ballot = deliberation.ballot(wrapper, review_record=review, votes=c["votes"], root=root)
        records.append(("proposal",ballot))
    protocol = prospective.protocol(wrapper, portfolio=portfolio, start=window["startInclusive"],
                                   end=window["endExclusive"], root=root)
    resources = shared_resources.diagnostic(wrapper, protocol=protocol,
                  capacities=c["resourceCapacities"], demands=c["resourceDemands"], root=root)
    records.extend((("proposal",protocol),("proposal",resources)))
    # Use existing proposal identities; do not pretend the cycle ID is an external timestamp.
    ids = [r["id"] for _,r in records]
    state.require(len(set(ids)) == len(ids), "Duplicate cycle record")
    for kind, record in records:
        if kind == "proposal":
            p = record["proposal"]
            state.require(p["realWorldActionAllowed"] is False and
                          p["actualLedgerPostings"] == [] and p["selectedAlternative"] is None and
                          p["independentReview"] == {k:"not_completed" for k in deliberation.ROLES},
                          "Unexpected actual-action or review state")
    summary = {"schemaVersion":VERSION, "cycleId":state.identity({"version":VERSION,"recordIds":ids}),
               "recordIds":ids, "snapshotId":wrapper["id"],
               "budgetCheck":portfolio["proposal"]["budgetCheck"],
               "fictionalReview":review["proposal"]["simulation"],
               "fictionalBallot":None if ballot is None else ballot["proposal"]["simulation"],
               "resourceCheck":resources["proposal"]["assumedPoolStatus"],
               "prospectiveMetrics":protocol["proposal"]["metrics"],
               "commonModelHorizonVerified":False, "actualDecisionAdopted":False,
               "realWorldActionAllowed":False, "actualLedgerPostings":[],
               "independentReviewCompleted":False,
               "classification":"explicit_offline_cycle_not_operational_government"}
    return records, summary

def execute(db, config, *, root=state.ROOT):
    """Append through existing transactional record API. Each event is atomic.

    The entire sequence is not one transaction. A failed/interrupted invocation
    may leave a valid prefix; the same configuration resumes idempotently.
    Do not use a canonical source-collection database for this simulation.
    """
    records, summary = prepare(config, root=root)
    before = state.check_history(db, root=root)
    appended = [state.append(db, kind, record, root=root) for kind,record in records]
    after = state.check_history(db, root=root)
    state.require(set(summary["recordIds"]) <= {r["id"] for r in after["records"]},
                  "Cycle history incomplete")
    return {**summary,"createdRecords":sum(r["created"] for r in appended),
            "beforeRecordCount":before["recordCount"],"afterRecordCount":after["recordCount"],
            "historyHead":after["head"],"localReplayPassed":True,
            "externallyAnchored":False,"atomicCycle":False}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",help="Explicit private simulation DB path outside checkout; omit for read-only preparation")
    args=parser.parse_args()
    config=parse(sys.stdin.buffer.read(MAX_INPUT_BYTES+1))
    if args.db is None:
        _, summary=prepare(config)
        result={**summary,"persisted":False}
    else:
        # Validate before opening or creating private state.
        prepare(config)
        db=state.connect(args.db)
        try:
            result={**execute(db,config),"persisted":True}
        finally:
            db.close()
    print(json.dumps(result,indent=2))

if __name__ == "__main__":
    main()
