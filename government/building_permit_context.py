"""Exact public release transcription; never source transport or fiscal/housing inference."""
import json
from decimal import Decimal, ROUND_HALF_UP
from government import city_state as state, population_evidence
PATH="government/evidence/halifax-cma-building-permits-2026-09/transcription.json"
BLOB="1084e62370bd1f38b0b7d0506ad81b32a0ee9da1"
SIZE=2949
KNOWN="2026-12-03"
VERSION="reported-building-permit-context-v1"
CLASSIFICATION="reported_historical_cma_building_permit_values"
EXPECTED=[["value-2025-09","permit_value","2025-09","",1423,"million_dollars","not_flagged"],["value-2026-07","permit_value","2026-07","",1178,"million_dollars","revised"],["value-2026-08","permit_value","2026-08","",1436,"million_dollars","revised"],["value-2026-09","permit_value","2026-09","",1113,"million_dollars","preliminary"],["monthly-change","reported_percent_change","2026-09","2026-08",-225,"percent","reported_change"],["annual-change","reported_percent_change","2026-09","2025-09",-218,"percent","reported_change"]]
UNKNOWN=["housingStarts","housingCompletions","housingStock","permitCount","actualConstructionExpenditure","municipalRevenue","currentFinancialPosition"]
SOURCE=json.loads("{\"publisher\":\"Statistics Canada\",\"sourceTable\":\"34-10-0292-01\",\"releaseTable\":\"3\",\"publishedOn\":\"2026-11-12\",\"sourceURL\":\"https://www150.statcan.gc.ca/n1/daily-quotidien/261112/t003a-eng.htm\",\"releaseURL\":\"https://www150.statcan.gc.ca/n1/daily-quotidien/261112/dq261112a-eng.htm\",\"licenceURL\":\"https://www.statcan.gc.ca/en/terms-conditions/open-licence\",\"attribution\":\"Adapted from Statistics Canada, Building permits, September 2026, Table 3 (Table 34-10-0292-01), released November 12, 2026. This does not constitute an endorsement by Statistics Canada of this product.\",\"originalSourceBytesRetained\":false,\"originalSourceSha256\":null,\"rawCopyAttempt\":{\"outcome\":\"local_dns_resolution_failed\",\"curlExitCode\":6,\"httpStatus\":null,\"retryAllowed\":false}}")
KEYS=["key","measure","referencePeriod","comparisonPeriod","displayedTenths","unit","revision"]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact permit transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical permit transcription")
    state.require(d["schemaVersion"]=="halifax-cma-permit-release-transcription-v1" and d["classification"]==CLASSIFICATION
                  and d["observedOn"]==KNOWN and d["entityId"]=="halifax-cma-building-permits" and d["geography"]=="Halifax census metropolitan area"
                  and d["geographyCode"] is None and d["boundaryVintage"] is None and d["currencyCode"] is None
                  and d["priceBasis"]=="current_dollars" and d["seasonalAdjustment"]=="seasonally_adjusted"
                  and d["source"]==SOURCE and d["collectionAuthorized"] is False and d["modelAdmissionAllowed"] is False,"Permit scope mismatch")
    rows=d["facts"]
    state.require([[x[k] if x[k] is not None else "" for k in KEYS] for x in rows]==EXPECTED
                  and all(type(x["displayedTenths"]) is int for x in rows),"Permit release facts mismatch")
    amounts={x["referencePeriod"]:x["displayedTenths"] for x in rows if x["measure"]=="permit_value"}
    for x in rows:
        if x["measure"]!="reported_percent_change":continue
        start,end=amounts[x["comparisonPeriod"]],amounts[x["referencePeriod"]]
        rounded=int((Decimal(1000)*(end-start)/start).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
        state.require(rounded==x["displayedTenths"],"Displayed percent comparison mismatch")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    cutoff=state.verify_snapshot(wrapper)["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact dated snapshot required")
    d,digest=transcription(root)
    facts=[{**x,"id":d["entityId"]+":"+x["key"],"knownOn":KNOWN} for x in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"geography":d["geography"],
          "geographyCode":None,"boundaryVintage":None,"municipalCrosswalkVerified":False,"currencyCode":None,
          "priceBasis":d["priceBasis"],"seasonalAdjustment":d["seasonalAdjustment"],"facts":facts,"factCount":len(facts),
          **dict.fromkeys(UNKNOWN),"displayedChangesReconcile":True,
          "source":{**d["source"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},"limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-building-permit-context-v1","record":r,"availableByDate":KNOWN,"privateHistoryPublished":False,
          "persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"building-permits:context":state.identity(context),**{"building-permits:fact:"+x["id"]:state.identity(x) for x in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
