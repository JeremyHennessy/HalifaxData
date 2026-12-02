"""One Bank of Canada Valet historical capture, never a municipal rate or balance."""
import argparse
import datetime as dt
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from government import city_state as state, evidence_recovery
from government import statcan_journal as journal
from government.simulation_receipts import git

ROOT=state.ROOT
REF="refs/heads/source-journal/boc-overnight-2025"
BRANCH="refs/heads/data/boc-overnight-2025-20261202"
REPO="JeremyHennessy/HalifaxData"
POLICY="government/boc-overnight-policy.json"
SERIES="V39079"
URL="https://www.bankofcanada.ca/valet/observations/V39079/json?start_date=2025-01-01&end_date=2025-12-31"
TERMS="https://www.bankofcanada.ca/terms/"
LIMIT=262144
START=dt.date(2025,1,1)
END=dt.date(2025,12,31)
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
def decode(raw):
    check(type(raw) is bytes and 0<len(raw)<=LIMIT,"response_size")
    def pairs(items):
        out={}
        for k,v in items:
            check(k not in out,"duplicate_json_key");out[k]=v
        return out
    def invalid(_):raise Rejected("nonfinite_json")
    try:return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=invalid)
    except (UnicodeError,json.JSONDecodeError):raise Rejected("invalid_json") from None
def policy(root=ROOT):
    raw=(Path(root)/POLICY).read_bytes();p=decode(raw)
    need(raw==encode(p),"Noncanonical scope")
    expected={"schemaVersion":"boc-overnight-fixed-window-v1","sourceId":"boc-overnight-2025","publisher":"Bank of Canada",
        "series":SERIES,"measure":"target_for_overnight_rate","geography":"Canada","frequency":"business_daily","unit":"percent",
        "validStart":START.isoformat(),"validEnd":END.isoformat(),"requestURL":URL,"method":"GET","maxRequests":1,
        "maxResponseBytes":LIMIT,"terms":TERMS,"apiGuide":"https://www.bankofcanada.ca/valet-api-how-to/",
        "apiSpec":"https://www.bankofcanada.ca/valet/static/swagger/api-en.yml","checkedOn":"2026-12-02","expiresOn":"2026-12-09",
        "attribution":"Bank of Canada; HalifaxData normalizes dates and values from Valet series V39079. No endorsement.",
        "legacyHistoryComplete":False,"recurring":False,"modelAdmissionAllowed":False,"applicationPublicationAllowed":False,
        "realWorldActionAllowed":False}
    need(p==expected,"Exact fixed historical scope required")
    return raw,p
def admit(root=ROOT,today=None):
    raw,p=policy(root);today=today or dt.datetime.now(dt.timezone.utc).date()
    need(dt.date.fromisoformat(p["checkedOn"])<=today<dt.date.fromisoformat(p["expiresOn"]),"Scope review expired")
    held=evidence_recovery.inspect(root)["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]
    for u in held:
        h=(urllib.parse.urlsplit(u).hostname or "").lower()
        need(not any(h==d or h.endswith("."+d) for d in ("bankofcanada.ca","banqueducanada.ca")),"Related publisher restriction")
    return raw,p
def public_text(s,maxlen):
    return type(s) is str and 0<len(s)<=maxlen and all(c.isprintable() for c in s) and not any(x in s.lower() for x in ("<",">","@", "javascript:"))
def normalize(raw):
    d=decode(raw);check(type(d) is dict and set(d)=={"terms","seriesDetail","observations"},"response_schema")
    check(d["terms"]=={"url":TERMS},"terms_identity")
    sd=d["seriesDetail"];check(type(sd) is dict and set(sd)=={SERIES},"series_identity")
    m=sd[SERIES]
    check(type(m) is dict and {"label","description"}<=set(m)<= {"label","description","dimension","dateFormat","metadata"},"metadata_schema")
    check(public_text(m["label"],200) and public_text(m["description"],500),"metadata_text")
    labels=(m["label"]+" "+m["description"]).lower()
    check("target" in labels and "overnight rate" in labels,"measure_identity")
    if "dimension" in m:check(m["dimension"]=={"key":"d","name":"Date"},"date_dimension")
    if "dateFormat" in m:check(m["dateFormat"]=="daily","date_format")
    if "metadata" in m:
        x=m["metadata"]
        check(type(x) is dict and set(x)<= {"frequency","unit","unit_symbol"} and x.get("unit")=="Percent" and
              x.get("frequency")=="Business daily" and x.get("unit_symbol","%")=="%","unit_frequency_identity")
    obs=d["observations"];check(type(obs) is list and 0<len(obs)<=261,"observation_count")
    rows=[];seen=set()
    for row in obs:
        check(type(row) is dict and set(row)=={"d",SERIES},"observation_schema")
        s=row["d"];check(type(s) is str and re.fullmatch(r"2025-\d{2}-\d{2}",s) is not None,"date_identity")
        try:date=dt.date.fromisoformat(s)
        except ValueError:raise Rejected("date_identity") from None
        check(START<=date<=END and date.weekday()<5 and date not in seen,"date_scope_or_duplicate")
        seen.add(date);v=row[SERIES]
        check(type(v) is dict and set(v)=={"v"},"value_schema")
        text=v["v"]
        check(type(text) is str and re.fullmatch(r"\d{1,2}(?:\.\d{1,6})?",text) is not None,"rate_representation")
        n=Decimal(text);check(0<=n<=25,"rate_range")
        rows.append({"observationDate":s,"ratePercentAsReported":text})
    rows.sort(key=lambda x:x["observationDate"])
    weekdays=[START+dt.timedelta(days=i) for i in range((END-START).days+1) if (START+dt.timedelta(days=i)).weekday()<5]
    missing=[x.isoformat() for x in weekdays if x not in seen]
    return {"schemaVersion":"boc-overnight-context-v1","classification":"historical_national_policy_rate_not_municipal_borrowing_rate",
        "series":SERIES,"publisher":"Bank of Canada","geography":"Canada","unit":"percent","frequency":"business_daily",
        "sourceURL":URL,"terms":TERMS,"rawSha256":state.digest(raw),"validStart":START.isoformat(),"validEnd":END.isoformat(),
        "reportedDays":len(rows),"unreportedWeekdays":missing,"observations":rows,
        "currentRate":None,"municipalBorrowingRate":None,"actualLedgerEligible":False,"empiricalPolicyValidation":False,
        "realWorldActionAllowed":False}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise urllib.error.HTTPError(req.full_url,code,"Redirect refused",headers,fp)
def request():
    req=urllib.request.Request(URL,headers={"Accept":"application/json","Accept-Encoding":"identity",
        "User-Agent":"HalifaxData-historical-macro-context/1.0"})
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
    files=journal.read_tree(root,parent)
    need(len(files)<=4 and all(0<len(v)<=LIMIT for v in files.values()),"Journal size bound")
    return files
def inspect(files,scope):
    need(files.get("scope.json")==scope,"Scope mismatch")
    if RES not in files:
        need(set(files)=={"scope.json"},"Unreserved history");return "unused"
    r=journal.load_json(files,RES)
    need(set(r)=={"schemaVersion","attemptId","scopeSha256","sourceCommit","reservedAt","requestURL","maxRequests","workflowRunId"} and
         r["schemaVersion"]=="boc-reservation-v1" and r["attemptId"]=="000001" and r["scopeSha256"]==state.digest(scope) and
         SHA.fullmatch(r["sourceCommit"]) and r["requestURL"]==URL and r["maxRequests"]==1,"Reservation mismatch")
    start=journal.timestamp(r["reservedAt"])
    if OUT not in files:
        need(set(files)=={"scope.json",RES},"Unexpected pending history");return "pending"
    o=journal.load_json(files,OUT)
    need(set(o)=={"schemaVersion","reservationSha256","finishedAt","status","sourceRequests","httpStatus","failureCode","failureType",
        "rawSha256","rawBytes","rawRetained","projectionSha256","observations","applicationPublicationAllowed","modelAdmissionAllowed"}
        and o["schemaVersion"]=="boc-outcome-v1" and o["reservationSha256"]==state.digest(files[RES]) and
        o["sourceRequests"]==1 and journal.timestamp(o["finishedAt"])>=start and
        o["applicationPublicationAllowed"] is False and o["modelAdmissionAllowed"] is False,"Outcome mismatch")
    if o["status"]=="captured_candidate":
        need(o["httpStatus"]==200 and o["failureCode"] is None and o["failureType"] is None and o["rawRetained"] is True and
            type(o["rawSha256"]) is str and HEX.fullmatch(o["rawSha256"]),"Capture mismatch")
        path="raw/"+o["rawSha256"]+".json"
        need(set(files)=={"scope.json",RES,OUT,path},"Unexpected archive")
        raw=files[path];p=normalize(raw)
        need(state.digest(raw)==o["rawSha256"] and len(raw)==o["rawBytes"] and state.digest(encode(p))==o["projectionSha256"] and
             p["reportedDays"]==o["observations"],"Exact projection replay failed")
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
    r=encode({"schemaVersion":"boc-reservation-v1","attemptId":"000001","scopeSha256":state.digest(scope),
       "sourceCommit":commit,"reservedAt":now(),"requestURL":URL,"maxRequests":1,"workflowRunId":os.environ.get("GITHUB_RUN_ID")})
    reserved=append(root,parent,known,{RES:r},"Reserve one independent historical Valet request")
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
    o={"schemaVersion":"boc-outcome-v1","reservationSha256":state.digest(r),"finishedAt":now(),"status":status,
       "sourceRequests":1,"httpStatus":http,"failureCode":failure,"failureType":kind,
       "rawSha256":state.digest(raw) if type(raw) is bytes and 0<len(raw)<=LIMIT else None,
       "rawBytes":len(raw) if type(raw) is bytes and 0<len(raw)<=LIMIT else None,"rawRetained":p is not None,
       "projectionSha256":state.digest(encode(p)) if p is not None else None,
       "observations":p["reportedDays"] if p is not None else 0,"applicationPublicationAllowed":False,"modelAdmissionAllowed":False}
    add={OUT:encode(o)}
    if p is not None:add["raw/"+o["rawSha256"]+".json"]=raw
    inspect({**known,**add},scope)
    final=append(root,reserved,known,add,"Record Bank of Canada historical attempt "+status)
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
