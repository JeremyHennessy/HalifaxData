"""Exact retained seventh-period execution receipt and canonical replay.

This retained artifact was independently byte-checked against the successful
registered PR experiment. Replaying it is not another policy decision.
No actual outcomes, source transport, scheduler or private DB is published.
"""
import json
from government import city_state as state, operating_world as world, population_evidence
from government import operating_world_paired_public as paired
from government import operating_world_progression_execution as execution

PATH = "government/evidence/matched-progression-20261203/period-000007.json"
BLOB = "54590dbe86863c67c343bc0b9567d947dff9aec4"
SHA256 = "c20873426e182c6bff858d932125d239ee030c87e5b41efacb65508e51a4b090"
RESULT = "a69e9a3e4691b882a4c718d58743be2648a4785223f7b6fc17f9912e729e2261"
PAIR = "2b8de7bd3439ca682638e251701e887b43ac7728b552f571522c13b1279eb424"
SOURCE_COMMIT = "75234ddf2d512b29724831505355c9462e13768e"
RUN = "47177859583"
AVAILABLE = "2026-12-03"
need = state.require


def receipt(root=state.ROOT):
    raw = population_evidence.read(root, PATH, execution.MAX_BYTES)
    need(len(raw) == 8320 and state.git_blob_hash(raw) == BLOB and state.digest(raw) == SHA256,
         "Progression receipt byte identity mismatch")
    report = json.loads(raw)
    result = report["result"]
    need(world.encode(report) == raw and report["resultId"] == state.identity(result) == RESULT
         and report["sourceCommit"] == SOURCE_COMMIT and report["workflowRunId"] == RUN
         and report["event"] == "pull_request"
         and report["startedAt"] == "2026-12-03T18:48:08.452122+00:00"
         and report["finishedAt"] == "2026-12-03T18:50:45.021524+00:00"
         and report["finishedAt"][:10] == AVAILABLE,
         "Progression receipt execution identity mismatch")
    need(result["schemaVersion"] == execution.VERSION and result["classification"] == execution.CLASSIFICATION
         and result["request"] == execution.registered_request(root)
         and result["requestId"] == state.identity(result["request"])
         and result["request"]["expectedParent"] == paired.PAIR
         and result["period"] == 7 and result["pairId"] == PAIR
         and result["privateRecordCount"] == 16 and result["addedRecordIds"] == [PAIR]
         and result["actualOutcomes"] is None and result["actualLedgerPostings"] == []
         and all(result[k] is False for k in ("collectionAuthorized", "realWorldActionAllowed", "empiricalModelValidated",
                  "privateDatabaseExported", "originalPrivateEventChainReproduced", "scheduledCycleExecutionEstablished"))
         and all(result[k] is True for k in ("canonicalReplayPassed", "atomicPairAppendVerified",
                  "databaseReopenedBeforeAndAfterExecution", "duplicateNoOpVerified")),
         "Progression receipt boundary mismatch")
    return report


def canonical_history(root=state.ROOT):
    """All retained continuation projections from the same verified replay."""
    report = receipt(root)
    result = report["result"]
    expected, linked, previous = paired.canonical_records(root)
    need(len(expected) == 15 and expected[-1][1]["id"] == paired.PAIR
         and previous["resultId"] == paired.RESULT, "Exact sixth-period prefix required")
    additions = execution.reconstruct(expected, result, root=root)
    need(len(additions) == 1 and additions[0][0] == "proposal" and additions[0][1]["id"] == PAIR,
         "Exact retained seventh-period addition required")
    obj = additions[0][1]
    details = {mode: {**paired.period_detail(row), "pairedRecordId": obj["id"]}
               for mode, row in obj["proposal"]["worlds"].items()}
    body = {"schemaVersion": "public-matched-progression-v1", "availableByDate": AVAILABLE,
            "previousResultId": previous["resultId"], "result": result, "resultId": RESULT,
            "receiptSha256": SHA256, "execution": {k: report[k] for k in
                ("sourceCommit", "workflowRunId", "event", "startedAt", "finishedAt")},
            "periodDetails": details, "periodSemanticReplayPassed": True, "privateHistoryPublished": False}
    return expected + additions, linked, previous, {**body, "projectionId": state.identity(body)}


def canonical_records(root=state.ROOT):
    expected, _, previous, projection = canonical_history(root)
    return expected, previous, projection


def public_projection(root=state.ROOT):
    return canonical_records(root)[2]
