"""One bounded independent provincial allocation PDF capture.
Retain an unmodified, attributed non-commercial research copy only after
exact document, row and total checks. No payment or actual budget inferred.
"""
import argparse
import datetime as dt
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import tempfile
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from government import city_state as state, evidence_recovery
from government import statcan_journal as journal
from government.simulation_receipts import git

ROOT=state.ROOT
REF="refs/heads/source-journal/bcsf-allocation-2026-27"
BRANCH="refs/heads/data/bcsf-allocation-2026-27-20261202"
REPO="JeremyHennessy/HalifaxData"
POLICY="government/bcsf-allocation-policy.json"
URL="https://www.novascotia.ca/sites/default/files/documents/1-3794/build-communities-strong-fund-community-stream-2026-27-municipal-allocations-en.pdf"
LIMIT=1048576
RES="attempts/000001/reservation.json"
OUT="attempts/000001/outcome.json"
SHA=re.compile(r"[0-9a-f]{40}")
HEX=re.compile(r"[0-9a-f]{64}")
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def encode(x): return journal.encode(x)
def need(ok,msg): state.require(ok,msg)
class Rejected(ValueError):
    def __init__(self,code,http=None):
        super().__init__(code);self.code=code;self.http=http
def check(ok,code):
    if not ok: raise Rejected(code)
def policy(root=ROOT):
    raw=(Path(root)/POLICY).read_bytes();p=json.loads(raw)
    need(raw==encode(p) and raw==encode(json.loads("{\"applicationPublicationAllowed\":false,\"attribution\":\"Government of Nova Scotia. Crown copyright acknowledged. Unmodified original retained only for non-commercial research and verification; not an official reproduction or government affiliation/endorsement.\",\"checkedOn\":\"2026-12-02\",\"commercialReuseAuthorized\":false,\"expiresOn\":\"2026-12-09\",\"fiscalLabel\":\"2026-27\",\"legacyHistoryComplete\":false,\"maxRequests\":1,\"maxResponseBytes\":1048576,\"method\":\"GET\",\"modelAdmissionAllowed\":false,\"publisher\":\"Government of Nova Scotia, Department of Municipal Affairs\",\"realWorldActionAllowed\":false,\"recurring\":false,\"requestURL\":\"https://www.novascotia.ca/sites/default/files/documents/1-3794/build-communities-strong-fund-community-stream-2026-27-municipal-allocations-en.pdf\",\"schemaVersion\":\"bcsf-allocation-one-capture-v1\",\"scope\":\"Published one-page municipal allocation schedule; not cash received, available funding, actual expenditure or municipal borrowing.\",\"sourceId\":\"ns-bcsf-community-allocation-2026-27\",\"sourceLandingURL\":\"https://www.novascotia.ca/build-communities-strong-fund-community-stream-municipalities\",\"terms\":\"https://www.novascotia.ca/copyright\"}")),"Exact allocation scope required")
    return raw,p
def admit(root=ROOT,today=None):
    raw,p=policy(root);today=today or dt.datetime.now(dt.timezone.utc).date()
    need(dt.date.fromisoformat(p["checkedOn"])<=today<dt.date.fromisoformat(p["expiresOn"]),"Scope review expired")
    held=evidence_recovery.inspect(root)["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]
    target=urllib.parse.urlsplit(URL)
    for u in held:
        q=urllib.parse.urlsplit(u)
        need(q.path!=target.path and u not in (p["sourceLandingURL"],p["requestURL"]),"Related allocation publication restriction")
    # No request may occur if the exact offline parser is unavailable.
    for cmd in ("pdftotext","pdfinfo"):
        import shutil
        need(shutil.which(cmd) is not None,"Required existing PDF parser unavailable")
    return raw,p
def normalize_text(text):
    check(type(text) is str and 0<len(text)<=65536,"text_size")
    check("BCSF Community stream 2026-27 Allocations" in text and "Municipality" in text and "Allocation" in text,"document_identity")
    rows=[]
    for line in text.splitlines():
        m=re.fullmatch(r"\s*(.+?)\s+\$\s*([0-9]{1,3}(?:,[0-9]{3})*\.\d{2})\s*",line)
        if m:
            label=" ".join(m[1].split());value=m[2]
            cents=int(Decimal(value.replace(",",""))*100)
            check(label and len(label)<=150 and cents>0,"allocation_row")
            rows.append((label,value,cents))
    check(len(rows)==50 and len({x[0] for x in rows})==50,"row_count_identity")
    check(rows[-1]==("Total","62,385,655.62",6238565562),"reported_total_identity")
    hrm=[(i,x) for i,x in enumerate(rows[:-1],1) if x[0]=="Halifax Regional Municipality"]
    check(hrm==[(2,("Halifax Regional Municipality","29,374,819.65",2937481965))],"halifax_allocation_identity")
    check(sum(x[2] for x in rows[:-1])==rows[-1][2],"allocation_sum_mismatch")
    return {"schemaVersion":"bcsf-2026-27-allocation-candidate-v1","classification":"source_reported_allocation_not_payment_or_available_funds",
            "sourceURL":URL,"sourceTitle":"BCSF Community stream 2026-27 Allocations","fiscalLabel":"2026-27",
            "recipientAsReported":"Halifax Regional Municipality","displayedAmount":"29,374,819.65","displayedTotal":"62,385,655.62",
            "sourceCurrencySymbol":"$","currencyCode":None,"sourceDollarCents":2937481965,"sourceTotalDollarCents":6238565562,
            "physicalPage":1,"municipalityRow":2,"municipalityRows":49,"fullTableSumMatched":True,
            "actualLedgerPostings":[],"cashReceived":None,"availableFunds":None,
            "modelAdmissionAllowed":False,"applicationPublicationAllowed":False,"realWorldActionAllowed":False,
            "attribution":"Government of Nova Scotia. Crown copyright acknowledged. Independent non-commercial factual extraction, not official or endorsed."}
def normalize(raw):
    check(type(raw) is bytes and 0<len(raw)<=LIMIT and raw.startswith(b"%PDF-"),"pdf_representation")
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/"source.pdf";f.write_bytes(raw)
        try:
            info=subprocess.run(["pdfinfo",str(f)],capture_output=True,check=True,timeout=10).stdout.decode("utf-8")
            check(re.search(r"^Pages:\s+1\s*$",info,re.M) is not None and re.search(r"^Encrypted:\s+no\s*$",info,re.M) is not None,"pdf_page_or_encryption")
            text=subprocess.run(["pdftotext","-layout","-f","1","-l","1",str(f),"-"],capture_output=True,check=True,timeout=10).stdout.decode("utf-8")
        except (subprocess.SubprocessError,UnicodeError):raise Rejected("pdf_parse") from None
        result=normalize_text(text)
        return {**result,"rawSha256":state.digest(raw)}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise urllib.error.HTTPError(req.full_url,code,"Redirect refused",headers,fp)
def request():
    req=urllib.request.Request(URL,headers={"Accept":"application/pdf","Accept-Encoding":"identity",
        "User-Agent":"HalifaxData-noncommercial-allocation-research/1.0"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=40) as resp:
        if resp.status!=200 or resp.geturl()!=URL:raise Rejected("unexpected_http",resp.status)
        if resp.headers.get_content_type()!="application/json" or resp.headers.get("Content-Encoding","identity")!="identity":
            raise Rejected("unexpected_representation",200)
        raw=resp.read(LIMIT+1)
    if not 0<len(raw)<=LIMIT:raise Rejected("response_size",200)
    return raw
def tip(root):
    a=git(root,"ls-remote","--heads","origin",REF).decode("ascii").strip().split("\t")
    need(len(a)==2 and SHA.fullmatch(a[0]) and a[1]==REF,"Initialized exact source journal required")
    return a[0]
def read_tree(root,parent):
    entries=git(root,"ls-tree","-r","-z",parent).split(b"\0")
    need(entries.pop()==b"" and len(entries)<=4,"Journal count bound")
    found={}
    for entry in entries:
        meta,path=entry.decode("ascii").split("\t");mode,kind,blob=meta.split()
        need(mode=="100644" and kind=="blob" and SHA.fullmatch(blob) and (path in ("scope.json",RES,OUT) or re.fullmatch(r"raw/[0-9a-f]{64}\.pdf",path)),"Unexpected journal entry")
        size=int(git(root,"cat-file","-s",blob));need(0<size<=LIMIT,"Journal file size bound")
        raw=git(root,"cat-file","blob",blob);need(len(raw)==size,"Journal byte count")
        if path.startswith("raw/"):need(path=="raw/"+state.digest(raw)+".pdf","PDF digest mismatch")
        found[path]=raw
    return found
def inspect(files,scope):
    need(files.get("scope.json")==scope,"Scope mismatch")
    if RES not in files:
        need(set(files)=={"scope.json"},"Unreserved history");return "unused"
    r=journal.load_json(files,RES)
    need(set(r)=={"schemaVersion","attemptId","scopeSha256","sourceCommit","reservedAt","requestURL","maxRequests","workflowRunId"} and
         r["schemaVersion"]=="bcsf-reservation-v1" and r["attemptId"]=="000001" and r["scopeSha256"]==state.digest(scope) and
         SHA.fullmatch(r["sourceCommit"]) and r["requestURL"]==URL and r["maxRequests"]==1,"Reservation mismatch")
    start=journal.timestamp(r["reservedAt"])
    if OUT not in files:
        need(set(files)=={"scope.json",RES},"Unexpected pending history");return "pending"
    o=journal.load_json(files,OUT)
    need(set(o)=={"schemaVersion","reservationSha256","finishedAt","status","sourceRequests","httpStatus","failureCode","failureType",
        "rawSha256","rawBytes","rawRetained","projectionSha256","observations","applicationPublicationAllowed","modelAdmissionAllowed"}
        and o["schemaVersion"]=="bcsf-outcome-v1" and o["reservationSha256"]==state.digest(files[RES]) and
        o["sourceRequests"]==1 and journal.timestamp(o["finishedAt"])>=start and
        o["applicationPublicationAllowed"] is False and o["modelAdmissionAllowed"] is False,"Outcome mismatch")
    if o["status"]=="captured_candidate":
        need(o["httpStatus"]==200 and o["failureCode"] is None and o["failureType"] is None and o["rawRetained"] is True and
            type(o["rawSha256"]) is str and HEX.fullmatch(o["rawSha256"]),"Capture mismatch")
        path="raw/"+o["rawSha256"]+".pdf"
        need(set(files)=={"scope.json",RES,OUT,path},"Unexpected archive")
        raw=files[path];p=normalize(raw)
        need(state.digest(raw)==o["rawSha256"] and len(raw)==o["rawBytes"] and state.digest(encode(p))==o["projectionSha256"] and
             p["municipalityRows"]==o["observations"],"Exact projection replay failed")
    else:
        need(o["status"]=="held" and set(files)=={"scope.json",RES,OUT} and o["rawRetained"] is False and
             o["projectionSha256"] is None and o["observations"]==0 and type(o["failureCode"]) is str and
             re.fullmatch(r"[a-z_]{1,80}",o["failureCode"]),"Invalid held outcome")
    return o["status"]
def append(root,parent,known,add,message):
    need(not set(known)&set(add),"Journal history immutable")
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/"index"),GIT_AUTHOR_NAME="HalifaxData source journal",
           GIT_AUTHOR_EMAIL="halifaxdata-source@users.noreply.github.com",GIT_COMMITTER_NAME="HalifaxData source journal",
           GIT_COMMITTER_EMAIL="halifaxdata-source@users.noreply.github.com")
        git(root,"read-tree",parent,env=env)
        for path,raw in sorted(add.items()):
            blob=git(root,"hash-object","-w","--stdin",data=raw).decode().strip()
            git(root,"update-index","--add","--cacheinfo","100644,"+blob+","+path,env=env)
        t=git(root,"write-tree",env=env).decode().strip()
        c=git(root,"commit-tree",t,"-p",parent,"-m",message,env=env).decode().strip()
    need(tip(root)==parent,"Journal moved")
    git(root,"push","origin",c+":"+REF)
    need(tip(root)==c and read_tree(root,c)=={**known,**add},"Journal readback failed")
    return c
def capture(root,scope,commit,fetch=request):
    parent=tip(root);git(root,"fetch","--no-tags","--depth=1","origin",REF)
    need(git(root,"rev-parse","FETCH_HEAD").decode().strip()==parent,"Journal moved")
    known=read_tree(root,parent);status=inspect(known,scope)
    if status!="unused":return {"status":"blocked_already_"+status,"sourceRequests":0,"journalHead":parent}
    r=encode({"schemaVersion":"bcsf-reservation-v1","attemptId":"000001","scopeSha256":state.digest(scope),
       "sourceCommit":commit,"reservedAt":now(),"requestURL":URL,"maxRequests":1,"workflowRunId":os.environ.get("GITHUB_RUN_ID")})
    reserved=append(root,parent,known,{RES:r},"Reserve one independent provincial allocation request")
    known={**known,RES:r};inspect(known,scope)
    raw=None;p=None;http=None;failure=None;kind=None
    try:
        raw=fetch();http=200;p=normalize(raw)
    except Rejected as e:
        failure=e.code;http=e.http if e.http is not None else http;kind="Rejected"
    except urllib.error.HTTPError as e:
        failure="http_error";http=e.code;kind="HTTPError"
    except (OSError,urllib.error.URLError,TimeoutError):
        failure="transport_error";kind="TransportError"
    except Exception:
        failure="unexpected_validation_error";kind="UnexpectedError"
    status="captured_candidate" if p is not None else "held"
    o={"schemaVersion":"bcsf-outcome-v1","reservationSha256":state.digest(r),"finishedAt":now(),"status":status,
       "sourceRequests":1,"httpStatus":http,"failureCode":failure,"failureType":kind,
       "rawSha256":state.digest(raw) if type(raw) is bytes and 0<len(raw)<=LIMIT else None,
       "rawBytes":len(raw) if type(raw) is bytes and 0<len(raw)<=LIMIT else None,"rawRetained":p is not None,
       "projectionSha256":state.digest(encode(p)) if p is not None else None,
       "observations":p["municipalityRows"] if p is not None else 0,"applicationPublicationAllowed":False,"modelAdmissionAllowed":False}
    add={OUT:encode(o)}
    if p is not None:add["raw/"+o["rawSha256"]+".pdf"]=raw
    inspect({**known,**add},scope)
    final=append(root,reserved,known,add,"Record provincial allocation attempt "+status)
    return {**o,"journalHead":final}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--capture",action="store_true");args=a.parse_args()
    scope,p=admit()
    if not args.capture:print(json.dumps({"scopeSha256":state.digest(scope),"sourceRequests":0}));return
    commit=git(ROOT,"rev-parse","HEAD").decode().strip()
    need(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_EVENT_NAME")=="push" and
         os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("GITHUB_SHA")==commit and SHA.fullmatch(commit),
         "Exact isolated branch workflow required")
    need(git(ROOT,"status","--porcelain","--untracked-files=normal")==b"","Clean checkout required")
    result=capture(ROOT,scope,commit);print(json.dumps(result,sort_keys=True))
    if result["status"]=="held":raise SystemExit(2)
if __name__=="__main__":main()
