"""Exact eighth-period archive admission candidate; no new decision or source access.

Original registered receipt bytes were independently checked against Actions artifact
16774704124. Deterministically regenerate those exact bytes from native records,
rather than publishing the private reconstruction or trusting a test flag.
The immutable seventh-period archive and its callers remain unchanged.
"""
from government import city_state as state, operating_world as world
from government import operating_world_progression_execution as execution
from government import operating_world_progression_public as seven
from government import operating_world_recovery as recovery
from government import operating_world_linked_recovery as linked

RESULT = "05c0b4c08211f545df688e7dece6e1b7c9fd9126d9e7de7313ad6120d6ecb34c"
PAIR = execution.CORRECTIVE_EIGHTH_PAIR
RECEIPT_SHA256 = "a14c29aab4b107ec0491e91cf1aea445aabb88ee9fa51e0c04a2d4b6e69643d9"
RECEIPT_BLOB = "9008946577eb3720aa31e59353cfc4a5969cf3ad"
ARCHIVE_SHA256 = "cf692898529224dfee9b622f47aa6b453264203efc1a3227679bc7c425a0496d"
AVAILABLE = "2026-12-14"
METADATA = {"sourceCommit": "9fc1879878b5360c491c8d8b69d88bd414ba1314",
            "workflowRunId": "49326074730", "event": "pull_request",
            "startedAt": "2026-12-14T15:46:53.727914+00:00",
            "finishedAt": "2026-12-14T15:51:11.041698+00:00"}
need = state.require


def authenticate_records(prior, additions):
    """Bind exact native records to original receipt; no caller metadata accepted."""
    need(len(prior) == 20 and len(additions) == 3 and prior[15][1]["id"] == seven.PAIR
         and additions[-1][0] == "proposal" and additions[-1][1]["id"] == PAIR,
         "Exact eighth-period archive shape required")
    request = {"schemaVersion": execution.REQUEST_VERSION,
               "classification": "explicit_bounded_synthetic_continuation",
               "expectedParent": seven.PAIR, "period": 8, "cutoff": AVAILABLE}
    body = execution.result_body(request, prior, additions, additions[-1][1])
    need(state.identity(body) == RESULT, "Eighth-period result identity mismatch")
    raw = world.encode({"result": body, "resultId": RESULT, **METADATA})
    need(len(raw) == 8769 and state.digest(raw) == RECEIPT_SHA256
         and state.git_blob_hash(raw) == RECEIPT_BLOB,
         "Eighth-period original receipt byte identity mismatch")
    return body


def canonical_records(root=state.ROOT):
    """Return private reconstructed canonical candidate; do not serialize rows publicly."""
    report, prior, additions = execution.execute_corrective_eighth(
        root, _retain_private_records=True)
    body = authenticate_records(prior, additions)
    need(report["result"] == body and report["resultId"] == RESULT,
         "Eighth-period replay differs from original")
    # The engine has already compared the native append with semantic reconstruct
    # and checked exact reopening and duplicate behavior.
    return prior + additions, body


def restore(db, *, root=state.ROOT):
    """Resume an exact prefix through period eight, with exclusive private DB access.

    Reconstruct and authenticate before any write. Each append is checked;
    interruption leaves only a recoverable exact prefix, never a rewritten history.
    This restores an existing simulated decision, not another allocation.
    """
    expected, body = canonical_records(root)
    canonical = [(kind, obj["id"], state.canonical(obj).decode()) for kind, obj in expected]
    before = recovery.require_exact_prefix(db, expected, root)
    start = before["recordCount"]
    for index, (kind, obj) in enumerate(expected[start:], start):
        need(linked.rows(db) == canonical[:index], "Unexpected eighth-period recovery history change")
        result = state.append(db, kind, obj, root=root)
        need(result["created"] and result["id"] == obj["id"]
             and linked.rows(db) == canonical[:index+1], "Exact eighth-period append mismatch")
    final = recovery.require_exact_prefix(db, expected, root)
    need(final["recordCount"] == 23 and linked.rows(db) == canonical,
         "Incomplete eighth-period recovery")
    if start == 23:
        need(final == before, "Duplicate eighth-period recovery changed history")
    return {"classification": "private_canonical_archive_recovery_not_new_policy_execution",
            "historicalPeriodsPerMode": 8, "previousRecordCount": start,
            "restoredRecordCount": 23, "addedRecordCount": 23-start,
            "resultId": RESULT, "pairId": PAIR, "receiptSha256": RECEIPT_SHA256,
            "terminalPeriodIds": {mode: body["worlds"][mode]["recordId"]
                                  for mode in ("realistic", "integrated")},
            "originalPrivateEventChainReproduced": False, "privateHistoryPublished": False,
            "newSimulatedPeriods": 0, "newPolicyDecisions": 0, "actualLedgerPostings": [],
            "collectionAuthorized": False, "realWorldActionAllowed": False,
            "empiricalModelValidated": False, "scheduledCycleExecutionEstablished": False}
