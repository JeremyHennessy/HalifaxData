"""Dated public utility work notices, not live incident or outage observations."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/utility-traffic-notices.json"
BLOB="748895b9da9977d54c502f1b4d4349f247efc1ce"
SIZE=3160
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","monitoringEstablished","actualDecisionAdopted","simulatedDecisionAdopted")
HOLD_ID="halifax-water-kempt-dec3-render"
HOLD_URL="https://www.halifaxwater.ca/notice/traffic-advisory-kempt-road-2"
KEYS=("id","sourceURL","publishedLocal","startOn","endOn","endBasis","dailyStartLocal","dailyEndLocal")
EXPECTED=(
    ("robie-stormwater-20261203","https://halifaxwater.ca/notice/robie-street-stormwater-infrastructure-repair","2026-12-02T13:53","2026-12-03","2026-12-03","announced_window","09:00","16:00"),
    ("eisener-sewer-20261202","https://www.halifaxwater.ca/notice/eisener-boulevard-emergency-sewer-main-repair","2026-12-02T11:30",None,"2026-12-04","minimum_reported_impact_horizon",None,None),
)

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact utility notice research required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical utility notice research")
    state.require(d["schemaVersion"]=="utility-traffic-notice-context-v1" and d["classification"]=="dated_primary_public_work_notices_not_live_incidents" and d["knownOn"]==KNOWN and d["timezone"]=="America/Halifax" and d["publisher"]=="Halifax Water" and all(d[k] is False for k in FLAGS) and d["actualLedgerPostings"]==[],"Utility notice authority mismatch")
    state.require(tuple(tuple(n[k] for k in KEYS) for n in d["notices"])==EXPECTED and all(n["actualCompletionOn"] is None and n["currentConditionsVerified"] is False and n["utilityServiceImpactExpected"] is False for n in d["notices"]),"Utility notice chronology or outcome mismatch")
    state.require(d["notices"][0]["trails"]==[] and d["notices"][1]["trails"]==["Portland Lakes Trail","Freshwater Trail"],"Utility notice trail scope mismatch")
    h=d["accessObservation"]
    state.require(h["id"]==HOLD_ID and h["url"]==HOLD_URL and h["observedOn"]==KNOWN and h["result"]=="research_renderer_unavailable" and h["httpStatus"] is None and all(h[k] is False for k in ("sourceBytesRetained","retryAllowed","collectionAuthorized")),"Utility notice restriction must remain held")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-utility-traffic-notices-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
