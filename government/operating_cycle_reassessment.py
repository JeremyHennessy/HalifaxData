"""Read-only operating reassessment; no implicit advancement of simulated time.

The prior government period and evidence journal have distinct identities.
A changed retained-evidence hash is not permission to calibrate a model.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
from government import city_state as state, evidence_cycle, evidence_checkpoint_journal as journal
from government import evidence_checkpoint_public as archive
from government import operating_agenda, operating_world as world
from government import operating_world_progression_public as progression

VERSION="operating-cycle-reassessment-v1"
CLASSIFICATION="read_only_reassessment_not_policy_adoption_or_source_acquisition"
MAX_BYTES=32000
need=state.require

def delta(before,after):
    return {"added":sorted(after.keys()-before.keys()),
            "removed":sorted(before.keys()-after.keys()),
            "changed":sorted(k for k in before.keys()&after.keys() if before[k]!=after[k])}

def classification(changes,model_facing_delta):
    if any(model_facing_delta.values()):
        return "model_facing_context_changed_requires_parameter_qualification"
    if changes["retainedEvidence"]:
        return "retained_context_changed_without_model_parameter_admission"
    if changes["agenda"] or changes["sourceStatus"]:
        return "evidence_dependency_review_changed_without_model_parameter_admission"
    return "no_material_retained_change"

def review(root,observed_at):
    observed=journal.timestamp(observed_at)
    cutoff=observed.date().isoformat()
    records,_,projection=progression.canonical_records(root)
    receipt=projection["execution"]
    need(journal.timestamp(receipt["finishedAt"])<=observed,"Government receipt not yet known")
    need(len(records)==16 and records[-1][0]=="proposal"
         and records[-1][1]["id"]==progression.PAIR
         and projection["resultId"]==progression.RESULT,"Exact retained government prefix required")
    parent=records[-1][1];p=parent["proposal"]
    need(p["period"]==7 and p["actualOutcomes"] is None and p["actualLedgerPostings"]==[]
         and p["empiricalModelValidated"] is False and p["scheduledCycleExecutionEstablished"] is False,
         "Retained parent scope mismatch")
    wrapper=state.snapshot(root,p["cutoff"])
    frozen=evidence_cycle.frozen_agenda(wrapper,p["assumptions"]["agenda"],root=root)
    need(wrapper["id"]==p["snapshotId"] and frozen["id"]==p["agendaId"],"Exact frozen parent inputs required")
    before=evidence_cycle.components(wrapper,frozen,root=root)
    current_wrapper,current_agenda=operating_agenda.at_cutoff(root,cutoff)
    current=journal.checkpoint(root,observed_at)
    need(current["snapshotId"]==current_wrapper["id"] and current["agendaId"]==current_agenda["id"],"Current checkpoint identity mismatch")
    after=evidence_cycle.components(current_wrapper,current_agenda,root=root)
    changed=delta(before,after)
    history=journal.inspect(archive.archive(root))
    eligible=[row for row in history if journal.timestamp(row["body"]["observedAt"])<=observed]
    need(bool(eligible),"No retained evidence operation before selected observation")
    latest=eligible[-1]
    status,changes=journal.compare(current,latest)
    need(changes is not None,"Expected retained checkpoint comparison")
    decision=classification(changes,changed)
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"observedAt":observed_at,"cutoff":cutoff,
          "parent":{"pairId":parent["id"],"period":p["period"],"cutoff":p["cutoff"],"snapshotId":wrapper["id"],
                    "agendaId":frozen["id"],"resultId":progression.RESULT,"receiptSha256":progression.SHA256,
                    "canonicalRecordCount":len(records)},
          "retainedCheckpoint":{"receiptId":latest["receiptId"],"sequence":latest["body"]["sequence"],
                    "observedAt":latest["body"]["observedAt"],"workflowEvent":latest["body"]["workflowEvent"],
                    "evidenceComponentCount":latest["body"]["checkpoint"]["evidenceComponentCount"]},
          "currentCheckpoint":current,"retainedChangeStatus":status,"retainedChanges":changes,
          "frozenModelFacingComponentCount":len(before),"currentModelFacingComponentCount":len(after),
          "frozenModelFacingIdentity":state.identity(before),"currentModelFacingIdentity":state.identity(after),
          "modelFacingContextDelta":changed,"reviewDisposition":decision,
          "nextExplicitPeriod":p["period"]+1,"selectedNextAction":"retain_state_and_qualify_decision_inputs",
          "newModelParameterAdmissionEstablished":False,"modelRecalibrated":False,"newSimulatedPeriods":0,
          "simulatedDecisionAdopted":False,"actualDecisionAdopted":False,"actualLedgerPostings":[],
          "sourceRequestsDuringReview":0,"observationsAdmittedDuringReview":0,"privateHistoryPublished":False,
          "realWorldActionAllowed":False,"recurringGovernmentCycleEstablished":False,
          "limitations":["Current model-facing evidence and agenda are compared with the frozen retained parent; this does not prove changed model parameters.",
                         "The archived operation comparison is against the latest retained eligible receipt, not a live remote journal tip.",
                         "A retained historical context, source hold or review task is not a calibrated policy input.",
                         "No simulated time advances and no state or ledger is written. An actual workflow event is distinct from recurring government advancement."]}
    return {"reviewId":state.identity(body),"body":body}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    root=state.ROOT
    commit=world.git(root,"rev-parse","HEAD").decode().strip()
    event=os.environ.get("GITHUB_EVENT_NAME","")
    run=os.environ.get("GITHUB_RUN_ID","")
    need(os.environ.get("GITHUB_REPOSITORY")=="JeremyHennessy/HalifaxData"
         and os.environ.get("GITHUB_SHA")==commit and re.fullmatch(r"[0-9a-f]{40}",commit)
         and event in ("push","pull_request","schedule","workflow_dispatch")
         and re.fullmatch(r"[1-9][0-9]{0,19}",run),"Exact own-repository workflow required")
    output=Path(args.output).resolve()
    need(output.parent.is_dir() and not output.exists() and not output.is_relative_to(Path(root).resolve()),"Unused output outside checkout required")
    observed=dt.datetime.now(dt.timezone.utc).isoformat()
    report=review(root,observed)
    result={"sourceCommit":commit,"workflowRunId":run,"workflowEvent":event,"review":report}
    raw=world.encode(result)
    need(len(raw)<=MAX_BYTES,"Reassessment receipt exceeds bounded output")
    with output.open("xb") as handle:handle.write(raw)
    print("Read-only government reassessment",report["reviewId"],report["body"]["reviewDisposition"],state.digest(raw))

if __name__=="__main__":main()
