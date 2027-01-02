"""Bounded linked successor periods for the two retained synthetic government histories.

The original three-period configuration and records remain immutable. A new
versioned continuation binds to the exact executed terminal record, then reuses
the existing evaluation, conservation and frozen-evidence contracts. Explicit
private execution only; not real time, new actual evidence or recurring proof.
"""
import argparse
import json
from government import city_state as state, operating_world as world, operating_agenda, census_housing_hold

VERSION = "linked-government-period-v1"
# Exact terminal record identities from the verified matched-authority receipt.
TERMINALS = {
    "realistic": "fd544f73f01b662d38a91963b4fd66719a969ea757c3a97095ce9cf5a366c5c7",
    "integrated": "3905eb84af2755bdafd65f23129dfaa029635207012b11ddb12e7cd8f2df0d53",
}
ORIGINS = {
    "realistic": "d69c5eb384232afed062d4fb21374a914d810e819b51854c9d384e906839c9fd",
    "integrated": "f609af2362267df95b9d73c900d84067e3b3cfcba152941238253e1e6d71e62d",
}
FIRST, LAST = 4, 5
need = state.require


def next_config(parent):
    p = parent["proposal"]
    cfg = json.loads(state.canonical(p["assumptions"]["configuration"]))
    if p["schemaVersion"] == world.VERSION:
        need(p["period"] == FIRST - 1 and p["mode"] in TERMINALS
             and parent["id"] == TERMINALS[p["mode"]]
             and p["campaignId"] == ORIGINS[p["mode"]]
             and cfg["transitionProfile"]["periods"] == FIRST - 1,
             "Exact retained terminal required")
        cfg["transitionProfile"]["periods"] = LAST
    else:
        need(p["schemaVersion"] == VERSION and p["period"] == FIRST
             and cfg["transitionProfile"]["periods"] == LAST,
             "Exact linked predecessor required")
    return cfg


def evaluate(wrapper, *, configuration, agenda, include_census_hold, period,
             previous_id, previous_closing, root=state.ROOT):
    period = state.integer(period, FIRST, LAST)
    need(configuration["mode"] in TERMINALS
         and configuration["transitionProfile"]["periods"] == LAST,
         "Bounded successor configuration required")
    original = world.evaluate(wrapper, config=configuration, agenda_assumptions=agenda,
                              include_census_hold=include_census_hold, period=period,
                              previous_id=previous_id, previous_closing=previous_closing, root=root)
    p = original["proposal"]
    # Change only the new record's schema and explicit lineage. The previous
    # version is never rewritten; replay uses the same evaluator.
    p["schemaVersion"] = VERSION
    p["originCampaignId"] = ORIGINS[p["mode"]]
    p["originTerminalId"] = TERMINALS[p["mode"]]
    return {"id": state.identity(p), "proposal": p}


def rebuild(wrapper, p, *, root=state.ROOT):
    a = p["assumptions"]
    return evaluate(wrapper, configuration=a["configuration"], agenda=a["agenda"],
                    include_census_hold=a["includeCensusHold"], period=a["period"],
                    previous_id=a["previousRecordId"], previous_closing=a["previousClosingState"],
                    root=root)


def require_prior_records(p, prior):
    mode = p["mode"]
    need(mode in TERMINALS and p["originTerminalId"] == TERMINALS[mode]
         and p["originCampaignId"] == ORIGINS[mode], "Linked origin mismatch")
    parent = prior.get(p["priorPeriodId"])
    need(parent is not None, "Linked predecessor missing")
    q = parent["proposal"]
    need(q["mode"] == mode and q["period"] == p["period"] - 1
         and q["window"]["endExclusive"] == p["window"]["startInclusive"]
         and q["closingState"] == p["priorClosingState"] == p["assumptions"]["previousClosingState"]
         and q["cutoff"] <= p["cutoff"]
         and p["priorPeriodId"] == p["assumptions"]["previousRecordId"],
         "Linked predecessor state, mode or time mismatch")
    need(p["assumptions"]["configuration"] == next_config(parent)
         and p["campaignId"] == state.identity(next_config(parent)),
         "Linked configuration mismatch")
    if p["period"] == FIRST:
        need(parent["id"] == TERMINALS[mode], "Exact retained terminal required")
    else:
        need(q["schemaVersion"] == VERSION and q["originTerminalId"] == TERMINALS[mode],
             "Linked predecessor lineage mismatch")
    agenda = prior.get(p["agendaId"])
    need(agenda is not None and agenda["proposal"]["schemaVersion"] == operating_agenda.VERSION
         and agenda["proposal"]["snapshotId"] == p["snapshotId"]
         and agenda["proposal"]["contextIds"] == p["contextIds"],
         "Exact frozen agenda required")
    # One successor per mode/period, including competing cutoffs. Existing
    # exact duplicates remain idempotent.
    others = [x for x in prior.values() if x["proposal"]["schemaVersion"] == VERSION
              and x["proposal"]["mode"] == mode]
    rid = state.identity(p)
    if rid not in prior:
        need(sorted(x["proposal"]["period"] for x in others) == list(range(FIRST, p["period"])),
             "Noncontiguous or conflicting linked period")


def execute(db, mode, period, cutoff, *, root=state.ROOT):
    """Advance one explicitly chosen simulated period; exclusive writer required."""
    need(mode in TERMINALS, "Explicit authority mode required")
    period = state.integer(period, FIRST, LAST)
    before = state.check_history(db, root=root)
    prior = {rid: json.loads(body) for rid, body in
             db.execute("SELECT record_id,body FROM records WHERE kind='proposal'")}
    existing = [x for x in prior.values() if x["proposal"]["schemaVersion"] == VERSION
                and x["proposal"]["mode"] == mode and x["proposal"]["period"] == period]
    if existing:
        need(len(existing) == 1 and existing[0]["proposal"]["cutoff"] == cutoff,
             "Existing linked period cannot be rewritten")
        return {"record": existing[0], "created": False, "history": before}
    if period == FIRST:
        parent = prior.get(TERMINALS[mode])
    else:
        matches = [x for x in prior.values() if x["proposal"]["schemaVersion"] == VERSION
                   and x["proposal"]["mode"] == mode and x["proposal"]["period"] == period - 1]
        parent = matches[0] if len(matches) == 1 else None
    need(parent is not None, "Linked predecessor missing")
    q = parent["proposal"]
    need(q["cutoff"] <= cutoff, "Evidence cutoff cannot regress")
    cfg = next_config(parent)
    wrapper, agenda = operating_agenda.at_cutoff(root, cutoff)
    obj = evaluate(wrapper, configuration=cfg, agenda=agenda["proposal"]["assumptions"],
                   include_census_hold=census_housing_hold.hold(root)["availableByDate"] <= cutoff,
                   period=period, previous_id=parent["id"], previous_closing=q["closingState"], root=root)
    require_prior_records(obj["proposal"], {**prior, agenda["id"]: agenda})
    state.append(db, "snapshot", wrapper, root=root)
    state.append(db, "proposal", agenda, root=root)
    written = state.append(db, "proposal", obj, root=root)
    after = state.check_history(db, root=root)
    need(written["created"] and after["records"][:before["recordCount"]] == before["records"]
         and after["records"][-1]["id"] == obj["id"], "Linked history append mismatch")
    return {"record": obj, "created": True, "history": after}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True)
    parser.add_argument("--mode", choices=tuple(TERMINALS), required=True)
    parser.add_argument("--period", type=int, required=True)
    parser.add_argument("--cutoff", required=True)
    args = parser.parse_args()
    db = state.connect(args.db)
    try:
        print(json.dumps(execute(db, args.mode, args.period, args.cutoff), indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
