"""Exact dated school-travel aggregate research; no empirical traffic or authority admission."""
import json
from government import city_state as state, population_evidence, school_travel_procurement

PATH="government/research/20261204/school-travel-engagement-evaluation.json"
BLOB="d868747809d8d769584bc599c6afe061623a2cf4"
RAW_SHA="30b9f07b6692ecb1fb581380d3eea18e14b6cabc201547e3eebe5ae46b9ade4e"
CANONICAL_SHA="3f7a21a15fad28d12f304fc131f9bdf080dc179dd8ef689bae627c2950adaf69"
KNOWN="2026-12-04"
FLAGS=["originalSourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","personalDataRetained","participantRecordsRetained","representativeEngagementEstablished","empiricalTrafficValidationEstablished","collectionAuthorized","automatedCollectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted"]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,16384)
    state.require(len(raw)==4590 and state.git_blob_hash(raw)==BLOB and state.digest(raw)==RAW_SHA,"Exact school-travel research required")
    d=json.loads(raw)
    state.require(state.identity(d)==CANONICAL_SHA and d["knownOn"]==KNOWN and d["classification"]=="manually_reviewed_aggregate_engagement_not_measured_traffic_or_policy" and all(d[k] is False for k in FLAGS) and d["actualLedgerPostings"]==[],"School-travel research identity or authority mismatch")
    e=d["engagement"];m=e["mainMode"];s=e["trafficSafety"];a=d["sources"]["award"];q=d["proposedResponse"]
    state.require(e["sampling"]=="convenience_nonprobability" and e["uniquePersonCount"] is None and e["engagementCount"]==1157 and e["surveyResponseCount"]==839 and m["validResponses"]==688 and s["validResponses"]==817 and sum(m["roundedPercent"].values())==100 and sum(s["roundedPercent"].values())==100 and m["activePercent"]==m["roundedPercent"]["walkRoll"]+m["roundedPercent"]["bicycle"]==39 and s["unsafePercent"]==s["roundedPercent"]["somewhatUnsafe"]+s["roundedPercent"]["veryUnsafe"]==67 and e["resourcingSupport"]["validResponses"] is None,"School-travel sample mismatch")
    state.require(a["awardSummaryCents"]==8254000 and a["actualPaidCents"] is None and a["currentAvailableImplementationFundingCents"] is None and a["genericAwardedVendorTableConflicts"] is True and q["selectedOption"] is None and q["pilotSchools"] is None and q["currentApprovedBudgetCents"] is None and q["actualCouncilMotionVerified"] is False and q["finalFeasibilityStudyVerified"] is False and [x["id"] for x in q["options"]]==["A0","A1","A2","A3"],"School-travel funding or decision mismatch")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-school-travel-research-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":RAW_SHA,"canonicalRecordSha256":CANONICAL_SHA,"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    body["procurementReferences"]=school_travel_procurement.validate(root)
    return {**body,"projectionId":state.identity(body)}
