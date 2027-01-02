"""One fixed-window ECCC station capture. Import/replay/tests never use network."""
import argparse
import datetime as dt
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from government import city_state as state, evidence_recovery
from government.simulation_receipts import git

ROOT=state.ROOT
POLICY="government/eccc-climate-policy.json"
REF="refs/heads/source-journal/eccc-halifax-stanfield-2025"
BRANCH="data/eccc-halifax-stanfield-context-20261202"
REPO="JeremyHennessy/HalifaxData"
URL="https://api.weather.gc.ca/collections/climate-daily/items?f=json&CLIMATE_IDENTIFIER=8202251&LOCAL_YEAR=2025&limit=366"
LIMIT=2097152
STATION="8202251"
FIELDS={"MIN_TEMPERATURE":(-100,100),"MAX_TEMPERATURE":(-100,100),"MEAN_TEMPERATURE":(-100,100),
        "TOTAL_PRECIPITATION":(0,2000),"TOTAL_RAIN":(0,2000),"TOTAL_SNOW":(0,2000),"SNOW_ON_GROUND":(0,3000)}
BASE_FIELDS={"ID","CLIMATE_IDENTIFIER","STATION_NAME","PROVINCE_CODE","STN_ID","SOURCE","LOCAL_DATE","LOCAL_YEAR","LOCAL_MONTH","LOCAL_DAY"}
AUX_FIELDS={"COOLING_DEGREE_DAYS","DIRECTION_MAX_GUST","HEATING_DEGREE_DAYS","MAX_REL_HUMIDITY","MIN_REL_HUMIDITY","SPEED_MAX_GUST"}
PROPERTIES=BASE_FIELDS|set(FIELDS)|AUX_FIELDS|{x+"_FLAG" for x in set(FIELDS)|AUX_FIELDS}
SHA=re.compile(r"^[a-f0-9]{40}$")
HEX=re.compile(r"^[a-f0-9]{64}$")
def need(ok,msg):
    if not ok: raise ValueError(msg)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return (json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def decode(raw):
    need(type(raw) is bytes and 0<len(raw)<=LIMIT,"bounded_response")
    def pairs(items):
        out={}
        for k,v in items:
            need(k not in out,"duplicate_json_key");out[k]=v
        return out
    def invalid(_):raise ValueError("nonfinite_json")
    return json.loads(raw.decode("utf-8"),parse_float=Decimal,object_pairs_hook=pairs,parse_constant=invalid)
def policy(root=ROOT):
    raw=(Path(root)/POLICY).read_bytes();p=decode(raw)
    need(p["schemaVersion"]=="eccc-climate-fixed-window-scope-v1" and p["sourceId"]=="eccc-halifax-stanfield-2025"
         and p["requestURL"]==URL and p["stationClimateId"]==STATION and p["stationName"]=="HALIFAX STANFIELD INT'L A"
         and p["method"]=="GET" and p["maxRequests"]==1 and p["maxResponseBytes"]==LIMIT
         and p["validStart"]=="2025-01-01" and p["validEnd"]=="2025-12-31"
         and p["legacyHistoryComplete"] is False and p["recurring"] is False and p["modelAdmissionAllowed"] is False
         and p["applicationPublicationAllowed"] is False and p["realWorldActionAllowed"] is False
         and p["licence"]=="https://eccc-msc.github.io/open-data/licence/readme_en/"
         and p["usagePolicy"]=="https://eccc-msc.github.io/open-data/usage-policy/readme_en/","exact_scope")
    return raw,p
def admit(root=ROOT,today=None):
    raw,p=policy(root);today=today or dt.datetime.now(dt.timezone.utc).date()
    need(dt.date.fromisoformat(p["checkedOn"])<=today<dt.date.fromisoformat(p["expiresOn"]),"scope_expired")
    held=evidence_recovery.inspect(root)["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]
    for u in held:
        host=urllib.parse.urlsplit(u).hostname or ""
        need(not (host=="weather.gc.ca" or host.endswith(".weather.gc.ca") or host=="meteo.gc.ca"
                  or host.endswith(".meteo.gc.ca") or host=="eccc-msc.github.io"),"related_source_restriction")
    return raw,p
def number(v,bounds):
    if v is None:return None
    need(type(v) in (int,Decimal),"invalid_numeric_measure")
    n=Decimal(v)
    need(n.is_finite() and bounds[0]<=n<=bounds[1] and n.as_tuple().exponent>=-15,"measure_out_of_bounds")
    return format(n,"f")
def flag(v):
    need(v is None or (type(v) is str and len(v)<=16 and all(32<=ord(c)<127 for c in v)),"invalid_measure_flag")
    return v
def clean(m):
    return m["value"] is not None and m["flag"] in (None,"")
def normalize(raw):
    doc=decode(raw)
    need(type(doc) is dict and doc.get("type")=="FeatureCollection","feature_collection_required")
    fs=doc.get("features")
    need(type(fs) is list and 0<len(fs)<=365,"invalid_feature_count")
    links=doc.get("links",[])
    need(type(links) is list and all(type(x) is dict and x.get("rel")!="next" for x in links),"unexpected_pagination")
    if "numberReturned" in doc:need(type(doc["numberReturned"]) is int and doc["numberReturned"]==len(fs),"returned_count_mismatch")
    matched=doc.get("numberMatched")
    need(matched is None or (type(matched) is int and matched==len(fs)),"matched_count_mismatch")
    rows=[];dates=set();ids=set();station_ids=set()
    for f in fs:
        need(type(f) is dict and f.get("type")=="Feature","invalid_feature")
        p=f.get("properties");g=f.get("geometry")
        need(type(p) is dict and set(p)<=PROPERTIES,"unexpected_property_schema")
        need(p.get("CLIMATE_IDENTIFIER")==STATION and p.get("STATION_NAME")== "HALIFAX STANFIELD INT'L A"
             and p.get("PROVINCE_CODE")=="NS","wrong_station")
        need(type(p.get("STN_ID")) is int and p["STN_ID"]>0,"invalid_station_id")
        station_ids.add(p["STN_ID"])
        need(type(g) is dict and g.get("type")=="Point" and type(g.get("coordinates")) is list and len(g["coordinates"])==2,"station_point_required")
        lon,lat=g["coordinates"]
        number(lon,(-64,-63));number(lat,(44,45))
        need(Decimal("-63.62")<=Decimal(lon)<=Decimal("-63.40") and Decimal("44.77")<=Decimal(lat)<=Decimal("44.99"),"station_location_mismatch")
        text=p.get("LOCAL_DATE")
        need(type(text) is str and re.fullmatch(r"2025-\d{2}-\d{2}(?:T00:00:00(?:\.0+)?(?:Z|[+-]00:00)?)?",text) is not None,"invalid_local_date")
        day=dt.date.fromisoformat(text[:10])
        need(all(type(p.get(k)) is int and p[k]==v for k,v in (("LOCAL_YEAR",2025),("LOCAL_MONTH",day.month),("LOCAL_DAY",day.day))),"inconsistent_local_date")
        need(day not in dates,"duplicate_station_date");dates.add(day)
        source_id=p.get("ID")
        need(type(source_id) is str and 0<len(source_id)<=120 and source_id not in ids,"invalid_source_record_id");ids.add(source_id)
        source=p.get("SOURCE")
        need(source is None or (type(source) is str and len(source)<=100 and all(c.isprintable() for c in source)),"unexpected_source_attribution")
        measures={}
        for k,b in FIELDS.items():
            need(k in p and k+"_FLAG" in p,"missing_measure_schema")
            measures[k]={"value":number(p[k],b),"flag":flag(p[k+"_FLAG"])}
        mn,mean,mx=(measures[k] for k in ("MIN_TEMPERATURE","MEAN_TEMPERATURE","MAX_TEMPERATURE"))
        if all(clean(m) for m in (mn,mean,mx)):
            need(Decimal(mn["value"])<=Decimal(mean["value"])<=Decimal(mx["value"]),"temperature_order")
        rows.append({"sourceRecordId":source_id,"localDate":day.isoformat(),"stationId":p["STN_ID"],"sourceAsReported":source,
                     "longitude":number(lon,(-180,180)),"latitude":number(lat,(-90,90)),"measures":measures})
    need(len(station_ids)==1,"mixed_station_ids")
    rows.sort(key=lambda x:x["localDate"])
    missing=[(dt.date(2025,1,1)+dt.timedelta(days=i)).isoformat() for i in range(365) if dt.date(2025,1,1)+dt.timedelta(days=i) not in dates]
    valid={k:sum(clean(r["measures"][k]) for r in rows) for k in FIELDS}
    thaw=sum(clean(r["measures"]["MIN_TEMPERATURE"]) and clean(r["measures"]["MAX_TEMPERATURE"]) and
             Decimal(r["measures"]["MIN_TEMPERATURE"]["value"])<0<Decimal(r["measures"]["MAX_TEMPERATURE"]["value"]) for r in rows)
    thaw_coverage=sum(clean(r["measures"]["MIN_TEMPERATURE"]) and clean(r["measures"]["MAX_TEMPERATURE"]) for r in rows)
    precip=sum((Decimal(r["measures"]["TOTAL_PRECIPITATION"]["value"]) for r in rows if clean(r["measures"]["TOTAL_PRECIPITATION"])),Decimal(0))
    return {"schemaVersion":"eccc-station-context-v1","classification":"historical_point_station_observations_not_citywide_or_forecast",
            "stationClimateId":STATION,"sourceURL":URL,"rawSha256":digest(raw),"expectedCalendarDays":365,"returnedDays":len(rows),
            "numberMatchedAsReported":matched,"missingDates":missing,"unflaggedMeasureCounts":valid,
            "freezeThawDaysWithinUnflaggedCoverage":thaw,"freezeThawCoveredDays":thaw_coverage,
            "unflaggedPrecipitationSubtotalMm":format(precip,"f") if valid["TOTAL_PRECIPITATION"] else None,
            "annualPrecipitationMm":format(precip,"f") if valid["TOTAL_PRECIPITATION"]==365 else None,
            "rows":rows,"districtJoinVerified":False,"empiricalPolicyValidation":False,"realWorldActionAllowed":False}
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise urllib.error.HTTPError(req.full_url,code,"Redirect refused",headers,fp)
def request():
    req=urllib.request.Request(URL,headers={"Accept":"application/geo+json, application/json","Accept-Encoding":"identity",
                                           "User-Agent":"HalifaxData-historical-station-context/1.0"})
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=45) as resp:
        need(resp.status==200 and resp.geturl()==URL,"unexpected_http_response")
        need(resp.headers.get_content_type() in ("application/json","application/geo+json") and resp.headers.get("Content-Encoding","identity")=="identity","unexpected_representation")
        raw=resp.read(LIMIT+1)
    need(0<len(raw)<=LIMIT,"bounded_response")
    return raw
def tip(root):
    parts=git(root,"ls-remote","--heads","origin",REF).decode("ascii").strip().split("\t")
    need(len(parts)==2 and SHA.fullmatch(parts[0]) and parts[1]==REF,"exact_initialized_journal_required")
    return parts[0]
def tree(root,commit):
    result={};entries=git(root,"ls-tree","-r","-z",commit).split(b"\0")
    need(entries.pop()==b"" and len(entries)<=4,"journal_path_bound")
    for entry in entries:
        meta,path=entry.decode("ascii").split("\t");mode,kind,blob=meta.split(" ")
        need(mode=="100644" and kind=="blob" and SHA.fullmatch(blob),"invalid_journal_blob")
        need(path in ("scope.json","attempts/000001/reservation.json","attempts/000001/outcome.json") or re.fullmatch(r"raw/[a-f0-9]{64}\.json",path),"unexpected_journal_path")
        need(int(git(root,"cat-file","-s",blob))<=LIMIT,"journal_blob_bound")
        raw=git(root,"cat-file","blob",blob)
        if path.startswith("raw/"):need(path=="raw/"+digest(raw)+".json","raw_digest_mismatch")
        result[path]=raw
    return result
def inspect(files,scope):
    need(files.get("scope.json")==scope,"journal_scope_mismatch")
    res="attempts/000001/reservation.json";out="attempts/000001/outcome.json"
    if res not in files:
        need(set(files)=={"scope.json"},"unreserved_journal_data");return "unused"
    r=json.loads(files[res]);need(r["attemptId"]=="000001" and r["scopeSha256"]==digest(scope) and r["requestURL"]==URL
                                  and r["maxRequests"]==1 and SHA.fullmatch(r["sourceCommit"]),"reservation_mismatch")
    if out not in files:
        need(set(files)=={"scope.json",res},"unresolved_reservation");return "pending"
    o=json.loads(files[out]);need(o["reservationSha256"]==digest(files[res]) and o["sourceRequests"]==1,"outcome_mismatch")
    if o["status"]=="captured_candidate":
        rawpath="raw/"+o["rawSha256"]+".json"
        need(set(files)=={"scope.json",res,out,rawpath},"capture_archive_mismatch")
        projection=normalize(files[rawpath])
        need(o["projectionSha256"]==digest(encode(projection)) and o["returnedDays"]==projection["returnedDays"],"projection_replay_mismatch")
    else:
        need(o["status"]=="held" and set(files)=={"scope.json",res,out},"held_archive_mismatch")
    return o["status"]
def append(root,parent,known,add,message):
    need(not set(known)&set(add),"journal_history_immutable")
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
    need(tip(root)==parent,"journal_moved")
    git(root,"push","origin",c+":"+REF)
    need(tip(root)==c and tree(root,c)=={**known,**add},"journal_readback_failed")
    return c
def capture(root,scope,commit,fetch=request):
    parent=tip(root);git(root,"fetch","--no-tags","--depth=1","origin",REF)
    need(git(root,"rev-parse","FETCH_HEAD").decode().strip()==parent,"journal_moved")
    known=tree(root,parent);status=inspect(known,scope)
    if status!="unused":return {"status":"blocked_already_"+status,"sourceRequests":0,"journalHead":parent}
    res="attempts/000001/reservation.json";out="attempts/000001/outcome.json"
    reservation=encode({"schemaVersion":"eccc-reservation-v1","attemptId":"000001","scopeSha256":digest(scope),"sourceCommit":commit,
                        "reservedAt":now(),"requestURL":URL,"method":"GET","maxRequests":1,"workflowRunId":os.environ.get("GITHUB_RUN_ID")})
    reserved=append(root,parent,known,{res:reservation},"Reserve one bounded ECCC historical station request")
    known={**known,res:reservation};inspect(known,scope)
    raw=None;status="held";projection=None;error=None;http=None
    try:
        raw=fetch();http=200;projection=normalize(raw);status="captured_candidate"
    except Exception as exc:
        error=type(exc).__name__;http=exc.code if isinstance(exc,urllib.error.HTTPError) else http
        # Retain exact bounded response digest if present, not unvalidated source content or exception text.
    outcome={"schemaVersion":"eccc-outcome-v1","reservationSha256":digest(reservation),"finishedAt":now(),
             "status":status,"sourceRequests":1,"httpStatus":http,"failureType":error,
             "rawSha256":digest(raw) if type(raw) is bytes and 0<len(raw)<=LIMIT else None,
             "rawBytes":len(raw) if type(raw) is bytes and 0<len(raw)<=LIMIT else None,
             "rawRetained":status=="captured_candidate","projectionSha256":digest(encode(projection)) if projection else None,
             "returnedDays":projection["returnedDays"] if projection else 0,"applicationPublicationAllowed":False,"modelAdmissionAllowed":False}
    add={out:encode(outcome)}
    if projection:add["raw/"+digest(raw)+".json"]=raw
    inspect({**known,**add},scope)
    final=append(root,reserved,known,add,"Record ECCC fixed-window attempt "+status)
    return {**outcome,"journalHead":final}
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--capture",action="store_true");args=parser.parse_args()
    if not args.capture:
        raw,p=policy();print(json.dumps({"scopeSha256":digest(raw),"sourceRequests":0,"sourceId":p["sourceId"]}));return
    e=json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    pr=e["pull_request"]
    commit=git(ROOT,"rev-parse","HEAD").decode().strip()
    need(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_EVENT_NAME")=="pull_request"
         and pr["head"]["repo"]["full_name"]==REPO and pr["base"]["repo"]["full_name"]==REPO
         and pr["head"]["ref"]==BRANCH and pr["base"]["ref"]=="main" and pr["head"]["sha"]==commit
         and SHA.fullmatch(commit),"exact_same_repository_non_deploying_candidate_required")
    need(git(ROOT,"status","--porcelain","--untracked-files=normal")==b"","clean_candidate_required")
    raw,p=admit();result=capture(ROOT,raw,commit);print(json.dumps(result,sort_keys=True))
    if result["status"]=="held":raise SystemExit(2)
if __name__=="__main__":main()
