"""Exact selected facts from dated provincial releases; not current HRM accounts."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/market-stock-context.json"
BLOB="06a9ede4ba4ad5f272858249a8c35628c600987c"
SIZE=4795
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","broadReuseLicenceEstablished","bulkRedistributionAuthorized","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted","municipalCrosswalkVerified")
UNKNOWN=("currentHrmBusinessCount","currentHrmHousingStock","currentHrmHousingAvailability","currentHrmTaxRevenue","currentHomePrices")
EXPECTED=(("business-cma-year",260),("business-ns-year",190),("business-canada-year",33),("business-ns-count",21522),("business-ns-month",37),("condo-halifax-year",-10),("condo-halifax-2017",2070),("stock-ns-count",506844),("stock-ns-quarter",32),("stock-ns-year",140),("stock-ns-per1000",4593))
SOURCES=(("business","2026-11-26","2026-08","https://novascotia.ca/finance/statistics/news.asp?id=22527"),("condo","2026-11-03","2026-Q3","https://novascotia.ca/finance/statistics/news.asp?id=22468"),("stock","2026-11-30","2026-Q3","https://novascotia.ca/finance/statistics/news.asp?id=22534"))

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact market-stock research record required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical market-stock record")
    state.require(d["schemaVersion"]=="reported-market-stock-transcription-v1" and d["classification"]=="dated_reported_statistical_context_not_current_municipal_conditions" and d["knownOn"]==KNOWN and all(d[k] is False for k in FLAGS) and all(d[k] is None for k in UNKNOWN) and d["actualLedgerPostings"]==[],"Market-stock scope or authority mismatch")
    state.require(tuple((s["id"],s["publishedOn"],s["referencePeriod"],s["url"]) for s in d["sources"])==SOURCES,"Market-stock source identity mismatch")
    sources={s["id"]:s for s in d["sources"]}
    state.require(tuple((x["id"],x["value"]) for x in d["facts"])==EXPECTED and all(type(x["value"]) is int and x["sourceId"] in sources and x["referencePeriod"]==sources[x["sourceId"]]["referencePeriod"] for x in d["facts"]),"Market-stock fact mismatch")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-market-stock-context-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
