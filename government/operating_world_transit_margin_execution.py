"""Execute the registered v2 alternatives against the exact immutable v1 prefix."""
import argparse
import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path
from government import city_state as state, operating_world as world
from government import operating_world_linked_recovery as recovery
from government import operating_world_transit_reassessment as alternative
from government import operating_world_transit_feedback as feedback
from government import operating_world_transit_feedback_public as authenticated
from government import operating_world_transit_margin as margin
from government import operating_world_progression_public as progression

BRANCH = "government/transit-feedback-margin-20261210"
REPO = "JeremyHennessy/HalifaxData"
need = state.require


def execute_registered(root=state.ROOT):
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    expected, _, _ = progression.canonical_records(root)
    ids = [obj["id"] for _, obj in expected]
    need(len(ids) == len(set(ids)) == 16 and ids[-1] == progression.PAIR,
         "Exact canonical seven-period prefix required")
    with tempfile.TemporaryDirectory(prefix="halifaxdata-margin-private-") as tmp:
        path = Path(tmp) / "state.sqlite"
        db = state.connect(path, root=root)
        try:
            recovery.restore(db, root=root, include_progression=True)
            need(recovery.rows(db) == [(kind, obj["id"], state.canonical(obj).decode())
                                       for kind, obj in expected], "Exact restored prefix required")
            transit = alternative.execute(db, root=root)
            prior = feedback.execute(db, root=root)
            need(transit["created"] and prior["created"] and prior["record"]["id"] == authenticated.RECORD,
                 "Exact v1 feedback required")
            before = state.check_history(db, root=root)
            prefix = ids + [transit["record"]["id"], authenticated.RECORD]
            need([x["id"] for x in before["records"]] == prefix, "Exact alternative prefix required")
            before_rows = recovery.rows(db)
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == before, "Reopened prefix mismatch")
            execution = margin.execute(db, root=root)
            obj = execution["record"]
            after = state.check_history(db, root=root)
            rows = recovery.rows(db)
            need(execution["created"] and execution["history"] == after
                 and after["records"][:-1] == before["records"]
                 and rows[:-1] == before_rows
                 and [x["id"] for x in after["records"]] == prefix + [obj["id"]],
                 "Atomic margin append mismatch")
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == after, "Reopened margin mismatch")
            retry = margin.execute(db, root=root)
            need(not retry["created"] and retry["record"] == obj and retry["history"] == after
                 and recovery.rows(db) == rows, "Duplicate changed margin history")
        finally:
            db.close()
    p = obj["proposal"]
    need(p["selectedMargin"] is None and p["publicationAllowed"] is False
         and p["simulatedDecisionAdopted"] is False and p["actualLedgerPostings"] == [],
         "Privacy or adoption mismatch")
    worlds = {}
    for mode, registered in p["worlds"].items():
        alternatives = {}
        for limit in margin.MARGINS:
            entry = registered["marginAlternatives"][str(limit)]
            cases = entry["cases"]
            need(len(cases) == len(margin.FIXTURES) and state.identity(cases) == entry["caseSetId"],
                 "Fixture identity mismatch")
            alternatives[str(limit)] = {"caseSetId": entry["caseSetId"],
                 "cases": [{"observation": c["observation"], "decision": c["decision"],
                            "result": c["result"], "benchmark": c["benchmark"]} for c in cases]}
        need(len(registered["fixedPrograms"]) == 9, "Fixed program count mismatch")
        worlds[mode] = {"fixedProgramCount": 9, "marginAlternatives": alternatives}
    body = {"schemaVersion": "bounded-transit-margin-execution-v1",
            "classification": p["classification"], "originalRecordIds": prefix,
            "addedRecordIds": [obj["id"]], "privateRecordCount": len(prefix)+1,
            "period": p["period"], "cutoff": p["cutoff"], "worlds": worlds,
            "selectedMargin": None, "simulatedDecisionAdopted": False,
            "canonicalReplayPassed": True, "atomicAppendVerified": True,
            "databaseReopenedBeforeAndAfterExecution": True, "duplicateNoOpVerified": True,
            "externalIndependentReviewClaimed": False, "privateDatabaseExported": False,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "collectionAuthorized": False, "publicationAllowed": False,
            "empiricalModelValidated": False, "scheduledCycleExecutionEstablished": False}
    return {"result": body, "resultId": state.identity(body), "startedAt": started,
            "finishedAt": dt.datetime.now(dt.timezone.utc).isoformat()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = state.ROOT
    output = Path(args.output).resolve()
    need(not output.is_relative_to(root.resolve()) and not output.exists() and output.parent.is_dir(),
         "Unused output outside checkout required")
    commit = world.git(root, "rev-parse", "HEAD").decode().strip()
    run = os.environ.get("GITHUB_RUN_ID", "")
    need(os.environ.get("GITHUB_REPOSITORY") == REPO
         and os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
         and os.environ.get("GITHUB_HEAD_REF") == BRANCH
         and os.environ.get("GITHUB_SHA") == commit and re.fullmatch(r"[1-9][0-9]{0,19}",run)
         and world.git(root,"status","--porcelain","--untracked-files=normal") == b"",
         "Exact isolated PR experiment required")
    pr = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["pull_request"]
    need(pr["head"]["repo"]["full_name"] == REPO and pr["head"]["ref"] == BRANCH
         and pr["number"] == 245 and pr["base"]["ref"] == "main", "Exact own-repository PR required")
    report = execute_registered(root)
    report.update(sourceCommit=commit,candidateHead=pr["head"]["sha"],workflowRunId=run,event="pull_request")
    raw = world.encode(report)
    need(0 < len(raw) <= 262144, "Bounded receipt size exceeded")
    with output.open("xb") as handle:
        handle.write(raw)
    print("TRANSIT_MARGIN_RESULT",report["resultId"],state.digest(raw))


if __name__ == "__main__":
    main()
