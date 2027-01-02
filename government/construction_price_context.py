"""Historical reported contractor-price changes, not project-level costs."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/construction-price-context.json"
BLOB="3913d044b438aa3e5c9bcf3f1c11a558366480eb"
SIZE=4909
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","broadReuseLicenceEstablished","bulkRedistributionAuthorized","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","municipalCrosswalkVerified","projectComparabilityVerified","actualDecisionAdopted","simulatedDecisionAdopted")
UNKNOWN=("currentProjectCost","currentMunicipalCapitalCostInflation","forecast")
EXPECTED=(("res-halifax",590,True),("res-canada",270,False),("single",630,True),("townhouse",600,True),("highrise",580,True),("lowrise",560,True),("nonres-halifax",490,True),("nonres-15",430,False),("bus-depot",610,True),("shopping",560,True),("factory",540,True))

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact construction-price research record required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical construction-price context")
    state.require(d["schemaVersion"]=="construction-price-context-v1" and d["classification"]=="dated_reported_contractor_price_index_changes_not_project_costs" and d["knownOn"]==KNOWN and all(d[k] is False for k in FLAGS) and all(d[k] is None for k in UNKNOWN) and d["actualLedgerPostings"]==[],"Construction-price scope or authority mismatch")
    source=d["source"]
    state.require(source["url"]=="https://novascotia.ca/finance/statistics/news.asp?id=22454" and source["publishedOn"]=="2026-10-29" and source["underlyingTable"]=="18-10-0289-01","Construction-price source mismatch")
    state.require(tuple((x["id"],x["changeBp"],x["illustrativeBridgeEligible"]) for x in d["facts"])==EXPECTED and all(type(x["changeBp"]) is int and type(x["illustrativeBridgeEligible"]) is bool and x["referencePeriod"]=="2026-Q3" and x["comparisonPeriod"]=="2025-Q3" and x["seasonalAdjustment"]=="not_seasonally_adjusted" and (x["geography"]=="Halifax CMA as reported")==x["illustrativeBridgeEligible"] for x in d["facts"]),"Construction-price fact mismatch")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-construction-price-context-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
