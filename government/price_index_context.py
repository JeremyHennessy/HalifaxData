"""Selected reported price-index changes, not household costs or municipal inflation."""
import json
from government import city_state as state, population_evidence
PATH="government/evidence/halifax-reported-price-indices-2026-10/transcription.json"
BLOB="97067bb9894dbdd2b37ad69c97a46b1a785fc557"
SIZE=4113
KNOWN="2026-12-03"
VERSION="reported-price-index-context-v1"
CLASSIFICATION="reported_historical_price_index_context"
KEYS=["key","measure","geography","referencePeriod","comparisonPeriod","comparisonKind","changeTenthsPercent","seasonalAdjustment"]
EXPECTED=json.loads(r'''[["cpi-halifax-year","all_items_cpi","Halifax as reported","2026-10","2025-10","year_over_year",58,"not_seasonally_adjusted"],["cpi-ns-year","all_items_cpi","Nova Scotia","2026-10","2025-10","year_over_year",59,"not_seasonally_adjusted"],["cpi-canada-year","all_items_cpi","Canada","2026-10","2025-10","year_over_year",31,"not_seasonally_adjusted"],["cpi-halifax-month","all_items_cpi","Halifax as reported","2026-10","2026-09","month_over_month",5,"not_seasonally_adjusted"],["cpi-ns-month","all_items_cpi","Nova Scotia","2026-10","2026-09","month_over_month",4,"not_seasonally_adjusted"],["cpi-canada-month","all_items_cpi","Canada","2026-10","2026-09","month_over_month",2,"not_seasonally_adjusted"],["nhpi-halifax-year","new_housing_price_index","Halifax CMA as reported","2026-10","2025-10","year_over_year",-2,null],["nhpi-halifax-ytd","new_housing_price_index","Halifax CMA as reported","2026-01/2026-10","2025-01/2025-10","year_to_date",14,null]]''')
SOURCE=json.loads(r'''{"attribution":"Crown copyright, Province of Nova Scotia. Selected reported statistical facts from November 16 and 18, 2026. No government endorsement implied.","automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"copyrightURL":"https://novascotia.ca/copyright","originalSourceBytesRetained":false,"originalSourceSha256":null,"publications":[{"publishedOn":"2026-11-16","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"Consumer price index, October 2026","sourceURL":"https://novascotia.ca/finance/statistics/news.asp?id=22503","underlyingTable":"18-10-0004-01"},{"publishedOn":"2026-11-18","publisher":"Province of Nova Scotia, Department of Finance, Economics and Statistics","releaseTitle":"New housing price index, October 2026","sourceURL":"https://novascotia.ca/finance/statistics/news.asp?id=22509","underlyingTable":"18-10-0205-01"}]}''')
UNKNOWN=["currentHouseholdExpenditure","currentHouseholdIncome","currentRent","currentHomeSalePrice","currentHousingAffordability","municipalOperatingCostInflation","currentFinancialPosition"]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact price-index transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical price-index transcription")
    state.require(d["schemaVersion"]=="halifax-reported-price-context-transcription-v1" and d["classification"]==CLASSIFICATION
                  and d["observedOn"]==KNOWN and d["entityId"]=="halifax-reported-price-indices"
                  and d["geographyCode"] is None and d["boundaryVintage"] is None and d["municipalCrosswalkVerified"] is False
                  and d["source"]==SOURCE and d["collectionAuthorized"] is False and d["modelAdmissionAllowed"] is False,"Price-index scope mismatch")
    facts=d["facts"]
    state.require([[x[k] for k in KEYS] for x in facts]==EXPECTED and all(type(x["changeTenthsPercent"]) is int for x in facts),"Price-index facts mismatch")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    cutoff=state.verify_snapshot(wrapper)["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact dated snapshot required")
    d,digest=transcription(root)
    facts=[{**x,"id":d["entityId"]+":"+x["key"],"knownOn":KNOWN} for x in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"geographyCode":None,"boundaryVintage":None,"municipalCrosswalkVerified":False,
          "facts":facts,"factCount":len(facts),**dict.fromkeys(UNKNOWN),
          "source":{**d["source"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},"limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-price-index-context-v1","record":r,"availableByDate":KNOWN,"privateHistoryPublished":False,
          "persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"price-indices:context":state.identity(context),**{"price-indices:fact:"+x["id"]:state.identity(x) for x in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
