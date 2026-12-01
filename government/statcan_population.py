"""Exact bounded Statistics Canada aggregate population source adapter.

No source request occurs on import or in tests. The caller must first reserve
a durable source-specific attempt and pass the machine-checked scope.
"""
import datetime as dt
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import urllib.error
from government import city_state as state, evidence_recovery

PID=17100155
GEO="1209034"
VINTAGE=2021
TITLE="Population estimates, July 1, by census subdivision, 2021 boundaries"
NAMES=("Halifax (RGM), Nova Scotia","Halifax (RGM)")
BASE="https://www150.statcan.gc.ca/t1/wds/rest/"
METHODS=("getCubeMetadata","getSeriesInfoFromCubePidCoord","getDataFromVectorsAndLatestNPeriods")
LIMITS={METHODS[0]:8*1024*1024,METHODS[1]:65536,METHODS[2]:262144}
PUBLISHED_2026_01_14={2021:456241,2022:471974,2023:488595,2024:508991,2025:516822}

def need(ok,msg):state.require(ok,msg)

def policy(root=state.ROOT):
    p=Path(root)/"government/statcan-population-policy.json"
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=16384,"Exact bounded source scope required")
    return json.loads(p.read_bytes())

def admission(root=state.ROOT,*,today=None):
    p=policy(root);today=dt.datetime.now(dt.timezone.utc).date() if today is None else today
    need(p["schemaVersion"]=="statcan-population-source-scope-v1" and p["classification"]=="new_bounded_public_aggregate_api_scope"
         and p["productId"]==PID and p["geography"]==GEO and p["boundaryVintage"]==VINTAGE and p["title"]==TITLE
         and p["methods"]==list(METHODS) and p["maxRequests"]==3 and p["cadenceDays"]==7
         and p["legacyHistoryComplete"] is False,"Scope identity mismatch")
    need(state.date(p["policyCheckedOn"])<=today<state.date(p["policyExpiresOn"]),"Source policy requires fresh automated review")
    report=evidence_recovery.inspect(root)
    from urllib.parse import urlsplit
    held=report["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]
    need(not any((urlsplit(url).hostname or "").endswith("statcan.gc.ca") for url in held),"Retained Statistics Canada source restriction; no new request")
    need(all(x["url"] not in {BASE+m for m in METHODS} for x in p["priorUnresolvedResearch"]),"Prior unresolved endpoint cannot be retried")
    need(p["guide"]=="https://www.statcan.gc.ca/en/developers/wds/user-guide" and
         p["licence"]=="https://www.statcan.gc.ca/en/terms-conditions/open-licence","Source documentation identity mismatch")
    return p

def decode(raw,method):
    need(type(raw) is bytes and 0<len(raw)<=LIMITS[method],"Bounded source response required")
    def pairs(items):
        d={}
        for k,v in items:
            need(k not in d,"Duplicate JSON key");d[k]=v
        return d
    def invalid(_):raise ValueError("Nonfinite JSON")
    doc=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_float=Decimal,parse_constant=invalid)
    need(type(doc) is list and len(doc)==1 and type(doc[0]) is dict and doc[0].get("status")=="SUCCESS","Publisher response not successful")
    obj=doc[0].get("object")
    need(type(obj) is dict and type(obj.get("responseStatusCode")) is int and obj["responseStatusCode"]==0
         and str(obj.get("productId"))==str(PID),"Publisher product/status mismatch")
    return obj

def metadata(raw):
    o=decode(raw,METHODS[0])
    need(o.get("cubeTitleEn")==TITLE and o.get("frequencyCode")==12,"Table title or frequency changed")
    dims=o.get("dimension")
    need(type(dims) is list and len(dims)==1 and dims[0].get("dimensionPositionId")==1
         and dims[0].get("dimensionNameEn")=="Geography","Unexpected source dimensions")
    members=dims[0].get("member")
    need(type(members) is list and 1<=len(members)<=10000,"Bounded geography members required")
    matched=[m for m in members if m.get("classificationCode")==GEO and m.get("vintage")==VINTAGE]
    need(len(matched)==1,"Halifax CSD identity ambiguous or missing")
    g=matched[0]
    need(g.get("memberNameEn") in NAMES and g.get("terminated")==0,"Halifax geography identity changed")
    member=state.integer(g.get("memberId"),1,1000000)
    release=o.get("releaseTime")
    need(type(release) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?",release),"Table release time missing")
    dt.datetime.fromisoformat(release.replace("Z","+00:00"))
    return {"coordinate":".".join([str(member)]+["0"]*9),"memberNameEn":g["memberNameEn"],
            "classificationCode":GEO,"vintage":VINTAGE,"releaseTime":release}

def series(raw,meta):
    o=decode(raw,METHODS[1])
    need(o.get("coordinate")==meta["coordinate"] and o.get("SeriesTitleEn") in NAMES
         and o.get("frequencyCode")==12 and o.get("scalarFactorCode")==0 and o.get("decimals")==0
         and o.get("memberUomCode")==249 and o.get("terminated")==0,"Population series semantics mismatch")
    return state.integer(o.get("vectorId"),1,9_999_999_999)

def positive_integer(v):
    need(type(v) in (int,str,Decimal),"Population value not numeric")
    need(type(v) is not str or re.fullmatch(r"[0-9]+(?:\.0+)?",v),"Population token not an integer")
    n=Decimal(v)
    need(n.is_finite() and n==n.to_integral_value() and 0<n<=100_000_000,"Population value outside integer range")
    return int(n)

def observations(raw,meta,vector):
    o=decode(raw,METHODS[2])
    need(o.get("coordinate")==meta["coordinate"] and o.get("vectorId")==vector,"Population vector mismatch")
    points=o.get("vectorDataPoint")
    need(type(points) is list and len(points)==5,"Require five annual public observations")
    rows=[]
    for x in points:
        need(x.get("frequencyCode")==12 and x.get("scalarFactorCode")==0 and x.get("decimals")==0
             and x.get("securityLevelCode")==0 and x.get("statusCode") in (0,3,4,5,6,7)
             and x.get("symbolCode") in (0,1,3) and x.get("refPer2") in ("",None)
             and x.get("refPerRaw2") in ("",None),"Suppressed, noncomparable or unexpected source observation")
        ref=state.date(x["refPer"])
        raw_ref=state.date(x.get("refPerRaw",x["refPer"]))
        need(ref.year==raw_ref.year and (ref.month,ref.day) in ((1,1),(7,1))
             and (raw_ref.month,raw_ref.day) in ((1,1),(7,1)),"Unexpected annual reference date")
        release=x.get("releaseTime")
        need(type(release) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?",release),"Observation release time missing")
        dt.datetime.fromisoformat(release.replace("Z","+00:00"))
        need(state.date(release[:10])>=dt.date(ref.year,7,1),"Observation released before reference")
        rows.append({"referenceDate":f"{ref.year:04d}-07-01","sourceRefPer":x["refPer"],"sourceRefPerRaw":x.get("refPerRaw",x["refPer"]),
                     "persons":positive_integer(x["value"]),"releaseTimeAsReported":release,
                     "symbolCode":x["symbolCode"],"statusCode":x["statusCode"]})
    rows.sort(key=lambda x:x["referenceDate"])
    years=[int(r["referenceDate"][:4]) for r in rows]
    need(years==list(range(years[0],years[0]+5)) and years[0]>=2021,"Unexpected annual sequence")
    if meta["releaseTime"][:10]=="2026-01-14":
        need({int(r["referenceDate"][:4]):r["persons"] for r in rows}==PUBLISHED_2026_01_14,"Same-release published row comparison mismatch")
    return rows

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise urllib.error.HTTPError(req.full_url,code,"Redirect blocked",headers,fp)

def request(method,payload):
    need(method in METHODS,"Method not permitted")
    url=BASE+method
    data=state.canonical(payload)
    req=urllib.request.Request(url,data=data,method="POST",headers={"Content-Type":"application/json","Accept":"application/json",
          "Accept-Encoding":"identity","User-Agent":"HalifaxData-public-aggregate-research/1.0"})
    opener=urllib.request.build_opener(NoRedirect())
    with opener.open(req,timeout=25) as response:
        need(response.status==200 and response.geturl()==url,"Unexpected HTTP response")
        need(response.headers.get_content_type()=="application/json" and response.headers.get("Content-Encoding","identity")=="identity","Unexpected content representation")
        raw=response.read(LIMITS[method]+1)
    need(0<len(raw)<=LIMITS[method],"Response size limit exceeded")
    return raw

def capture(approved,fetch=request,*,before_request=lambda method,payload:None):
    """Bounded source capture after durable reservation; no fallback or retry."""
    need(approved["methods"]==list(METHODS) and approved["productId"]==PID and approved["maxRequests"]==3,"Unapproved API scope")
    raw={}
    def call(method,payload):
        need(method not in raw and len(raw)<3,"Request budget exceeded")
        before_request(method,payload)
        b=fetch(method,payload)
        need(type(b) is bytes and 0<len(b)<=LIMITS[method],"Response size limit")
        raw[method]=b
        return b
    meta=metadata(call(METHODS[0],[{"productId":PID}]))
    vector=series(call(METHODS[1],[{"productId":PID,"coordinate":meta["coordinate"]}]),meta)
    rows=observations(call(METHODS[2],[{"vectorId":vector,"latestN":5}]),meta,vector)
    report={"schemaVersion":"statcan-halifax-population-capture-v1","classification":"public_aggregate_source_capture_candidate",
            "productId":PID,"table":"17-10-0155-01","title":TITLE,"geography":meta,"vectorId":vector,"observations":rows,
            "rawSha256":{m:hashlib.sha256(b).hexdigest() for m,b in raw.items()},"sourceURLs":[BASE+m for m in METHODS],
            "licence":approved["licence"],"attribution":approved["attribution"],
            "sameReleaseIndexedRowMatched":meta["releaseTime"][:10]=="2026-01-14",
            "currentPopulation":None,"districtPopulation":None,"modelAdmissionAllowed":False,"publicationAllowed":False,
            "realWorldActionAllowed":False,"sourceRequests":3}
    return report,raw
