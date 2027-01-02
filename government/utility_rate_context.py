"""Selected dated utility-published charge facts, not a complete legal tariff or bill."""
import json
from government import city_state as state, population_evidence
PATH="government/evidence/halifax-water-metered-rates-2026/transcription.json"
BLOB="50fd7c9fac6e47d16b166c66e8e45bc9eee74ab5"
SIZE=2883
KNOWN="2026-12-03"
VERSION="reported-utility-rate-context-v1"
CLASSIFICATION="reported_historical_utility_charge_context"
KEYS=["key","effectiveFrom","service","chargeType","meterSizeMm","displayedValue","unit"]
EXPECTED=json.loads(r'''[["jan-water","2026-01-01","water","metered_volume",null,1596,"cad_mills_per_cubic_metre"],["jan-wastewater","2026-01-01","wastewater","metered_volume",null,2425,"cad_mills_per_cubic_metre"],["apr-water","2026-04-01","water","metered_volume",null,1722,"cad_mills_per_cubic_metre"],["apr-wastewater","2026-04-01","wastewater","metered_volume",null,2591,"cad_mills_per_cubic_metre"],["apr-water-base","2026-04-01","water","daily_base",15,4274,"cad_ten_thousandths_per_day"],["apr-wastewater-base","2026-04-01","wastewater","daily_base",15,4603,"cad_ten_thousandths_per_day"]]''')
SOURCE=json.loads(r'''{"attribution":"Selected numerical facts from Halifax Water, Rates & Charges, observed December 3, 2026. Independent research; no endorsement implied.","automatedCollectionAuthorized":false,"bulkRedistributionAuthorized":false,"legalTariffOrderVerified":false,"observedOn":"2026-12-03","originalSourceBytesRetained":false,"originalSourceSha256":null,"publishedOn":null,"publisher":"Halifax Water","title":"Rates & Charges","url":"https://www.halifaxwater.ca/rates-charges"}''')
UNKNOWN=["currentLegalTariff","actualHouseholdBill","actualUtilityRevenue","currentFinancialPosition","currentServiceCapacity","municipalTaxRevenue","legalEffectiveEndDates"]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact utility charge transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical utility charge transcription")
    state.require(d["schemaVersion"]=="halifax-water-reported-rate-transcription-v1" and d["classification"]==CLASSIFICATION
                  and d["observedOn"]==KNOWN and d["entityId"]=="halifax-water-reported-metered-rates"
                  and d["accountingPerimeter"]=="halifax_water" and d["currency"]=="CAD"
                  and d["source"]==SOURCE and d["collectionAuthorized"] is False and d["modelAdmissionAllowed"] is False,"Utility charge scope mismatch")
    rows=d["facts"]
    state.require([[x[k] for k in KEYS] for x in rows]==EXPECTED and all(type(x["displayedValue"]) is int and x["displayedValue"]>=0 for x in rows),"Utility charge facts mismatch")
    return d,state.digest(raw)

def changes(facts):
    v={x["key"]:x["displayedValue"] for x in facts}
    return [{"service":k,"fromEffectiveDate":"2026-01-01","toEffectiveDate":"2026-04-01","differenceMillsPerCubicMetre":v["apr-"+k]-v["jan-"+k]} for k in ("water","wastewater")]

def extension(wrapper,*,root=state.ROOT):
    cutoff=state.verify_snapshot(wrapper)["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact dated snapshot required")
    d,digest=transcription(root)
    facts=[{**x,"id":d["entityId"]+":"+x["key"],"knownOn":KNOWN} for x in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"accountingPerimeter":"halifax_water","currency":"CAD",
          "facts":facts,"factCount":len(facts),"descriptiveVolumeRateChanges":changes(facts),**dict.fromkeys(UNKNOWN),
          "source":{**d["source"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},"limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-utility-rate-context-v1","record":r,"availableByDate":KNOWN,"privateHistoryPublished":False,
          "persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"utility-rate:context":state.identity(context),**{"utility-rate:fact:"+x["id"]:state.identity(x) for x in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
