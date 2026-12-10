"""Replay exact authenticated margin result; publish only bounded aggregate."""
from government import city_state as state
from government import operating_world_progression_public as progression
from government import operating_world_transit_reassessment as alternative
from government import operating_world_transit_public as transit
from government import operating_world_transit_feedback as feedback
from government import operating_world_transit_feedback_public as authenticated
from government import operating_world_transit_margin as margin

RESULT = "14676de2a8b80a50caab4b3fe3522462f0b018de4cd6bfe51f4c910f6e3ce78b"
RECORD = "a2d69a45fe8acdcd2eb33c0876bd1f8b12aa0d07dbd35ab77a1c13c95643722f"
need = state.require


def public_projection(root=state.ROOT, *, expected=None):
    if expected is None:
        expected, _, _ = progression.canonical_records(root)
    ids = [obj["id"] for _, obj in expected]
    need(len(ids) == len(set(ids)) == 16 and ids[-1] == progression.PAIR,
         "Exact margin baseline required")
    baseline = expected[-1][1]
    wrapper = next(obj for kind, obj in expected if kind == "snapshot"
                   and obj["id"] == baseline["proposal"]["snapshotId"])
    executed = alternative.evaluate(wrapper, baseline)
    prior = feedback.evaluate(wrapper, baseline, executed)
    need(executed["id"] == transit.RECORD and prior["id"] == authenticated.RECORD,
         "Exact preceding alternatives required")
    obj = margin.evaluate(wrapper, baseline, executed, prior)
    p = obj["proposal"]
    need(obj["id"] == RECORD and p["publicationAllowed"] is False
         and p["selectedMargin"] is None and p["simulatedDecisionAdopted"] is False,
         "Exact private margin experiment required")
    prefix = ids + [transit.RECORD, authenticated.RECORD]
    worlds = {}
    for mode, registered in p["worlds"].items():
        alternatives = {}
        for limit in margin.MARGINS:
            entry = registered["marginAlternatives"][str(limit)]
            cases = entry["cases"]
            need(len(cases) == len(margin.FIXTURES) and state.identity(cases) == entry["caseSetId"],
                 "Fixture identity mismatch")
            alternatives[str(limit)] = {"caseSetId": entry["caseSetId"],
                 "cases": [{"observation": c["observation"], "decision": c["decision"],
                            "result": c["result"], "benchmark": c["benchmark"]} for c in cases]}
        need(len(registered["fixedPrograms"]) == 9, "Fixed program count mismatch")
        worlds[mode] = {"fixedProgramCount": 9, "marginAlternatives": alternatives}
    body = {"schemaVersion": "bounded-transit-margin-execution-v1",
            "classification": p["classification"], "originalRecordIds": prefix,
            "addedRecordIds": [obj["id"]], "privateRecordCount": len(prefix)+1,
            "period": p["period"], "cutoff": p["cutoff"], "worlds": worlds,
            "selectedMargin": None, "simulatedDecisionAdopted": False,
            "canonicalReplayPassed": True, "atomicAppendVerified": True,
            "databaseReopenedBeforeAndAfterExecution": True, "duplicateNoOpVerified": True,
            "externalIndependentReviewClaimed": False, "privateDatabaseExported": False,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "collectionAuthorized": False, "publicationAllowed": False,
            "empiricalModelValidated": False, "scheduledCycleExecutionEstablished": False}
    need(state.identity(body) == RESULT, "Authenticated margin result replay mismatch")
    summary = {}
    for mode, registered in worlds.items():
        rows = []
        target = executed["proposal"]["worlds"][mode]["targetOnTime"]
        for limit in margin.MARGINS:
            cases = registered["marginAlternatives"][str(limit)]["cases"]
            sample = cases[2]
            need(sample["observation"]["initialRealizationBp"] == 4000
                 and sample["result"]["laterRealizationBp"] == 10000
                 and sample["observation"]["lostSlots"] == 0, "Illustrative fixture changed")
            rows.append({"marginBp": limit, "fixtureCount": len(cases),
                "targetMetCount": sum(c["result"]["targetMet"] for c in cases),
                "maximumTargetMetCount": sum(c["benchmark"]["maximumClosingOnTime"] >= target for c in cases),
                "exampleAttempts": sample["decision"]["additionalAttempts"],
                "exampleExtraAllocationCents": sample["result"]["extraTransitAllocationCents"],
                "exampleClosingOnTime": sample["result"]["closingOnTime"]})
        summary[mode] = {"fixedProgramCount": 9, "rows": rows}
    public = {"schemaVersion": "public-transit-margin-v2", "classification": p["classification"],
              "availableByDate": "2026-12-10", "evidenceCutoff": p["cutoff"], "period": p["period"],
              "priorFeedbackRecordId": authenticated.RECORD, "resultId": RESULT,
              "workflowRunId": "48571823112", "sourceCommit": "2bdea6d53249e4a64a4b8ddc68c3f9508f647fb9",
              "receiptSha256": "658b55b6a45f3879d624d57e805be5b40df2300114e34143b33c01e77e6b4617",
              "worlds": summary, "selectedMargin": None, "simulatedDecisionAdopted": False,
              "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
              "collectionAuthorized": False, "privateHistoryPublished": False, "rawReceiptPublished": False,
              "empiricalModelValidated": False, "scheduledCycleExecutionEstablished": False,
              "externalIndependentReviewClaimed": False}
    return {**public, "projectionId": state.identity(public)}
