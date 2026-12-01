"""Bounded Statistics Canada Halifax CMA unemployment-rate series.

No transport on import. Retain the 2021 CMA perimeter, not HRM or district
population; five overlapping monthly three-month averages, not independent
monthly observations. New source-specific journal required.
"""
import datetime as dt
from decimal import Decimal
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from government import city_state as state, statcan_population as transport, evidence_recovery

PID=14100459
GEO="205"
VINTAGE=2021
TITLE="Labour force characteristics by census metropolitan area, three-month moving average, seasonally adjusted"
METHODS=transport.METHODS
BASE=transport.BASE
LIMITS=transport.LIMITS
MEASURE="Unemployment rate"
STATISTIC="Estimate"
NAMES=("Halifax, Nova Scotia","Halifax")
REFERENCE={"2026-06-01":56,"2026-07-01":57,"2026-08-01":55,"2026-09-01":58,"2026-10-01":54}

def need(ok,msg):state.require(ok,msg)

def policy(root=state.ROOT):
    p=Path(root)/"government/statcan-labour-policy.json"
    need(p.is_file() and not p.is_symlink() and p.stat().st_size<=16384,"Exact bounded labour scope required")
    return json.loads(p.read_bytes())

def admission(root=state.ROOT,*,today=None):
    p=policy(root);today=dt.datetime.now(dt.timezone.utc).date() if today is None else today
    need(p["schemaVersion"]=="statcan-labour-cma-source-scope-v1" and p["classification"]=="new_bounded_public_aggregate_api_scope"
         and p["productId"]==PID and p["geography"]==GEO and p["boundaryVintage"]==VINTAGE and p["title"]==TITLE
         and p["measure"]==MEASURE and p["statistic"]==STATISTIC and p["methods"]==list(METHODS)
         and p["maxRequests"]==3 and p["cadenceDays"]==7 and p["legacyHistoryComplete"] is False,"Labour scope identity mismatch")
    need(state.date(p["policyCheckedOn"])<=today<state.date(p["policyExpiresOn"]),"Source policy requires fresh automated review")
    held=evidence_recovery.inspect(root)["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]
    need(not any((urlsplit(url).hostname or "").endswith("statcan.gc.ca") for url in held),"Retained Statistics Canada source restriction")
    need(p["guide"]=="https://www.statcan.gc.ca/en/developers/wds/user-guide" and
         p["licence"]=="https://www.statcan.gc.ca/en/terms-conditions/open-licence","Source documentation identity mismatch")
    need(all(x["url"] not in {BASE+m for m in METHODS} and x["retryAllowed"] is False for x in p["priorUnresolvedResearch"]),"Unresolved exact route cannot be retried")
    return p

def decode(raw,method):
    need(type(raw) is bytes and 0<len(raw)<=LIMITS[method],"Bounded source response required")
    def pairs(items):
        d={}
        for k,v in items:
            need(k not in d,"Duplicate source key");d[k]=v
        return d
    def invalid(_):raise ValueError("Nonfinite source JSON")
    doc=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_float=Decimal,parse_constant=invalid)
    need(type(doc) is list and len(doc)==1 and type(doc[0]) is dict and doc[0].get("status")=="SUCCESS","Publisher response not successful")
    o=doc[0].get("object")
    need(type(o) is dict and type(o.get("responseStatusCode")) is int and o["responseStatusCode"]==0 and str(o.get("productId"))==str(PID),"Publisher product/status mismatch")
    return o

def release(v):
    need(type(v) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?",v),"Source release time required")
    dt.datetime.fromisoformat(v.replace("Z","+00:00"))
    return v

def metadata(raw):
    o=decode(raw,METHODS[0])
    need(o.get("cubeTitleEn")==TITLE and o.get("frequencyCode")==6,"Labour table title or frequency changed")
    dims=o.get("dimension")
    need(type(dims) is list and len(dims)==3,"Unexpected labour dimension count")
    dims=sorted(dims,key=lambda x:x["dimensionPositionId"])
    need([d["dimensionPositionId"] for d in dims]==[1,2,3] and
         [d["dimensionNameEn"] for d in dims]==["Geography","Labour force characteristics","Statistics"],"Unexpected labour dimensions")
    selected=[]
    for i,d in enumerate(dims):
        members=d.get("member")
        need(type(members) is list and 1<=len(members)<=10000,"Bounded source dimension members")
        if i==0:matches=[m for m in members if m.get("memberNameEn") in NAMES and m.get("classificationCode")==GEO and m.get("vintage")==VINTAGE]
        else:matches=[m for m in members if m.get("memberNameEn")==[None,MEASURE,STATISTIC][i]]
        need(len(matches)==1 and matches[0].get("terminated")==0,"Missing or ambiguous exact labour series member")
        selected.append(matches[0])
    ids=[str(state.integer(m["memberId"],1,1000000)) for m in selected]
    return {"coordinate":".".join(ids+["0"]*7),"memberNames":[m["memberNameEn"] for m in selected],
            "classificationCode":GEO,"vintage":VINTAGE,"releaseTime":release(o.get("releaseTime"))}

def series(raw,meta):
    o=decode(raw,METHODS[1])
    need(o.get("coordinate")==meta["coordinate"] and o.get("SeriesTitleEn")==";".join(meta["memberNames"])
         and o.get("frequencyCode")==6 and o.get("scalarFactorCode")==0 and o.get("decimals")==1
         and o.get("memberUomCode")==239 and o.get("terminated")==0,"Labour series semantics mismatch")
    return state.integer(o.get("vectorId"),1,9_999_999_999)

def rate_tenths(v):
    need(type(v) in (int,Decimal),"Numeric rate token required")
    n=Decimal(v)*10
    need(n.is_finite() and n==n.to_integral_value() and 0<=n<=1000,"Rate outside exact tenth-percent range")
    return int(n)

def observations(raw,meta,vector):
    o=decode(raw,METHODS[2])
    need(o.get("coordinate")==meta["coordinate"] and o.get("vectorId")==vector,"Labour vector mismatch")
    pts=o.get("vectorDataPoint")
    need(type(pts) is list and len(pts)==5,"Require five latest monthly observations")
    rows=[]
    for x in pts:
        need(x.get("frequencyCode")==6 and x.get("scalarFactorCode")==0 and x.get("decimals")==1 and
             x.get("securityLevelCode")==0 and x.get("statusCode")==0 and x.get("symbolCode")==0 and
             x.get("refPer2") in ("",None) and x.get("refPerRaw2") in ("",None),"Flagged, suppressed or unexpected labour observation")
        d=state.date(x["refPer"]);raw_d=state.date(x.get("refPerRaw",x["refPer"]))
        need(d==raw_d and d.day==1,"Monthly reference identity mismatch")
        released=release(x.get("releaseTime"))
        need(state.date(released[:10])>=d,"Observation released before reference")
        rows.append({"referenceDate":d.isoformat(),"sourceRefPer":x["refPer"],"sourceRefPerRaw":x.get("refPerRaw",x["refPer"]),
                     "rateTenthsPercent":rate_tenths(x["value"]),"releaseTimeAsReported":released,
                     "statusCode":x["statusCode"],"symbolCode":x["symbolCode"]})
    rows.sort(key=lambda x:x["referenceDate"])
    months=[state.date(x["referenceDate"]).year*12+state.date(x["referenceDate"]).month for x in rows]
    need(months==list(range(months[0],months[0]+5)) and state.date(rows[0]["referenceDate"]).year>=2011,"Monthly continuity or geography vintage mismatch")
    if meta["releaseTime"][:10]=="2026-11-06":
        need({x["referenceDate"]:x["rateTenthsPercent"] for x in rows}==REFERENCE,"Same-release indexed labour values disagree")
    return rows

request=transport.request

def capture(approved,fetch=request,*,before_request=lambda method,payload:None):
    need(approved["methods"]==list(METHODS) and approved["productId"]==PID and approved["maxRequests"]==3,"Unapproved labour API scope")
    raw={}
    def call(method,payload):
        need(method not in raw and len(raw)<3,"Request budget exceeded")
        before_request(method,payload);body=fetch(method,payload)
        need(type(body) is bytes and 0<len(body)<=LIMITS[method],"Response size limit")
        raw[method]=body;return body
    meta=metadata(call(METHODS[0],[{"productId":PID}]))
    vector=series(call(METHODS[1],[{"productId":PID,"coordinate":meta["coordinate"]}]),meta)
    rows=observations(call(METHODS[2],[{"vectorId":vector,"latestN":5}]),meta,vector)
    return {"schemaVersion":"statcan-halifax-cma-labour-capture-v1","classification":"public_aggregate_source_capture_candidate",
            "productId":PID,"table":"14-10-0459-01","title":TITLE,"geography":meta,"geographyType":"census metropolitan area",
            "measure":MEASURE,"statistic":STATISTIC,"unit":"tenths_percent","frequency":"monthly_three_month_moving_average",
            "seasonallyAdjusted":True,"vectorId":vector,"observations":rows,
            "rawSha256":{m:state.digest(b) for m,b in raw.items()},"sourceURLs":[BASE+m for m in METHODS],
            "licence":approved["licence"],"attribution":approved["attribution"],
            "sameReleaseIndexedRowMatched":meta["releaseTime"][:10]=="2026-11-06",
            "hrmUnemploymentRate":None,"districtUnemploymentRate":None,
            "modelAdmissionAllowed":False,"publicationAllowed":False,"realWorldActionAllowed":False,"sourceRequests":3},raw
