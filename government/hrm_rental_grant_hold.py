"""Offline replay of an unsuccessful scoped federal organisational disclosure."""
from pathlib import Path
from government import city_state as state, population_evidence, statcan_journal as journal

FOLDER="government/evidence/hrm-rental-grant-hold"
HEAD="409d7904f80416b661db8ecf1de90ef8639b9a7c"
PINS={"attempts/000001/outcome.json":("a2a34e070d3da9d0cf141e060898f297bcf8a107",500),"attempts/000001/reservation.json":("3fa6ce269f9f42b8fede145d27d34f7965d35aa5",397),"scope.json":("a79d2486c2217f7300db81d10ad1b0a5cddf666b",1648)}
URL="https://search.open.canada.ca/grants/record/infc,278-2024-2025-Q4-00058,current"
def need(ok,message):state.require(ok,message)
def hold(root=state.ROOT):
    files={}
    for path,(blob,size) in PINS.items():
        raw=population_evidence.read(root,FOLDER+"/"+path,16384)
        need(len(raw)==size and state.git_blob_hash(raw)==blob,"Grant held journal byte identity mismatch")
        files[path]=raw
    seen=set()
    for p in (Path(root)/FOLDER).rglob("*"):
        need(not p.is_symlink(),"Symlink in grant journal")
        if p.is_file():seen.add(p.relative_to(Path(root)/FOLDER).as_posix())
        else:need(p.is_dir(),"Unexpected grant journal path")
    need(seen==set(PINS),"Unlisted grant journal entry")
    s=journal.load_json(files,"scope.json");r=journal.load_json(files,"attempts/000001/reservation.json");o=journal.load_json(files,"attempts/000001/outcome.json")
    need(s["schemaVersion"]=="federal-grant-fixed-record-v1" and s["sourceId"]=="federal-hrm-rental-grant-00058" and s["inventoryReference"]=="SI034"
         and s["url"]==URL and s["maxRequests"]==1 and s["recurring"] is False and s["applicationPublicationAllowed"] is False
         and s["modelAdmissionAllowed"] is False and s["realWorldActionAllowed"] is False,"Grant scope mismatch")
    need(r["schemaVersion"]=="grant-record-reservation-v1" and r["attemptId"]=="000001" and r["scopeSha256"]==state.digest(files["scope.json"])
         and r["sourceCommit"]=="151373fe4cb41ab2075c08d63d04505fc1d350e2" and r["workflowRunId"]=="46900764265"
         and r["requestURL"]==URL and r["maxRequests"]==1,"Grant reservation mismatch")
    end=journal.timestamp(o["finishedAt"])
    need(o["schemaVersion"]=="grant-record-outcome-v1" and o["reservationSha256"]==state.digest(files["attempts/000001/reservation.json"])
         and end>=journal.timestamp(r["reservedAt"]) and o["status"]=="held" and o["sourceRequests"]==1
         and o["failureCode"]=="transport_error" and o["httpStatus"] is None and o["rawResponseSha256AsRecorded"] is None
         and o["rawResponseBytesAsRecorded"] is None and o["fullRawResponseRetained"] is False and o["fieldExtractSha256"] is None
         and o["recordsAdmitted"]==o["candidateRecords"]==0 and o["applicationPublicationAllowed"] is False and o["modelAdmissionAllowed"] is False,
         "Grant outcome mismatch")
    return {"sourceId":s["sourceId"],"publisher":s["publisher"],"referenceNumber":"278-2024-2025-Q4-00058",
            "inventoryReference":"SI034","status":"held","journalHead":HEAD,"sourceCommit":r["sourceCommit"],
            "workflowRunId":r["workflowRunId"],"attemptId":"000001","reservedAt":r["reservedAt"],"finishedAt":o["finishedAt"],
            "availableByDate":end.date().isoformat(),"requestURL":URL,"sourceRequests":1,"requestMethods":["GET"],"observationsAdmitted":0,
            "httpStatus":None,"failureCode":"transport_error","rawResponseRetained":False,"preciseCauseEstablished":False,
            "actualPublisherDenialEstablished":False,"retryAllowed":False,"modelAdmissionAllowed":False,"applicationPublicationAllowed":False,
            "journalReplayPassed":True,"journalBytesVerified":True,"currentAccessibility":None,"licence":s["licence"],"attribution":s["attribution"],
            "nextAction":"Preserve the exact failed request and do not retry the record or obtain it through another route to evade the hold.",
            "limitations":["No HTTP status or response bytes were recorded; the underlying transport failure is not established.",
                           "Expected field values in the scope came from public research and are not captured or qualified grant records.",
                           "No financial commitment, payment, housing outcome or actual enforcement authority was admitted."]}
