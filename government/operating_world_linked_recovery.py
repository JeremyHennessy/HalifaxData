"""Restore the entire exact matched five-period history into explicit private SQLite.

This is archive recovery, not new execution, real time or a scheduled decision.
The original private storage-event timestamps are not exported. Only canonical
record content and identities can be reproduced; a restored event-chain head
must never be attributed to the original execution.
"""
import argparse
import json
from government import city_state as state, operating_world_recovery as recovery
from government import operating_world_successor_public as linked

VERSION = "private-linked-government-recovery-v1"


def rows(db):
    return db.execute("SELECT kind,record_id,body FROM records ORDER BY seq").fetchall()


def restore(db, *, root=state.ROOT):
    """Resume from an exact canonical prefix; exclusive caller write access required."""
    expected, projection = linked.canonical_records(root)
    canonical = [(kind, obj["id"], state.canonical(obj).decode()) for kind, obj in expected]
    before = recovery.require_exact_prefix(db, expected, root)
    start = before["recordCount"]
    for index, (kind, obj) in enumerate(expected[start:], start):
        state.require(rows(db) == canonical[:index], "Unexpected recovery history change")
        result = state.append(db, kind, obj, root=root)
        state.require(result["created"] and result["id"] == obj["id"] and
                      rows(db) == canonical[:index+1], "Exact linked recovery append mismatch")
    final = recovery.require_exact_prefix(db, expected, root)
    ids = [obj["id"] for _, obj in expected]
    state.require(final["recordCount"] == len(ids) and
                  [x["id"] for x in final["records"]] == ids,
                  "Incomplete matched history recovery")
    if start == len(expected):
        state.require(final == before, "Duplicate recovery changed private history")
    terminal = projection["result"]["periods"][-1]
    return {"schemaVersion": VERSION,
            "classification": "private_canonical_archive_recovery_not_new_policy_execution",
            "linkedResultId": projection["resultId"], "sourceProjectionId": projection["projectionId"],
            "sourceReceiptSha256": projection["receiptSha256"],
            "canonicalRecordIds": ids, "previousRecordCount": start,
            "addedRecordCount": len(expected)-start, "restoredRecordCount": final["recordCount"],
            "restoredLocalHead": final["head"], "canonicalReplayPassed": True,
            "originalPrivateEventChainReproduced": False,
            "terminalPeriodIds": {mode: terminal[mode]["recordId"] for mode in ("realistic", "integrated")},
            "historicalPeriodsPerMode": 5, "newSimulatedPeriods": 0, "newPolicyDecisions": 0,
            "simulatedDecisionAdoptedDuringRestore": False, "actualLedgerPostings": [],
            "realWorldActionAllowed": False, "collectionAuthorized": False,
            "privateHistoryPublished": False, "scheduledCycleExecutionEstablished": False,
            "limitations": ["Restored event-chain timestamps and head are local, not original execution metadata.",
                            "No new government decision, source observation, simulated year or recurring run is established."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="Explicit private database outside checkout")
    args = parser.parse_args()
    db = state.connect(args.db)
    try:
        print(json.dumps(restore(db), indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
