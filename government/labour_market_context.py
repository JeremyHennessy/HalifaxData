"""Selected dated provincial labour-market estimates, not operational WDS acquisition."""
import json
from government import city_state as state, population_evidence
PATH="government/evidence/halifax-east-hants-labour-2026-10/transcription.json"
BLOB="845b249819af1a05bab62ef19a5b021b6f1c52fc"
SIZE=3448
KNOWN="2026-12-03"
VERSION="reported-labour-market-context-v1"
CLASSIFICATION="reported_historical_cma_labour_market_estimates"
GEOGRAPHY="Halifax and East Hants Census Metropolitan Area as reported"
KEYS=["key","referenceMonth","measure","displayedValue","unit","sourceId"]
EXPECTED=[["sep-force","2026-09","labour_force",317600,"persons","sep"],["sep-employed","2026-09","employment",299300,"persons","sep"],["sep-unemployed","2026-09","unemployment",18300,"persons","sep"],["sep-rate","2026-09","unemployment_rate",58,"tenths_percent","sep"],["oct-force","2026-10","labour_force",320600,"persons","oct"],["oct-employed","2026-10","employment",303200,"persons","oct"],["oct-unemployed","2026-10","unemployment",17400,"persons","oct"],["oct-rate","2026-10","unemployment_rate",54,"tenths_percent","oct"]]
SOURCE=json.loads(r'''{"attribution":"Crown copyright, Province of Nova Scotia. Selected numerical facts reported in the September and October 2026 provincial Labour Force Survey releases, based on Statistics Canada table 14-10-0459-01. Independent non-commercial research; no government endorsement is implied.","automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"copyrightURL":"https://www.novascotia.ca/copyright","heldWdsEndpointRetried":false,"metadataURL":"https://www150.statcan.gc.ca/n1/en/catalogue/1410045901","originalSourceBytesRetained":false,"originalSourceSha256":null,"publisher":"Province of Nova Scotia, Department of Finance and Treasury Board, Economics and Statistics","releases":[{"id":"sep","publishedOn":"2026-10-09","referenceMonth":"2026-09","title":"Labour force survey, September 2026","url":"https://novascotia.ca/finance/statistics/news.asp?id=22408"},{"id":"oct","publishedOn":"2026-11-06","referenceMonth":"2026-10","title":"Labour force survey, October 2026","url":"https://novascotia.ca/finance/statistics/news.asp?id=22482"}],"underlyingTable":"14-10-0459-01"}''')
UNKNOWN=["currentEmployment","currentUnemploymentRate","hrmEmployment","districtEmployment","samplingStandardErrors","actualMunicipalRevenue","causalPolicyEffect"]
MEASURES=("labour_force","employment","unemployment","unemployment_rate")

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact labour release transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical labour transcription")
    state.require(d["schemaVersion"]=="halifax-east-hants-labour-transcription-v1" and d["classification"]==CLASSIFICATION
                  and d["observedOn"]==KNOWN and d["entityId"]=="halifax-east-hants-reported-labour-market"
                  and d["geography"]==GEOGRAPHY and d["geographyCode"] is None and d["boundaryVintage"] is None
                  and d["seasonalAdjustment"]=="seasonally_adjusted" and d["averagingMonths"]==3
                  and d["source"]==SOURCE and d["collectionAuthorized"] is False and d["modelAdmissionAllowed"] is False,"Labour scope mismatch")
    rows=d["facts"]
    state.require([[x[k] for k in KEYS] for x in rows]==EXPECTED and all(type(x["displayedValue"]) is int and x["displayedValue"]>=0 for x in rows),"Labour facts mismatch")
    for month in ("2026-09","2026-10"):
        v={x["measure"]:x["displayedValue"] for x in rows if x["referenceMonth"]==month}
        force=v["labour_force"]; unemployed=v["unemployment"]
        state.require(force>0 and force==v["employment"]+unemployed
                      and (2000*unemployed+force)//(2*force)==v["unemployment_rate"],"Displayed labour estimates fail arithmetic reconciliation")
    return d,state.digest(raw)

def changes(facts):
    values={(x["referenceMonth"],x["measure"]):x["displayedValue"] for x in facts}
    return [{"measure":k,"fromMonth":"2026-09","toMonth":"2026-10","displayedDifference":values["2026-10",k]-values["2026-09",k],
             "unit":"tenths_percentage_points" if k=="unemployment_rate" else "persons"} for k in MEASURES]

def extension(wrapper,*,root=state.ROOT):
    cutoff=state.verify_snapshot(wrapper)["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact dated snapshot required")
    d,digest=transcription(root)
    facts=[{**x,"id":d["entityId"]+":"+x["key"],"knownOn":KNOWN} for x in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"geography":GEOGRAPHY,
          "geographyCode":None,"boundaryVintage":None,"municipalCrosswalkVerified":False,"seasonalAdjustment":"seasonally_adjusted","averagingMonths":3,
          "facts":facts,"factCount":len(facts),"descriptiveChanges":changes(facts),**dict.fromkeys(UNKNOWN),
          "source":{**d["source"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},"limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-labour-market-context-v1","record":r,"availableByDate":KNOWN,"privateHistoryPublished":False,
          "persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"labour-market:context":state.identity(context),**{"labour-market:fact:"+x["id"]:state.identity(x) for x in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
