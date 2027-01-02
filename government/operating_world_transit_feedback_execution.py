"""Bounded private feedback execution and separate, versioned off-grid challenge."""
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
from government import operating_world_transit_public as authenticated
from government import operating_world_transit_feedback as feedback

BRANCH = "government/transit-feedback-20261210"
REPO = "JeremyHennessy/HalifaxData"
CHALLENGE_VERSION = "transit-feedback-off-grid-challenge-v1"
need = state.require


def challenge(w, registered):
    """Independent integer enumeration, not an extension of the registered v1 fixture."""
    opening = w["openingState"]["core"]["transitOnTime"]
    target = w["targetOnTime"]
    initial, retained = (w["alternatives"][k] for k in ("targeted", "retained"))
    delta = retained["attempts"] - initial["attempts"]
    need(delta == 150 and initial["attempts"] == 150 and feedback.FLOOR == 2000
         and feedback.SLOT_ATTEMPTS == 75 and feedback.SLOTS == 2,
         "Exact challenge envelope required")
    cents = retained["allocatedCents"] - initial["allocatedCents"]
    need(cents >= 0 and cents % delta == 0, "Integral challenge cost")
    cost = cents // delta
    rows = []
    failures = []
    counts = dict(scenarios=0, adaptiveTargetMet=0, maximumTargetMet=0,
                  usesFewerResources=0, targetMetAndUsesFewer=0, avoidableFailures=0)
    coarse = {(c["initialRealizationBp"], c["laterRealizationBp"], c["lostSlots"]): c
              for c in registered["cases"]}
    matched = 0
    for i in range(0, 10001, 500):
        observed = opening + initial["attempts"] * i // 10000
        for d in range(3):
            cap = min(75 * (2-d), delta, w["denominator"]-opening-initial["attempts"])
            need(cap >= 0, "Negative challenge capacity")
            gap = max(0, target-observed)
            n = min(cap, (gap*10000+1999)//2000) if cap*2000//10000 else 0
            # The decision is fixed before iterating the subsequent realization.
            for j in range(0, 10001, 500):
                adaptive = observed + n*j//10000
                maximum = observed + cap*j//10000
                need(0 <= n <= cap and observed <= adaptive <= maximum <= w["denominator"],
                     "Challenge stock or capacity mismatch")
                need(initial["totalAllocatedCents"] + cap*cost <= retained["totalAllocatedCents"]
                     <= retained["totalReservedCents"] <= w["simulatedBudget"]["annualEnvelopeCents"],
                     "Challenge budget mismatch")
                for k, v in initial["resourceDemands"].items():
                    increment = retained["resourceDemands"][k]-v
                    need(increment >= 0 and increment % delta == 0
                         and v+cap*(increment//delta) <= retained["resourceDemands"][k]
                         <= w["resources"][k]["capacity"], "Challenge shared resource mismatch")
                row = [i, j, d, observed, cap, n, adaptive, maximum, (cap-n)*cost]
                rows.append(row)
                counts["scenarios"] += 1
                counts["adaptiveTargetMet"] += int(adaptive >= target)
                counts["maximumTargetMet"] += int(maximum >= target)
                counts["usesFewerResources"] += int(n < cap)
                counts["targetMetAndUsesFewer"] += int(n < cap and adaptive >= target)
                if adaptive < target <= maximum:
                    counts["avoidableFailures"] += 1
                    failures.append(row)
                if (i,j,d) in coarse:
                    c = coarse[(i,j,d)]
                    need(c["observation"]["onTime"] == observed
                         and c["decision"]["remainingAttemptCapacity"] == cap
                         and c["decision"]["additionalAttempts"] == n
                         and c["result"]["closingOnTime"] == adaptive,
                         "Independent challenge diverges from registered fixture")
                    matched += 1
    need(matched == len(coarse) == 75, "Every original coarse case must match")
    need(counts == dict(scenarios=1323, adaptiveTargetMet=1034, maximumTargetMet=1039,
                       usesFewerResources=630, targetMetAndUsesFewer=614, avoidableFailures=5),
         "Prespecified adverse challenge counts changed")
    return {"schemaVersion": CHALLENGE_VERSION, "counts": counts,
            "coarseCasesMatched": matched, "gridStepBp": 500,
            "rowFields": ["initialBp","laterBp","lostSlots","observedOnTime","capacity",
                          "adaptiveAttempts","adaptiveOnTime","maximumOnTime","allocationDifferenceCents"],
            "matrixId": state.identity(sorted(rows)), "avoidableFailureRows": sorted(failures),
            "interpretation": "Equal-grid scenarios, not probabilities; benchmark is maximum remaining capacity."}


def execute_registered(root=state.ROOT):
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    expected, _, _ = public.canonical_records(root)
    ids = [obj["id"] for _, obj in expected]
    need(len(ids) == len(set(ids)) == 16 and ids[-1] == public.PAIR,
         "Exact seven-period prefix required")
    with tempfile.TemporaryDirectory(prefix="halifaxdata-feedback-private-") as tmp:
        path = Path(tmp)/"state.sqlite"
        db = state.connect(path, root=root)
        try:
            recovery.restore(db, root=root, include_progression=True)
            need(recovery.rows(db) == [(kind,obj["id"],state.canonical(obj).decode())
                                      for kind,obj in expected], "Exact restored prefix required")
            prior = alternative.execute(db, root=root)
            need(prior["created"] and prior["record"]["id"] == authenticated.RECORD,
                 "Exact authenticated alternative required")
            before = state.check_history(db, root=root)
            need([x["id"] for x in before["records"]] == ids+[authenticated.RECORD],
                 "Exact alternate prefix required")
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == before, "Reopened prefix mismatch")
            execution = feedback.execute(db, root=root)
            obj = execution["record"]
            after = state.check_history(db, root=root)
            need(execution["created"] and execution["history"] == after
                 and after["records"][:-1] == before["records"]
                 and [x["id"] for x in after["records"]] == ids+[authenticated.RECORD,obj["id"]],
                 "Atomic feedback append mismatch")
            rows = recovery.rows(db)
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == after, "Reopened feedback mismatch")
            retry = feedback.execute(db, root=root)
            need(not retry["created"] and retry["record"] == obj and retry["history"] == after
                 and recovery.rows(db) == rows, "Duplicate changed feedback history")
        finally:
            db.close()
    p = obj["proposal"]
    by_id = {o["id"]:o for _,o in expected}
    need(feedback.evaluate(by_id[p["snapshotId"]], by_id[public.PAIR], prior["record"]) == obj
         and p["publicationAllowed"] is False, "Semantic replay or privacy mismatch")
    worlds = {}
    for mode in alternative.MODES:
        registered = p["worlds"][mode]
        worlds[mode] = {"primary": {k:v for k,v in registered["primary"].items() if k != "events"},
                        "scenarioCount": registered["scenarioCount"],
                        "scenarioSetId": registered["scenarioSetId"],
                        "fixedProgramCount": len(registered["fixedPrograms"]),
                        "challenge": challenge(prior["record"]["proposal"]["worlds"][mode], registered)}
        need(worlds[mode]["fixedProgramCount"] == 9, "Fixed program count mismatch")
    body = {"schemaVersion":"bounded-transit-feedback-execution-v1",
            "classification":"executed_synthetic_feedback_alternative_not_new_period",
            "originalRecordIds":ids+[authenticated.RECORD], "addedRecordIds":[obj["id"]],
            "privateRecordCount":18, "baselinePairId":public.PAIR,
            "executedAlternativeId":authenticated.RECORD, "snapshotId":p["snapshotId"],
            "cutoff":p["cutoff"], "period":p["period"], "worlds":worlds,
            "canonicalReplayPassed":True, "atomicAppendVerified":True,
            "databaseReopenedBeforeAndAfterExecution":True, "duplicateNoOpVerified":True,
            "externalIndependentReviewClaimed":False, "privateDatabaseExported":False,
            "actualOutcomes":None, "actualLedgerPostings":[], "realWorldActionAllowed":False,
            "collectionAuthorized":False, "publicationAllowed":False,
            "empiricalModelValidated":False, "scheduledCycleExecutionEstablished":False}
    return {"result":body,"resultId":state.identity(body),"startedAt":started,
            "finishedAt":dt.datetime.now(dt.timezone.utc).isoformat()}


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
         and pr["number"] == 244 and pr["base"]["ref"] == "main", "Exact own-repository PR required")
    report = execute_registered(root)
    report.update(sourceCommit=commit,candidateHead=pr["head"]["sha"],workflowRunId=run,event="pull_request")
    raw = world.encode(report)
    need(0 < len(raw) <= 32768, "Bounded receipt size exceeded")
    with output.open("xb") as handle:
        handle.write(raw)
    print("TRANSIT_FEEDBACK_RESULT",report["resultId"],state.digest(raw))


if __name__ == "__main__":
    main()
