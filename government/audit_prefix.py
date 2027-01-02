"""Read-only comparison with a caller-retained checkpoint; no trust or timestamp certification."""
import re
from government import city_state as state

VERSION = "history-prefix-check-v1"
SHA256 = re.compile(r"[0-9a-f]{64}")

def verify(db, *, expected_count, expected_head, root=state.ROOT, preflight=None):
    count = state.integer(expected_count, 1, 2**63-1)
    state.require(type(expected_head) is str and SHA256.fullmatch(expected_head) is not None,
                  "Nonempty independently retained SHA-256 checkpoint required")
    state.require(not db.in_transaction, "Use a connection outside an active transaction")
    # Both replay and prefix lookup must see the same SQLite read snapshot.
    db.execute("BEGIN")
    try:
        if preflight is not None:preflight(db)
        history = state.check_history(db, root=root)
        observed_count = history["recordCount"]
        row = db.execute("SELECT event_hash FROM records WHERE seq=?", (count,)).fetchone()
        if observed_count < count:
            status = "history_shorter_than_checkpoint"
        elif row is None or row[0] != expected_head:
            status = "checkpoint_prefix_mismatch"
        else:
            status = "checkpoint_prefix_matches"
        result = {"schemaVersion": VERSION,
                  "expectedRecordCount": count, "expectedHead": expected_head,
                  "observedRecordCount": observed_count, "observedHead": history["head"],
                  "observedPrefixHead": row[0] if row else None,
                  "status": status, "prefixMatches": status == "checkpoint_prefix_matches",
                  "additionalRecords": observed_count-count if status == "checkpoint_prefix_matches" else None,
                  "checkpointProvenanceVerified": False, "independentTimestampVerified": False,
                  "independentReviewCompleted": False, "realWorldActionAllowed": False,
                  "classification": "local_replay_against_caller_supplied_checkpoint_not_certification"}
        db.execute("COMMIT")
        return result
    except BaseException:
        db.execute("ROLLBACK")
        raise
