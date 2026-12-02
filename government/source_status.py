"""Offline machine status of exact retained source-attempt evidence.

A historical operational receipt, not a live job monitor or source authorization.
Never fetches a publisher, changes a journal, or admits indexed statistics.
"""
import json
from pathlib import Path
from government import city_state as state, statcan_labour as source, statcan_labour_journal as journal, population_evidence

FOLDER="government/evidence/statcan-labour-hold"
VERSION="public-source-hold-status-v1"
CLASSIFICATION="retained_operational_hold_not_source_observations"
HEAD="8ef18bcb765bac1db9e21eeac144b51a8a1b1b0b"
PATHS={"scope.json","attempts/000001/reservation.json","attempts/000001/outcome.json"}

def need(ok,msg):state.require(ok,msg)

def load(root=state.ROOT):
    cp=json.loads(population_evidence.read(root,FOLDER+"/checkpoint.json",16384))
    need(set(cp)=={"schemaVersion","journalHead","files"} and cp["schemaVersion"]=="statcan-labour-hold-checkpoint-v1"
         and cp["journalHead"]==HEAD and set(cp["files"])==PATHS,"Exact held source checkpoint required")
    files={}
    for path,pin in cp["files"].items():
        need(set(pin)=={"gitBlob","bytes"} and journal.SHA.fullmatch(pin["gitBlob"]),"Invalid source status blob pin")
        raw=population_evidence.read(root,FOLDER+"/journal/"+path,16384)
        need(len(raw)==pin["bytes"] and state.git_blob_hash(raw)==pin["gitBlob"],"Held source byte identity mismatch")
        files[path]=raw
    archive=Path(root)/FOLDER/"journal"
    actual=set()
    for p in archive.rglob("*"):
        need(not p.is_symlink(),"Symlink held source archive")
        if p.is_file():actual.add(p.relative_to(archive).as_posix())
        else:need(p.is_dir(),"Unexpected held source archive entry")
    need(actual==PATHS,"Unlisted held source archive path")
    return cp,files

def qualify(cp,files,policy):
    need(cp["journalHead"]==HEAD and set(files)==PATHS and set(cp["files"])==PATHS,"Exact hold evidence required")
    for path,raw in files.items():
        pin=cp["files"][path]
        need(state.git_blob_hash(raw)==pin["gitBlob"] and len(raw)==pin["bytes"],"Held source byte identity mismatch")
    report=journal.inspect(files,policy);last=report["last"]
    need(report["attemptCount"]==1 and last["status"]=="held" and last["attemptId"]=="000001" and last["capture"] is None
         and last["requests"]==["getCubeMetadata"] and last["httpStatus"] is None and last["failureType"]=="ValueError","Unexpected source hold")
    res=journal.load_json(files,"attempts/000001/reservation.json")
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"scopeId":res["scopeId"],"journalHead":HEAD,
          "sourceCommit":res["sourceCommit"],"attemptId":last["attemptId"],"reservationId":last["reservationId"],
          "finishedAt":last["finishedAt"],"availableByDate":journal.timestamp(last["finishedAt"]).date().isoformat(),
          "table":"14-10-0459-01","geography":"Halifax CMA, 2021 boundaries","status":"held",
          "requestsMade":len(last["requests"]),"lastRequestMethod":last["requests"][-1],
          "failureType":last["failureType"],"publisherHttpStatus":None,"preciseCauseEstablished":False,
          "rawResponseRetained":False,"admittedObservations":0,"retryAllowed":False,"sourceRequestsDuringQualification":0,
          "sourceJournalReplayPassed":True,"originalJournalBytesVerified":True,"isLiveJobMonitor":False,
          "hrmUnemploymentRate":None,"districtUnemploymentRate":None,"modelAdmissionAllowed":False,
          "realWorldActionAllowed":False,
          "limitations":["Retained attempt stopped at the first request or validation boundary; exact cause is not known.",
                         "No original response body or publisher HTTP status was retained. No publisher denial is inferred.",
                         "No labour observation has been admitted. Do not reset or retry this held scope without a separately evidenced source-specific resolution.",
                         "This is a retained operational checkpoint, not a live status monitor or a new source request."]}
    return {**body,"statusId":state.identity(body)}

def public_projection(root=state.ROOT):
    cp,files=load(root)
    return qualify(cp,files,source.policy(root))
