"""Selected published provincial engagement facts; no HRM sample or budget inference."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/provincial-budget-engagement.json"
BLOB="0e09ba0f3ac6c408d1d2cd83aa15c96c34e1f355"
SIZE=4967
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","sourceContentPublicationAllowed","bulkCollectionAuthorized","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","actualDecisionAdopted","simulatedDecisionAdopted","representativeHrmEngagementEstablished","uniqueParticipantCountVerified","pollingMethodVerified","participantResponsesRetained","personalDataRetained")
UNKNOWN=("uniqueHrmParticipants","actualConsultationExpenditure","currentMunicipalBudgetEffect","pollingMarginOfError")
KEYS=("id","value","unit","precision")
EXPECTED=[["people-overall",4000,"people","approximate"],["in-person-sessions",6,"sessions","reported"],["virtual-sessions",3,"sessions","reported"],["online-budgets",2177,"people","reported"],["session-attendance",393,"people","reported"],["email-submissions",334,"submissions","reported"],["stakeholder-organizations",350,"organizations","strictly_more_than"],["polling",703,"people","reported"],["expected-cost",400000,"displayed_source_dollars","approximate_expected_not_actual"],["online-health-increase",31800000,"displayed_source_dollars","reported_participant_choice_not_budget"]]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact provincial budget engagement record required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical provincial budget engagement")
    state.require(d["schemaVersion"]=="provincial-budget-engagement-v1" and d["classification"]=="reported_provincial_engagement_context_not_municipal_mandate" and d["knownOn"]==KNOWN and d["geography"]=="Nova Scotia" and d["budgetYear"]=="2027/28" and all(d[k] is False for k in FLAGS) and all(d[k] is None for k in UNKNOWN) and d["actualLedgerPostings"]==[],"Provincial budget engagement scope mismatch")
    s=d["source"]
    state.require(s["url"]=="https://news.novascotia.ca/en/2026/12/04/building-our-budget-together-report-released" and s["publishedOn"]==KNOWN and s["publishedLocalTime"]=="10:08","Provincial engagement source mismatch")
    state.require([[x[k] for k in KEYS] for x in d["facts"]]==EXPECTED and all(type(x["value"]) is int for x in d["facts"]),"Provincial engagement fact mismatch")
    h=d["accessObservation"]
    state.require(h["id"]=="ns-2027-28-budget-engagement-report-render" and h["url"]=="https://www.novascotia.ca/documents/building-our-budget-together-what-we-heard-report" and h["observedOn"]==KNOWN and h["result"]=="research_renderer_unavailable" and h["httpStatus"] is None and all(h[k] is False for k in ("sourceBytesRetained","retryAllowed","collectionAuthorized")),"Provincial budget report hold must remain held")
    state.require(len(d["priorities"])==3 and len(d["proposedMunicipalFollowup"])==3 and d["method"]["yearInReleaseExplicit"] is False,"Engagement methodology boundary mismatch")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-provincial-budget-engagement-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
