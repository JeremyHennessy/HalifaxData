"""Dated reported housing-transit proportions, not current service access or a policy-effect estimate."""
import json
from government import city_state as state, population_evidence
PATH="government/evidence/halifax-housing-transit-access-2024/transcription.json"
BLOB="0feec30c921325f46084f284123cdba628394c18"
SIZE=3057
KNOWN="2026-12-03"
VERSION="reported-housing-transit-access-context-v1"
CLASSIFICATION="reported_historical_housing_transit_access_context"
GEOGRAPHY="Halifax CMA as reported by the Province of Nova Scotia"
MEASURE="proportion_of_in_scope_completed_housing_within_500m_of_public_transit_as_reported"
KEYS=["key","dimension","category","referenceYear","displayedTenthsPercent","denominatorCount"]
EXPECTED=json.loads(r'''[["urban","location","urban",2024,835,null],["rural","location","rural",2024,201,null],["rental","market_type","rental",2024,812,null],["owner-occupied","market_type","owner_occupied",2024,169,null]]''')
SOURCE=json.loads(r'''{"attribution":"Crown copyright, Province of Nova Scotia. Selected numerical facts reported by the Province, August 14, 2026. Underlying source: Statistics Canada table 34-10-0298-01 (CMHC construction records). Independent non-commercial research; no government endorsement is implied.","automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"copyrightURL":"https://www.novascotia.ca/copyright","methodologyURL":"https://www150.statcan.gc.ca/n1/daily-quotidien/260814/dq260814e-eng.htm","originalSourceBytesRetained":false,"originalSourceSha256":null,"publishedOn":"2026-08-14","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"Housing development and transit access, 2024","sourceURL":"https://novascotia.ca/finance/statistics/archive_news.asp?df=&dg=&dti=36&dto=0&id=22260","underlyingTable":"34-10-0298-01","underlyingTableURL":"https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3410029801"}''')
UNKNOWN=["currentHousingStock","currentTransitCapacity","currentTransitReliability","currentAccessibility","causalPolicyEffect","currentFinancialPosition"]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact housing-transit transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical housing-transit transcription")
    state.require(d["schemaVersion"]=="halifax-housing-transit-access-transcription-v1" and d["classification"]==CLASSIFICATION
                  and d["observedOn"]==KNOWN and d["entityId"]=="halifax-reported-housing-transit-access"
                  and d["geography"]==GEOGRAPHY and d["geographyCode"] is None and d["boundaryVintage"] is None
                  and d["measure"]==MEASURE and d["distanceMetres"]==500 and d["distanceCapacityDefinitionVerified"] is False
                  and d["source"]==SOURCE and d["collectionAuthorized"] is False and d["modelAdmissionAllowed"] is False,"Housing-transit scope mismatch")
    rows=d["facts"]
    state.require([[x[k] for k in KEYS] for x in rows]==EXPECTED and all(type(x["displayedTenthsPercent"]) is int and 0<=x["displayedTenthsPercent"]<=1000 and x["denominatorCount"] is None for x in rows),"Housing-transit facts mismatch")
    return d,state.digest(raw)

def gaps(facts):
    v={x["key"]:x["displayedTenthsPercent"] for x in facts}
    return [{"dimension":"location","higherCategory":"urban","lowerCategory":"rural","displayedTenthsPercentagePoints":v["urban"]-v["rural"]},
            {"dimension":"market_type","higherCategory":"rental","lowerCategory":"owner_occupied","displayedTenthsPercentagePoints":v["rental"]-v["owner-occupied"]}]

def extension(wrapper,*,root=state.ROOT):
    cutoff=state.verify_snapshot(wrapper)["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact dated snapshot required")
    d,digest=transcription(root)
    facts=[{**x,"id":d["entityId"]+":"+x["key"],"knownOn":KNOWN} for x in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"geography":GEOGRAPHY,
          "geographyCode":None,"boundaryVintage":None,"municipalCrosswalkVerified":False,"measure":MEASURE,"distanceMetres":500,"distanceCapacityDefinitionVerified":False,
          "facts":facts,"factCount":len(facts),"descriptiveGaps":gaps(facts),**dict.fromkeys(UNKNOWN),
          "source":{**d["source"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},"limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-housing-transit-access-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"housing-transit-access:context":state.identity(context),**{"housing-transit-access:fact:"+x["id"]:state.identity(x) for x in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
