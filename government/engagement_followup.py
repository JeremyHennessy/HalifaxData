"""Bounded dated public notice facts, not survey responses or government authority."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/community-engagement-followup.json"
BLOB="f809b27fe826e9ef8a432c4990d344c544f9f6f2"
SIZE=3909
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","collectionAuthorized","automatedCollectionAuthorized","participantResponsesRetained","personalDataRetained","representativeEngagementEstablished","modelAdmissionAllowed","realWorldActionAllowed","monitoringEstablished","actualDecisionAdopted","simulatedDecisionAdopted")
SOURCES=(("climate","https://engagehalifax.ca/ccvra"),("school-travel","https://engagehalifax.ca/AST-baseline-study"),("outdoor","https://engagehalifax.ca/outdoor-recreation"))
EXPECTED=(
    ("climate-survey","climate","survey",None,"2027-01-06",None,"publisher_stated_survey_deadline","services?department=environment"),
    ("climate-validation","climate","follow_up",None,None,"Spring/summer 2027","publisher_expected_window_not_deadline","services?department=environment"),
    ("school-travel-webinar","school-travel","past_event","2026-09-28",None,None,"publisher_reported_past_webinar_and_report_availability","services?department=mobility"),
    ("outdoor-recreation","outdoor","survey",None,None,None,"publisher_solicitation_without_verified_deadline","services?department=culture"),
)
KEYS=("id","sourceId","kind","eventOn","deadlineOn","expectedWindow","basis","route")

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact engagement follow-up research required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical engagement follow-up")
    state.require(d["schemaVersion"]=="community-engagement-followup-v1" and d["classification"]=="dated_public_notice_facts_not_participant_evidence" and d["knownOn"]==KNOWN and d["timezone"]=="America/Halifax" and all(d[k] is False for k in FLAGS) and d["actualLedgerPostings"]==[],"Engagement privacy or authority mismatch")
    state.require(tuple((s["id"],s["url"]) for s in d["sources"])==SOURCES and all(s["observedOn"]==KNOWN and s["publishedOn"] is None and s["publisher"]=="Halifax Regional Municipality" for s in d["sources"]),"Engagement source identity mismatch")
    state.require(tuple(tuple(x[k] for k in KEYS) for x in d["items"])==EXPECTED and all(x["outcome"] is None for x in d["items"]),"Engagement date or outcome mismatch")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-engagement-followup-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
