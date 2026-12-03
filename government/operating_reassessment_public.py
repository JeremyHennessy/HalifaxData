"""Pinned observed candidate reassessment, not a new or scheduled policy decision."""
import json
from government import city_state as state, population_evidence, operating_world as world
from government import operating_world_progression_public as progression
from government import evidence_checkpoint_public as archive, evidence_checkpoint_journal as journal

PATH="government/evidence/operating-reassessment-20261203/20261203T202628Z.json"
BLOB="27c948867f1a531ea6f9c9e8e58a9d2ebc62cf12"
SHA256="36c4ef27a9b5c417fdb3fcdd63dc5ec46057fe2151e9eb0bf6dcf4f3854b4c9b"
REVIEW="44499e4c3d2f3426ddd0c7dd3cf154a9c8fb2be0d92a75373463c1f5b3baa64a"
SOURCE="9d542bd320870ce44d4f1219c1fdbb0b58094d7f"
TREE="bba0b6103a312804c17ec833856157bde1ac774f"
RUN="47195719934"
ARTIFACT="15770183431"
ZIP_SHA256="7bf51c0930f189a475c7f3830e493a7b35105bf3bb63a3ab918b37d185c43ded"
AVAILABLE="2026-12-03"
OBSERVED="2026-12-03T20:26:28.642550+00:00"
need=state.require

def receipt(root=state.ROOT):
    raw=population_evidence.read(root,PATH,32000)
    need(len(raw)==4681 and state.git_blob_hash(raw)==BLOB and state.digest(raw)==SHA256,"Exact reassessment receipt bytes required")
    r=json.loads(raw)
    p=r["review"]["body"]
    need(raw==world.encode(r) and r["review"]["reviewId"]==state.identity(p)==REVIEW
         and r["sourceCommit"]==SOURCE and r["workflowRunId"]==RUN and r["workflowEvent"]=="pull_request"
         and p["observedAt"]==OBSERVED and p["cutoff"]==AVAILABLE
         and p["schemaVersion"]=="operating-cycle-reassessment-v1"
         and p["classification"]=="read_only_reassessment_not_policy_adoption_or_source_acquisition","Reassessment execution identity mismatch")
    need(p["parent"]["pairId"]==progression.PAIR and p["parent"]["resultId"]==progression.RESULT
         and p["parent"]["receiptSha256"]==progression.SHA256 and p["parent"]["period"]==7
         and p["parent"]["canonicalRecordCount"]==16 and p["nextExplicitPeriod"]==8,"Reassessment parent mismatch")
    records=journal.inspect(archive.archive(root))
    old=records[27]
    need(old["body"]["sequence"]==28 and p["retainedCheckpoint"]=={
         "receiptId":old["receiptId"],"sequence":28,"observedAt":old["body"]["observedAt"],
         "workflowEvent":old["body"]["workflowEvent"],"evidenceComponentCount":old["body"]["checkpoint"]["evidenceComponentCount"]},
         "Reassessment prior archived checkpoint mismatch")
    status,changes=journal.compare(p["currentCheckpoint"],old)
    need(status==p["retainedChangeStatus"]=="retained_evidence_changed"
         and changes==p["retainedChanges"]=={"retainedEvidence":True,"agenda":False,"sourceStatus":False}
         and p["retainedCheckpoint"]["evidenceComponentCount"]==772
         and p["currentCheckpoint"]["evidenceComponentCount"]==794
         and p["frozenModelFacingComponentCount"]==p["currentModelFacingComponentCount"]==684
         and p["frozenModelFacingIdentity"]==p["currentModelFacingIdentity"]
         and p["modelFacingContextDelta"]=={"added":[],"changed":[],"removed":[]}
         and p["reviewDisposition"]=="retained_context_changed_without_model_parameter_admission"
         and p["selectedNextAction"]=="retain_state_and_qualify_decision_inputs","Reassessment change boundary mismatch")
    need(p["newSimulatedPeriods"]==p["sourceRequestsDuringReview"]==p["observationsAdmittedDuringReview"]==0
         and p["actualLedgerPostings"]==[]
         and all(p[k] is False for k in ("actualDecisionAdopted","simulatedDecisionAdopted","modelRecalibrated",
              "newModelParameterAdmissionEstablished","privateHistoryPublished","realWorldActionAllowed",
              "recurringGovernmentCycleEstablished")),"Unsafe reassessment receipt")
    return r

def public_projection(root=state.ROOT):
    r=receipt(root)
    body={"schemaVersion":"public-retained-operating-reassessment-v1","availableByDate":AVAILABLE,
          "classification":"archived_candidate_reassessment_not_scheduled_execution",
          "receipt":r,"receiptSha256":SHA256,"receiptGitBlob":BLOB,"sourceTree":TREE,
          "workflowArtifactId":ARTIFACT,"workflowArtifactZipSha256":ZIP_SHA256,
          "privateHistoryPublished":False,"realWorldActionAllowed":False,"collectionAuthorized":False,
          "recurringGovernmentCycleEstablished":False}
    return {**body,"projectionId":state.identity(body)}
