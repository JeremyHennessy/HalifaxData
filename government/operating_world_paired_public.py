"""Replay the exact retained paired execution receipt; no private DB export or writes."""
import json
from government import city_state as state, operating_world as world, population_evidence
from government import operating_world_successor_public as linked
from government import operating_world_paired_successor as pair
from government import operating_world_paired_execution as execution

PATH = "government/evidence/paired-government-20261203/result.json"
BLOB = "6ed411b50842eb3e327a6e06eac6a8c1ecd3238c"
SHA256 = "f9681ae312ea6225a4e46080f033fe60e55602242d7e21b7aa9fe36357b43a4e"
RESULT = "14ee1ce969163ac6936e4d895f79e50e0402e4957637a8fd42fc4b0f73eb8022"
PAIR = "5b0e4dd69d22ce8821d7a6460bb3ce84267935139a234f121503a3645ded87df"
need = state.require


def receipt(root=state.ROOT):
    raw = population_evidence.read(root, PATH, 32000)
    need(len(raw) == 5646 and state.git_blob_hash(raw) == BLOB and state.digest(raw) == SHA256,
         "Paired receipt byte identity mismatch")
    report = json.loads(raw)
    r = report["result"]
    need(world.encode(report) == raw and report["resultId"] == state.identity(r) == RESULT
         and r["pairId"] == PAIR and report["sourceCommit"] == "b44358c7b6a39c216c5967e3d45f73602b954f07"
         and report["workflowRunId"] == "47160180265" and report["event"] == "pull_request"
         and report["startedAt"] <= report["finishedAt"]
         and report["finishedAt"][:10] == pair.CUTOFF, "Paired receipt execution identity mismatch")
    need(r["schemaVersion"] == execution.VERSION and r["classification"] == execution.CLASSIFICATION
         and r["sourceResultId"] == linked.RESULT and r["period"] == pair.PERIOD
         and r["evidenceCutoff"] == pair.CUTOFF and r["privateRecordCount"] == 15
         and r["actualOutcomes"] is None and r["actualLedgerPostings"] == []
         and all(r[k] is False for k in ("collectionAuthorized", "realWorldActionAllowed", "empiricalModelValidated",
                  "privateDatabaseExported", "originalPrivateEventChainReproduced", "scheduledCycleExecutionEstablished"))
         and all(r[k] is True for k in ("canonicalReplayPassed", "atomicPairAppendVerified",
                 "databaseReopenedBeforeAndAfterExecution", "duplicateNoOpVerified")), "Paired receipt boundary mismatch")
    return report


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
              "resources", "programs", "audit", "reassessAtSimulatedDate", "limitations")
    alternatives = {}
    for name, a in p["alternatives"].items():
        selection = a["selection"]
        alternatives[name] = {**{k:a[k] for k in ("portfoliosEvaluated", "eligiblePortfolios", "feasibleSelection", "selected", "rationale")},
                              **{k:selection[k] for k in ("allocatedCents", "reservedCents", "housingCompletions", "weightedAttainment",
                                                        "minimumPositiveNeedAttainmentBp", "unservedPositiveNeedDomains")}}
    return {"periodId":obj["id"], **{k:p[k] for k in fields}, "alternatives":alternatives,
            "registeredAssumptions":p["assumptions"]["configuration"]}



def canonical_records(root=state.ROOT):
    report = receipt(root)
    r = report["result"]
    expected, previous = linked.canonical_records(root)
    need(len(expected) == 14 and [obj["id"] for _, obj in expected] == r["originalRecordIds"]
         and previous["resultId"] == r["sourceResultId"], "Paired history prefix mismatch")
    prior = {obj["id"]: obj for kind, obj in expected if kind == "proposal"}
    wrapper = next(obj for kind, obj in expected if kind == "snapshot" and obj["id"] == r["snapshotId"])
    agenda = prior[r["agendaId"]]
    parents = {mode: prior[terminal] for mode, terminal in pair.TERMINALS.items()}
    obj = pair.evaluate(wrapper, parents, agenda["proposal"]["assumptions"], root=root)
    pair.require_prior_records(obj["proposal"], prior)
    summary = execution.summarize(obj)
    need(obj["id"] == PAIR and summary == {k:r[k] for k in summary}, "Paired semantic replay mismatch")
    details = {mode: {**period_detail(row), "pairedRecordId": obj["id"]}
               for mode, row in obj["proposal"]["worlds"].items()}
    body = {"schemaVersion":"public-paired-government-v1", "availableByDate":pair.CUTOFF,
            "result":r, "resultId":RESULT, "receiptSha256":SHA256,
            "execution":{k:report[k] for k in ("sourceCommit","workflowRunId","event","startedAt","finishedAt")},
            "periodDetails":details,"periodSemanticReplayPassed":True,"privateHistoryPublished":False}
    return expected + [("proposal", obj)], previous, {**body,"projectionId":state.identity(body)}


def public_projection(root=state.ROOT):
    return canonical_records(root)[2]
