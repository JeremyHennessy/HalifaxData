"""Run the complete matched integrated-authority experiment in isolated private storage.

Only a bounded synthetic summary leaves the temporary database. No source
collection, real authority, private database, schedule claim or deployment.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import tempfile

from government import city_state as state, operating_world as world
from government import operating_world_recovery as recovery
from government import operating_world_alternative as alternative

VERSION = "matched-authority-execution-v1"
FIELDS = ("period", "window", "realisticPeriodId", "integratedPeriodId",
          "realisticClosingState", "integratedClosingState",
          "realisticSimulatedBudget", "integratedSimulatedBudget")


def execute(root=state.ROOT):
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    _, projection = recovery.canonical_records(root)
    horizon = len(projection["periods"])
    state.require(horizon == 3, "Only the pinned three-period comparison is authorized")
    results = []
    with tempfile.TemporaryDirectory(prefix="halifaxdata-private-matched-") as tmp:
        path = Path(tmp) / "state.sqlite"
        db = state.connect(path, root=root)
        try:
            recovered = recovery.restore(db, root=root)
            state.require(recovered["restoredRecordCount"] == 5, "Exact recovered prefix required")
        finally:
            db.close()
        for period in range(1, horizon + 1):
            db = state.connect(path, root=root)
            try:
                receipt = alternative.advance(db, period, root=root)
                state.require(receipt["created"] and receipt["period"] == period
                              and receipt["privateHistoryRecordCount"] == 5 + period
                              and receipt["originalRealisticRecordIds"] == recovered["canonicalRecordIds"]
                              and receipt["realisticCampaignId"] != receipt["integratedCampaignId"]
                              and receipt["actualOutcomes"] is None
                              and receipt["actualLedgerPostings"] == []
                              and receipt["realWorldActionAllowed"] is False
                              and receipt["empiricalModelValidated"] is False
                              and receipt["scheduledCycleExecutionEstablished"] is False
                              and receipt["privateHistoryPublished"] is False,
                              "Matched execution boundary or coverage mismatch")
                results.append({key: receipt[key] for key in FIELDS})
                integrated = receipt["integratedCampaignId"]
            finally:
                db.close()
        db = state.connect(path, root=root)
        try:
            replay = state.check_history(db, root=root)
            again = alternative.advance(db, horizon, root=root)
            state.require(not again["created"] and state.check_history(db, root=root) == replay
                          and {key: again[key] for key in FIELDS} == results[-1]
                          and replay["recordCount"] == 5 + horizon
                          and [x["id"] for x in replay["records"]] ==
                              recovered["canonicalRecordIds"] +
                              [x["integratedPeriodId"] for x in results],
                          "Reopened history or duplicate execution mismatch")
        finally:
            db.close()
    body = {"schemaVersion": VERSION,
            "classification": "executed_bounded_matched_synthetic_authority_experiment",
            "sourceArchiveCommit": projection["archiveCommit"],
            "sourceProjectionId": projection["projectionId"],
            "evidenceCutoff": projection["evidenceCutoff"],
            "realisticCampaignId": projection["campaignId"],
            "integratedCampaignId": integrated,
            "originalRealisticRecordIds": recovered["canonicalRecordIds"],
            "periods": results,
            "privateRecordCount": replay["recordCount"],
            "canonicalReplayPassed": True, "databaseReopenedBetweenPeriods": True,
            "duplicateNoOpVerified": True,
            "actualOutcomes": None, "actualLedgerPostings": [],
            "realWorldActionAllowed": False, "empiricalModelValidated": False,
            "scheduledCycleExecutionEstablished": False,
            "privateDatabaseExported": False, "collectionAuthorized": False,
            "limitations": [
                "Same pinned historical evidence and registered synthetic assumptions, except hypothetical authority mode.",
                "Three simulated periods, not elapsed real time or a recurring operation.",
                "No empirical effect, actual government action or observed service outcome is inferred.",
                "The temporary database is not exported; this artifact is not automatically published."]}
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
    print("Matched synthetic execution summary", report["resultId"], state.digest(raw))


if __name__ == "__main__":
    main()
