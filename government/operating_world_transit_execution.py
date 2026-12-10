"""One explicitly bounded PR experiment; no scheduler, real action or DB export."""
import argparse
import datetime as dt
import json
import os
import re
import tempfile
from pathlib import Path
from government import city_state as state, operating_world as world
from government import operating_world_progression_public as public
from government import operating_world_linked_recovery as recovery
from government import operating_world_transit_reassessment as alternative

BRANCH = "government/transit-targeted-counterfactual-20261210"
REPO = "JeremyHennessy/HalifaxData"
need = state.require


def execute_registered(root=state.ROOT):
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    expected, _, _ = public.canonical_records(root)
    ids = [obj["id"] for _, obj in expected]
    need(len(ids) == len(set(ids)) == 16 and ids[-1] == public.PAIR,
         "Exact retained seven-period prefix required")
    with tempfile.TemporaryDirectory(prefix="halifaxdata-transit-private-") as tmp:
        path = Path(tmp) / "state.sqlite"
        db = state.connect(path, root=root)
        try:
            recovery.restore(db, root=root, include_progression=True)
            before = state.check_history(db, root=root)
            need(recovery.rows(db) == [(kind, obj["id"], state.canonical(obj).decode())
                                      for kind, obj in expected], "Exact restored prefix required")
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == before, "Reopened prefix mismatch")
            result = alternative.execute(db, root=root)
            obj = result["record"]
            after = state.check_history(db, root=root)
            need(result["created"] and result["history"] == after
                 and after["records"][:-1] == before["records"]
                 and [x["id"] for x in after["records"]] == ids + [obj["id"]],
                 "Atomic alternate append mismatch")
            rows = recovery.rows(db)
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == after, "Reopened alternate mismatch")
            retry = alternative.execute(db, root=root)
            need(not retry["created"] and retry["record"] == obj and retry["history"] == after
                 and recovery.rows(db) == rows, "Duplicate changed alternate history")
        finally:
            db.close()
    by_id = {o["id"]: o for _, o in expected}
    p = obj["proposal"]
    baseline = by_id[public.PAIR]
    need(alternative.evaluate(by_id[p["snapshotId"]], baseline) == obj,
         "Canonical semantic replay mismatch")
    worlds = {}
    for mode in alternative.MODES:
        q = baseline["proposal"]["worlds"][mode]["proposal"]
        w = p["worlds"][mode]
        m = q["assumptions"]["configuration"]["coreProfile"]["mobility"]
        opening = q["openingState"]["core"]["transitOnTime"]
        target = (m["observations"] * m["targetBasisPoints"] + 9999) // 10000
        # Separate closed-form challenge to the enumeration, not external review.
        gap = max(0, target-opening)
        minimum = (gap*10000 + alternative.STRESS_BP-1) // alternative.STRESS_BP
        x = w["alternatives"]["targeted"]
        need(x["attempts"] == minimum and x["allocatedCents"] == minimum*m["costPerAttemptCents"]
             and x["onTimeAtStress"] >= target
             and (minimum == 0 or opening+(minimum-1)*alternative.STRESS_BP//10000 < target)
             and all(w["programs"][d] == q["programs"][d] for d in q["programs"] if d != "mobility"),
             "Closed-form challenge or fixed-program parity failed")
        worlds[mode] = {k: w[k] for k in ("baselineRecordId", "alternatives", "targetOnTime",
                        "denominator", "nominalRealizationBp", "stressRealizationBp", "simulatedBudget",
                        "resources", "sensitivity", "decision", "reassessAtSimulatedDate", "limitations")}
    body = {"schemaVersion": "bounded-transit-counterfactual-execution-v1",
            "classification": "executed_synthetic_alternative_not_actual_policy_or_new_period",
            "originalRecordIds": ids, "addedRecordIds": [obj["id"]], "privateRecordCount": len(ids)+1,
            "baselinePairId": public.PAIR, "snapshotId": p["snapshotId"], "cutoff": p["cutoff"],
            "period": p["period"], "worlds": worlds, "canonicalReplayPassed": True,
            "atomicAppendVerified": True, "databaseReopenedBeforeAndAfterExecution": True,
            "duplicateNoOpVerified": True, "closedFormChallengePassed": True,
            "externalIndependentReviewClaimed": False, "privateDatabaseExported": False,
            "originalPrivateEventChainReproduced": False, "actualOutcomes": None,
            "actualLedgerPostings": [], "realWorldActionAllowed": False, "collectionAuthorized": False,
            "publicationAllowed": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False}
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
         and os.environ.get("GITHUB_SHA") == commit and re.fullmatch(r"[1-9][0-9]{0,19}", run)
         and world.git(root, "status", "--porcelain", "--untracked-files=normal") == b"",
         "Exact isolated PR experiment required")
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    pr = event["pull_request"]
    need(pr["head"]["repo"]["full_name"] == REPO and pr["head"]["ref"] == BRANCH
         and pr["number"] == 242 and pr["base"]["ref"] == "main", "Exact own-repository PR required")
    report = execute_registered(root)
    report.update(sourceCommit=commit, candidateHead=pr["head"]["sha"], workflowRunId=run,
                  event="pull_request")
    raw = world.encode(report)
    need(0 < len(raw) <= 32768, "Bounded receipt size exceeded")
    with output.open("xb") as handle:
        handle.write(raw)
    print("TRANSIT_COUNTERFACTUAL_RESULT", report["resultId"], state.digest(raw))
    print("TRANSIT_COUNTERFACTUAL_RESULT_JSON", raw.decode("ascii").rstrip("\n"))


if __name__ == "__main__":
    main()
