"""Replay an authenticated feedback experiment into a bounded public aggregate.

The immutable private receipt and original event history are never published.
Execution flags refer to the separately authenticated experiment, not this replay.
"""
from government import city_state as state
from government import operating_world_progression_public as progression
from government import operating_world_transit_reassessment as alternative
from government import operating_world_transit_public as authenticated
from government import operating_world_transit_feedback as feedback
from government import operating_world_transit_feedback_execution as execution

RESULT = "87743d4074437eea9ac9b3569643c5dba9d88e18d89b984568c001f35ddbf877"
RECORD = "b27752def0322285000077b7b84286e0733ebf6298eec85a8930e18571a253c1"
PROJECTION = "b7571bf1f35b77a6ec61c89c8700b943e27af36b1d176a7b44374e1a06f0b29d"
RECEIPT_SHA = "2e7d89a7ca01de1f25f3a0dc44fecebbc467c14dddf8bd6fb66ea1c24d5f3937"
ARCHIVE_SHA = "05b838d35c02dcf3235a411d8b9c5f51a3dd88b7f5c554a212aef2918f6a0898"
EXECUTION = {"sourceCommit":"c51746f7d79960b27746abb3bf6b92509d4a8a6e",
             "candidateHead":"5d8bb79e705d0031f83439aeac4cca9923969edf",
             "workflowRunId":"48528765994",
             "finishedAt":"2026-12-10T10:49:53.338262+00:00"}
CLASSIFICATION = "executed_synthetic_feedback_alternative_not_new_period"
need = state.require


def public_projection(root=state.ROOT, *, expected=None):
    if expected is None:
        expected, _, _ = progression.canonical_records(root)
    ids = [obj["id"] for _, obj in expected]
    need(len(ids) == len(set(ids)) == 16 and ids[-1] == progression.PAIR,
         "Exact feedback prefix required")
    baseline = expected[-1][1]
    wrapper = next(obj for kind,obj in expected if kind == "snapshot"
                   and obj["id"] == baseline["proposal"]["snapshotId"])
    prior = alternative.evaluate(wrapper, baseline)
    need(prior["id"] == authenticated.RECORD, "Exact executed transit alternative required")
    obj = feedback.evaluate(wrapper, baseline, prior)
    p = obj["proposal"]
    need(obj["id"] == RECORD and p["publicationAllowed"] is False,
         "Exact executed private feedback required")
    worlds = {}
    aggregate = {}
    for mode in alternative.MODES:
        registered = p["worlds"][mode]
        challenge = execution.challenge(prior["proposal"]["worlds"][mode], registered)
        primary = {k:v for k,v in registered["primary"].items() if k != "events"}
        fixed = len(registered["fixedPrograms"])
        worlds[mode] = {"primary":primary,"scenarioCount":registered["scenarioCount"],
                        "scenarioSetId":registered["scenarioSetId"],
                        "fixedProgramCount":fixed,"challenge":challenge}
        aggregate[mode] = {"primary":{k:primary[k] for k in ("observation","decision","result")},
                           "scenarioCount":registered["scenarioCount"],"fixedProgramCount":fixed,
                           "challengeCounts":challenge["counts"],"challengeGridStepBp":challenge["gridStepBp"],
                           "adverseExample":challenge["avoidableFailureRows"][0]}
    result = {"schemaVersion":"bounded-transit-feedback-execution-v1",
              "classification":CLASSIFICATION,"originalRecordIds":ids+[authenticated.RECORD],
              "addedRecordIds":[obj["id"]],"privateRecordCount":18,"baselinePairId":progression.PAIR,
              "executedAlternativeId":authenticated.RECORD,"snapshotId":p["snapshotId"],
              "cutoff":p["cutoff"],"period":p["period"],"worlds":worlds,
              "canonicalReplayPassed":True,"atomicAppendVerified":True,
              "databaseReopenedBeforeAndAfterExecution":True,"duplicateNoOpVerified":True,
              "externalIndependentReviewClaimed":False,"privateDatabaseExported":False,
              "actualOutcomes":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,
              "collectionAuthorized":False,"publicationAllowed":False,"empiricalModelValidated":False,
              "scheduledCycleExecutionEstablished":False}
    need(state.identity(result) == RESULT, "Authenticated feedback result replay mismatch")
    body = {"schemaVersion":"public-transit-feedback-v1","classification":CLASSIFICATION,
            "availableByDate":"2026-12-10","evidenceCutoff":p["cutoff"],"period":p["period"],
            "baselinePairId":progression.PAIR,"executedAlternativeId":authenticated.RECORD,
            "feedbackRecordId":RECORD,"resultId":RESULT,"receiptSha256":RECEIPT_SHA,
            "archiveSha256":ARCHIVE_SHA,"execution":EXECUTION,"worlds":aggregate,
            "actualOutcomes":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,
            "empiricalModelValidated":False,"privateHistoryPublished":False,"rawReceiptPublished":False,
            "collectionAuthorized":False,"scheduledCycleExecutionEstablished":False,
            "externalIndependentReviewClaimed":False}
    need(state.identity(body) == PROJECTION, "Feedback aggregate projection mismatch")
    return {**body,"projectionId":PROJECTION}
