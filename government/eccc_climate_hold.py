"""Verify an exact held ECCC journal without reopening source transport."""
import datetime as dt
import json
from pathlib import Path
from government import city_state as state, population_evidence, eccc_climate_capture as candidate

FOLDER="government/evidence/eccc-halifax-stanfield-2025-hold"
HEAD="558d6abf89ab06aa4fd5b5ad6c4b5c97ccbac9f4"
PINS={"scope.json":("864166b184871a1d72cb871a99217d422a1140a8",1865),
      "attempts/000001/reservation.json":("9dc177a5e33b9939617c371c90873e2ba9dd8bb9",442),
      "attempts/000001/outcome.json":("37118489238dc44afce18a95ff628c74dfdbad87",476)}
def need(ok,msg):state.require(ok,msg)

def hold(root=state.ROOT):
    files={}
    for path,(pin,size) in PINS.items():
        raw=population_evidence.read(root,FOLDER+"/"+path,16384)
        need(len(raw)==size and state.git_blob_hash(raw)==pin,"ECCC held journal byte identity mismatch")
        files[path]=raw
    actual=set()
    for p in (Path(root)/FOLDER).rglob("*"):
        need(not p.is_symlink(),"Symlink in ECCC held journal")
        if p.is_file():actual.add(p.relative_to(Path(root)/FOLDER).as_posix())
        else:need(p.is_dir(),"Unexpected ECCC archive entry")
    need(actual==set(PINS),"Unexpected ECCC held archive file")
    scope,policy=candidate.policy(root)
    need(candidate.inspect(files,scope)=="held","Expected exactly one held ECCC attempt")
    a=json.loads(files["attempts/000001/reservation.json"]);o=json.loads(files["attempts/000001/outcome.json"])
    need(a["sourceCommit"]=="2daa5eb65f03809b9439e081e3cb694722c16f14" and a["workflowRunId"]=="46859841772"
         and a["schemaVersion"]=="eccc-reservation-v1" and a["method"]=="GET","ECCC reservation provenance mismatch")
    need(o["schemaVersion"]=="eccc-outcome-v1" and o["httpStatus"]==200 and o["rawBytes"]==351878
         and o["rawSha256"]=="f53984a03b13cc89448cdc65d28f860a9e4a7385cea45f669579950496d2134d"
         and o["rawRetained"] is False and o["projectionSha256"] is None and o["returnedDays"]==0
         and o["failureType"]=="ValueError" and o["applicationPublicationAllowed"] is False and o["modelAdmissionAllowed"] is False,
         "ECCC held outcome scope mismatch")
    start=dt.datetime.fromisoformat(a["reservedAt"]);end=dt.datetime.fromisoformat(o["finishedAt"])
    need(start.tzinfo is not None and end.tzinfo is not None and start<=end,"Invalid ECCC chronology")
    return {"sourceId":policy["sourceId"],"publisher":policy["publisher"],"dataset":policy["dataset"],
            "geography":policy["geography"],"stationClimateId":policy["stationClimateId"],"stationName":policy["stationName"],
            "validStart":policy["validStart"],"validEnd":policy["validEnd"],"requestURL":policy["requestURL"],
            "status":"held","journalHead":HEAD,"sourceCommit":a["sourceCommit"],"workflowRunId":a["workflowRunId"],
            "attemptId":a["attemptId"],"reservedAt":a["reservedAt"],"finishedAt":o["finishedAt"],
            "availableByDate":end.date().isoformat(),"requestMethods":["GET"],"sourceRequests":1,"observationsAdmitted":0,
            "httpStatus":200,"failureType":o["failureType"],"rawResponseRetained":False,
            "rawResponseBytesAsRecorded":o["rawBytes"],"rawResponseSha256AsRecorded":o["rawSha256"],
            "rawResponseDigestIndependentlyVerified":False,"preciseCauseEstablished":False,
            "actualPublisherDenialEstablished":False,"retryAllowed":False,"modelAdmissionAllowed":False,
            "applicationPublicationAllowed":False,"journalReplayPassed":True,"journalBytesVerified":True,
            "currentAccessibility":None,"licence":policy["licence"],"attribution":policy["attribution"],
            "nextAction":"Preserve the hold. The exact response was not retained; do not repeat the request or infer which validation check failed.",
            "limitations":["HTTP 200 confirms a response was received, not that the contents qualified.",
                           "The digest and byte count describe the recorded response; the missing response body cannot be independently hashed or diagnosed.",
                           "No station observations, district climate values or modeled outcomes are admitted."]}

if __name__=="__main__":print(json.dumps(hold(),indent=2))
