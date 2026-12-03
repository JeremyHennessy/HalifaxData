"""Selected reported housing construction facts; no source transport or model admission."""
import json
from government import city_state as state, population_evidence
PATH="government/evidence/halifax-housing-construction-2026-09/transcription.json"
BLOB="11e05131291cd673d8683b72dec763aada123ea2"
SIZE=2169
KNOWN="2026-12-03"
VERSION="reported-housing-construction-context-v1"
CLASSIFICATION="reported_historical_housing_construction_context"
KEYS=["key","measure","referencePeriod","units","measurementKind"]
EXPECTED=[["starts-2026-09","housing_starts","2026-09",388,"monthly_flow"],["completions-2026-09","housing_completions","2026-09",205,"monthly_flow"],["construction-2026-09","units_under_construction","2026-09",14573,"reported_stock"],["construction-2025-09","units_under_construction","2025-09",12930,"reported_stock"]]
SOURCE=json.loads("{\"publisher\":\"Province of Nova Scotia, Department of Finance, Economics and Statistics\",\"releaseTitle\":\"Housing starts, September 2026\",\"publishedOn\":\"2026-10-19\",\"sourceURL\":\"https://novascotia.ca/finance/statistics/archive_news.asp?df=&dg=&dti=12&dto=0&id=22427\",\"copyrightURL\":\"https://novascotia.ca/copyright\",\"attribution\":\"Crown copyright, Province of Nova Scotia. Selected numerical facts reported by the Province, October 19, 2026. Underlying sources: Statistics Canada / CMHC, as identified in the release. No government endorsement is implied.\",\"originalSourceBytesRetained\":false,\"originalSourceSha256\":null,\"automatedCollectionAuthorized\":false}")
UNKNOWN=["currentHousingStock","currentHousingNeed","currentActualConstructionExpenditure","currentMunicipalRevenue","currentFinancialPosition"]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact housing construction transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical housing construction transcription")
    state.require(d["schemaVersion"]=="halifax-housing-construction-release-transcription-v1" and d["classification"]==CLASSIFICATION
                  and d["observedOn"]==KNOWN and d["entityId"]=="halifax-reported-housing-construction"
                  and d["geography"]=="Halifax as reported by the Province of Nova Scotia" and d["geographyCode"] is None
                  and d["boundaryVintage"] is None and d["seasonalAdjustment"]=="unadjusted"
                  and d["source"]==SOURCE and d["collectionAuthorized"] is False and d["modelAdmissionAllowed"] is False,"Housing construction scope mismatch")
    rows=d["facts"]
    state.require([[x[k] for k in KEYS] for x in rows]==EXPECTED and all(type(x["units"]) is int for x in rows),"Housing construction facts mismatch")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    cutoff=state.verify_snapshot(wrapper)["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact dated snapshot required")
    d,digest=transcription(root)
    facts=[{**x,"id":d["entityId"]+":"+x["key"],"knownOn":KNOWN} for x in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"geography":d["geography"],
          "geographyCode":None,"boundaryVintage":None,"municipalCrosswalkVerified":False,"seasonalAdjustment":"unadjusted",
          "facts":facts,"factCount":len(facts),**dict.fromkeys(UNKNOWN),
          "source":{**d["source"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},"limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-housing-construction-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"housing-construction:context":state.identity(context),**{"housing-construction:fact:"+x["id"]:state.identity(x) for x in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
