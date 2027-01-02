"""Reusable, explicit atomic continuation of the exact retained period-six experiment.

Private SQLite, caller-coordinated exclusive writer. No scheduler, publication,
source transport or real government action. A request names the prior pair,
next simulated period, and frozen evidence cutoff. Repeating a request cannot
advance time again. Changing the evidence cutoff does not recalibrate the
registered experimental costs, capacities or transition assumptions.
"""
import argparse
import json
import re
from government import city_state as state, operating_world as world
from government import operating_agenda, census_housing_hold
from government import operating_world_paired_successor as seed
from government import operating_world_paired_public as public
from government import operating_world_linked_recovery as recovery

VERSION = "matched-government-progression-v1"
FIRST = 7
LAST = 25
MODES = ("realistic", "integrated")
CLASSIFICATION = "atomic_explicit_synthetic_progression_not_actual_outcome"
need = state.require


def identity(v):
    return type(v) is str and re.fullmatch(r"[0-9a-f]{64}", v) is not None


def parent_info(obj, corrective=None):
    """Compact predecessor fields, checked against the actual prior record.

    Do not embed the entire preceding pair recursively. Its canonical identity
    and exact stored contents are enforced by require_prior_records on replay
    and append. Nested worlds remain part of one atomic parent proposal.
    """
    p = obj["proposal"]
    need(obj["id"] == state.identity(p) and p["schemaVersion"] in (seed.VERSION, VERSION),
         "Exact matched predecessor identity required")
    period = state.integer(p["period"], FIRST-1, LAST)
    if period == FIRST-1:
        need(p["schemaVersion"] == seed.VERSION and obj["id"] == public.PAIR,
             "Exact retained sixth-period root required")
    else:
        need(p["schemaVersion"] == VERSION, "Wrong progression version")
    need(set(p["worlds"]) == set(MODES) and p["actualOutcomes"] is None
         and p["actualLedgerPostings"] == [] and p["realWorldActionAllowed"] is False,
         "Predecessor authority boundary")
    rows = {}
    for mode in MODES:
        row = p["worlds"][mode]
        q = row["proposal"]
        need(row["id"] == state.identity(q) and q["period"] == period
             and q["mode"] == mode and q["cutoff"] == p["cutoff"]
             and q["snapshotId"] == p["snapshotId"] and q["agendaId"] == p["agendaId"]
             and q["actualOutcomes"] is None and q["actualLedgerPostings"] == []
             and q["realWorldActionAllowed"] is False, "Predecessor world identity mismatch")
        rows[mode] = {"recordId": row["id"], "closingState": q["closingState"],
                      "window": q["window"], "configuration": q["assumptions"]["configuration"]}
    need(rows["realistic"]["window"] == rows["integrated"]["window"], "Predecessor calendar mismatch")
    parent = {"pairId": obj["id"], "period": period, "cutoff": p["cutoff"], "worlds": rows}
    if corrective is None:
        return parent
    # Only the exact already-qualified corrective alternative is eligible.
    # Preserve the original period-seven record; its successor binds the correction.
    from government import operating_world_corrective_public as correction_public
    summary = correction_public.summary_from_record(corrective)
    cp = corrective["proposal"]
    need(period == 7 and cp["assumptions"]["baseline"] == obj
         and cp["baselinePairId"] == obj["id"] and cp["snapshotId"] == p["snapshotId"],
         "Corrective carry-forward must match retained period seven")
    settlement = cp["assumptions"]["settlement"]
    carry = {}
    for mode in MODES:
        w = cp["worlds"][mode]
        q = p["worlds"][mode]["proposal"]
        settled = settlement["proposal"]["worlds"][mode]
        prior_schedule = settlement["proposal"]["assumptions"]["schedule"]["proposal"]["worlds"][mode]["checkpoint"]["body"]["prior"]
        case = w["cases"][w["realizedCase"]]
        closed = case["schedule"]
        need(w["realizedCase"] == "second_success" and summary[mode]["selectedAttempts"] == 2
             and w["baselinePeriodId"] == p["worlds"][mode]["id"]
             and case["followup"] is None and closed["inFlightCapacityVerified"]
             and not closed["pendingBeyondHorizon"] and not closed["holdingViolations"]
             and closed["actualLedgerPostings"] == [] and closed["transferCents"] == 0,
             "Only the exact settled selected synthetic correction may carry forward")
        b0, b1, b2 = q["simulatedBudget"], settled["simulatedBudget"], closed["simulatedBudget"]
        first = sum(e["cents"] for e in prior_schedule["additionalSimulatedLedger"])
        second = sum(e["cents"] for e in closed["additionalSimulatedLedger"])
        need(first >= 0 and second == 4000000 and settled["newAllocationCents"] == 0
             and b1["allocatedCents"] == b0["allocatedCents"] + first
             and b2["allocatedCents"] == b1["allocatedCents"] + second
             and b2["unallocatedReservedCents"] == b0["unallocatedReservedCents"] - first - second
             and all(b2[k] == b0[k] for k in ("annualEnvelopeCents", "reservedCents", "unassignedCents"))
             and b2["reservedCents"] == b2["allocatedCents"] + b2["unallocatedReservedCents"]
             and 0 <= b2["unallocatedReservedCents"]
             and closed["closingState"]["core"]["housingEligible"] == settled["closingState"]["core"]["housingEligible"] - 1
             and closed["closingState"]["supplemental"] == settled["closingState"]["supplemental"],
             "Corrective carry-forward stock or allocation mismatch")
        rows[mode]["closingState"] = closed["closingState"]
        carry[mode] = {"originalClosingState": q["closingState"],
                       "settledClosingState": settled["closingState"],
                       "correctedClosingState": closed["closingState"],
                       "originalBudget": b0, "settledBudget": b1, "correctedBudget": b2,
                       "priorRecoveryAllocationCents": first, "correctiveAllocationCents": second,
                       "correctedResources": closed["resources"]}
    parent["correctiveCarryforward"] = {"recordId": corrective["id"], "knownByDate": "2026-12-14",
                                         "settlementId": settlement["id"], "worlds": carry}
    return parent


def resolve_parent_info(obj, prior, period):
    # A stored correction is binding at period eight, not an optional switch.
    # Historical replay and later periods keep the original parent schema.
    from government import operating_world_corrective_public as correction_public
    corrective = prior.get(correction_public.RECORD) if period == 8 else None
    # A branch-local eighth-period housing alternative cannot silently be
    # discarded or treated as adopted. Until its disposition is registered,
    # neither execution nor history replay may advance that branch to nine.
    parent = parent_info(obj, corrective=corrective)
    if period == 9:
        from government import operating_world_eighth_housing_recovery as housing
        alternatives = [x for x in prior.values() if x["proposal"]["schemaVersion"] == housing.VERSION]
        dispositions = [x for x in prior.values() if x["proposal"]["schemaVersion"] == housing.DISPOSITION_VERSION]
        if alternatives:
            need(len(alternatives) == len(dispositions) == 1,
                 "Explicit eighth-housing disposition required before period nine")
            a, d = alternatives[0], dispositions[0]
            dp = d["proposal"]
            need(d["id"] == state.identity(dp) and dp["alternativeId"] == a["id"] and
                 dp["baselinePairId"] == obj["id"] and dp["assumptions"]["alternative"] == a,
                 "Housing disposition predecessor mismatch")
            for mode in MODES:
                w = dp["worlds"][mode]
                need(w["baselineRecordId"] == parent["worlds"][mode]["recordId"] and
                     w["originalClosingState"] == parent["worlds"][mode]["closingState"],
                     "Housing disposition world mismatch")
                parent["worlds"][mode]["closingState"] = w["outcome"]["closingState"]
            parent["housingCarryforward"] = {"recordId": d["id"], "alternativeId": a["id"],
                                              "choice": dp["choice"], "knownByDate": dp["cutoff"],
                                              "worlds": dp["worlds"]}
        else:
            need(not dispositions, "Housing disposition without alternative")
    return parent


def evaluate(wrapper, *, parent, agenda, period, root=state.ROOT):
    """Rebuild a single candidate. State admission additionally verifies parent."""
    need(type(parent) is dict and set(parent) in ({"pairId", "period", "cutoff", "worlds"},
              {"pairId", "period", "cutoff", "worlds", "correctiveCarryforward"},
              {"pairId", "period", "cutoff", "worlds", "housingCarryforward"})
         and identity(parent["pairId"]) and set(parent["worlds"]) == set(MODES),
         "Exact compact predecessor required")
    period = state.integer(period, FIRST, LAST)
    need(type(parent["period"]) is int and parent["period"] == period-1,
         "Advance exactly one contiguous matched period")
    if period == FIRST:
        need(parent["pairId"] == public.PAIR, "Exact retained sixth-period root required")
    cutoff = state.verify_snapshot(wrapper)["cutoff"]
    need(state.date(parent["cutoff"]) <= state.date(cutoff), "Evidence cutoff cannot regress")
    if "correctiveCarryforward" in parent:
        from government import operating_world_corrective_public as correction_public
        carry = parent["correctiveCarryforward"]
        need(period == 8 and carry["recordId"] == correction_public.RECORD
             and carry["knownByDate"] == "2026-12-14" and state.date(cutoff) >= state.date(carry["knownByDate"]),
             "Correction must be known before continuation")
    if "housingCarryforward" in parent:
        carry = parent["housingCarryforward"]
        need(period == 9 and identity(carry["recordId"]) and identity(carry["alternativeId"])
             and carry["choice"] in ("adopt", "decline") and state.date(cutoff) >= state.date(carry["knownByDate"])
             and set(carry["worlds"]) == set(MODES) and
             all(parent["worlds"][mode]["closingState"] == carry["worlds"][mode]["outcome"]["closingState"]
                 for mode in MODES), "Housing disposition must bind corrected opening stock")
    frozen = world.frozen_agenda(wrapper, agenda, root)
    worlds = {}
    for mode in MODES:
        q = parent["worlds"][mode]
        need(type(q) is dict and set(q) == {"recordId", "closingState", "window", "configuration"}
             and identity(q["recordId"]), "Exact predecessor world required")
        cfg = json.loads(state.canonical(q["configuration"]))
        need(cfg["mode"] == mode and cfg["transitionProfile"]["periods"] == period-1,
             "Exact predecessor configuration required")
        cfg["transitionProfile"]["periods"] = period
        row = world.evaluate(wrapper, config=cfg, agenda_assumptions=agenda,
                             include_census_hold=census_housing_hold.hold(root)["availableByDate"] <= cutoff,
                             period=period, previous_id=q["recordId"], previous_closing=q["closingState"],
                             root=root, max_periods=LAST)
        p = row["proposal"]
        need(p["mode"] == mode and p["priorPeriodId"] == q["recordId"]
             and p["priorClosingState"] == q["closingState"]
             and p["window"]["startInclusive"] == q["window"]["endExclusive"]
             and p["agendaId"] == frozen["id"] and p["snapshotId"] == wrapper["id"]
             and p["actualOutcomes"] is None and p["actualLedgerPostings"] == []
             and p["decision"]["actualDecisionAdopted"] is False
             and all(p[k] is False for k in ("realWorldActionAllowed", "collectionAuthorized",
                 "publicationAllowed", "empiricalModelValidated"))
             and all(p["audit"][k] is True for k in ("exactSnapshotReproduced", "frozenAgendaReproduced",
                 "budgetAndResourceConservation", "stockConservation")),
             "Matched continuation boundary mismatch")
        worlds[mode] = row
    need(worlds["realistic"]["proposal"]["window"] == worlds["integrated"]["proposal"]["window"],
         "Matched calendar mismatch")
    body = {"schemaVersion": VERSION, "classification": CLASSIFICATION,
            "snapshotId": wrapper["id"], "cutoff": cutoff, "mode": None, "period": period,
            "rootPairId": public.PAIR, "parentPairId": parent["pairId"],
            "assumptions": {"parent": parent, "agenda": agenda},
            "agendaId": frozen["id"], "worlds": worlds,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "collectionAuthorized": False, "publicationAllowed": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False,
            "limitations": ["Explicit synthetic time advance; not elapsed real time or a recurring trigger.",
                            "Retains registered model assumptions. A new evidence cutoff alone is not calibration.",
                            "The two authority modes are committed as a single record. No real-world action."]}
    return {"id": state.identity(body), "proposal": body}


def rebuild(wrapper, p, *, root=state.ROOT):
    return evaluate(wrapper, parent=p["assumptions"]["parent"], agenda=p["assumptions"]["agenda"],
                    period=p["period"], root=root)


def require_prior_records(p, prior):
    parent = prior.get(p["parentPairId"])
    need(parent is not None and resolve_parent_info(parent, prior, p["period"]) == p["assumptions"]["parent"],
         "Exact retained matched predecessor must precede progression")
    a = prior.get(p["agendaId"])
    need(a is not None and a["proposal"]["schemaVersion"] == operating_agenda.VERSION
         and a["proposal"]["snapshotId"] == p["snapshotId"]
         and a["proposal"]["assumptions"] == p["assumptions"]["agenda"],
         "Exact frozen agenda must precede progression")
    rid = state.identity(p)
    if rid in prior:
        need(prior[rid]["proposal"] == p, "Existing progression identity collision")
        return
    pairs = [x for x in prior.values() if x["proposal"]["schemaVersion"] == VERSION]
    need(sorted(x["proposal"]["period"] for x in pairs) == list(range(FIRST, p["period"])),
         "Noncontiguous or conflicting matched progression")
    last = max(pairs, key=lambda x: x["proposal"]["period"]) if pairs else prior.get(public.PAIR)
    need(last is not None and last["id"] == p["parentPairId"], "Progression must extend latest pair")


def execute(db, *, expected_parent, period, cutoff, root=state.ROOT):
    """Explicit idempotency key = exact parent, period and cutoff. No implicit clock."""
    need(identity(expected_parent), "Exact expected parent required")
    period = state.integer(period, FIRST, LAST)
    state.date(cutoff)
    expected, _, _ = public.canonical_records(root)
    prefix = [(kind, obj["id"], state.canonical(obj).decode()) for kind, obj in expected]
    before = state.check_history(db, root=root)
    need(len(prefix) == 15 and recovery.rows(db)[:15] == prefix,
         "Complete exact retained paired archive required")
    prior = {rid: json.loads(body) for rid, body in
             db.execute("SELECT record_id,body FROM records WHERE kind='proposal'")}
    pairs = [x for x in prior.values() if x["proposal"]["schemaVersion"] == VERSION]
    same = [x for x in pairs if x["proposal"]["period"] == period]
    if same:
        need(len(same) == 1 and same[0]["proposal"]["parentPairId"] == expected_parent
             and same[0]["proposal"]["cutoff"] == cutoff,
             "Existing period cannot be rewritten")
        return {"record": same[0], "created": False, "history": before}
    parent = max(pairs, key=lambda x: x["proposal"]["period"]) if pairs else prior[public.PAIR]
    need(parent["id"] == expected_parent and parent["proposal"]["period"] == period-1,
         "Stale expected parent or skipped simulated period")
    info = resolve_parent_info(parent, prior, period)
    wrapper, agenda = operating_agenda.at_cutoff(root, cutoff)
    obj = evaluate(wrapper, parent=info, agenda=agenda["proposal"]["assumptions"],
                   period=period, root=root)
    require_prior_records(obj["proposal"], {**prior, agenda["id"]: agenda})
    # Snapshot and agenda may be safely retained after an interruption; the two
    # governmental decisions themselves are a single atomic append.
    state.append(db, "snapshot", wrapper, root=root)
    state.append(db, "proposal", agenda, root=root)
    written = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need(written["created"] and after["records"][:before["recordCount"]] == before["records"]
         and after["records"][-1]["id"] == obj["id"], "Exact progression append mismatch")
    return {"record": obj, "created": True, "history": after}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--expected-parent", required=True)
    parser.add_argument("--period", type=int, required=True)
    parser.add_argument("--cutoff", required=True)
    args = parser.parse_args()
    db = state.connect(args.db)
    try:
        result = execute(db, expected_parent=args.expected_parent, period=args.period, cutoff=args.cutoff)
        print(json.dumps({"recordId": result["record"]["id"], "created": result["created"],
                          "period": args.period, "recordCount": result["history"]["recordCount"],
                          "scheduledCycleExecutionEstablished": False}))
    finally:
        db.close()


if __name__ == "__main__":
    main()
