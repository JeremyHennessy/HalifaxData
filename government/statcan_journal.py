"""Durable append-only journal for the new narrow StatCan aggregate scope."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.error
from government import statcan_population as source, city_state as state
from government.simulation_receipts import git

REF="refs/heads/source-journal/statcan-population"
MAX_ATTEMPTS=128
MAX_TOTAL=64*1024*1024
SHA=re.compile(r"^[0-9a-f]{40}$")
HEX=re.compile(r"^[0-9a-f]{64}$")
RESERVATION="statcan-population-reservation-v1"
OUTCOME="statcan-population-outcome-v1"

def encode(x):return state.canonical(x)+b"\n"
def identity(p):return state.identity(p)
def require(ok,msg):state.require(ok,msg)

def tip(root):
    lines=git(root,"ls-remote","--heads","origin",REF).decode("ascii").splitlines()
    require(len(lines)==1,"Exact initialized source journal required; never reset missing state")
    fields=lines[0].split("\t")
    require(len(fields)==2 and SHA.fullmatch(fields[0]) and fields[1]==REF,"Invalid journal head")
    return fields[0]

def read_tree(root,parent):
    entries=git(root,"ls-tree","-r","-z",parent).split(b"\0")
    require(entries.pop()==b"" and len(entries)<=1+MAX_ATTEMPTS*5,"Source journal path count limit")
    found={};total=0
    for entry in entries:
        meta,path=entry.decode("ascii").split("\t");mode,kind,blob=meta.split(" ")
        valid=path=="scope.json" or re.fullmatch(r"attempts/[0-9]{6}/(?:reservation|outcome)\.json",path) or re.fullmatch(r"raw/[0-9a-f]{64}\.json",path)
        require(mode=="100644" and kind=="blob" and SHA.fullmatch(blob) and valid,"Unexpected source journal path")
        size=int(git(root,"cat-file","-s",blob));total+=size
        bound=8*1024*1024 if path.startswith("raw/") else 262144
        require(0<size<=bound and total<=MAX_TOTAL,"Source journal size limit")
        raw=git(root,"cat-file","blob",blob)
        require(len(raw)==size,"Source journal byte mismatch")
        if path.startswith("raw/"):require(path=="raw/"+state.digest(raw)+".json","Raw source digest mismatch")
        found[path]=raw
    return found

def load_json(files,path):
    raw=files[path];value=json.loads(raw)
    require(raw==encode(value),"Noncanonical source journal record")
    return value

def timestamp(value):
    require(type(value) is str,"Timestamp required")
    t=dt.datetime.fromisoformat(value)
    require(t.tzinfo is not None and t.utcoffset()==dt.timedelta(0),"UTC journal timestamp required")
    return t

def inspect(files,p):
    require("scope.json" in files and files["scope.json"]==encode(p),"Exact journal scope missing or changed")
    ids=sorted({x.split("/")[1] for x in files if x.startswith("attempts/")})
    require(ids==[f"{i+1:06d}" for i in range(len(ids))] and len(ids)<=MAX_ATTEMPTS,"Noncontiguous attempt journal")
    used={"scope.json"};last=None;prior_time=None
    for i in ids:
        prefix="attempts/"+i+"/";r=load_json(files,prefix+"reservation.json");used.add(prefix+"reservation.json")
        require(set(r)=={"schemaVersion","attemptId","scopeId","sourceCommit","reservedAt","methods","maxRequests"} and
                r["schemaVersion"]==RESERVATION and r["attemptId"]==i and r["scopeId"]==identity(p)
                and SHA.fullmatch(r["sourceCommit"]) and r["methods"]==list(source.METHODS) and r["maxRequests"]==3,
                "Invalid source reservation")
        when=timestamp(r["reservedAt"])
        require(prior_time is None or when-prior_time>=dt.timedelta(days=p["cadenceDays"]),"Historical cadence violation")
        require(last is None or last["status"]=="captured_candidate","Later attempt after held or pending state")
        prior_time=when;path=prefix+"outcome.json"
        if path not in files:
            last={"status":"pending","reservedAt":r["reservedAt"]};continue
        used.add(path);o=load_json(files,path)
        require(set(o)=={"schemaVersion","attemptId","reservationId","finishedAt","status","requests","httpStatus","failureType","capture"} and
                o["schemaVersion"]==OUTCOME and o["attemptId"]==i and o["reservationId"]==identity(r)
                and timestamp(o["finishedAt"])>=when and o["status"] in ("captured_candidate","held")
                and o["requests"]==list(source.METHODS[:len(o["requests"])]),"Invalid source outcome")
        if o["status"]=="captured_candidate":
            require(o["requests"]==list(source.METHODS) and o["httpStatus"] is None and o["failureType"] is None,
                    "Capture outcome inconsistent")
            refs=o["capture"]["rawSha256"];require(set(refs)==set(source.METHODS),"Missing exact source bodies")
            raw={}
            for method,digest in refs.items():
                require(HEX.fullmatch(digest),"Invalid raw identity")
                path="raw/"+digest+".json";used.add(path);raw[method]=files[path]
                require(state.digest(raw[method])==digest,"Source body identity mismatch")
            replay,_=source.capture(p,lambda method,payload:raw[method])
            require(replay==o["capture"],"Archived population capture cannot reproduce")
            require(all(state.date(x["referenceDate"])<=timestamp(o["finishedAt"]).date() and
                        state.date(x["releaseTimeAsReported"][:10])<=timestamp(o["finishedAt"]).date()
                        for x in replay["observations"]),"Future observation in source capture")
        else:
            require(o["capture"] is None and type(o["failureType"]) is str and 0<len(o["failureType"])<=100 and
                    (o["httpStatus"] is None or type(o["httpStatus"]) is int and 100<=o["httpStatus"]<=599),"Held outcome malformed")
        last={**o,"reservedAt":r["reservedAt"]}
    require(used==set(files),"Unexpected unreferenced source journal files")
    return {"attemptCount":len(ids),"last":last}

def append(root,parent,known,add,message):
    require(not (set(known)&set(add)) and add,"Journal history cannot be overwritten")
    require(sum(len(v) for v in (*known.values(),*add.values()))<=MAX_TOTAL,"Source journal archive exhausted")
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/"index"),
                 GIT_AUTHOR_NAME="HalifaxData source journal",GIT_AUTHOR_EMAIL="halifaxdata-source@users.noreply.github.com",
                 GIT_COMMITTER_NAME="HalifaxData source journal",GIT_COMMITTER_EMAIL="halifaxdata-source@users.noreply.github.com")
        git(root,"read-tree",parent,env=env)
        for path,raw in sorted(add.items()):
            blob=git(root,"hash-object","-w","--stdin",data=raw).decode().strip()
            git(root,"update-index","--add","--cacheinfo","100644,"+blob+","+path,env=env)
        tree=git(root,"write-tree",env=env).decode().strip()
        commit=git(root,"commit-tree",tree,"-p",parent,"-m",message,env=env).decode().strip()
    require(tip(root)==parent,"Source journal moved; no request or history reset")
    git(root,"push","origin",commit+":"+REF)
    require(tip(root)==commit and read_tree(root,commit)=={**known,**add},"Source journal readback mismatch")
    return commit

def now():return dt.datetime.now(dt.timezone.utc)

def run(root,p,source_commit,*,fetch=source.request,clock=now):
    require(SHA.fullmatch(source_commit),"Exact source commit required")
    parent=tip(root);git(root,"fetch","--no-tags","--depth=1","origin",REF)
    require(git(root,"rev-parse","FETCH_HEAD").decode().strip()==parent,"Source journal moved during fetch")
    known=read_tree(root,parent);status=inspect(known,p);last=status["last"];when=clock()
    require(when.tzinfo is not None and when.utcoffset()==dt.timedelta(0),"UTC clock required")
    if last and last["status"]!="captured_candidate":
        return {"status":"blocked_pending_or_held_attempt","sourceRequests":0,"journalHead":parent}
    if last and when-timestamp(last["reservedAt"])<dt.timedelta(days=p["cadenceDays"]):
        return {"status":"cadence_not_due","sourceRequests":0,"journalHead":parent}
    require(status["attemptCount"]<MAX_ATTEMPTS,"Source attempt capacity exhausted")
    # Reserve before any source request. An interruption leaves a pending entry.
    i=f'{status["attemptCount"]+1:06d}';prefix="attempts/"+i+"/"
    r={"schemaVersion":RESERVATION,"attemptId":i,"scopeId":identity(p),"sourceCommit":source_commit,
       "reservedAt":when.isoformat(),"methods":list(source.METHODS),"maxRequests":3}
    reservation={prefix+"reservation.json":encode(r)}
    reserved=append(root,parent,known,reservation,"Reserve StatCan population attempt "+i)
    known={**known,**reservation}
    inspect(known,p)
    requests=[]
    def before(method,payload):
        require(len(requests)<3 and method==source.METHODS[len(requests)],"Source request budget/order")
        requests.append(method)
    raw={};capture=None;error=None;http=None
    try:
        capture,raw=source.capture(p,fetch,before_request=before)
        finished=clock()
        require(all(state.date(x["referenceDate"])<=finished.date() and state.date(x["releaseTimeAsReported"][:10])<=finished.date()
                    for x in capture["observations"]),"Future source observation")
    except Exception as exc:
        error=type(exc).__name__;http=exc.code if isinstance(exc,urllib.error.HTTPError) else None
        capture=None;raw={};finished=clock()
    require(finished>=when,"Source clock moved backwards; reservation remains pending")
    o={"schemaVersion":OUTCOME,"attemptId":i,"reservationId":identity(r),"finishedAt":finished.isoformat(),
       "status":"captured_candidate" if capture else "held","requests":requests,"httpStatus":http,"failureType":error,"capture":capture}
    add={prefix+"outcome.json":encode(o)}
    for body in raw.values():
        path="raw/"+state.digest(body)+".json"
        if path in known:require(known[path]==body,"Raw source identity collision")
        else:add[path]=body
    inspect({**known,**add},p)
    final=append(root,reserved,known,add,"Record StatCan population attempt "+i+" "+o["status"])
    return {"status":o["status"],"attemptId":i,"sourceRequests":len(requests),"journalHead":final,
            "httpStatus":http,"failureType":error,"observations":len(capture["observations"]) if capture else 0,
            "modelAdmissionAllowed":False,"publicationAllowed":False}

def apply_with_retained_hold(root,p,source_commit):
    """Operational entry only: distinct product IDs cannot clear a shared URL hold."""
    from government import operational_source_status as operations, statcan_labour as labour
    held=operations.hold(root)
    require(held["status"]=="held" and held["retryAllowed"] is False,
            "Retained labour hold requires separate reconciliation")
    shared=sorted({source.BASE+m for m in source.METHODS} &
                  {labour.BASE+m for m in held["requestMethods"]})
    if shared:
        return {"status":"blocked_shared_endpoint_hold","sourceRequests":0,
                "journalHead":tip(root),"heldSourceId":held["sourceId"],
                "heldJournalHead":held["journalHead"],"sharedURLs":shared,
                "actualPublisherDenialEstablished":False,
                "modelAdmissionAllowed":False,"publicationAllowed":False}
    return run(root,p,source_commit)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");parser.add_argument("--apply",action="store_true");parser.add_argument("--expect")
    a=parser.parse_args();require(a.check!=a.apply,"Select check or apply")
    p=source.admission()
    if a.check:print(identity(p));return
    root=state.ROOT;commit=git(root,"rev-parse","HEAD").decode().strip()
    require(os.environ.get("GITHUB_REPOSITORY")=="JeremyHennessy/HalifaxData" and os.environ.get("GITHUB_REF")=="refs/heads/main"
            and os.environ.get("GITHUB_EVENT_NAME") in ("push","schedule","workflow_dispatch")
            and os.environ.get("GITHUB_SHA")==commit and a.expect==identity(p),"Own-main verified scope required")
    require(git(root,"remote","get-url","origin").decode().strip() in
            ("https://github.com/JeremyHennessy/HalifaxData","https://github.com/JeremyHennessy/HalifaxData.git")
            and git(root,"status","--porcelain","--untracked-files=normal")==b"","Exact clean repository required")
    result=apply_with_retained_hold(root,p,commit)
    print(json.dumps(result,sort_keys=True))
    if result["status"]=="held":raise SystemExit(2)

if __name__=="__main__":main()
