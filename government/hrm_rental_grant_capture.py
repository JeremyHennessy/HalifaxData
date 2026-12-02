"""One fixed organisational grant record; no generic scraping, retries or payment inference."""
import argparse
import datetime as dt
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from government import city_state as state, evidence_recovery, source_admission, statcan_journal as journal
from government.simulation_receipts import git
from government.boc_overnight_capture import NoRedirect

ROOT=state.ROOT
REF="refs/heads/source-journal/hrm-rental-grant-20261202"
BRANCH="refs/heads/data/hrm-rental-grant-20261202"
POLICY="government/hrm-rental-grant-policy.json"
URL="https://search.open.canada.ca/grants/record/infc,278-2024-2025-Q4-00058,current"
LIMIT=524288
RES="attempts/000001/reservation.json"
OUT="attempts/000001/outcome.json"
def need(ok,msg):state.require(ok,msg)
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def encode(x):return journal.encode(x)
def policy(root=ROOT):
    raw=(Path(root)/POLICY).read_bytes();p=json.loads(raw)
    need(raw==encode(p) and p["schemaVersion"]=="federal-grant-fixed-record-v1" and p["url"]==URL
         and p["inventoryReference"]=="SI034" and p["maxRequests"]==1 and p["maxResponseBytes"]==LIMIT
         and p["method"]=="GET" and p["recurring"] is False and p["rawHtmlRetentionAllowed"] is False
         and p["applicationPublicationAllowed"] is False and p["modelAdmissionAllowed"] is False
         and p["realWorldActionAllowed"] is False,"Exact scope required")
    f=p["expectedFields"]
    need(set(f)=={"Title","Agreement Number","Agreement Value","Agreement Date","Organization","Location","Reference Number",
         "Agreement Type","Report Type","Recipient's Legal Name","Program"} and
         f["Reference Number"]=="278-2024-2025-Q4-00058" and f["Recipient's Legal Name"]=="Halifax Regional Municipality"
         and f["Agreement Value"]=="$1,200,000.00" and f["Agreement Date"]=="Mar 13, 2025 - Mar 31, 2027"
         and f["Agreement Type"]=="Grant" and f["Program"]=="Short-Term Rental Enforcement Fund","Scope field mismatch")
    return raw,p
def admit(root=ROOT):
    raw,p=policy(root);today=dt.datetime.now(dt.timezone.utc).date()
    need(state.date(p["checkedOn"])<=today<state.date(p["expiresOn"]),"Expired scope")
    inventory=source_admission.inspect(root);s=next(e for e in inventory["entries"] if e["id"]=="SI034")
    need(s["url"]=="https://search.open.canada.ca/grants/" and not s["retainedPauseNotes"] and not s["retainedExactAccessHoldStatements"],"Grant inventory hold")
    held=evidence_recovery.inspect(root)["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]
    need(not any(urlsplit(u).hostname=="search.open.canada.ca" for u in held),"Related search service hold")
    # Different dataset and search service from retained federal catalogue URL holds.
    # No requests to the unavailable schema or bulk CSV; no circumvention.
    return raw,p

def clean(s):return " ".join(s.split())
class Text(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.hidden=0;self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style","noscript"):self.hidden+=1
    def handle_endtag(self,tag):
        if tag in ("script","style","noscript") and self.hidden:self.hidden-=1
    def handle_data(self,data):
        if not self.hidden and data.strip():self.parts.append(data)
class Reject(ValueError):
    def __init__(self,code):super().__init__(code);self.code=code
def check(ok,code):
    if not ok:raise Reject(code)
def normalize(raw,p):
    check(type(raw) is bytes and 0<len(raw)<=LIMIT,"response_size")
    try:s=raw.decode("utf-8")
    except UnicodeError:raise Reject("encoding") from None
    parser=Text();parser.feed(s);parser.close()
    one=clean(" ".join(parser.parts))
    # Separate extraction using tag removal rather than HTMLParser. The exact
    # independently discovered label/value pair must occur once in both views.
    no_script=re.sub(r"<(script|style|noscript)\b[^>]*>.*?</\1\s*>"," ",s,flags=re.I|re.S)
    two=clean(html.unescape(re.sub(r"<[^>]*>"," ",re.sub(r"<!--.*?-->"," ",no_script,flags=re.S))))
    pairs={}
    for k,v in p["expectedFields"].items():
        pattern=re.compile(r"(?<!\w)"+re.escape(k)+r"\s*:\s*"+re.escape(v)+r"(?!\w)")
        check(len(pattern.findall(one))==len(pattern.findall(two))==1,"field_"+re.sub(r"[^a-z]+","_",k.lower()).strip("_"))
        pairs[k]=v
    # Only the licensed organisational data fields are retained. HTML, scripts,
    # official marks, free text, cookies and unrelated fields are not archived.
    return {"schemaVersion":"federal-grant-field-extract-v1","sourceURL":URL,"fields":pairs,
            "rawResponseSha256AsRecorded":state.digest(raw),"rawResponseBytesAsRecorded":len(raw),
            "fullRawResponseRetained":False,"twoTextExtractorsMatched":True,"independentWebDiscoveryMatched":True}
def fetch():
    req=urllib.request.Request(URL,headers={"Accept":"text/html","Accept-Encoding":"identity","User-Agent":"HalifaxData-bounded-grant-context/1.0"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=40) as resp:
        check(resp.status==200 and resp.geturl()==URL,"response_identity")
        check(resp.headers.get_content_type()=="text/html" and resp.headers.get("Content-Encoding","identity")=="identity","representation")
        raw=resp.read(LIMIT+1)
    check(0<len(raw)<=LIMIT,"response_size")
    return raw
def tip(root):
    x=git(root,"ls-remote","--heads","origin",REF).decode().strip().split("\t")
    need(len(x)==2 and journal.SHA.fullmatch(x[0]) and x[1]==REF,"Exact initialized journal required");return x[0]
def append(root,parent,known,add,message):
    need(not set(known)&set(add),"Immutable journal")
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/"index"),GIT_AUTHOR_NAME="HalifaxData source journal",
                 GIT_AUTHOR_EMAIL="halifaxdata-source@users.noreply.github.com",GIT_COMMITTER_NAME="HalifaxData source journal",
                 GIT_COMMITTER_EMAIL="halifaxdata-source@users.noreply.github.com")
        git(root,"read-tree",parent,env=env)
        for path,raw in sorted(add.items()):
            blob=git(root,"hash-object","-w","--stdin",data=raw).decode().strip()
            git(root,"update-index","--add","--cacheinfo","100644,"+blob+","+path,env=env)
        tree=git(root,"write-tree",env=env).decode().strip()
        commit=git(root,"commit-tree",tree,"-p",parent,"-m",message,env=env).decode().strip()
    need(tip(root)==parent,"Journal advanced")
    git(root,"push","origin",commit+":"+REF)
    need(tip(root)==commit and journal.read_tree(root,commit)=={**known,**add},"Journal readback mismatch")
    return commit
def capture(root,scope,p,commit,request=fetch):
    parent=tip(root);git(root,"fetch","--no-tags","--depth=1","origin",REF)
    need(git(root,"rev-parse","FETCH_HEAD").decode().strip()==parent,"Journal advanced")
    known=journal.read_tree(root,parent);need(known.get("scope.json")==scope,"Scope identity mismatch")
    if RES in known:return {"status":"blocked_prior_reservation","sourceRequests":0,"journalHead":parent}
    need(set(known)=={"scope.json"},"Unexpected journal")
    r=encode({"schemaVersion":"grant-record-reservation-v1","attemptId":"000001","scopeSha256":state.digest(scope),
              "sourceCommit":commit,"reservedAt":now(),"requestURL":URL,"maxRequests":1,"workflowRunId":os.environ.get("GITHUB_RUN_ID")})
    reserved=append(root,parent,known,{RES:r},"Reserve one independent organisational grant record request")
    known={**known,RES:r};raw=None;data=None;http=None;failure=None
    try:
        raw=request();http=200;data=normalize(raw,p)
    except urllib.error.HTTPError as e:http=e.code;failure="http_error"
    except Reject as e:failure=e.code
    except (OSError,TimeoutError):failure="transport_error"
    except Exception:failure="unexpected_validation_error"
    status="captured_candidate" if data is not None else "held"
    saved=encode(data) if data is not None else None
    o={"schemaVersion":"grant-record-outcome-v1","reservationSha256":state.digest(r),"finishedAt":now(),"status":status,
       "sourceRequests":1,"httpStatus":http,"failureCode":failure,"rawResponseSha256AsRecorded":state.digest(raw) if isinstance(raw,bytes) and 0<len(raw)<=LIMIT else None,
       "rawResponseBytesAsRecorded":len(raw) if isinstance(raw,bytes) and 0<len(raw)<=LIMIT else None,
       "fullRawResponseRetained":False,"fieldExtractSha256":state.digest(saved) if saved else None,"recordsAdmitted":0,
       "candidateRecords":1 if saved else 0,"applicationPublicationAllowed":False,"modelAdmissionAllowed":False}
    add={OUT:encode(o)}
    if saved:add["raw/"+state.digest(saved)+".json"]=saved
    final=append(root,reserved,known,add,"Record bounded federal grant disclosure "+status)
    return {**o,"journalHead":final}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--capture",action="store_true");args=a.parse_args()
    scope,p=admit()
    if not args.capture:print(json.dumps({"scopeSha256":state.digest(scope),"sourceRequests":0}));return
    commit=git(ROOT,"rev-parse","HEAD").decode().strip()
    need(os.environ.get("GITHUB_REPOSITORY")=="JeremyHennessy/HalifaxData" and os.environ.get("GITHUB_EVENT_NAME")=="push"
         and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("GITHUB_SHA")==commit and journal.SHA.fullmatch(commit),"Exact isolated workflow required")
    need(git(ROOT,"status","--porcelain","--untracked-files=normal")==b"","Clean checkout required")
    result=capture(ROOT,scope,p,commit);print(json.dumps(result,sort_keys=True))
    if result["status"]!="captured_candidate":raise SystemExit(2)
if __name__=="__main__":main()
