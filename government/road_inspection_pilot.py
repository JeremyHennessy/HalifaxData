"""Independent prospective inspection evaluation; no executed pilot or empirical results."""
import json
from government import city_state as state, population_evidence, council_decision_briefs

PATH="government/research/20261204/road-inspection-pilot.json"
BLOB="7705ce60e4bda0d7c9643d9fc368b0d84a45e6af"
SIZE=5488
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted","pilotAuthorized","pilotExecuted","independentReferenceLabelsVerified","routeGeometryVerified","empiricalValidationEstablished","cashSavingsVerified","personalDataRetained")
UNKNOWN=("currentInspectionCostCents","currentDefectRate","currentDetectionRecall","currentRepairDelayHours","actualPilotCostCents","actualPilotOutcome")

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact road inspection pilot protocol required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical road inspection protocol")
    state.require(d["schemaVersion"]=="road-inspection-pilot-v1" and d["classification"]=="independent_prospective_service_evaluation_not_executed_pilot" and d["knownOn"]==KNOWN and d["department"]=="works" and d["parentBriefId"]=="municipal-service-review-2026-12-01" and d["parentBriefSourceGitBlob"]==council_decision_briefs.BLOB and all(d[k] is False for k in FLAGS) and all(d[k] is None for k in UNKNOWN) and d["actualLedgerPostings"]==[],"Road inspection pilot scope mismatch")
    brief,_=council_decision_briefs.transcription(root)
    parent=next(b for b in brief["briefs"] if b["id"]==d["parentBriefId"])
    source=next(s for s in brief["sources"] if s["id"]=="laker-service-review")
    state.require(parent["actualDecisionAuthenticated"] is False and parent["simulatedPolicyAdopted"] is False and d["source"]["url"]==source["url"] and d["source"]["publishedOn"]==source["publishedOn"] and d["source"]["publisher"]==source["publisher"] and d["followup"]["reportedWindow"]==parent["followUp"]["window"],"Pilot parent brief or source mismatch")
    state.require([x["id"] for x in d["alternatives"]]==["manual","assisted","defer"] and [x["id"] for x in d["metrics"]]==["recall","precision","false-alert-rate","inspection-cost","cost-per-detection"] and len(d["design"])==5,"Pilot evaluation design mismatch")
    h=d["accessObservation"]
    state.require(h["id"]=="hrm-service-review-approval-release-render" and h["url"]=="https://www.halifax.ca/home/news/halifax-regional-council-approves-work-plan-improve-services-value-residents" and h["observedOn"]==KNOWN and h["result"]=="research_renderer_unavailable" and h["httpStatus"] is None and all(h[k] is False for k in ("sourceBytesRetained","retryAllowed","collectionAuthorized")),"Primary service-review release hold must remain held")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-road-inspection-pilot-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
