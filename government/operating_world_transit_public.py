"""Replay a verified executed alternative into a separate public aggregate.

Never publish the raw receipt or private history. The source experiment's
publicationAllowed=False remains unchanged. Historical execution flags are
bound to the authenticated result, not a new execution claim.
"""
from government import city_state as state, operating_world_progression_public as progression
from government import operating_world_transit_reassessment as reassessment

AVAILABLE = "2026-12-10"
RESULT = "b65c876fd9b8e3171f7f38c65314f86130ece961d3fe38a36cc847f2b98e189b"
RECORD = "41cd9164bc4a8575da4807d6e0817cd9e5e026023df187c55b7eb95ea28ab212"
RECEIPT_SHA = "ef9280572dcc814e2c331de60086565ea76ecaf20f083b2a28e9bd697333f37c"
ARCHIVE_SHA = "43406939464cb3ab8fc51aa051ff75f1efd7c8489b0641c06af8b49cff35e251"
PROJECTION = "298b69879e55a87d2160325fee0433d690e1f47ff64d782a48fd78134f4c300c"
EXECUTION = {"sourceCommit": "1f9fbb7ef55c5f9fa1075e5d51aef27779c92f55",
             "candidateHead": "5823ffedf4ce00645d52d594637fa68c6da450bb",
             "workflowRunId": "48451695877",
             "finishedAt": "2026-12-10T01:52:22.466358+00:00"}
CLASSIFICATION = "executed_synthetic_alternative_not_actual_policy_or_new_period"
FIELDS = ("baselineRecordId", "alternatives", "targetOnTime", "denominator",
          "nominalRealizationBp", "stressRealizationBp", "simulatedBudget",
          "resources", "sensitivity", "decision", "reassessAtSimulatedDate", "limitations")
need = state.require


def public_projection(root=state.ROOT, *, expected=None):
    if expected is None:
        expected, _, _ = progression.canonical_records(root)
    ids = [obj["id"] for _, obj in expected]
    need(len(ids) == len(set(ids)) == 16 and ids[-1] == progression.PAIR,
         "Exact transit counterfactual prefix required")
    baseline = expected[-1][1]
    wrapper = next(obj for kind, obj in expected if kind == "snapshot"
                   and obj["id"] == baseline["proposal"]["snapshotId"])
    obj = reassessment.evaluate(wrapper, baseline)
    p = obj["proposal"]
    need(obj["id"] == RECORD and p["publicationAllowed"] is False,
         "Exact executed transit alternative and private execution boundary required")
    worlds = {mode: {k: p["worlds"][mode][k] for k in FIELDS}
              for mode in reassessment.MODES}
    result = {"schemaVersion": "bounded-transit-counterfactual-execution-v1",
              "classification": CLASSIFICATION, "originalRecordIds": ids,
              "addedRecordIds": [obj["id"]], "privateRecordCount": 17,
              "baselinePairId": progression.PAIR, "snapshotId": p["snapshotId"],
              "cutoff": p["cutoff"], "period": p["period"], "worlds": worlds,
              "canonicalReplayPassed": True, "atomicAppendVerified": True,
              "databaseReopenedBeforeAndAfterExecution": True, "duplicateNoOpVerified": True,
              "closedFormChallengePassed": True, "externalIndependentReviewClaimed": False,
              "privateDatabaseExported": False, "originalPrivateEventChainReproduced": False,
              "actualOutcomes": None, "actualLedgerPostings": [], "realWorldActionAllowed": False,
              "collectionAuthorized": False, "publicationAllowed": False,
              "empiricalModelValidated": False, "scheduledCycleExecutionEstablished": False}
    need(state.identity(result) == RESULT, "Authenticated transit result replay mismatch")
    body = {"schemaVersion": "public-transit-counterfactual-v1",
            "classification": CLASSIFICATION, "availableByDate": AVAILABLE,
            "evidenceCutoff": p["cutoff"], "period": p["period"],
            "baselinePairId": progression.PAIR, "alternativeRecordId": RECORD,
            "resultId": RESULT, "receiptSha256": RECEIPT_SHA, "archiveSha256": ARCHIVE_SHA,
            "execution": EXECUTION, "worlds": worlds, "actualOutcomes": None,
            "actualLedgerPostings": [], "realWorldActionAllowed": False,
            "empiricalModelValidated": False, "privateHistoryPublished": False,
            "rawReceiptPublished": False, "collectionAuthorized": False,
            "scheduledCycleExecutionEstablished": False, "externalIndependentReviewClaimed": False}
    need(state.identity(body) == PROJECTION, "Transit aggregate projection mismatch")
    return {**body, "projectionId": PROJECTION}
