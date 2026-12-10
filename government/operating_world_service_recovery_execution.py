"""Execute the registered same-program recovery alternative against period seven."""
import argparse
import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path
from government import city_state as state, operating_world as world
from government import operating_world_linked_recovery as restore
from government import operating_world_service_recovery as recovery
from government import operating_world_progression_public as progression

BRANCH = "government/service-retry-preflight-20261210"
REPO = "JeremyHennessy/HalifaxData"
need = state.require


def execute_registered(root=state.ROOT):
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    expected, _, _ = progression.canonical_records(root)
    ids = [obj["id"] for _, obj in expected]
    need(len(ids) == len(set(ids)) == 16 and ids[-1] == progression.PAIR,
         "Exact seven-period prefix required")
    with tempfile.TemporaryDirectory(prefix="halifaxdata-service-recovery-private-") as tmp:
        path = Path(tmp) / "state.sqlite"
        db = state.connect(path, root=root)
        try:
            restore.restore(db, root=root, include_progression=True)
            before = state.check_history(db, root=root)
            prefix_rows = restore.rows(db)
            need(prefix_rows == [(kind, obj["id"], state.canonical(obj).decode())
                                 for kind, obj in expected], "Exact restored prefix required")
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == before, "Reopened prefix mismatch")
            execution = recovery.execute(db, root=root)
            obj = execution["record"]
            after = state.check_history(db, root=root)
            rows = restore.rows(db)
            need(execution["created"] and execution["history"] == after
                 and after["records"][:-1] == before["records"] and rows[:-1] == prefix_rows
                 and [x["id"] for x in after["records"]] == ids + [obj["id"]],
                 "Atomic recovery append mismatch")
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == after, "Reopened recovery mismatch")
            repeat = recovery.execute(db, root=root)
            need(not repeat["created"] and repeat["record"] == obj
                 and repeat["history"] == after and restore.rows(db) == rows,
                 "Duplicate changed recovery history")
        finally:
            db.close()
    p = obj["proposal"]
    need(p["simulatedDecisionAdopted"] is True and p["actualDecisionAdopted"] is False
         and p["publicationAllowed"] is False and p["actualLedgerPostings"] == []
         and p["realWorldActionAllowed"] is False, "Privacy or adoption mismatch")
    worlds = {}
    for mode, registered in p["worlds"].items():
        cases = []
        for fixture in registered["fixtures"]:
            alternatives = {}
            for name, outcome in fixture["alternatives"].items():
                alternatives[name] = {key: outcome[key] for key in (
                    "programRecovery", "additionalAllocationCents", "simulatedBudget",
                    "resources", "transferCents", "reassessAtSimulatedDate")}
                need(outcome["transferCents"] == 0, "Unexpected transfer")
            cases.append({"timeCap": fixture["timeCap"], "realizationBp": fixture["realizationBp"],
                          "alternatives": alternatives, "fixtureId": state.identity(fixture)})
        need(len(cases) == len(recovery.CAPS)*len(recovery.RATES), "Fixture count mismatch")
        worlds[mode] = {"fixtures": cases, "primaryFixtureId": registered["primaryFixtureId"],
                        "selectedAlternative": registered["selectedAlternative"]}
    body = {"schemaVersion": "bounded-service-recovery-execution-v1",
            "classification": p["classification"], "originalRecordIds": ids,
            "addedRecordIds": [obj["id"]], "privateRecordCount": len(ids)+1,
            "period": p["period"], "cutoff": p["cutoff"], "worlds": worlds,
            "simulatedAlternativeDecisionAdopted": True, "canonicalAdoption": False,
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
         and pr["number"] == 246 and pr["base"]["ref"] == "main", "Exact own-repository PR required")
    report = execute_registered(root)
    report.update(sourceCommit=commit,candidateHead=pr["head"]["sha"],workflowRunId=run,event="pull_request")
    raw = world.encode(report)
    need(0 < len(raw) <= 1048576, "Bounded receipt size exceeded")
    with output.open("xb") as handle:
        handle.write(raw)
    print("SERVICE_RECOVERY_RESULT",report["resultId"],state.digest(raw))


if __name__ == "__main__":
    main()
