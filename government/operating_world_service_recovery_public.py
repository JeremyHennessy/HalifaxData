"""Replay the authenticated private recovery result and expose only selected aggregates."""
from government import city_state as state
from government import operating_world_progression_public as progression
from government import operating_world_service_recovery as recovery

RESULT = "31feb96109e0cd31ed03dc530f3f15fdaac4345f5c24abd238a21b5025193807"
RECORD = "d84a0daa1c1f0a0ccbb9e0c490f9867452b95b3bea623ba051404aba28e86215"
need = state.require


def public_projection(root=state.ROOT, *, expected=None, progression_projection=None):
    if expected is None:
        # Both values originate from the same complete retained-history replay.
        expected, _, progression_projection = progression.canonical_records(root)
    ids = [obj["id"] for _, obj in expected]
    need(len(ids) == len(set(ids)) == 16 and ids[-1] == progression.PAIR,
         "Exact recovery baseline required")
    baseline = expected[-1][1]
    wrapper = next(obj for kind, obj in expected if kind == "snapshot"
                   and obj["id"] == baseline["proposal"]["snapshotId"])
    obj = recovery._evaluate(wrapper, baseline, root=root, projection=progression_projection)
    p = obj["proposal"]
    need(obj["id"] == RECORD and p["publicationAllowed"] is False
         and p["simulatedDecisionAdopted"] is True and p["actualDecisionAdopted"] is False
         and p["actualLedgerPostings"] == [] and p["realWorldActionAllowed"] is False,
         "Exact private recovery alternative required")
    worlds, summary = {}, {}
    for mode, registered in p["worlds"].items():
        cases = []
        for fixture in registered["fixtures"]:
            alternatives = {}
            for name, outcome in fixture["alternatives"].items():
                alternatives[name] = {key: outcome[key] for key in (
                    "programRecovery", "additionalAllocationCents", "simulatedBudget",
                    "resources", "transferCents", "reassessAtSimulatedDate")}
                need(outcome["transferCents"] == 0, "Unexpected transfer")
            cases.append({"timeCap": fixture["timeCap"], "realizationBp": fixture["realizationBp"],
                          "alternatives": alternatives, "fixtureId": state.identity(fixture)})
        need(len(cases) == len(recovery.CAPS)*len(recovery.RATES), "Fixture count mismatch")
        worlds[mode] = {"fixtures": cases, "primaryFixtureId": registered["primaryFixtureId"],
                        "selectedAlternative": registered["selectedAlternative"]}
        main = next(f for f in cases if f["fixtureId"] == registered["primaryFixtureId"])
        adverse = next(f for f in cases if f["timeCap"] == 20 and f["realizationBp"] == 0)
        need(main["timeCap"] == 20 and main["realizationBp"] == 5000
             and registered["selectedAlternative"] == "targeted", "Primary fixture changed")
        a = main["alternatives"]
        rows = []
        for domain, t in a["targeted"]["programRecovery"].items():
            full = a["full_retry"]["programRecovery"][domain]
            rows.append({"program": domain, "unit": t["unit"], "failedCohort": t["failedCohort"],
                         "targetedAttempts": t["attempts"], "targetedCompleted": t["additionalCompleted"],
                         "targetedAllocationCents": t["additionalAllocationCents"],
                         "fullAttempts": full["attempts"], "fullCompleted": full["additionalCompleted"],
                         "fullAllocationCents": full["additionalAllocationCents"],
                         "floorTargetAttainable": t["floorTargetAttainable"]})
        rows.sort(key=lambda row: row["program"])
        summary[mode] = {"rows": rows, "fixtureCount": len(cases), "selectedAlternative": "targeted",
                         "alternatives": {k: {x: v[x] for x in ("additionalAllocationCents",
                            "simulatedBudget", "resources", "transferCents", "reassessAtSimulatedDate")}
                                          for k, v in a.items()},
                         "zeroEffectTargetedAllocationCents": adverse["alternatives"]["targeted"]["additionalAllocationCents"],
                         "zeroEffectNoCompletion": all(x["additionalCompleted"] == 0 for x in
                             adverse["alternatives"]["targeted"]["programRecovery"].values())}
    body = {"schemaVersion": "bounded-service-recovery-execution-v1",
            "classification": p["classification"], "originalRecordIds": ids,
            "addedRecordIds": [obj["id"]], "privateRecordCount": len(ids)+1,
            "period": p["period"], "cutoff": p["cutoff"], "worlds": worlds,
            "simulatedAlternativeDecisionAdopted": True, "canonicalAdoption": False,
            "canonicalReplayPassed": True, "atomicAppendVerified": True,
            "databaseReopenedBeforeAndAfterExecution": True, "duplicateNoOpVerified": True,
            "externalIndependentReviewClaimed": False, "privateDatabaseExported": False,
            "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "collectionAuthorized": False, "publicationAllowed": False,
            "empiricalModelValidated": False, "scheduledCycleExecutionEstablished": False}
    need(state.identity(body) == RESULT, "Authenticated recovery result replay mismatch")
    public = {"schemaVersion": "public-service-recovery-v1", "classification": p["classification"],
              "availableByDate": "2026-12-10", "evidenceCutoff": p["cutoff"], "period": p["period"],
              "baselinePairId": progression.PAIR, "resultId": RESULT, "workflowRunId": "48643631148",
              "sourceCommit": "98cefa506bf5d79636c27d4189c07fc8c419581b",
              "receiptSha256": "58fc4529f5f2826bf2b145d589aa3c64917211be0e4ea8f792832a956e2358b9",
              "worlds": summary, "floorBp": 5000, "timeCap": 20,
              "simulatedAlternativeDecisionAdopted": True, "canonicalAdoption": False,
              "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
              "collectionAuthorized": False, "privateHistoryPublished": False, "rawReceiptPublished": False,
              "empiricalModelValidated": False, "scheduledCycleExecutionEstablished": False,
              "externalIndependentReviewClaimed": False}
    return {**public, "projectionId": state.identity(public)}
