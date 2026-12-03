"""Validate and replay retained linked synthetic continuation without private DB writes."""
import json
from government import city_state as state, operating_world as world, operating_world_recovery as recovery, operating_world_matched_public as matched, operating_world_successor as successor, operating_agenda, census_housing_hold, population_evidence

PATH = "government/evidence/linked-government-20261203/result.json"
BLOB = "23498b61a7532f97f5a031fd6affcf176c2d6d91"
SHA256 = "12d3d929628099af7e8c73d35388c7e4f0a9384e98fe205fbfa8c1a08a5b7de9"
RESULT = "b3e76775a5a270b79f126520d9b0e76cbf237f3f82222b3e92f49be88254538a"
CUTOFF = "2026-12-03"
need = state.require

def period_detail(obj):
    """Public-safe details from the exact semantically replayed successor record."""
    p = obj["proposal"]
    need(p["actualOutcomes"] is None and p["actualLedgerPostings"] == []
         and not any(p[k] for k in ("realWorldActionAllowed", "collectionAuthorized", "empiricalModelValidated"))
         and p["actualEvidenceGates"]["actualPolicyEligible"] is False
         and p["decision"]["actualDecisionAdopted"] is False,
         "Linked detailed record authority boundary")
    fields = ("period", "priorPeriodId", "cutoff", "window", "mode", "snapshotId", "agendaId", "contextIds",
              "evidenceCoverage", "censusHoldJournalHead", "actualEvidenceGates", "priorClosingState", "openingState",
              "exogenousChanges", "closingState", "objectives", "decision", "simulatedBudget", "simulatedLedger",
              "resources", "programs", "audit", "reassessAtSimulatedDate", "limitations", "originCampaignId", "originTerminalId")
    alternatives = {}
    for name, a in p["alternatives"].items():
        selection = a["selection"]
        alternatives[name] = {**{k:a[k] for k in ("portfoliosEvaluated", "eligiblePortfolios", "feasibleSelection", "selected", "rationale")},
                              **{k:selection[k] for k in ("allocatedCents", "reservedCents", "housingCompletions", "weightedAttainment",
                                                        "minimumPositiveNeedAttainmentBp", "unservedPositiveNeedDomains")}}
    return {"periodId":obj["id"], **{k:p[k] for k in fields}, "alternatives":alternatives,
            "registeredAssumptions":p["assumptions"]["configuration"]}


def canonical_records(root=state.ROOT):
    """Return the exact executed canonical sequence and verified public projection."""
    raw = population_evidence.read(root, PATH, 32000)
    need(len(raw) == 5065 and state.git_blob_hash(raw) == BLOB and state.digest(raw) == SHA256, "Linked receipt byte identity mismatch")
    report = json.loads(raw)
    r = report["result"]
    need(world.encode(report) == raw and report["resultId"] == state.identity(r) == RESULT
         and report["sourceCommit"] == "79e350a2c726402bcce9d38f275a9a2c9aa18b80"
         and report["workflowRunId"] == "47069534816" and report["event"] == "pull_request",
         "Linked receipt execution identity mismatch")
    need(r["schemaVersion"] == "linked-government-execution-v1"
         and r["classification"] == "executed_bounded_linked_synthetic_continuation"
         and r["evidenceCutoff"] == CUTOFF and r["privateRecordCount"] == 14
         and r["actualOutcomes"] is None and r["actualLedgerPostings"] == []
         and all(r[k] is False for k in ("collectionAuthorized", "empiricalModelValidated", "privateDatabaseExported", "realWorldActionAllowed", "scheduledCycleExecutionEstablished"))
         and all(r[k] is True for k in ("canonicalReplayPassed", "databaseReopenedBetweenPeriods", "duplicateNoOpVerified")),
         "Linked synthetic boundary mismatch")
    m = matched.public_projection(root)
    need(r["matchedResultId"] == m["resultId"] and r["originalRecordIds"] == m["result"]["originalRealisticRecordIds"] + [x["integratedPeriodId"] for x in m["result"]["periods"]], "Linked original prefix mismatch")
    expected, projection = recovery.canonical_records(root)
    originals = [obj for kind, obj in expected if kind == "proposal" and obj["proposal"]["schemaVersion"] == world.VERSION]
    cfg = json.loads(state.canonical(projection["registeredAssumptions"]))
    cfg["mode"] = cfg["coreProfile"]["mode"] = "integrated"
    cfg, _, _ = world.configuration(cfg, root)
    wrapper = state.snapshot(root, projection["evidenceCutoff"])
    previous = None
    for i, real in enumerate(originals, 1):
        p = real["proposal"]
        previous = world.evaluate(wrapper, config=cfg, agenda_assumptions=p["assumptions"]["agenda"], include_census_hold=p["assumptions"]["includeCensusHold"], period=i, previous_id=previous["id"] if previous else None, previous_closing=previous["proposal"]["closingState"] if previous else None, root=root)
        need(previous["id"] == m["result"]["periods"][i-1]["integratedPeriodId"], "Integrated record replay mismatch")
        expected.append(("proposal", previous))
    need([obj["id"] for _, obj in expected] == r["originalRecordIds"], "Exact original matched prefix mismatch")
    parents = {"realistic": originals[-1], "integrated": previous}
    prior = {obj["id"]: obj for kind, obj in expected if kind == "proposal"}
    prior[previous["id"]] = previous
    wrapper, agenda = operating_agenda.at_cutoff(root, CUTOFF)
    prior[agenda["id"]] = agenda
    need(wrapper["id"] not in {obj["id"] for _, obj in expected} and agenda["id"] not in {obj["id"] for _, obj in expected}, "Linked snapshot/agenda must extend prefix")
    expected.extend([("snapshot", wrapper), ("proposal", agenda)])
    need([x["period"] for x in r["periods"]] == [4, 5], "Linked period coverage mismatch")
    details = []
    for row in r["periods"]:
        detail = {"period": row["period"]}
        for mode, parent in parents.items():
            obj = successor.evaluate(wrapper, configuration=successor.next_config(parent), agenda=agenda["proposal"]["assumptions"], include_census_hold=census_housing_hold.hold(root)["availableByDate"] <= CUTOFF, period=row["period"], previous_id=parent["id"], previous_closing=parent["proposal"]["closingState"], root=root)
            p = obj["proposal"]
            successor.require_prior_records(p, prior)
            need(row[mode] == {"recordId": obj["id"], "priorPeriodId": parent["id"], "window": p["window"], "openingState": p["priorClosingState"], "closingState": p["closingState"], "budget": p["simulatedBudget"]}, "Linked period semantic replay mismatch")
            detail[mode] = period_detail(obj)
            expected.append(("proposal", obj))
            prior[obj["id"]] = obj
            parents[mode] = obj
        need(row["realistic"]["window"] == row["integrated"]["window"], "Linked matched window mismatch")
        details.append(detail)
    body = {"schemaVersion": "public-linked-government-v2", "periodDetails": details, "availableByDate": CUTOFF, "result": r, "resultId": RESULT, "receiptSha256": SHA256, "execution": {k: report[k] for k in ("sourceCommit", "workflowRunId", "event", "startedAt", "finishedAt")}, "periodSemanticReplayPassed": True}
    need(len(expected) == r["privateRecordCount"] == 14 and len({obj["id"] for _, obj in expected}) == len(expected), "Exact linked private record coverage mismatch")
    return expected, {**body, "projectionId": state.identity(body)}


def public_projection(root=state.ROOT):
    return canonical_records(root)[1]
