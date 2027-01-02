"""Restore the exact matched five-, six- or seven-period history into private SQLite.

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
PAIRED_VERSION = "private-paired-government-recovery-v1"
PROGRESSION_VERSION = "private-progression-government-recovery-v1"


def rows(db):
    return db.execute("SELECT kind,record_id,body FROM records ORDER BY seq").fetchall()


def restore(db, *, root=state.ROOT, include_paired=False, include_progression=False):
    """Resume from an exact canonical prefix; exclusive caller write access required.

    The original five-period contract is unchanged. The explicit paired scope
    replays the retained receipt before writes and restores its single atomic
    successor as canonical history, not as another government decision.
    """
    state.require(type(include_paired) is bool and type(include_progression) is bool
                  and not (include_paired and include_progression), "Explicit exclusive recovery scope required")
    if include_progression:
        from government import operating_world_progression_public as progressed
        from government import operating_world_paired_public as paired
        expected, previous, projection = progressed.canonical_records(root)
        state.require(len(expected) == 16 and len({obj["id"] for _, obj in expected}) == 16
                      and previous["resultId"] == paired.RESULT
                      and projection["resultId"] == progressed.RESULT
                      and expected[-2][1]["id"] == paired.PAIR
                      and expected[-1][0] == "proposal"
                      and expected[-1][1]["id"] == projection["result"]["pairId"] == progressed.PAIR
                      and projection["result"]["period"] == 7,
                      "Exact seven-period recovery archive required")
        terminal = projection["result"]["worlds"]
        version = PROGRESSION_VERSION
        linked_result = linked.RESULT
        extra = {"pairedResultId": previous["resultId"], "pairedRecordId": paired.PAIR,
                 "progressionResultId": projection["resultId"], "progressionRecordId": progressed.PAIR}
    elif include_paired:
        # Local import avoids the existing paired successor's dependency on
        # this recovery module and does not alter the five-period path.
        from government import operating_world_paired_public as paired
        expected, previous, projection = paired.canonical_records(root)
        state.require(len(expected) == 15 and len({obj["id"] for _, obj in expected}) == 15
                      and previous["resultId"] == linked.RESULT
                      and projection["resultId"] == paired.RESULT
                      and expected[-1][0] == "proposal"
                      and expected[-1][1]["id"] == projection["result"]["pairId"] == paired.PAIR
                      and projection["result"]["period"] == 6,
                      "Exact six-period recovery archive required")
        terminal = projection["result"]["worlds"]
        version = PAIRED_VERSION
        linked_result = previous["resultId"]
        extra = {"pairedResultId": projection["resultId"],
                 "pairedRecordId": projection["result"]["pairId"]}
    else:
        expected, projection = linked.canonical_records(root)
        terminal = projection["result"]["periods"][-1]
        version = VERSION
        linked_result = projection["resultId"]
        extra = {}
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
    return {"schemaVersion": version, **extra,
            "classification": "private_canonical_archive_recovery_not_new_policy_execution",
            "linkedResultId": linked_result, "sourceProjectionId": projection["projectionId"],
            "sourceReceiptSha256": projection["receiptSha256"],
            "canonicalRecordIds": ids, "previousRecordCount": start,
            "addedRecordCount": len(expected)-start, "restoredRecordCount": final["recordCount"],
            "restoredLocalHead": final["head"], "canonicalReplayPassed": True,
            "originalPrivateEventChainReproduced": False,
            "terminalPeriodIds": {mode: terminal[mode]["recordId"] for mode in ("realistic", "integrated")},
            "historicalPeriodsPerMode": 7 if include_progression else 6 if include_paired else 5, "newSimulatedPeriods": 0, "newPolicyDecisions": 0,
            "simulatedDecisionAdoptedDuringRestore": False, "actualLedgerPostings": [],
            "realWorldActionAllowed": False, "collectionAuthorized": False,
            "privateHistoryPublished": False, "scheduledCycleExecutionEstablished": False,
            "limitations": ["Restored event-chain timestamps and head are local, not original execution metadata.",
                            "No new government decision, source observation, simulated year or recurring run is established."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="Explicit private database outside checkout")
    scopes = parser.add_mutually_exclusive_group()
    scopes.add_argument("--include-paired", action="store_true", help="Restore through the retained atomic sixth period")
    scopes.add_argument("--include-progression", action="store_true", help="Restore through the retained atomic seventh period")
    args = parser.parse_args()
    db = state.connect(args.db)
    try:
        print(json.dumps(restore(db, include_paired=args.include_paired,
                                 include_progression=args.include_progression), indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
