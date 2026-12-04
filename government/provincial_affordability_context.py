"""Selected provincial price and wage facts, not household or municipal affordability."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/provincial-affordability-context.json"
BLOB="8c54f1d06548526e032f2e13030d8362491b4469"
SIZE=3290
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","broadReuseLicenceEstablished","bulkRedistributionAuthorized","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted","municipalCrosswalkVerified","representativeHouseholdBasketVerified")
UNKNOWN=("currentHrmFoodPrices","currentHouseholdExpenditure","currentHouseholdIncome","currentHouseholdAffordability","currentMunicipalOperatingCostInflation")
EXPECTED=(("nonfood-cpi","all_items_excluding_food_cpi_change",670),("food-cpi","food_cpi_change",230),("weekly-wage","average_weekly_wage_all_industries_change",670))
PRODUCTS=[["ground-beef","above_reported_average_wage_growth","below_national_average"],["apples","above_reported_average_wage_growth","more_than_10_percent_above_national_average"],["bananas","above_reported_average_wage_growth","more_than_10_percent_above_national_average"],["potatoes-kg","reported_price_decline","below_national_average"],["eggs",None,"more_than_10_percent_above_national_average"]]
def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact provincial affordability context required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical affordability context")
    state.require(d["schemaVersion"]=="provincial-affordability-context-v1" and d["classification"]=="dated_reported_provincial_price_and_wage_changes_not_hrm_household_affordability" and d["knownOn"]==KNOWN and d["geography"]=="Nova Scotia" and d["referencePeriod"]=="2026-10" and d["comparisonPeriod"]=="2025-10" and all(d[k] is False for k in FLAGS) and all(d[k] is None for k in UNKNOWN) and d["actualLedgerPostings"]==[],"Affordability geography, time or authority mismatch")
    s=d["source"]
    state.require(s["url"]=="https://novascotia.ca/finance/statistics/topic_news.asp?fto=21u&id=22545&rdval=2026-12" and s["publishedOn"]=="2026-12-02" and s["tables"]==["18-10-0245-01","18-10-0004-01","14-10-0063-01"],"Affordability source mismatch")
    state.require(tuple((x["id"],x["measure"],x["changeBp"]) for x in d["facts"])==EXPECTED and all(type(x["changeBp"]) is int for x in d["facts"]),"Affordability fact mismatch")
    state.require(d["reportedProductCoverage"]==110 and [[x["id"],x["yearChange"],x["relativeNational"]] for x in d["selectedProductComparisons"]]==PRODUCTS,"Product comparison scope mismatch")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-provincial-affordability-context-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
