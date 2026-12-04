"""Bounded municipal notice metadata; no participant evidence or live polling."""
import json
from government import city_state as state, population_evidence

PATH = "government/research/20261203/engagement-calendar.json"
BLOB = "612f2781d39d9f4875f6e6a8de27a840070883b6"
SIZE = 5602
KNOWN = "2026-12-03"
FLAGS = ("originalSourceBytesRetained", "broadReuseLicenceEstablished",
         "automatedCollectionAuthorized", "sourceContentPublicationAllowed",
         "personalDataRetained", "participantResponsesRetained",
         "representativeEngagementEstablished", "modelAdmissionAllowed",
         "realWorldActionAllowed", "monitoringEstablished")
EXPECTED = (
    ("transit-access-followup", "survey", None, "2026-12-18", "indexed_deadline_not_visible_in_opened_text"),
    ("connector-openhouse-1", "open_house", "2026-10-07", "2026-10-07", "publisher_announced_event"),
    ("connector-openhouse-2", "open_house", "2026-10-15", "2026-10-15", "publisher_announced_event"),
    ("connector-survey", "survey", "2026-10-05", "2026-10-23", "publisher_announced_window"),
    ("mass-timber-closure", "survey", None, "2026-11-30", "publisher_reported_closed"),
    ("planning-council-approach", "council_context", "2026-12-01", "2026-12-01", "municipal_project_page_reported_council_step"),
    ("connector-report", "follow_up", None, None, "publisher_expected_window_not_deadline"),
)

def transcription(root=state.ROOT):
    raw = population_evidence.read(root, PATH, 8192)
    state.require(len(raw) == SIZE and state.git_blob_hash(raw) == BLOB,
                  "Exact engagement calendar record required")
    d = json.loads(raw)
    state.require(raw == state.canonical(d) + b"\n", "Noncanonical engagement calendar")
    state.require(d["schemaVersion"] == "engagement-calendar-transcription-v1"
                  and d["classification"] == "public_notice_metadata_not_participant_evidence"
                  and d["knownOn"] == KNOWN and d["revision"] == 1
                  and d["timezone"] == "America/Halifax" and all(d[k] is False for k in FLAGS)
                  and d["actualLedgerPostings"] == [], "Engagement authority/privacy boundary")
    sources = {s["id"]: s for s in d["sources"]}
    state.require(len(sources) == len(d["sources"]) == 3 and
                  all(s["observedOn"] == KNOWN and s["publishedOn"] is None
                      and s["url"].startswith("https://engagehalifax.ca/") for s in sources.values()),
                  "Calendar source scope mismatch")
    state.require(tuple((e["id"], e["kind"], e["startOn"], e["endOn"], e["basis"])
                        for e in d["items"]) == EXPECTED, "Exact notice chronology mismatch")
    for e in d["items"]:
        start, end = e["startOn"], e["endOn"]
        state.require(e["sourceId"] in sources and e["outcome"] is None
                      and e["route"] in ("services?department=mobility", "services?department=planning")
                      and (start is None or end is not None and state.date(start) <= state.date(end))
                      and (end is None or state.date(end))
                      and e["reportedClosed"] is (e["basis"] == "publisher_reported_closed"),
                      "Calendar item boundary mismatch")
    ranks = d["context"]["connectorStudyReportedRanking"]
    state.require(ranks["denominator"] == 362 and
                  [x["rank"] for x in ranks["entries"]] == [3,21,115]
                  and ranks["methodologyIndependentlyVerified"] is False
                  and ranks["geometryVerified"] is False and d["context"]["separateEmergencyRoadExpectedYear"] == 2027,
                  "Connector context mismatch")
    return d, raw

def public_projection(root=state.ROOT):
    d, raw = transcription(root)
    body = {"schemaVersion": "public-engagement-calendar-v1", "availableByDate": KNOWN,
            "sourceGitBlob": BLOB, "sourceRecordSha256": state.digest(raw), "record": d,
            "sourceCollectionAuthorized": False, "modelAdmissionAllowed": False,
            "realWorldActionAllowed": False, "monitoringEstablished": False,
            "actualLedgerPostings": []}
    return {**body, "projectionId": state.identity(body)}


# Separate dated notice supplement: do not modify the original calendar
# projection, its frozen record, or its government checkpoint identity.
CLIMATE_PATH = "government/research/20261204/climate-engagement-notice.json"
CLIMATE_BLOB = "6c6131ce3d45d51c2ca224e74b103530d8e219e2"
CLIMATE_SIZE = 2151
CLIMATE_KNOWN = "2026-12-04"

def climate_projection(root=state.ROOT):
    raw = population_evidence.read(root, CLIMATE_PATH, 4096)
    state.require(len(raw) == CLIMATE_SIZE and state.git_blob_hash(raw) == CLIMATE_BLOB,
                  "Exact climate notice record required")
    d = json.loads(raw)
    state.require(raw == state.canonical(d) + b"\n"
                  and d["schemaVersion"] == "engagement-climate-notice-v1"
                  and d["classification"] == "public_notice_metadata_not_participant_evidence"
                  and d["knownOn"] == CLIMATE_KNOWN and d["revision"] == 1
                  and d["timezone"] == "America/Halifax" and all(d[k] is False for k in FLAGS)
                  and d["actualLedgerPostings"] == [], "Climate notice privacy/authority boundary")
    source = d["source"]
    state.require(source["url"] == "https://engagehalifax.ca/ccvra" and
                  source["id"] == "climate-risk" and source["observedOn"] == CLIMATE_KNOWN
                  and source["publishedOn"] is None, "Climate notice source mismatch")
    expected = (("climate-risk-phase1", "survey", None, "2027-01-06", None, "publisher_announced_window"),
                ("climate-risk-phase2", "follow_up", None, None, "Spring/summer 2027", "publisher_expected_window_not_deadline"))
    state.require(tuple((e["id"], e["kind"], e["startOn"], e["endOn"], e["window"], e["basis"])
                        for e in d["items"]) == expected
                  and all(e["sourceId"] == source["id"] and e["outcome"] is None
                          and e["reportedClosed"] is False and e["timeLocal"] is None
                          and e["route"] == "services?department=environment" for e in d["items"]),
                  "Climate notice dates or outcome mismatch")
    body = {"schemaVersion": "public-climate-engagement-notice-v1", "availableByDate": CLIMATE_KNOWN,
            "sourceGitBlob": CLIMATE_BLOB, "sourceRecordSha256": state.digest(raw), "record": d,
            "sourceCollectionAuthorized": False, "modelAdmissionAllowed": False,
            "realWorldActionAllowed": False, "monitoringEstablished": False, "actualLedgerPostings": []}
    return {**body, "projectionId": state.identity(body)}
