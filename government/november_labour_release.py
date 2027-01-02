"""Selected published CMA survey estimates; not recovery of held API or CSV."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/november-labour-release.json"
BLOB="619690351a644666ad86b8e991402f244b40cb35"
SIZE=3602
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","sourceContentPublicationAllowed","bulkCollectionAuthorized","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted","municipalCrosswalkVerified","heldWdsEndpointRetried","heldHistoricalCsvRetried","statisticalSignificanceEstablished")
UNKNOWN=("currentHrmEmployment","currentHrmUnemploymentRate","currentOfficialPopulation","currentMunicipalRevenue","causalPolicyEffect")
KEYS=("id","unit","october","november","averageChangeStandardError","monthlyChange","annualChange")
EXPECTED=[["survey_population_15plus","persons",466500,467300,None,800,8500],["labour_force","persons",320600,322400,1400,1800,11400],["employment","persons",303200,305200,1500,2000,11700],["unemployment","persons",17400,17200,800,-200,-200],["participation_rate","tenths_percent",687,690,3,3,12],["unemployment_rate","tenths_percent",54,53,3,-1,-3],["employment_rate","tenths_percent",650,653,3,3,13]]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact November labour release required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical labour release")
    state.require(d["schemaVersion"]=="november-labour-release-v1" and d["classification"]=="reported_cma_survey_release_not_current_municipal_conditions" and d["knownOn"]==KNOWN and d["geography"]=="Halifax, Nova Scotia CMA as reported" and d["averagingMonths"]==3 and d["seasonalAdjustment"]=="seasonally_adjusted" and d["referenceMonth"]=="2026-11" and d["comparisonMonth"]=="2026-10" and d["annualComparisonMonth"]=="2025-11" and all(d[k] is False for k in FLAGS) and all(d[k] is None for k in UNKNOWN) and d["actualLedgerPostings"]==[],"November labour release scope mismatch")
    s=d["source"]
    state.require(s["url"]=="https://www150.statcan.gc.ca/n1/daily-quotidien/261204/t007a-eng.htm" and s["publishedOn"]==KNOWN and s["underlyingTable"]=="14-10-0459-02" and s["standardErrorMeaning"]=="average_standard_error_of_change_between_consecutive_months" and s["accessMethod"]=="manual_public_html_selected_facts","November labour source mismatch")
    facts=d["facts"]
    state.require([[x[k] for k in KEYS] for x in facts]==EXPECTED and all(type(x["october"]) is int and type(x["november"]) is int and x["november"]-x["october"]==x["monthlyChange"] for x in facts),"November labour facts or changes mismatch")
    values={x["id"]:x for x in facts}
    for period in ("october","november"):
        force=values["labour_force"][period]; employed=values["employment"][period]; unemployed=values["unemployment"][period]; pop=values["survey_population_15plus"][period]
        state.require(force==employed+unemployed and pop>=force>0 and (2000*unemployed+force)//(2*force)==values["unemployment_rate"][period] and (2000*force+pop)//(2*pop)==values["participation_rate"][period] and (2000*employed+pop)//(2*pop)==values["employment_rate"][period],"Displayed labour values fail reconciliation")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-november-labour-release-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
