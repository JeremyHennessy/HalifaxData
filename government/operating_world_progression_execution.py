"""Execute and replay bounded matched continuation receipts, not recurring operation.

The registered PR experiment restores exact canonical history in temporary
private SQLite and executes one explicit next period. No source transport,
private database export, actual governmental action, or scheduler installation.
Receipt content can be semantically replayed; workflow provenance still needs
independent exact artifact qualification before public admission.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import tempfile
from government import city_state as state, operating_world as world, population_evidence
from government import operating_world_paired_public as public
from government import operating_world_paired_progression as progression
from government import operating_world_linked_recovery as recovery
from government import operating_agenda

VERSION = "matched-progression-execution-v1"
CLASSIFICATION = "executed_explicit_bounded_synthetic_progression"
REQUEST_VERSION = "matched-progression-request-v1"
REQUEST_PATH = "government/operating_world_progression_request.json"
REQUEST_BLOB = "866ce3c59889135455dffcaa333d4364f7db6b1b"
REQUEST_BYTES = 227
MAX_BYTES = 32000
need = state.require


def validate_request(r):
    need(type(r) is dict and set(r) == {"schemaVersion", "classification", "expectedParent", "period", "cutoff"}
         and r["schemaVersion"] == REQUEST_VERSION
         and r["classification"] == "explicit_bounded_synthetic_continuation"
         and progression.identity(r["expectedParent"]), "Exact bounded progression request required")
    state.integer(r["period"], progression.FIRST, progression.LAST)
    state.date(r["cutoff"])
    return r


def registered_request(root=state.ROOT):
    raw = population_evidence.read(root, REQUEST_PATH, 4096)
    need(len(raw) == REQUEST_BYTES and state.git_blob_hash(raw) == REQUEST_BLOB,
         "Registered progression request byte mismatch")
    r = validate_request(json.loads(raw))
    need(raw == world.encode(r) and r["expectedParent"] == public.PAIR
         and r["period"] == progression.FIRST and r["cutoff"] == "2026-12-03",
         "This isolated archive experiment permits only its registered request")
    return r


def summary(obj):
    p = obj["proposal"]
    progression.parent_info(obj)
    need(p["schemaVersion"] == progression.VERSION and p["rootPairId"] == public.PAIR
         and p["actualOutcomes"] is None and p["actualLedgerPostings"] == []
         and all(p[k] is False for k in ("realWorldActionAllowed", "collectionAuthorized",
              "publicationAllowed", "empiricalModelValidated", "scheduledCycleExecutionEstablished")),
         "Unsafe matched progression result")
    rows = {}
    for mode in progression.MODES:
        row = p["worlds"][mode]
        q = row["proposal"]
        b = q["simulatedBudget"]
        need(q["priorPeriodId"] == p["assumptions"]["parent"]["worlds"][mode]["recordId"]
             and q["priorClosingState"] == p["assumptions"]["parent"]["worlds"][mode]["closingState"]
             and q["actualOutcomes"] is None and q["actualLedgerPostings"] == []
             and q["decision"]["actualDecisionAdopted"] is False
             and q["actualEvidenceGates"]["actualPolicyEligible"] is False
             and all(q[k] is False for k in ("realWorldActionAllowed", "collectionAuthorized",
                 "publicationAllowed", "empiricalModelValidated"))
             and all(q["audit"][k] is True for k in ("exactSnapshotReproduced", "frozenAgendaReproduced",
                 "budgetAndResourceConservation", "stockConservation"))
             and q["audit"]["externalIndependentReviewClaimed"] is False, "Unsafe matched world")
        need(0 <= b["allocatedCents"] <= b["reservedCents"] <= b["annualEnvelopeCents"]
             and b["unassignedCents"] == b["annualEnvelopeCents"] - b["reservedCents"]
             and b["unallocatedReservedCents"] == b["reservedCents"] - b["allocatedCents"]
             and sum(x["cents"] for x in q["simulatedLedger"]) == b["allocatedCents"]
             and all(x["demand"] >= 0 and (x["demand"] == 0 if x["capacity"] is None else
                     x["demand"] <= x["capacity"]) for x in q["resources"].values()),
             "Matched budget and shared-resource conservation")
        rows[mode] = {"recordId": row["id"], "priorPeriodId": q["priorPeriodId"],
                      "window": q["window"], "priorClosingState": q["priorClosingState"],
                      "openingState": q["openingState"], "exogenousChanges": q["exogenousChanges"],
                      "closingState": q["closingState"], "budget": b,
                      "decision": q["decision"], "audit": q["audit"],
                      "programs": {k: {field: v[field] for field in ("unit", "completed", "allocatedCents")}
                                   for k, v in q["programs"].items()}}
    return {"pairId": obj["id"], "snapshotId": p["snapshotId"], "agendaId": p["agendaId"],
            "period": p["period"], "worlds": rows}


def result_body(request, prior, additions, obj):
    """Deterministic result binding; does not prove actual workflow execution."""
    validate_request(request)
    p = obj["proposal"]
    ids = [x["id"] for _, x in prior]
    added = [x["id"] for _, x in additions]
    need(len(ids) == len(set(ids)) and len(ids) >= 15 and len(added) in (1, 2, 3)
         and len(set(ids + added)) == len(ids) + len(added)
         and additions[-1] == ("proposal", obj)
         and p["parentPairId"] == request["expectedParent"]
         and p["period"] == request["period"] and p["cutoff"] == request["cutoff"],
         "Progression request or canonical append mismatch")
    return {"schemaVersion": VERSION, "classification": CLASSIFICATION,
            "request": request, "requestId": state.identity(request),
            "originalRecordIds": ids, "addedRecordIds": added,
            "privateRecordCount": len(ids) + len(added),
            "frozenAgendaSelection": p["assumptions"]["agenda"], **summary(obj),
            "canonicalReplayPassed": True, "atomicPairAppendVerified": True,
            "databaseReopenedBeforeAndAfterExecution": True, "duplicateNoOpVerified": True,
            "originalPrivateEventChainReproduced": False, "privateDatabaseExported": False,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "empiricalModelValidated": False, "scheduledCycleExecutionEstablished": False,
            "collectionAuthorized": False,
            "limitations": ["One explicit simulated annual period per mode, not elapsed real time.",
                            "The evidence cutoff and assumptions are frozen; no empirical calibration.",
                            "Temporary private state is reconstructed; no persistent hosted database.",
                            "Receipt identity and replay do not alone authenticate workflow execution."]}


def reconstruct(prior, result, *, root=state.ROOT):
    """Reconstruct expected new canonical records from an admitted prior prefix.

    This is semantic verification, not a claim that the receipt was executed.
    Independently authenticate workflow/commit/artifact bytes before admission.
    """
    request = validate_request(result["request"])
    need(result["requestId"] == state.identity(request)
         and result["originalRecordIds"] == [o["id"] for _, o in prior],
         "Progression receipt predecessor prefix mismatch")
    known = {o["id"]: o for kind, o in prior if kind == "proposal"}
    parent = known.get(request["expectedParent"])
    need(parent is not None, "Expected predecessor is missing")
    wrapper = state.snapshot(root, request["cutoff"])
    agenda = world.frozen_agenda(wrapper, result["frozenAgendaSelection"], root)
    obj = progression.evaluate(wrapper, parent=progression.resolve_parent_info(parent, known, request["period"]),
                              agenda=agenda["proposal"]["assumptions"],
                              period=request["period"], root=root)
    progression.require_prior_records(obj["proposal"], {**known, agenda["id"]: agenda})
    additions = []
    by_id = {o["id"]: (kind, o) for kind, o in prior}
    for kind, row in (("snapshot", wrapper), ("proposal", agenda), ("proposal", obj)):
        if row["id"] in by_id:
            need(by_id[row["id"]] == (kind, row), "Existing canonical identity collision")
        else:
            additions.append((kind, row))
    need(additions and additions[-1] == ("proposal", obj)
         and result_body(request, prior, additions, obj) == result, "Progression semantic replay mismatch")
    return additions


def read_rows(db):
    return [(kind, json.loads(raw)) for kind, _, raw in recovery.rows(db)]


def execute_registered(root=state.ROOT):
    request = registered_request(root)
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    expected, _, _ = public.canonical_records(root)
    need(len(expected) == 15 and expected[-1][1]["id"] == request["expectedParent"],
         "Exact retained six-period prefix required")
    with tempfile.TemporaryDirectory(prefix="halifaxdata-progression-private-") as tmp:
        path = Path(tmp) / "state.sqlite"
        db = state.connect(path, root=root)
        try:
            restored = recovery.restore(db, root=root, include_paired=True)
            before = state.check_history(db, root=root)
            need(restored["restoredRecordCount"] == 15 and read_rows(db) == expected,
                 "Restored exact prefix mismatch")
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == before, "Reopened predecessor differs")
            result = progression.execute(db, expected_parent=request["expectedParent"],
                                         period=request["period"], cutoff=request["cutoff"], root=root)
            after = state.check_history(db, root=root)
            rows = read_rows(db)
            need(result["created"] and result["history"] == after and rows[:15] == expected
                 and after["records"][:15] == before["records"] and len(rows) == 16,
                 "Registered progression atomic append mismatch")
            additions = rows[15:]
            obj = result["record"]
            body = result_body(request, expected, additions, obj)
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == after, "Reopened progression history differs")
            duplicate = progression.execute(db, expected_parent=request["expectedParent"],
                                             period=request["period"], cutoff=request["cutoff"], root=root)
            need(not duplicate["created"] and duplicate["record"] == obj and duplicate["history"] == after
                 and read_rows(db) == rows, "Exact retry changed matched history")
        finally:
            db.close()
    need(reconstruct(expected, body, root=root) == additions, "Independent semantic replay mismatch")
    return {"result": body, "resultId": state.identity(body), "startedAt": started,
            "finishedAt": dt.datetime.now(dt.timezone.utc).isoformat()}



# Separate registered successor: do not replace the retained seventh-period
# request or pretend the corrective test prefix is already canonical.
CORRECTIVE_EIGHTH_PAIR = "cfbe5a2dc174e241aa45c64e0c799b1cb80544a626d5a2ee169402f443405a39"
CORRECTIVE_EIGHTH_BRANCH = "government/period-eight-receipt-20261214"


def execute_corrective_eighth(root=state.ROOT, *, _retain_private_records=False):
    """One explicit receipt from the exact retained seven-period prefix.

    Recovery and corrective records are reconstructed in private temporary
    state, not admitted to public history. The previously qualified native
    test pair identity is pinned and must reproduce. No publisher requests.
    """
    from government import operating_world_progression_public as seven
    from government import operating_world_service_recovery as service
    from government import operating_world_coordinated_recovery as coordinated
    from government import operating_world_corrective_recovery as corrective
    from government import operating_world_corrective_public as correction_public

    request = validate_request({
        "schemaVersion": REQUEST_VERSION,
        "classification": "explicit_bounded_synthetic_continuation",
        "expectedParent": seven.PAIR,
        "period": 8,
        "cutoff": "2026-12-14",
    })
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    canonical, _, _ = seven.canonical_records(root)
    need(len(canonical) == 16 and canonical[-1][1]["id"] == seven.PAIR,
         "Exact retained seventh-period history required")
    with tempfile.TemporaryDirectory(prefix="halifaxdata-corrective-eighth-") as tmp:
        path = Path(tmp) / "state.sqlite"
        db = state.connect(path, root=root)
        try:
            recovery.restore(db, root=root, include_progression=True)
            need(read_rows(db) == canonical, "Retained history differs")
            service.execute(db, root=root)
            coordinated.execute(db, root=root)
            correction = corrective.execute(db, root=root)["record"]
            need(correction["id"] == correction_public.RECORD,
                 "Previously qualified correction identity differs")
            prior = read_rows(db)
            before = state.check_history(db, root=root)
            need(len(prior) == 20 and prior[:16] == canonical and
                 prior[-1] == ("proposal", correction), "Corrective prefix differs")
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == before and
                 read_rows(db) == prior, "Corrective prefix reopen mismatch")
            result = progression.execute(db, expected_parent=request["expectedParent"],
                                         period=8, cutoff=request["cutoff"], root=root)
            obj = result["record"]
            after = state.check_history(db, root=root)
            rows = read_rows(db)
            parent = obj["proposal"]["assumptions"]["parent"]
            need(result["created"] and obj["id"] == CORRECTIVE_EIGHTH_PAIR
                 and parent["correctiveCarryforward"]["recordId"] == correction_public.RECORD
                 and rows[:len(prior)] == prior
                 and after["records"][:len(prior)] == before["records"]
                 and rows[-1] == ("proposal", obj)
                 and result["history"] == after, "Corrective successor identity or append mismatch")
            additions = rows[len(prior):]
            body = result_body(request, prior, additions, obj)
        finally:
            db.close()
        db = state.connect(path, root=root)
        try:
            need(state.check_history(db, root=root) == after and
                 read_rows(db) == rows, "Corrective successor reopen mismatch")
            duplicate = progression.execute(db, expected_parent=request["expectedParent"],
                                            period=8, cutoff=request["cutoff"], root=root)
            need(not duplicate["created"] and duplicate["record"] == obj
                 and duplicate["history"] == after and read_rows(db) == rows,
                 "Corrective duplicate changed history")
        finally:
            db.close()
    need(reconstruct(prior, body, root=root) == additions,
         "Corrective successor semantic replay mismatch")
    report = {"result": body, "resultId": state.identity(body), "startedAt": started,
              "finishedAt": dt.datetime.now(dt.timezone.utc).isoformat()}
    # Only a private in-process archive consumer requests the reconstructed rows.
    # The registered CLI always returns the original bounded receipt shape.
    return (report, prior, additions) if _retain_private_records else report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--corrective-eighth", action="store_true")
    args = parser.parse_args()
    root = state.ROOT
    output = Path(args.output).resolve()
    need(not output.is_relative_to(Path(root).resolve()) and not output.exists() and output.parent.is_dir(),
         "Use unused output outside checkout")
    commit = world.git(root, "rev-parse", "HEAD").decode().strip()
    run = os.environ.get("GITHUB_RUN_ID", "")
    need(os.environ.get("GITHUB_REPOSITORY") == "JeremyHennessy/HalifaxData"
         and os.environ.get("GITHUB_EVENT_NAME") == "pull_request"
         and os.environ.get("GITHUB_SHA") == commit and re.fullmatch(r"[1-9][0-9]{0,19}", run)
         and world.git(root, "status", "--porcelain", "--untracked-files=normal") == b"",
         "Exact isolated own-repository candidate workflow required")
    if args.corrective_eighth:
        need(os.environ.get("GITHUB_HEAD_REF") == CORRECTIVE_EIGHTH_BRANCH,
             "Exact corrective eighth-period candidate branch required")
        report = execute_corrective_eighth(root)
    else:
        report = execute_registered(root)
    report.update(sourceCommit=commit, workflowRunId=run, event="pull_request")
    raw = world.encode(report)
    need(0 < len(raw) <= MAX_BYTES, "Bounded receipt size exceeded")
    with output.open("xb") as handle:
        handle.write(raw)
    print("Matched progression result", report["resultId"], state.digest(raw))
    print("MATCHED_PROGRESSION_RESULT_JSON", raw.decode("ascii").rstrip("\n"))


if __name__ == "__main__":
    main()
