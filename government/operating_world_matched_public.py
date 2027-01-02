"""Verify the retained matched execution receipt without rewriting the original archive."""
import json
from government import city_state as state, operating_world as world
from government import operating_world_recovery as recovery, population_evidence

PATH = "government/evidence/matched-authority-20261203/result.json"
BLOB = "dbdec2ea23395bb9cae1c5a30d8674f9f1251526"
SHA256 = "f460e583328d78e42da653c4a4d092f1bc18e384da745da043ef70388ccc318c"
RESULT = "2d9abf701e9ab64ec890ed3e1efbd9f1b1063c81da3ca463d9f2f24695f50946"
COMMIT = "70410a4859b0fd806bcbec9b2bca2131edb30917"
RUN = "47030495350"


def canonical_records(root=state.ROOT):
    """Return exact matched records and both verified projections from one replay."""
    raw = population_evidence.read(root, PATH, 32000)
    need = state.require
    need(len(raw) == 5103 and state.git_blob_hash(raw) == BLOB and state.digest(raw) == SHA256,
         "Matched execution receipt byte identity mismatch")
    report = json.loads(raw)
    result = report["result"]
    need(world.encode(report) == raw and state.identity(result) == report["resultId"] == RESULT
         and report["sourceCommit"] == COMMIT and report["workflowRunId"] == RUN
         and report["event"] == "pull_request"
         and report["startedAt"] == "2026-12-03T03:49:04.267418+00:00"
         and report["finishedAt"] == "2026-12-03T03:50:00.840311+00:00",
         "Matched receipt execution binding mismatch")
    need(result["schemaVersion"] == "matched-authority-execution-v1"
         and result["classification"] == "executed_bounded_matched_synthetic_authority_experiment"
         and result["actualOutcomes"] is None and result["actualLedgerPostings"] == []
         and all(result[k] is False for k in ("collectionAuthorized", "empiricalModelValidated",
             "privateDatabaseExported", "realWorldActionAllowed", "scheduledCycleExecutionEstablished"))
         and all(result[k] is True for k in ("canonicalReplayPassed",
             "databaseReopenedBetweenPeriods", "duplicateNoOpVerified"))
         and result["privateRecordCount"] == 8 and len(result["periods"]) == 3,
         "Matched receipt boundary mismatch")
    expected, projection = recovery.canonical_records(root)
    need(result["originalRealisticRecordIds"] == [obj["id"] for _, obj in expected]
         and result["sourceArchiveCommit"] == projection["archiveCommit"]
         and result["sourceProjectionId"] == projection["projectionId"]
         and result["evidenceCutoff"] == projection["evidenceCutoff"]
         and result["realisticCampaignId"] == projection["campaignId"],
         "Matched realistic archive identity mismatch")
    cfg = json.loads(state.canonical(projection["registeredAssumptions"]))
    need(cfg["mode"] == cfg["coreProfile"]["mode"] == "realistic", "Realistic genesis required")
    cfg["mode"] = cfg["coreProfile"]["mode"] = "integrated"
    cfg, _, _ = world.configuration(cfg, root)
    need(result["integratedCampaignId"] == state.identity(cfg)
         and result["integratedCampaignId"] != result["realisticCampaignId"], "Alternative configuration mismatch")
    original = [obj for kind, obj in expected if kind == "proposal" and
                obj["proposal"]["schemaVersion"] == world.VERSION]
    need(len(original) == 3, "Three original periods required")
    wrapper = state.snapshot(root, projection["evidenceCutoff"])
    previous = None
    for i, (real, matched) in enumerate(zip(original, result["periods"]), 1):
        p = real["proposal"]
        alt = world.evaluate(wrapper, config=cfg, agenda_assumptions=p["assumptions"]["agenda"],
                             include_census_hold=p["assumptions"]["includeCensusHold"],
                             period=i, previous_id=previous["id"] if previous else None,
                             previous_closing=previous["proposal"]["closingState"] if previous else None,
                             root=root)
        a = alt["proposal"]
        need(a["actualOutcomes"] is None and a["actualLedgerPostings"] == []
             and a["realWorldActionAllowed"] is False and a["window"] == p["window"]
             and a["snapshotId"] == p["snapshotId"] and a["agendaId"] == p["agendaId"],
             "Matched alternative replay boundary")
        need(matched == {"period": i, "window": p["window"],
                         "realisticPeriodId": real["id"], "integratedPeriodId": alt["id"],
                         "realisticClosingState": p["closingState"], "integratedClosingState": a["closingState"],
                         "realisticSimulatedBudget": p["simulatedBudget"], "integratedSimulatedBudget": a["simulatedBudget"]},
             "Matched receipt semantic replay mismatch")
        previous = alt
        expected.append(("proposal", alt))
    need(len(expected) == result["privateRecordCount"] == 8
         and len({obj["id"] for _, obj in expected}) == 8,
         "Exact matched private record coverage mismatch")
    body = {"schemaVersion": "public-matched-authority-v1", "availableByDate": "2026-12-03",
            "result": result, "resultId": RESULT, "receiptSha256": SHA256,
            "execution": {k: report[k] for k in ("sourceCommit", "workflowRunId", "event", "startedAt", "finishedAt")},
            "periodSemanticReplayPassed": True}
    return expected, projection, {**body, "projectionId": state.identity(body)}


def public_projection(root=state.ROOT):
    return canonical_records(root)[2]
