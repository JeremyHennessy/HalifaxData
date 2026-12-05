"""Offline qualification of retained provincial allocation hold; never fetches source."""
import datetime as dt
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
FOLDER="government/evidence/bcsf-allocation-hold"
HEAD="93f6bf46a72d6058fe0ee96f0b6f4654ea8cb6ce"
# Recovery/registration bound, not the historical attempt timestamp or deployment.
REGISTER_NOT_BEFORE="2026-12-05T20:49:25+00:00"
SOURCE_ID="ns-bcsf-community-allocation-2026-27"
URL="https://www.novascotia.ca/sites/default/files/documents/1-3794/build-communities-strong-fund-community-stream-2026-27-municipal-allocations-en.pdf"
PINS={"scope.json":("1ea2a839a02b120c8897ba6d5cfe477965b89437",1166),
      "attempts/000001/reservation.json":("4ab7b17d30140ef8736a8b7b8c9fbca8160b886b",456),
      "attempts/000001/outcome.json":("e986965466c9ae8b95ce1a10058ac0b5a08d61fc",452)}

def need(ok,message):
    if not ok:raise ValueError(message)

def timestamp(value):
    t=dt.datetime.fromisoformat(value)
    need(t.utcoffset()==dt.timedelta(0),"Allocation journal timestamp must be UTC")
    return t

def hold(root=ROOT):
    folder=Path(root)
    for part in FOLDER.split("/"):
        folder=folder/part
        need(not folder.is_symlink() and folder.is_dir(),"Unsafe or missing allocation archive")
    files={}
    for path,(pin,size) in PINS.items():
        p=folder
        for part in path.split("/"):
            p=p/part
            need(not p.is_symlink(),"Symlink in allocation archive")
        need(p.is_file() and p.stat().st_size==size,"Allocation held journal byte identity mismatch")
        raw=p.read_bytes()
        need(len(raw)==size and hashlib.sha1(f"blob {size}\0".encode()+raw).hexdigest()==pin,"Allocation held journal byte identity mismatch")
        value=json.loads(raw)
        need(raw==json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode()+b"\n","Noncanonical allocation record")
        files[path]=(raw,value)
    seen=set()
    for p in folder.rglob("*"):
        need(not p.is_symlink(),"Symlink in allocation archive")
        if p.is_file():seen.add(p.relative_to(folder).as_posix())
        else:need(p.is_dir(),"Unexpected allocation archive entry")
    need(seen==set(PINS),"Unlisted allocation archive entry")
    sr,s=files["scope.json"];rr,r=files["attempts/000001/reservation.json"];_,o=files["attempts/000001/outcome.json"]
    need(s["schemaVersion"]=="bcsf-allocation-one-capture-v1" and s["sourceId"]==SOURCE_ID and s["requestURL"]==URL
         and s["method"]=="GET" and s["maxRequests"]==1 and s["fiscalLabel"]=="2026-27"
         and all(s[k] is False for k in ("recurring","legacyHistoryComplete","applicationPublicationAllowed","modelAdmissionAllowed","realWorldActionAllowed","commercialReuseAuthorized")),"Allocation scope mismatch")
    need(r["schemaVersion"]=="bcsf-reservation-v1" and r["attemptId"]=="000001" and r["scopeSha256"]==hashlib.sha256(sr).hexdigest()
         and r["sourceCommit"]=="4bea43fb3728d372fb84eb7b16566eddd8275f68" and r["workflowRunId"]=="46891900619"
         and r["requestURL"]==URL and r["maxRequests"]==1,"Allocation reservation mismatch")
    end=timestamp(o["finishedAt"]);registration=timestamp(REGISTER_NOT_BEFORE)
    need(o["schemaVersion"]=="bcsf-outcome-v1" and o["reservationSha256"]==hashlib.sha256(rr).hexdigest()
         and timestamp(r["reservedAt"])<=end<registration and o["status"]=="held" and o["sourceRequests"]==1
         and o["failureCode"]=="unexpected_representation" and o["failureType"]=="Rejected" and o["httpStatus"]==200
         and o["rawRetained"] is False and o["rawBytes"] is o["rawSha256"] is o["projectionSha256"] is None
         and o["observations"]==0 and o["applicationPublicationAllowed"] is False and o["modelAdmissionAllowed"] is False,"Allocation outcome mismatch")
    return {"sourceId":SOURCE_ID,"publisher":s["publisher"],"fiscalLabel":s["fiscalLabel"],"status":"held",
            "journalHead":HEAD,"sourceCommit":r["sourceCommit"],"workflowRunId":r["workflowRunId"],"attemptId":"000001",
            "reservedAt":r["reservedAt"],"finishedAt":o["finishedAt"],"registrationNotBefore":REGISTER_NOT_BEFORE,
            "availableByDate":registration.date().isoformat(),"requestURL":URL,"requestMethods":["GET"],"sourceRequests":1,
            "observationsAdmitted":0,"httpStatus":200,"failureCode":"unexpected_representation","rawResponseRetained":False,
            "preciseCauseEstablished":False,"actualPublisherDenialEstablished":False,"retryAllowed":False,"modelAdmissionAllowed":False,
            "applicationPublicationAllowed":False,"journalReplayPassed":True,"journalBytesVerified":True,"currentAccessibility":None,
            "currentFunding":None,"nextAction":"Preserve the exact failed request; no retry or alternate route to evade the hold.",
            "limitations":["The original response was not retained; HTTP 200 does not establish a qualified PDF or publisher denial.",
                           "Only operational hold metadata is represented; no allocation observation, cash receipt, spending authority or model input is admitted.",
                           "The December 2 attempt and later registration bound are distinct; this is not a live source monitor."]}
