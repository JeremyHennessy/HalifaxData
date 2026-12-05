"""Offline source-operation evidence and machine-readable acquisition backlog.

The labour hold is an exact historical journal checkpoint, not a live branch
monitor. The successful population checkpoint is qualified independently.
No source URL is fetched, no missing history is reset, no hold is cleared.
"""
import json
from pathlib import Path
from government import city_state as state, source_admission, evidence_recovery, population_evidence, statcan_labour as labour, statcan_labour_journal as journal, eccc_climate_hold, boc_overnight_evidence, census_housing_hold, hrm_rental_grant_hold, bcsf_allocation_hold

VERSION="public-source-operations-v3"
CLASSIFICATION="retained_source_operation_evidence_not_live_monitor"
HOLD_FOLDER="government/evidence/statcan-labour-hold"
def need(ok,msg):state.require(ok,msg)

def hold(root=state.ROOT):
    raw_checkpoint=population_evidence.read(root,HOLD_FOLDER+"/checkpoint.json",16384)
    need(state.git_blob_hash(raw_checkpoint)=="843dc4359f52e5860305f838202abdac35a7a537","Held journal checkpoint identity mismatch")
    checkpoint=json.loads(raw_checkpoint)
    need(set(checkpoint)=={"schemaVersion","journalHead","files"} and checkpoint["schemaVersion"]=="statcan-labour-held-journal-checkpoint-v1"
         and journal.SHA.fullmatch(checkpoint["journalHead"]),"Exact labour hold checkpoint required")
    expected={"scope.json","attempts/000001/reservation.json","attempts/000001/outcome.json"}
    need(set(checkpoint["files"])==expected,"Incomplete labour hold archive")
    files={}
    for path,pin in checkpoint["files"].items():
        need(set(pin)=={"gitBlob","bytes"} and journal.SHA.fullmatch(pin["gitBlob"]),"Invalid hold blob identity")
        raw=population_evidence.read(root,HOLD_FOLDER+"/journal/"+path,16384)
        need(len(raw)==pin["bytes"] and state.git_blob_hash(raw)==pin["gitBlob"],"Held journal byte identity mismatch")
        files[path]=raw
    actual=set()
    for path in (Path(root)/HOLD_FOLDER/"journal").rglob("*"):
        need(not path.is_symlink(),"Symlink held archive")
        if path.is_file():actual.add(path.relative_to(Path(root)/HOLD_FOLDER/"journal").as_posix())
        else:need(path.is_dir(),"Unexpected held archive entry")
    need(actual==expected,"Unlisted held archive entry")
    report=journal.inspect(files,labour.policy(root));last=report["last"]
    need(report["attemptCount"]==1 and last["attemptId"]=="000001" and last["status"]=="held"
         and last["requests"]==["getCubeMetadata"] and last["capture"] is None
         and last["failureType"]=="ValueError" and last["httpStatus"] is None,"Unexpected held scope outcome")
    reservation=journal.load_json(files,"attempts/000001/reservation.json")
    return {"sourceId":"statcan-halifax-cma-labour","table":"14-10-0459-01","geography":"Halifax census metropolitan area (2021 boundaries)",
            "status":"held","journalHead":checkpoint["journalHead"],"sourceCommit":reservation["sourceCommit"],
            "attemptId":last["attemptId"],"reservedAt":reservation["reservedAt"],"finishedAt":last["finishedAt"],
            "availableByDate":journal.timestamp(last["finishedAt"]).date().isoformat(),"requestMethods":last["requests"],
            "sourceRequests":len(last["requests"]),"observationsAdmitted":0,"httpStatus":last["httpStatus"],
            "failureType":last["failureType"],"rawResponseRetained":False,"preciseCauseEstablished":False,
            "actualPublisherDenialEstablished":False,"retryAllowed":False,"modelAdmissionAllowed":False,
            "journalReplayPassed":True,"originalBytesVerified":True,"currentAccessibility":None,
            "nextAction":"Investigate publisher documentation and the first-request contract without retrying the held scope. Preserve exact journal and obtain evidence of the precise failure before any separately validated recovery.",
            "limitations":["This is a retained journal checkpoint, not a live job status.",
                           "A ValueError without original response bytes or HTTP status does not establish a publisher denial or a particular schema fault.",
                           "Do not represent indexed table figures as captured observations or infer an HRM unemployment rate."]}

def report(root=state.ROOT):
    original=source_admission.inspect(root)
    research=evidence_recovery.inspect(root)
    recovery=research["restrictions"]
    p=population_evidence.public_projection(root);h=hold(root);climate=eccc_climate_hold.hold(root);macro=boc_overnight_evidence.public_projection(root);census=census_housing_hold.hold(root)
    prior=original["entries"]
    entries=[e for e in prior if e["kind"]=="original_reference"]
    need(len(entries)==139 and len({e["url"] for e in entries})==121,"Original inventory scope changed")
    restricted=set(research["allResearchRestrictionURLs"])
    queue=[]
    for i,group in enumerate(original["dependencyOrderedReview"],1):
        references=[]
        for row in group["references"]:
            e=next(x for x in entries if x["id"]==row["id"])
            references.append({"id":e["id"],"title":e["title"],"exactURL":e["url"],"priority":e["priority"],
                               "retainedRestriction":e["url"] in restricted,"currentAccessibility":None,
                               "currentSourceAdmissionEstablished":False,"sourceRequestsAuthorized":False})
        queue.append({"rank":i,"dependency":group["dependency"],"references":references,
                      "nextAction":"Reconcile prior access restrictions and confirm source-specific provenance and permitted access before acquisition.",
                      "currentEvidenceComplete":False})
    pop={"sourceId":"statcan-halifax-population","table":"17-10-0155-01","geography":"Halifax census subdivision (2021 boundaries)",
         "status":"qualified_historical_context","journalHead":p["journalHead"],"sourceCommit":p["sourceCommit"],"attemptId":p["attemptId"],
         "finishedAt":p["capturedAt"],"availableByDate":p["availableByDate"],"observationsAdmitted":len(p["observations"]),
         "sourceRequests":3,"originalBytesVerified":p["checks"]["originalBytesVerified"],"projectionId":p["projectionId"],
         "currentPopulation":None,"currentAccessibility":None,"cadenceDays":7,
         "nextAction":"Use the existing bounded refresh workflow and independently qualify the next genuine changed capture.",
         "scheduledCronExecutionObserved":False}
    qualified=[pop,macro];held=[h,climate,census,hrm_rental_grant_hold.hold(root),bcsf_allocation_hold.hold(root)]
    need(len({x["sourceId"] for x in qualified+held})==len(qualified+held),"Duplicate source scope")
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"availableByDate":max(pop["availableByDate"],h["availableByDate"]),
          "inventory":{"originalReferences":len(entries),"originalDistinctURLs":len({e["url"] for e in entries}),
                       "supplementaryFiscalDocuments":original["supplementaryFiscalDocuments"],
                       "retainedRestrictionURLCount":len(recovery["reviewRequiredBeforeAnyRetryURLs"]),"retained403URLCount":len(recovery["additionalObserved403URLs"]),
                       "retainedHistoricalRestrictedURLCount":len(recovery["retainedHistoricalRestrictedURLs"]),
                       "otherUncertainDownloadURLCount":len(recovery["otherUncertainDownloadURLs"]),
                       "uncertainResearchRendererURLCount":len(recovery["uncertainResearchRendererURLs"]),
                       "canonicalHistoryComplete":False,"currentAccessibilityEstablishedForAll":False},
          "latestCheckpointAvailableByDate":max(x["availableByDate"] for x in qualified+held),
          "qualifiedSources":qualified,"heldSources":held,"dependencyBacklog":queue,
          "laterResearchRestrictions":research["laterResearchRestrictions"],
          "laterResearchRecordSha256":research["laterResearchRecordSha256"],
          "currentFinancialPosition":None,"currentDistrictGeometry":None,"actualLedgerPostings":[],
          "sourceRequestsDuringReport":0,"unrestrictedCollectionAuthorized":False,"realWorldActionAllowed":False,
          "limitations":["Frozen original references are inventory rows, not a count of qualified sources.",
                         "Retained restrictions may refer to particular URLs or retrieval paths, not an entire publisher.",
                         "The source-specific checkpoints do not reconstruct complete legacy acquisition history. The restriction URL count describes the frozen legacy recovery inventory; later source-specific holds are listed separately.",
                         "This report performs offline qualification and scheduling dependency checks, not live source requests.",
                         "No source admission or external action follows solely from a dependency priority."]}
    return {**body,"reportId":state.identity(body)}

if __name__=="__main__":print(json.dumps(report(),indent=2))
