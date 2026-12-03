"""One atomic matched successor to the exact five-period experimental archive.

Explicit private execution only. No scheduling, collection, actual authority,
or empirical validation. Both authority modes commit as one proposal or neither.
The old evaluator's default horizon and all archived identities remain unchanged.
"""
import argparse
import json
from government import city_state as state, operating_world as world
from government import operating_agenda, census_housing_hold
from government import operating_world_successor as linked
from government import operating_world_successor_public as public
from government import operating_world_linked_recovery as recovery

VERSION = "matched-government-period-v2"
PERIOD = 6
CUTOFF = "2026-12-03"
TERMINALS = {
    "realistic": "18bc0c9fac2ee70fda9e8beeb53a0894baf6b6b99c88b8dfb3d4aefbb4867046",
    "integrated": "db420b2c0f0e3c6152c83a8066facdb56622f04123a36fe634f1ae3c477c3165",
}
need = state.require


def evaluate(wrapper, parents, agenda, *, root=state.ROOT):
    need(wrapper["state"]["cutoff"] == CUTOFF and set(parents) == set(TERMINALS),
         "Exact bounded paired cutoff and authority modes required")
    frozen = world.frozen_agenda(wrapper, agenda, root)
    pair = {}
    for mode, terminal in TERMINALS.items():
        parent = parents[mode]
        p = parent["proposal"]
        need(parent["id"] == state.identity(p) == terminal
             and p["schemaVersion"] == linked.VERSION and p["mode"] == mode
             and p["period"] == PERIOD - 1 and p["cutoff"] == CUTOFF,
             "Exact period-five terminal required")
        cfg = json.loads(state.canonical(p["assumptions"]["configuration"]))
        need(cfg["transitionProfile"]["periods"] == PERIOD - 1,
             "Exact predecessor horizon required")
        cfg["transitionProfile"]["periods"] = PERIOD
        row = world.evaluate(wrapper, config=cfg, agenda_assumptions=agenda,
                             include_census_hold=census_housing_hold.hold(root)["availableByDate"] <= CUTOFF,
                             period=PERIOD, previous_id=terminal,
                             previous_closing=p["closingState"], root=root,
                             max_periods=PERIOD)
        q = row["proposal"]
        need(q["mode"] == mode and q["priorPeriodId"] == terminal
             and q["priorClosingState"] == p["closingState"]
             and q["window"]["startInclusive"] == p["window"]["endExclusive"]
             and q["agendaId"] == frozen["id"] and q["actualOutcomes"] is None
             and q["actualLedgerPostings"] == [] and not q["realWorldActionAllowed"],
             "Matched continuation boundary mismatch")
        pair[mode] = row
    need(pair["realistic"]["proposal"]["window"] == pair["integrated"]["proposal"]["window"],
         "Matched calendar mismatch")
    body = {"schemaVersion": VERSION,
            "classification": "atomic_matched_synthetic_continuation_not_actual_outcome",
            "snapshotId": wrapper["id"], "cutoff": CUTOFF, "mode": None,
            "period": PERIOD, "sourceResultId": public.RESULT,
            "assumptions": {"parents": parents, "agenda": agenda},
            "agendaId": frozen["id"], "terminalIds": TERMINALS,
            "worlds": pair, "actualOutcomes": None, "actualLedgerPostings": [],
            "realWorldActionAllowed": False, "collectionAuthorized": False,
            "publicationAllowed": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False}
    return {"id": state.identity(body), "proposal": body}


def rebuild(wrapper, p, *, root=state.ROOT):
    return evaluate(wrapper, p["assumptions"]["parents"], p["assumptions"]["agenda"], root=root)


def require_prior_records(p, prior):
    for mode, terminal in TERMINALS.items():
        need(prior.get(terminal) == p["assumptions"]["parents"][mode],
             "Exact retained parent must precede paired successor")
    agenda = prior.get(p["agendaId"])
    need(agenda is not None and agenda["proposal"]["schemaVersion"] == operating_agenda.VERSION
         and agenda["proposal"]["snapshotId"] == p["snapshotId"]
         and agenda["proposal"]["assumptions"] == p["assumptions"]["agenda"],
         "Exact frozen agenda must precede paired successor")
    rid = state.identity(p)
    need(not any(x["proposal"]["schemaVersion"] == VERSION and x["id"] != rid
                 for x in prior.values()), "Conflicting matched successor")


def execute(db, *, root=state.ROOT):
    """Resume from the complete exact archive; append the pair in one transaction."""
    expected, _ = public.canonical_records(root)
    prefix = [(kind, obj["id"], state.canonical(obj).decode()) for kind, obj in expected]
    before = state.check_history(db, root=root)
    rows = recovery.rows(db)
    need(rows[:len(prefix)] == prefix and len(rows) in (len(prefix), len(prefix)+1),
         "Complete exact matched archive required")
    parents = {mode: next(obj for _, obj in expected if obj["id"] == terminal)
               for mode, terminal in TERMINALS.items()}
    wrapper, agenda = operating_agenda.at_cutoff(root, CUTOFF)
    need(("snapshot", wrapper["id"], state.canonical(wrapper).decode()) in prefix
         and ("proposal", agenda["id"], state.canonical(agenda).decode()) in prefix,
         "Frozen snapshot and agenda must already be retained")
    if len(rows) == len(prefix)+1:
        obj = json.loads(rows[-1][2])
        need(obj["proposal"]["schemaVersion"] == VERSION, "Unrelated successor history")
        # check_history has already fully replayed the stored pair.
        return {"record": obj, "created": False, "history": before}
    obj = evaluate(wrapper, parents, agenda["proposal"]["assumptions"], root=root)
    written = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need(written["created"] and after["records"][:-1] == before["records"]
         and after["records"][-1]["id"] == obj["id"], "Atomic pair append mismatch")
    return {"record": obj, "created": True, "history": after}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="Existing complete private archive outside checkout")
    args = parser.parse_args()
    db = state.connect(args.db)
    try:
        result = execute(db)
        print(json.dumps({"recordId": result["record"]["id"], "created": result["created"],
                          "period": PERIOD, "recordCount": result["history"]["recordCount"],
                          "scheduledCycleExecutionEstablished": False}))
    finally:
        db.close()


if __name__ == "__main__":
    main()
