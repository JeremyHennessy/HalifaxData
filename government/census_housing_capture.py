"""One bounded 2021 Census Profile aggregate housing capture.

Distinct Census product and publisher download route, not the held WDS
population/labour endpoints. No retry, redirect, collection scheduler, model
admission or public-app publication. Retain exact qualified archive in an
isolated journal; keep precise bounded failure codes if rejected.
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
from html.parser import HTMLParser
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from government import city_state as state, evidence_recovery
from government import statcan_journal as journal
from government.simulation_receipts import git

ROOT=state.ROOT
REF="refs/heads/source-journal/census-housing-2021"
BRANCH="refs/heads/data/census-housing-2021-20261202"
REPO="JeremyHennessy/HalifaxData"
POLICY="government/census-housing-policy.json"
LANDING="https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/details/download-telecharger.cfm?Lang=E"
PREFIX="/census-recensement/2021/dp-pd/prof/details/"
DGUID="2021A00051209034"
LIMIT=8388608
LANDING_LIMIT=524288
UNZIP_LIMIT=67108864
RES="attempts/000001/reservation.json"
LINK="attempts/000001/download-link.json"
OUT="attempts/000001/outcome.json"
HEX=re.compile(r"[a-f0-9]{64}")
SHA=re.compile(r"[a-f0-9]{40}")
HEADER=("CENSUS_YEAR","DGUID","ALT_GEO_CODE","GEO_LEVEL","GEO_NAME","TNR_SF","TNR_LF","DATA_QUALITY_FLAG","CHARACTERISTIC_ID","CHARACTERISTIC_NAME","CHARACTERISTIC_NOTE")
TARGETS={1:("Population, 2021",439819),4:("Total private dwellings",200473),5:("Private dwellings occupied by usual residents",190512)}
def need(ok,msg):state.require(ok,msg)
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def encode(v):return journal.encode(v)
class Rejected(ValueError):
    def __init__(self,code):super().__init__(code);self.code=code
def check(ok,code):
    if not ok:raise Rejected(code)
def policy(root=ROOT):
    raw=(Path(root)/POLICY).read_bytes()
    expected={"applicationPublicationAllowed":False,"attribution":"Statistics Canada, Census of Population, 2021, Census Profile (98-401-X2021018). HalifaxData selects aggregate observations; no endorsement.","catalogue":"98-401-X2021018","catalogueURL":"https://www150.statcan.gc.ca/n1/en/catalogue/98-401-X2021018","checkedOn":"2026-12-02","dguid":"2021A00051209034","expiresOn":"2026-12-09","geography":"Halifax census subdivision, 2021 boundaries","landingURL":"https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/details/download-telecharger.cfm?Lang=E","legacyHistoryComplete":False,"licence":"https://www.statcan.gc.ca/en/terms-conditions/open-licence","licenceFAQ":"https://www.statcan.gc.ca/en/terms-conditions/open-licence-faq","maxLandingBytes":524288,"maxRequests":2,"maxUncompressedBytes":67108864,"maxZipBytes":8388608,"modelAdmissionAllowed":False,"publisher":"Statistics Canada","realWorldActionAllowed":False,"recurring":False,"schemaVersion":"census-housing-profile-one-capture-v1","scope":"Publisher's standard English Nova Scotia CSD comprehensive public aggregate census profile ZIP, historical housing and household baseline; no microdata","sgc":"1209034","sourceId":"statcan-census-2021-ns-csd-housing","year":2021}
    p=json.loads(raw)
    need(raw==encode(p) and p==expected,"Exact census scope required")
    return raw,p
def admit(root=ROOT,today=None):
    raw,p=policy(root);today=today or dt.datetime.now(dt.timezone.utc).date()
    need(state.date(p["checkedOn"])<=today<state.date(p["expiresOn"]),"Scope review expired")
    held=evidence_recovery.inspect(root)["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]
    for u in held:
        q=urllib.parse.urlsplit(u)
        need(not (q.hostname=="www12.statcan.gc.ca" and q.path.startswith(PREFIX)),"Related census profile restriction")
    return raw,p

class Rows(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.rows=[];self.row=None;self.href=None;self.label=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="tr":self.row={"text":[],"links":[]}
        if tag=="a" and self.row is not None:self.href=a.get("href");self.label=[]
    def handle_data(self,data):
        if self.row is not None:self.row["text"].append(data)
        if self.href is not None:self.label.append(data)
    def handle_endtag(self,tag):
        if tag=="a":
            if self.row is not None and self.href is not None:self.row["links"].append((" ".join(self.label),self.href))
            self.href=None;self.label=[]
        if tag=="tr" and self.row is not None:self.rows.append(self.row);self.row=None
def resolve_link(raw):
    check(type(raw) is bytes and 0<len(raw)<=LANDING_LIMIT,"landing_size")
    try:html=raw.decode("utf-8-sig")
    except UnicodeError:raise Rejected("landing_encoding") from None
    parser=Rows();parser.feed(html)
    rows=[]
    for row in parser.rows:
        label=" ".join(" ".join(row["text"]).split())
        if re.search(r"Census subdivisions \(CSDs\)\s*[-–]\s*Nova Scotia only",label):
            candidates=[href for text,href in row["links"] if re.match(r"\s*CSV\s*\(",text,re.I)]
            check(len(candidates)==1,"csv_link_ambiguity");rows.append(candidates[0])
    check(len(rows) in (1,2),"nova_scotia_row_ambiguity")
    u=urllib.parse.urljoin(LANDING,rows[0]);q=urllib.parse.urlsplit(u)
    check(q.scheme=="https" and q.netloc=="www12.statcan.gc.ca" and q.path.startswith(PREFIX) and not q.fragment and not q.username,"download_origin")
    query=urllib.parse.parse_qs(q.query,keep_blank_values=True)
    # Match the publisher's row to the intended product; never follow a
    # general redirect, arbitrary link or confidence-interval variant.
    static=(q.path.rsplit("/",1)[-1] in ("98-401-X2021018_English_CSV_data.zip","98-401-X2021018_eng_CSV.zip") and not q.query)
    dynamic=(q.path.endswith("/GetFile.cfm") and query=={"Lang":["E"],"FILETYPE":["CSV"],"GEONO":["018"]} and "/comp/" not in q.path)
    check(static or dynamic,"download_product_identity")
    return u

def archive_rows(raw):
    check(type(raw) is bytes and 0<len(raw)<=LIMIT,"archive_size")
    try:z=zipfile.ZipFile(io.BytesIO(raw))
    except zipfile.BadZipFile:raise Rejected("invalid_zip") from None
    with z:
        members=z.infolist()
        check(0<len(members)<=20 and len({x.filename for x in members})==len(members),"archive_members")
        check(sum(x.file_size for x in members)<=UNZIP_LIMIT,"archive_expansion")
        for x in members:
            name=PurePosixPath(x.filename)
            check(not name.is_absolute() and ".." not in name.parts and "\\" not in x.filename and
                  not x.flag_bits&1 and (x.is_dir() or name.suffix.lower() in (".csv",".txt")) and
                  (x.external_attr>>16)&0o170000!=0o120000,"archive_member_type")
        candidates=[]
        for x in members:
            if x.is_dir() or not x.filename.lower().endswith(".csv"):continue
            with z.open(x) as stream:
                prefix=stream.read(8192)
            # Census English CSV is generally UTF-8 or Windows-1252.
            encoding="utf-8-sig"
            try:line=prefix.splitlines()[0].decode(encoding)
            except (UnicodeError,IndexError):
                encoding="cp1252"
                try:line=prefix.splitlines()[0].decode(encoding)
                except (UnicodeError,IndexError):continue
            head=next(csv.reader([line]))
            if tuple(head[:len(HEADER)])==HEADER:candidates.append((x,head,encoding))
        check(len(candidates)==1,"data_csv_identity")
        x,head,encoding=candidates[0]
        count_col=head.index("C1_COUNT_TOTAL") if "C1_COUNT_TOTAL" in head else -1
        rate_col=head.index("C10_RATE_TOTAL") if "C10_RATE_TOTAL" in head else -1
        check(count_col>=11 and rate_col>count_col and rate_col+1<len(head) and head[count_col+1].startswith("SYMBOL") and head[rate_col+1].startswith("SYMBOL"),"data_total_columns")
        # CSV may have Windows-1252 in labels even though the header is ASCII.
        data=z.read(x)
        try:decoded=data.decode("utf-8-sig")
        except UnicodeError:
            try:decoded=data.decode("cp1252")
            except UnicodeError:raise Rejected("csv_encoding") from None
        reader=csv.reader(io.StringIO(decoded,newline=""),strict=True)
        check(next(reader)==head,"header_mismatch")
        rows=[];seen=set();scanned=0
        for line,row in enumerate(reader,2):
            scanned+=1
            check(scanned<=400000 and len(row)==len(head),"csv_shape")
            if row[1]!=DGUID:continue
            check(row[0]=="2021" and row[2]=="1209034" and row[3]=="Census subdivision" and row[4] in ("Halifax","Halifax, Regional municipality","Halifax (RGM)"),"halifax_identity")
            check(re.fullmatch(r"[0-9]{1,5}",row[8]) and int(row[8]) not in seen and 0<len(row[9].strip())<=500,"characteristic_identity")
            seen.add(int(row[8]))
            rows.append({"id":int(row[8]),"label":row[9].strip(),"note":row[10],"countTotal":row[count_col],"countSymbol":row[count_col+1],"rateTotal":row[rate_col],"rateSymbol":row[rate_col+1],"qualityFlag":row[7],"tnrShort":row[5],"tnrLong":row[6],"csvLine":line})
        check(1000<=len(rows)<=4000,"halifax_characteristic_coverage")
        by={r["id"]:r for r in rows}
        for key,(label,value) in TARGETS.items():
            check(key in by and by[key]["label"]==label and by[key]["countTotal"].replace(",","")==str(value) and by[key]["countSymbol"] in ("",None),"census_count_crosscheck")
        return {"schemaVersion":"census-profile-historical-candidate-v1","dguid":DGUID,"year":2021,"member":x.filename,
                "archiveSha256":state.digest(raw),"csvSha256":state.digest(data),"scannedRows":scanned,"rows":rows,
                "applicationPublicationAllowed":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):raise urllib.error.HTTPError(req.full_url,code,"Redirect refused",headers,fp)
def get(url,limit):
    req=urllib.request.Request(url,headers={"User-Agent":"HalifaxData-historical-census-profile/1.0","Accept-Encoding":"identity"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=45) as resp:
        check(resp.status==200 and resp.geturl()==url and resp.headers.get("Content-Encoding","identity")=="identity","unexpected_representation")
        raw=resp.read(limit+1)
    check(0<len(raw)<=limit,"response_size")
    return raw

def tip(root):
    x=git(root,"ls-remote","--heads","origin",REF).decode().strip().split("\t")
    need(len(x)==2 and SHA.fullmatch(x[0]) and x[1]==REF,"Exact initialized journal required")
    return x[0]
def read_tree(root,parent):
    result={}
    entries=git(root,"ls-tree","-r","-z",parent).split(b"\0");need(entries.pop()==b"" and len(entries)<=6,"Journal bound")
    for item in entries:
        meta,path=item.decode("ascii").split("\t");mode,kind,blob=meta.split()
        need(mode=="100644" and kind=="blob" and SHA.fullmatch(blob) and (path in ("scope.json",RES,LINK,OUT) or re.fullmatch(r"raw/[a-f0-9]{64}\.zip",path) or path=="candidate.json"),"Journal path")
        n=int(git(root,"cat-file","-s",blob))
        need(0<n<=LIMIT if path.startswith("raw/") else 0<n<=2097152,"Journal size")
        raw=git(root,"cat-file","blob",blob);need(len(raw)==n,"Journal byte count")
        if path.startswith("raw/"):need(path=="raw/"+state.digest(raw)+".zip","Archive identity")
        result[path]=raw
    return result
def inspect(files,scope):
    need(files.get("scope.json")==scope,"Scope mismatch")
    if RES not in files:need(set(files)=={"scope.json"},"Unreserved journal");return "unused"
    r=journal.load_json(files,RES)
    need(r["schemaVersion"]=="census-profile-reservation-v1" and r["scopeSha256"]==state.digest(scope) and r["landingURL"]==LANDING and r["maxRequests"]==2 and SHA.fullmatch(r["sourceCommit"]),"Reservation mismatch")
    t=journal.timestamp(r["reservedAt"])
    if LINK in files:
        link=journal.load_json(files,LINK)
        need(link["reservationSha256"]==state.digest(files[RES]) and HEX.fullmatch(link["landingSha256"]) and 0<link["landingBytes"]<=LANDING_LIMIT and journal.timestamp(link["resolvedAt"])>=t,"Link receipt")
        # Revalidate exact URL by using the same structural selector.
        escaped=link["downloadURL"].replace("&","&amp;").replace('"',"&quot;")
        fake=f'<tr><td>Census subdivisions (CSDs) - Nova Scotia only</td><td><a href="{escaped}">CSV (comma-separated values)</a></td></tr>'.encode()
        need(resolve_link(fake)==link["downloadURL"],"Download link scope")
    if OUT not in files:need(set(files)==({"scope.json",RES,LINK} if LINK in files else {"scope.json",RES}),"Pending history");return "pending"
    o=journal.load_json(files,OUT)
    need(o["schemaVersion"]=="census-profile-outcome-v1" and o["reservationSha256"]==state.digest(files[RES]) and journal.timestamp(o["finishedAt"])>=t and 1<=o["sourceRequests"]<=2 and o["applicationPublicationAllowed"] is False and o["modelAdmissionAllowed"] is False,"Outcome mismatch")
    paths={"scope.json",RES,OUT}|({LINK} if LINK in files else set())
    if o["status"]=="captured_candidate":
        rawpath="raw/"+o["rawSha256"]+".zip"
        need(LINK in files and o["sourceRequests"]==2 and o["httpStatus"]==200 and o["failureCode"] is None and o["rawRetained"] is True and set(files)==paths|{rawpath,"candidate.json"},"Capture mismatch")
        raw=files[rawpath];p=archive_rows(raw)
        need(len(raw)==o["rawBytes"] and state.digest(raw)==o["rawSha256"] and files["candidate.json"]==encode(p) and state.digest(files["candidate.json"])==o["projectionSha256"] and len(p["rows"])==o["halifaxRows"],"Exact census replay")
    else:need(o["status"]=="held" and set(files)==paths and o["rawRetained"] is False and o["halifaxRows"]==0 and type(o["failureCode"]) is str,"Held outcome")
    return o["status"]
def append(root,parent,known,add,msg):
    need(not set(known)&set(add),"Immutable journal")
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/"index"),GIT_AUTHOR_NAME="HalifaxData source journal",GIT_AUTHOR_EMAIL="halifaxdata-source@users.noreply.github.com",GIT_COMMITTER_NAME="HalifaxData source journal",GIT_COMMITTER_EMAIL="halifaxdata-source@users.noreply.github.com")
        git(root,"read-tree",parent,env=env)
        for path,raw in sorted(add.items()):
            blob=git(root,"hash-object","-w","--stdin",data=raw).decode().strip()
            git(root,"update-index","--add","--cacheinfo","100644,"+blob+","+path,env=env)
        tree=git(root,"write-tree",env=env).decode().strip()
        commit=git(root,"commit-tree",tree,"-p",parent,"-m",msg,env=env).decode().strip()
    need(tip(root)==parent,"Journal moved")
    git(root,"push","origin",commit+":"+REF)
    need(tip(root)==commit and read_tree(root,commit)=={**known,**add},"Journal readback failed")
    return commit
def capture(root,scope,source_commit,fetch=get):
    parent=tip(root);git(root,"fetch","--no-tags","--depth=1","origin",REF)
    need(git(root,"rev-parse","FETCH_HEAD").decode().strip()==parent,"Journal moved")
    known=read_tree(root,parent);status=inspect(known,scope)
    if status!="unused":return {"status":"blocked_already_"+status,"sourceRequests":0,"journalHead":parent}
    r=encode({"schemaVersion":"census-profile-reservation-v1","scopeSha256":state.digest(scope),"sourceCommit":source_commit,"reservedAt":now(),"landingURL":LANDING,"maxRequests":2,"workflowRunId":os.environ.get("GITHUB_RUN_ID")})
    parent=append(root,parent,known,{RES:r},"Reserve one bounded Census Profile acquisition");known={**known,RES:r}
    n=0;http=None;raw=None;p=None;failure=None
    try:
        n=1;landing=fetch(LANDING,LANDING_LIMIT);http=200
        u=resolve_link(landing)
        link=encode({"reservationSha256":state.digest(r),"resolvedAt":now(),"landingSha256":state.digest(landing),"landingBytes":len(landing),"downloadURL":u})
        parent=append(root,parent,known,{LINK:link},"Record exact publisher CSV link before archive request");known={**known,LINK:link}
        n=2;http=None;raw=fetch(u,LIMIT);http=200;p=archive_rows(raw)
    except Rejected as e:failure=e.code
    except urllib.error.HTTPError as e:failure="http_error";http=e.code
    except (OSError,urllib.error.URLError,TimeoutError):failure="transport_error"
    except (csv.Error,zipfile.BadZipFile,UnicodeError,KeyError,IndexError,ValueError):failure="schema_or_archive_validation"
    except Exception:failure="unexpected_error"
    status="captured_candidate" if p is not None else "held"
    o={"schemaVersion":"census-profile-outcome-v1","reservationSha256":state.digest(r),"finishedAt":now(),"status":status,
       "sourceRequests":n,"httpStatus":http,"failureCode":failure,"rawSha256":state.digest(raw) if isinstance(raw,bytes) else None,
       "rawBytes":len(raw) if isinstance(raw,bytes) else None,"rawRetained":p is not None,"projectionSha256":state.digest(encode(p)) if p is not None else None,
       "halifaxRows":len(p["rows"]) if p is not None else 0,"applicationPublicationAllowed":False,"modelAdmissionAllowed":False}
    add={OUT:encode(o)}
    if p is not None:add["raw/"+o["rawSha256"]+".zip"]=raw;add["candidate.json"]=encode(p)
    inspect({**known,**add},scope)
    end=append(root,parent,known,add,"Record independent census acquisition "+status)
    return {**o,"journalHead":end}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--capture",action="store_true");args=a.parse_args()
    scope,_=admit()
    if not args.capture:print(json.dumps({"scopeSha256":state.digest(scope),"sourceRequests":0}));return
    commit=git(ROOT,"rev-parse","HEAD").decode().strip()
    need(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_EVENT_NAME")=="push" and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("GITHUB_SHA")==commit and SHA.fullmatch(commit),"Exact isolated workflow required")
    need(git(ROOT,"status","--porcelain","--untracked-files=normal")==b"","Clean checkout required")
    result=capture(ROOT,scope,commit);print(json.dumps(result,sort_keys=True))
    if result["status"]=="held":raise SystemExit(2)
if __name__=="__main__":main()
