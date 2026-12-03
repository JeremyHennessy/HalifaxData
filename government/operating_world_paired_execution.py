"""Isolated atomic sixth-period execution receipt; only synthetic summaries leave SQLite."""
import argparse
import datetime as dt
import os
from pathlib import Path
import tempfile

from government import city_state as state, operating_world as world
from government import operating_world_linked_recovery as recovery
from government import operating_world_successor_public as linked
from government import operating_world_paired_successor as pair

VERSION = "atomic-paired-government-execution-v1"
CLASSIFICATION = "executed_bounded_atomic_synthetic_continuation"
need = state.require


def summarize(obj):
    """Bounded, exact projection of the pair, never a private database export."""
    p = obj["proposal"]
    need(obj["id"] == state.identity(p) and p["schemaVersion"] == pair.VERSION
         and p["period"] == pair.PERIOD and p["cutoff"] == pair.CUTOFF
         and p["sourceResultId"] == linked.RESULT and p["terminalIds"] == pair.TERMINALS
         and set(p["worlds"]) == set(pair.TERMINALS)
         and p["actualOutcomes"] is None and p["actualLedgerPostings"] == []
         and all(p[k] is False for k in ("realWorldActionAllowed", "collectionAuthorized",
             "publicationAllowed", "empiricalModelValidated", "scheduledCycleExecutionEstablished")),
         "Invalid paired synthetic result")
    rows = {}
    for mode, terminal in pair.TERMINALS.items():
        row = p["worlds"][mode]
        q = row["proposal"]
        budget = q["simulatedBudget"]
        need(row["id"] == state.identity(q) and q["period"] == pair.PERIOD
             and q["mode"] == mode and q["priorPeriodId"] == terminal
             and q["snapshotId"] == p["snapshotId"] and q["agendaId"] == p["agendaId"]
             and q["cutoff"] == pair.CUTOFF
             and q["actualOutcomes"] is None and q["actualLedgerPostings"] == []
             and q["actualEvidenceGates"]["actualPolicyEligible"] is False
             and q["decision"]["actualDecisionAdopted"] is False
             and all(q[k] is False for k in ("realWorldActionAllowed", "collectionAuthorized",
                 "publicationAllowed", "empiricalModelValidated"))
             and all(q["audit"][k] is True for k in ("exactSnapshotReproduced", "frozenAgendaReproduced",
                 "budgetAndResourceConservation", "stockConservation"))
             and q["audit"]["externalIndependentReviewClaimed"] is False,
             "Paired world identity or authority mismatch")
        need(0 <= budget["allocatedCents"] <= budget["reservedCents"] <= budget["annualEnvelopeCents"]
             and budget["unassignedCents"] == budget["annualEnvelopeCents"] - budget["reservedCents"]
             and budget["unallocatedReservedCents"] == budget["reservedCents"] - budget["allocatedCents"]
             and sum(x["cents"] for x in q["simulatedLedger"]) == budget["allocatedCents"]
             and all(0 <= r["demand"] <= r["capacity"] for r in q["resources"].values()),
             "Paired budget or resource conservation failed")
        rows[mode] = {"recordId": row["id"], "priorPeriodId": terminal,
                      "window": q["window"], "priorClosingState": q["priorClosingState"],
                      "openingState": q["openingState"], "closingState": q["closingState"],
                      "budget": budget, "decision": q["decision"], "audit": q["audit"]}
    need(rows["realistic"]["window"] == rows["integrated"]["window"],
         "Matched windows differ")
    return {"pairId": obj["id"], "snapshotId": p["snapshotId"], "agendaId": p["agendaId"],
            "period": pair.PERIOD, "worlds": rows}


def execute(root=state.ROOT):
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    expected, projection = linked.canonical_records(root)
    prefix = [obj["id"] for _, obj in expected]
    need(len(prefix) == len(set(prefix)) == 14 and projection["resultId"] == linked.RESULT,
         "Exact immutable fourteen-record prefix required")
    with tempfile.TemporaryDirectory(prefix="halifaxdata-paired-private-") as tmp:
        db_path = Path(tmp) / "state.sqlite"
        db = state.connect(db_path, root=root)
        try:
            recovered = recovery.restore(db, root=root)
            before = state.check_history(db, root=root)
            need(recovered["canonicalRecordIds"] == prefix
                 and [x["id"] for x in before["records"]] == prefix,
                 "Recovered prefix mismatch")
        finally:
            db.close()
        db = state.connect(db_path, root=root)
        try:
            result = pair.execute(db, root=root)
            obj = result["record"]
            after = state.check_history(db, root=root)
            need(result["created"] and after == result["history"]
                 and after["records"][:-1] == before["records"]
                 and after["recordCount"] == 15 and after["records"][-1]["id"] == obj["id"],
                 "Atomic paired append did not preserve exact prefix")
            summary = summarize(obj)
        finally:
            db.close()
        db = state.connect(db_path, root=root)
        try:
            need(state.check_history(db, root=root) == after,
                 "Reopened paired history differs")
            again = pair.execute(db, root=root)
            need(not again["created"] and again["record"] == obj and again["history"] == after
                 and state.check_history(db, root=root) == after,
                 "Duplicate paired execution was not an exact no-op")
        finally:
            db.close()
    body = {"schemaVersion": VERSION, "classification": CLASSIFICATION,
            "sourceResultId": linked.RESULT, "evidenceCutoff": pair.CUTOFF,
            "originalRecordIds": prefix, "privateRecordCount": 15, **summary,
            "canonicalReplayPassed": True, "atomicPairAppendVerified": True,
            "databaseReopenedBeforeAndAfterExecution": True, "duplicateNoOpVerified": True,
            "originalPrivateEventChainReproduced": False, "privateDatabaseExported": False,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "empiricalModelValidated": False, "scheduledCycleExecutionEstablished": False,
            "collectionAuthorized": False,
            "limitations": ["One additional simulated annual period per mode, not elapsed real time.",
                            "Frozen December 3 evidence and registered assumptions; not empirical outcomes.",
                            "Temporary private state recovered and destroyed, not a persistent hosted backend.",
                            "No original private event timestamps or private database are exported."]}
    return {"result": body, "resultId": state.identity(body),
            "startedAt": started, "finishedAt": dt.datetime.now(dt.timezone.utc).isoformat()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    root = Path(state.ROOT).resolve()
    need(not output.is_relative_to(root) and not output.exists() and output.parent.is_dir(),
         "Use an unused output outside the checkout")
    commit = world.git(root, "rev-parse", "HEAD").decode().strip()
    need(world.git(root, "status", "--porcelain", "--untracked-files=normal") == b"",
         "Clean checkout required")
    need(os.environ.get("GITHUB_REPOSITORY") == "JeremyHennessy/HalifaxData"
         and os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
         and os.environ.get("GITHUB_SHA") == commit
         and os.environ.get("GITHUB_RUN_ID", "").isdigit(),
         "Exact isolated candidate workflow required")
    report = execute(root)
    report.update(sourceCommit=commit, workflowRunId=os.environ["GITHUB_RUN_ID"], event="pull_request")
    raw = world.encode(report)
    need(0 < len(raw) <= 32000, "Bounded synthetic summary size exceeded")
    with output.open("xb") as handle:
        handle.write(raw)
    print("Paired synthetic execution summary", report["resultId"], state.digest(raw))
    print("PAIRED_RESULT_JSON", raw.decode("ascii").rstrip("\n"))


if __name__ == "__main__":
    main()
