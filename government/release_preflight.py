"""Read-only early qualification of retained source and checkpoint contracts.

Reuses existing validators; not an admission, policy operation or replacement
for the full test suite. No remote source, branch, or production access.
"""
import json
from government import city_state as state, evidence_recovery as recovery
from government import evidence_checkpoint_journal as journal, evidence_checkpoint_public as archive


def check(root=state.ROOT):
    sources = recovery.inspect(root)
    state.require(sources["sourceRequestsMade"] == 0
                  and sources["collectionAuthorized"] is False
                  and sources["modelAdmissionAllowed"] is False
                  and sources["operationalSchedulingAuthorized"] is False,
                  "Unsafe retained evidence preflight scope")
    projection = archive.public_projection(root)
    rows = [row for page in projection["pages"] for row in page["records"]]
    state.require(len(rows) == projection["recordCount"] and bool(rows)
                  and projection["chainReplayPassed"] is True
                  and projection["originalBytesVerified"] is True
                  and projection["collectionAuthorized"] is False
                  and projection["realWorldActionAllowed"] is False
                  and projection["actualLedgerPostings"] == [],
                  "Unsafe retained receipt preflight scope")
    latest = rows[-1]
    state.require(journal.checkpoint(root, latest["body"]["observedAt"]) == latest["body"]["checkpoint"],
                  "Latest archived checkpoint cannot be replayed under this tree")
    return {"classification": "offline_preflight_not_full_qualification",
            "legacyRestrictionCount": len(sources["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]),
            "laterRestrictionCount": len(sources["laterResearchRestrictions"]),
            "archivedReceiptCount": len(rows), "latestReceiptId": latest["receiptId"],
            "latestCheckpointReplayed": True, "sourceRequestsMade": 0,
            "modelAdmissionAllowed": False, "realWorldActionAllowed": False,
            "fullQualificationEstablished": False}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
