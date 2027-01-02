"""Dated media-reported municipal budget milestones; not an official timetable."""
import json
from government import city_state as state, population_evidence

PATH="government/research/20261204/budget-calendar-context.json"
BLOB="942d68885e1b89c5df7e41c2f2157b5aba0de11b"
SIZE=5320
KNOWN="2026-12-04"
FLAGS=("originalSourceBytesRetained","broadReuseLicenceEstablished","sourceContentPublicationAllowed","collectionAuthorized","modelAdmissionAllowed","realWorldActionAllowed","monitoringEstablished","primaryScheduleVerified","actualDecisionAdopted","simulatedDecisionAdopted","personalDataRetained")
HOLD_ID="hrm-wrights-cove-capital-plan-render"
HOLD_URL="https://pub-halifax.escribemeetings.com/filestream.ashx?DocumentId=3933"
EXPECTED=(
    ("capital-update","2026-12-08","2026-12-08",("coast","apna"),None,None),
    ("public-input","2027-01-26","2027-01-26",("coast","apna"),"18:00","coast"),
    ("capital-plan","2027-01-27","2027-01-28",("coast",),None,None),
    ("operations","2027-02-03","2027-02-05",("coast",),None,None),
    ("public-safety","2027-02-10","2027-02-12",("coast",),None,None),
    ("corporate","2027-02-17","2027-02-18",("coast",),None,None),
    ("adjustments","2027-03-02","2027-03-05",("coast",),None,None),
    ("approval","2027-03-30","2027-03-30",("coast","apna"),None,None),
)

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact budget calendar research required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical budget calendar record")
    state.require(d["schemaVersion"]=="budget-calendar-context-v1" and d["classification"]=="dated_secondary_budget_timetable_not_official_schedule_or_decisions" and d["knownOn"]==KNOWN and d["fiscalLabel"]=="2027/28" and d["timezone"]=="America/Halifax" and all(d[k] is False for k in FLAGS) and d["actualLedgerPostings"]==[],"Budget calendar scope mismatch")
    sources=d["sources"]
    state.require([(s["id"],s["url"]) for s in sources]==[("coast","https://www.thecoast.ca/news-opinion/affordability-and-property-taxes-halifax-may-see-another-hike-in-2027-28-budget/"),("apna","https://apnanews.ca/halifax-council-budget-direction-2027-28-tax/")] and all(s["publishedOn"]=="2026-11-25" and s["updatedOn"]=="2026-11-26" and s["role"]=="secondary_report_attributed_to_municipality" for s in sources),"Budget calendar source identity mismatch")
    events=d["events"]
    state.require(tuple((e["id"],e["startOn"],e["endOn"],tuple(e["sourceIds"]),e["timeLocal"],e["timeSourceId"]) for e in events)==EXPECTED and all(e["outcome"] is None and state.date(e["startOn"])<=state.date(e["endOn"]) for e in events),"Budget timetable chronology or outcome mismatch")
    h=d["accessObservation"]
    state.require(h["id"]==HOLD_ID and h["url"]==HOLD_URL and h["observedOn"]==KNOWN and h["result"]=="research_renderer_unavailable" and h["httpStatus"] is None and all(h[k] is False for k in ("sourceBytesRetained","retryAllowed","collectionAuthorized")),"Capital plan restriction must remain held")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-budget-calendar-context-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
