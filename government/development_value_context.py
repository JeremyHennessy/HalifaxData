"""Selected dated development-value facts, not municipal finances or forecasts."""
import json
from government import city_state as state, population_evidence
PATH="government/evidence/halifax-reported-development-values-2026-09/transcription.json"
BLOB="5237f974ff57d72886bdc506d6a63728b404258d"
SIZE=3153
KNOWN="2026-12-03"
VERSION="reported-development-value-context-v1"
CLASSIFICATION="reported_historical_development_value_context"
KEYS=["key","series","sector","amountTenthsMillions","monthlyChangeTenthsPercent"]
EXPECTED=[["permit-residential","permit_value","residential",483,-533],["permit-nonresidential","permit_value","nonresidential",630,572],["investment-total","construction_investment","total",2404,-38],["investment-residential","construction_investment","residential",1834,-43],["investment-nonresidential","construction_investment","nonresidential",570,-20]]
SOURCE=json.loads(r'''{"attribution":"Crown copyright, Province of Nova Scotia. Selected numerical facts reported November 12 and November 19, 2026; no government endorsement implied.","automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"copyrightURL":"https://novascotia.ca/copyright","originalSourceBytesRetained":false,"originalSourceSha256":null,"publications":[{"publishedOn":"2026-11-12","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"Building permits, September 2026","sourceURL":"https://novascotia.ca/finance/statistics/news.asp?id=22493","underlyingTable":"34-10-0292-01"},{"publishedOn":"2026-11-19","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"Building construction, September 2026","sourceURL":"https://novascotia.ca/finance/statistics/news.asp?id=22513","underlyingTable":"34-10-0293-01"}]}''')
UNKNOWN=["actualMunicipalExpenditure","municipalRevenue","completedUnits","currentFinancialPosition","projectLevelInvestment","currentHousingStock"]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact development value transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical development value transcription")
    state.require(d["schemaVersion"]=="halifax-reported-development-values-transcription-v1" and d["classification"]==CLASSIFICATION
                  and d["observedOn"]==KNOWN and d["entityId"]=="halifax-reported-development-values"
                  and d["geography"]=="Halifax as reported by the Province of Nova Scotia" and d["geographyCode"] is None
                  and d["boundaryVintage"] is None and d["seasonalAdjustment"]=="seasonally_adjusted" and d["referencePeriod"]=="2026-09" and d["comparisonPeriod"]=="2026-08" and d["currencyCode"] is None and d["priceBasis"] is None and d["municipalCrosswalkVerified"] is False
                  and d["source"]==SOURCE and d["collectionAuthorized"] is False and d["modelAdmissionAllowed"] is False,"Development value scope mismatch")
    rows=d["facts"]
    state.require([[x[k] for k in KEYS] for x in rows]==EXPECTED and all(type(x[k]) is int for x in rows for k in ("amountTenthsMillions","monthlyChangeTenthsPercent")),"Development value facts mismatch")
    v={x["key"]:x["amountTenthsMillions"] for x in rows}
    state.require(v["permit-residential"]+v["permit-nonresidential"]==1113 and v["investment-residential"]+v["investment-nonresidential"]==v["investment-total"],"Displayed sector sums mismatch")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    cutoff=state.verify_snapshot(wrapper)["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact dated snapshot required")
    d,digest=transcription(root)
    facts=[{**x,"id":d["entityId"]+":"+x["key"],"knownOn":KNOWN} for x in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"geography":d["geography"],
          "geographyCode":None,"boundaryVintage":None,"municipalCrosswalkVerified":False,"seasonalAdjustment":d["seasonalAdjustment"],
          "referencePeriod":d["referencePeriod"],"comparisonPeriod":d["comparisonPeriod"],"currencyCode":None,"priceBasis":None,
          "facts":facts,"factCount":len(facts),**dict.fromkeys(UNKNOWN),"displayedSectorSumsReconcile":True,
          "source":{**d["source"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},"limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-development-value-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"development-values:context":state.identity(context),**{"development-values:fact:"+x["id"]:state.identity(x) for x in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
