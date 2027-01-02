"""Allowlisted derived summary of the exact executed private fixture; not raw receipt publication."""
import json
from government import city_state as state

PROJECTION = "bc71df245031402ec274624fe28bbde68a088480f668c7059144b026165c3601"
POLICIES = ("none", "fixed", "isolate")
DOMAINS = ("culture", "economy", "environment", "planning", "wellbeing")
MODES = ("realistic", "integrated")
# This transformed result is bound to the exact test log, not a private
# proposal, input tape, database export, or new canonical period.
_BODY = "{\"actualDecisionAdopted\":false,\"actualOutcomes\":null,\"availableByDate\":\"2026-12-11\",\"baselineRecoveryResultId\":\"31feb96109e0cd31ed03dc530f3f15fdaac4345f5c24abd238a21b5025193807\",\"canonicalAdoption\":false,\"classification\":\"bounded_derived_synthetic_test_summary_not_canonical_adoption\",\"collectionAuthorized\":false,\"empiricalModelValidated\":false,\"externalIndependentReviewClaimed\":false,\"period\":7,\"privateHistoryPublished\":false,\"rawReceiptPublished\":false,\"realWorldActionAllowed\":false,\"receiptId\":\"3ee9db3da0db6c5f97257f1be1e3f7a2b4fa96269cbdfa3fbefd8c03bc0ca13c\",\"scheduledCycleExecutionEstablished\":false,\"schemaVersion\":\"public-coordinated-recovery-test-v1\",\"sourceCommit\":\"b8300af38f2c740bf5662da5bc2781a4afa08eb8\",\"summary\":{\"baselineRecoveryRecordId\":\"d84a0daa1c1f0a0ccbb9e0c490f9867452b95b3bea623ba051404aba28e86215\",\"evidenceCutoff\":\"2026-12-03\",\"reassessmentRecordId\":\"5b7686717256b1e0df887731b9d1612e9284b2202ff0ce675b83a190e5a47e8b\",\"recordCount\":19,\"scheduleRecordId\":\"28d2b012415fc71b3b19dd2f013e373da6388f21b8f16baabaacf6645db9ba0f\",\"worlds\":{\"integrated\":{\"alternatives\":[{\"adverseAllocationCents\":0,\"adverseCapacityVerified\":true,\"declaredAllocationCents\":0,\"declaredCapacityVerified\":true,\"policy\":\"none\"},{\"adverseAllocationCents\":1100000,\"adverseCapacityVerified\":false,\"declaredAllocationCents\":5700000,\"declaredCapacityVerified\":true,\"policy\":\"fixed\"},{\"adverseAllocationCents\":850000,\"adverseCapacityVerified\":false,\"declaredAllocationCents\":2850000,\"declaredCapacityVerified\":true,\"policy\":\"isolate\"}],\"programs\":[{\"adverse\":[0,1,0],\"adversePending\":1,\"declared\":[0,2,1],\"program\":\"culture\",\"reassessed\":1,\"reassessedPending\":0},{\"adverse\":[0,1,1],\"adversePending\":0,\"declared\":[0,2,1],\"program\":\"economy\",\"reassessed\":1,\"reassessedPending\":0},{\"adverse\":[0,2,1],\"adversePending\":0,\"declared\":[0,2,1],\"program\":\"environment\",\"reassessed\":1,\"reassessedPending\":0},{\"adverse\":[0,0,0],\"adversePending\":0,\"declared\":[0,2,1],\"program\":\"planning\",\"reassessed\":0,\"reassessedPending\":0},{\"adverse\":[0,0,1],\"adversePending\":0,\"declared\":[0,2,1],\"program\":\"wellbeing\",\"reassessed\":1,\"reassessedPending\":0}],\"selectedPolicy\":\"isolate\",\"settlement\":{\"fromTick\":12,\"holdingViolationTicks\":0,\"newAllocationCents\":0,\"newLaunches\":0,\"priorHoldingViolationTicks\":0,\"throughTick\":15}},\"realistic\":{\"alternatives\":[{\"adverseAllocationCents\":0,\"adverseCapacityVerified\":true,\"declaredAllocationCents\":0,\"declaredCapacityVerified\":true,\"policy\":\"none\"},{\"adverseAllocationCents\":1100000,\"adverseCapacityVerified\":false,\"declaredAllocationCents\":5700000,\"declaredCapacityVerified\":true,\"policy\":\"fixed\"},{\"adverseAllocationCents\":850000,\"adverseCapacityVerified\":false,\"declaredAllocationCents\":2850000,\"declaredCapacityVerified\":true,\"policy\":\"isolate\"}],\"programs\":[{\"adverse\":[0,1,0],\"adversePending\":1,\"declared\":[0,2,1],\"program\":\"culture\",\"reassessed\":1,\"reassessedPending\":0},{\"adverse\":[0,1,1],\"adversePending\":0,\"declared\":[0,2,1],\"program\":\"economy\",\"reassessed\":1,\"reassessedPending\":0},{\"adverse\":[0,2,1],\"adversePending\":0,\"declared\":[0,2,1],\"program\":\"environment\",\"reassessed\":1,\"reassessedPending\":0},{\"adverse\":[0,0,0],\"adversePending\":0,\"declared\":[0,2,1],\"program\":\"planning\",\"reassessed\":0,\"reassessedPending\":0},{\"adverse\":[0,0,1],\"adversePending\":0,\"declared\":[0,2,1],\"program\":\"wellbeing\",\"reassessed\":1,\"reassessedPending\":0}],\"selectedPolicy\":\"isolate\",\"settlement\":{\"fromTick\":12,\"holdingViolationTicks\":0,\"newAllocationCents\":0,\"newLaunches\":0,\"priorHoldingViolationTicks\":0,\"throughTick\":15}}}},\"testJobId\":\"150141284073\",\"workflowRunId\":\"48829938135\"}"


def summary_from_receipt(receipt):
    b = receipt["body"]
    state.require(receipt["receiptId"] == state.identity(b)
                  and b["schemaVersion"] == "bounded-coordinated-test-receipt-v1"
                  and b["classification"] == "isolated_synthetic_execution_test_not_canonical_adoption"
                  and b["appendReopenAndDuplicateNoOpTested"] is True
                  and b["actualOutcomes"] is None
                  and all(b[k] is False for k in ("canonicalAdoption", "actualDecisionAdopted",
                          "realWorldActionAllowed", "empiricalModelValidated",
                          "privateHistoryPublished", "publicationAllowed")),
                  "Unsafe coordinated test receipt")
    summary = {k: b[k] for k in ("scheduleRecordId", "reassessmentRecordId",
               "baselineRecoveryRecordId", "recordCount", "evidenceCutoff")}
    state.require(set(b["worlds"]) == set(MODES), "Coordinated jurisdictions mismatch")
    worlds = {}
    for mode in MODES:
        w = b["worlds"][mode]
        declared, adverse, settled = w["declaredAlternatives"], w["stressAlternatives"], w["reassessment"]
        policy = w["selectedPolicy"]
        state.require(set(declared) == set(adverse) == set(POLICIES)
                      and policy in POLICIES, "Coordinated alternatives mismatch")
        worlds[mode] = {
            "selectedPolicy": policy,
            "alternatives": [{"policy": p,
                "declaredAllocationCents": declared[p]["additionalAllocationCents"],
                "adverseAllocationCents": adverse[p]["additionalAllocationCents"],
                "declaredCapacityVerified": declared[p]["inFlightCapacityVerified"],
                "adverseCapacityVerified": adverse[p]["inFlightCapacityVerified"]} for p in POLICIES],
            "programs": [{"program": d,
                "declared": [declared[p]["programs"][d]["completed"] for p in POLICIES],
                "adverse": [adverse[p]["programs"][d]["completed"] for p in POLICIES],
                "adversePending": adverse[policy]["programs"][d]["pending"],
                "reassessed": settled["programs"][d]["completed"],
                "reassessedPending": settled["programs"][d]["pending"]} for d in DOMAINS],
            "settlement": {k: settled[k] for k in ("fromTick", "throughTick", "newAllocationCents",
                           "newLaunches", "holdingViolationTicks", "priorHoldingViolationTicks")}}
    summary["worlds"] = worlds
    return summary


def public_projection(recovery):
    body = json.loads(_BODY)
    state.require(state.identity(body) == PROJECTION
                  and recovery["resultId"] == body["baselineRecoveryResultId"]
                  and recovery["period"] == body["period"]
                  and recovery["evidenceCutoff"] == body["summary"]["evidenceCutoff"],
                  "Exact coordinated summary and retained recovery required")
    return {**body, "projectionId": PROJECTION}
