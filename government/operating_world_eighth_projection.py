"""Bounded projection from the recovered eighth-period private archive.

No database records, evidence tapes, actual outcomes or public publication.
The prior seven-period projection remains immutable. The caller must not
treat this readback as proof of persistent hosted storage.
"""
import json
from datetime import date
from government import city_state as state
from government import operating_world_eighth_archive as eighth
from government import operating_world_linked_recovery as linked

MODES = ("realistic", "integrated")
BUDGET = ("annualEnvelopeCents", "reservedCents", "allocatedCents",
          "unallocatedReservedCents", "unassignedCents")
PROGRAMS = ("works", "mobility", "planning", "culture", "economy",
            "environment", "procurement", "safety", "water", "wellbeing")


def from_archive(db, *, as_of, root=state.ROOT):
    """Authenticate an existing complete archive and emit only decision scalars.

    Returns None before the receipt was known. Does not restore, append or
    publish. Use only on a cooperatively exclusive private database connection.
    """
    cutoff = date.fromisoformat(as_of)
    state.require(cutoff.isoformat() == as_of, "Canonical cutoff date required")
    if as_of < eighth.AVAILABLE:
        return None
    history = state.check_history(db, root=root)
    rows = linked.rows(db)
    state.require(history["recordCount"] == len(rows) == 23,
                  "Complete recovered eighth-period history required")
    state.require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
                  and not db.execute("PRAGMA foreign_key_check").fetchall(),
                  "Private archive integrity required")
    records = [(kind, json.loads(raw)) for kind, rid, raw in rows]
    state.require(all(obj["id"] == row[1] for (_, obj), row in zip(records, rows)),
                  "Private record identity mismatch")
    receipt = eighth.authenticate_records(records[:20], records[20:])
    state.require(receipt["period"] == 8 and set(receipt["worlds"]) == set(MODES)
                  and receipt["actualOutcomes"] is None and receipt["actualLedgerPostings"] == []
                  and all(receipt[k] is False for k in ("realWorldActionAllowed",
                      "collectionAuthorized", "empiricalModelValidated",
                      "scheduledCycleExecutionEstablished", "privateDatabaseExported")),
                  "Eighth-period projection authority boundary")
    worlds = {}
    for mode in MODES:
        w = receipt["worlds"][mode]
        b = {k: w["budget"][k] for k in BUDGET}
        state.require(all(type(v) is int and v >= 0 for v in b.values())
                      and b["allocatedCents"] + b["unallocatedReservedCents"] == b["reservedCents"]
                      and b["reservedCents"] + b["unassignedCents"] == b["annualEnvelopeCents"]
                      and set(w["programs"]) == set(PROGRAMS), "Budget or program scope mismatch")
        programs = {p: {k: w["programs"][p][k] for k in
                        ("allocatedCents", "completed", "unit")} for p in PROGRAMS}
        state.require(sum(p["allocatedCents"] for p in programs.values()) == b["allocatedCents"]
                      and all(type(p[k]) is int and p[k] >= 0 for p in programs.values()
                              for k in ("allocatedCents", "completed")),
                      "Program allocation mismatch")
        worlds[mode] = {"periodId": w["recordId"], "priorPeriodId": w["priorPeriodId"],
                        "window": {k: w["window"][k] for k in
                                   ("calendar", "startInclusive", "endExclusive")},
                        "budget": b, "programs": programs,
                        "housing": {"priorClosing": w["priorClosingState"]["core"]["housingEligible"],
                                    "opening": w["openingState"]["core"]["housingEligible"],
                                    "closing": w["closingState"]["core"]["housingEligible"]}}
        h = worlds[mode]["housing"]
        state.require(h["opening"] - programs["planning"]["completed"] == h["closing"]
                      and h["priorClosing"] + w["exogenousChanges"]["housingEntrants"] == h["opening"],
                      "Housing stock does not reconcile")
    state.require(state.check_history(db, root=root) == history and linked.rows(db) == rows,
                  "Archive changed during projection")
    body = {"schemaVersion": "eighth-recovered-projection-v1",
            "classification": "bounded_private_archive_readback_not_public_admission",
            "availableByDate": eighth.AVAILABLE, "period": 8,
            "sourceResultId": eighth.RESULT, "receiptSha256": eighth.RECEIPT_SHA256,
            "pairId": eighth.PAIR, "worlds": worlds,
            "actualOutcomes": None, "actualLedgerPostings": [],
            "collectionAuthorized": False, "realWorldActionAllowed": False,
            "empiricalModelValidated": False, "privateHistoryPublished": False,
            "publicAdmissionEstablished": False, "persistentHostedStorageEstablished": False,
            "limitations": ["No sum of unlike service units.",
                            "Period-seven corrective postings must be reconciled separately.",
                            "No actual government expenditure or service result."]}
    return {**body, "projectionId": state.identity(body)}
