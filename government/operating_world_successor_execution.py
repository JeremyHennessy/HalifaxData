"""Execute the bounded linked successor experiment; export only synthetic summaries."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import tempfile

from government import city_state as state, operating_world as world
from government import operating_world_recovery as recovery
from government import operating_world_alternative as alternative
from government import operating_world_successor as successor

VERSION = "linked-government-execution-v1"
CUTOFF = "2026-12-03"
MATCHED_ID = "2d9abf701e9ab64ec890ed3e1efbd9f1b1063c81da3ca463d9f2f24695f50946"
need = state.require


def execute(root=state.ROOT):
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    archive = json.loads((Path(root) / "government/evidence/matched-authority-20261203/result.json").read_bytes())
    matched = archive["result"]
    need(archive["resultId"] == MATCHED_ID == state.identity(matched),
         "Exact previously executed comparison required")
    prefix = matched["originalRealisticRecordIds"] + [p["integratedPeriodId"] for p in matched["periods"]]
    records = []
    with tempfile.TemporaryDirectory(prefix="halifaxdata-private-linked-") as tmp:
        path = Path(tmp) / "state.sqlite"
        db = state.connect(path, root=root)
        try:
            recovery.restore(db, root=root)
            for period in range(1, 4):
                alternative.advance(db, period, root=root)
            before = state.check_history(db, root=root)
            need(before["recordCount"] == 8 and [x["id"] for x in before["records"]] == prefix,
                 "Exact matched eight-record prefix required")
        finally:
            db.close()
        last = dict(successor.TERMINALS)
        for period in (4, 5):
            pair = {}
            for mode in successor.TERMINALS:
                db = state.connect(path, root=root)
                try:
                    result = successor.execute(db, mode, period, CUTOFF, root=root)
                    record = result["record"]
                    p = record["proposal"]
                    need(result["created"] and p["priorPeriodId"] == last[mode]
                         and p["period"] == period and p["mode"] == mode
                         and p["actualOutcomes"] is None and p["actualLedgerPostings"] == []
                         and p["realWorldActionAllowed"] is False and p["empiricalModelValidated"] is False,
                         "Successor lineage or synthetic boundary mismatch")
                    pair[mode] = {"recordId": record["id"], "priorPeriodId": p["priorPeriodId"],
                                  "window": p["window"], "openingState": p["priorClosingState"],
                                  "closingState": p["closingState"], "budget": p["simulatedBudget"]}
                    last[mode] = record["id"]
                finally:
                    db.close()
            need(pair["realistic"]["window"] == pair["integrated"]["window"],
                 "Matched period window mismatch")
            records.append({"period": period, **pair})
        db = state.connect(path, root=root)
        try:
            final = state.check_history(db, root=root)
            need(final["records"][:8] == before["records"] and final["recordCount"] == 14,
                 "Expected original prefix, shared snapshot/agenda and four successors")
            for pair in records:
                for mode in successor.TERMINALS:
                    again = successor.execute(db, mode, pair["period"], CUTOFF, root=root)
                    need(not again["created"] and again["record"]["id"] == pair[mode]["recordId"],
                         "Duplicate execution must be a no-op")
            need(state.check_history(db, root=root) == final, "Reopened history changed")
        finally:
            db.close()
    body = {"schemaVersion": VERSION, "classification": "executed_bounded_linked_synthetic_continuation",
            "matchedResultId": MATCHED_ID, "evidenceCutoff": CUTOFF, "originalRecordIds": prefix,
            "periods": records, "privateRecordCount": final["recordCount"],
            "canonicalReplayPassed": True, "databaseReopenedBetweenPeriods": True,
            "duplicateNoOpVerified": True, "actualOutcomes": None, "actualLedgerPostings": [],
            "realWorldActionAllowed": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False, "privateDatabaseExported": False,
            "collectionAuthorized": False,
            "limitations": ["Two additional simulated periods per mode, not elapsed real time.",
                            "Frozen evidence cutoff; no new source acquisition or empirical effects.",
                            "Temporary private database not exported; no automatic publication."]}
    return {"result": body, "resultId": state.identity(body),
            "startedAt": started, "finishedAt": dt.datetime.now(dt.timezone.utc).isoformat()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    root = Path(state.ROOT).resolve()
    state.require(not output.is_relative_to(root) and not output.exists()
                  and output.parent.is_dir(), "Use an unused output outside the checkout")
    commit = world.git(root, "rev-parse", "HEAD").decode().strip()
    state.require(world.git(root, "status", "--porcelain", "--untracked-files=normal") == b"",
                  "Clean checkout required")
    state.require(os.environ.get("GITHUB_REPOSITORY") == "JeremyHennessy/HalifaxData"
                  and os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
                  and os.environ.get("GITHUB_SHA") == commit
                  and os.environ.get("GITHUB_RUN_ID", "").isdigit(),
                  "Exact isolated candidate workflow required")
    report = execute(root)
    report.update(sourceCommit=commit, workflowRunId=os.environ["GITHUB_RUN_ID"], event="pull_request")
    raw = world.encode(report)
    state.require(len(raw) <= 32000, "Bounded summary size exceeded")
    with output.open("xb") as handle:
        handle.write(raw)
    print("Linked synthetic execution summary", report["resultId"], state.digest(raw))


if __name__ == "__main__":
    main()
