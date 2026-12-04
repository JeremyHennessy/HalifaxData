"""Dated secondary municipal advisories, not live traffic or an operational feed."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/municipal-road-advisory.json"
BLOB="75cc6f582957ce55335685176898998a246461b2"
SIZE=3657
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","monitoringEstablished","actualDecisionAdopted","simulatedDecisionAdopted","primaryNoticeVerified","officialGeometryVerified")
EXPECTED=(("barrington-south-crane","2026-12-07","2026-12-10","exact_window"),("bayers-phase2",None,None,"approximate_horizon"),("halfway-lake-culverts","2026-04-17",None,"approximate_horizon"),("tower-road-bridge","2026-02-04",None,"approximate_horizon"))

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,16384)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact road advisory record required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical road advisory record")
    state.require(d["schemaVersion"]=="municipal-road-advisory-context-v1" and d["classification"]=="dated_secondary_municipal_advisory_reports_not_live_conditions" and d["knownOn"]==KNOWN and all(d[k] is False for k in FLAGS) and d["actualLedgerPostings"]==[],"Road advisory authority mismatch")
    s=d["source"]
    state.require(s["url"]=="https://waterfrontmediahfx.ca/news/weekly-traffic-advisories-4-dec" and s["role"]=="secondary_republication_attributed_to_municipality" and s["updatedLocal"]=="2026-12-04T10:08","Road advisory source mismatch")
    state.require(tuple((n["id"],n["startOn"],n["endOn"],n["endBasis"]) for n in d["notices"])==EXPECTED and all(n["actualCompletionOn"] is None and n["currentConditionsVerified"] is False and n["measuredDelayMinutes"] is None and n["actualProjectCost"] is None for n in d["notices"]),"Road advisory chronology or outcome mismatch")
    h=d["accessObservation"]
    state.require(h["id"]=="hrm-bayers-road-project-render" and h["url"]=="https://www.halifax.ca/bayersroad" and h["result"]=="research_renderer_unavailable" and h["observedOn"]==KNOWN and h["httpStatus"] is None and all(h[k] is False for k in ("sourceBytesRetained","retryAllowed","collectionAuthorized")),"Road advisory restriction must remain held")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-municipal-road-advisory-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
