"""Dated bounded decision briefs. Reported positions and proposals are not decisions."""
import json
from government import city_state as state, population_evidence

PATH = "government/research/20261203/council-decision-briefs.json"
BLOB = "b2a98046255ac466320802f9ceb9ade1431ff7d9"
SIZE = 8784
KNOWN = "2026-12-03"
FLAGS = ("originalSourceBytesRetained", "primaryResolutionsAuthenticated",
         "modelAdmissionAllowed", "collectionAuthorized", "realWorldActionAllowed",
         "representativeEngagementEstablished", "monitoringEstablished")
IDS = ("municipal-service-review-2026-12-01", "robie-transit-engagement-2026-12-03")
EXPECTED = [("opportunities",65),("proposal-priorities",46),("adopted-priorities",45),
            ("in_progress_or_exploration",29),("future-evaluation",16),("removed",1),
            ("other-consideration",19),("impact-low",11900000),("impact-high",56000000),
            ("proposal-impact-upper",57000000)]

def transcription(root=state.ROOT):
    raw = population_evidence.read(root, PATH, 16384)
    state.require(len(raw) == SIZE and state.git_blob_hash(raw) == BLOB,
                  "Exact decision brief source record required")
    d = json.loads(raw)
    state.require(raw == state.canonical(d) + b"\n", "Noncanonical decision brief record")
    state.require(d["schemaVersion"] == "council-decision-briefs-transcription-v1"
                  and d["classification"] == "independent_research_briefs_not_adopted_decisions"
                  and d["knownOn"] == KNOWN and d["actualLedgerPostings"] == []
                  and all(d[k] is False for k in FLAGS), "Brief authority boundary")
    state.require(tuple(b["id"] for b in d["briefs"]) == IDS, "Brief identity mismatch")
    sources = {s["id"]: s for s in d["sources"]}
    state.require(len(sources) == len(d["sources"]) == 3 and all(
        state.date(s["publishedOn"]) <= state.date(KNOWN) for s in sources.values()),
        "Source chronology mismatch")
    for b in d["briefs"]:
        state.require(b["knownOn"] == KNOWN and b["revision"] == 1 and
                      (b["eventOn"] is None or state.date(b["eventOn"]) <= state.date(KNOWN))
                      and b["actualDecisionAuthenticated"] is False
                      and b["simulatedPolicyAdopted"] is False and b["actualCost"] is None
                      and b["actualOutcome"] is None and len(b["options"]) == 3
                      and len(b["sourceIds"]) == len(set(b["sourceIds"]))
                      and set(b["sourceIds"]) <= set(sources)
                      and all(f["sourceIds"] and set(f["sourceIds"]) <= set(b["sourceIds"])
                              for f in b["facts"])
                      and set(b["followUp"]["sourceIds"]) <= set(b["sourceIds"]),
                      "Brief provenance or decision boundary mismatch")
    a,b = d["briefs"]
    state.require(a["eventOn"] == "2026-12-01" and
                  a["status"] == "reported_work_plan_approval_not_implementation"
                  and a["followUp"]["window"] == "March 2027"
                  and a["followUp"]["status"] == "reported_staff_update_target_not_completion"
                  and b["eventOn"] is None and b["facts"] == []
                  and b["status"] == "reported_stakeholder_dispute_and_municipal_position"
                  and b["followUp"]["window"] is None
                  and b["followUp"]["status"] == "proposed_review_trigger_not_official_deadline",
                  "Reported status mismatch")
    state.require([(x["id"],x["value"]) for x in a["facts"]] == EXPECTED,
                  "Reported service review counts or scopes mismatch")
    facts = {x["id"]:x["value"] for x in a["facts"]}
    state.require(facts["adopted-priorities"] == facts["in_progress_or_exploration"] + facts["future-evaluation"]
                  and facts["opportunities"] == facts["adopted-priorities"] + facts["removed"] + facts["other-consideration"]
                  and facts["proposal-priorities"] == facts["adopted-priorities"] + facts["removed"],
                  "Reported count reconciliation failed")
    state.require(len(d["holds"]) == 2 and all(h["retryAllowed"] is False and h["httpStatus"] is None
                  for h in d["holds"]), "Research restriction boundary")
    return d, raw

def public_projection(root=state.ROOT):
    d, raw = transcription(root)
    body = {"schemaVersion": "public-council-decision-briefs-v1",
            "availableByDate": KNOWN, "sourceGitBlob": BLOB, "sourceRecordSha256": state.digest(raw),
            "record": d, "actualLedgerPostings": [], "verifiedCashSavings": None,
            "sourceCollectionAuthorized": False, "modelAdmissionAllowed": False,
            "realWorldActionAllowed": False, "monitoringEstablished": False}
    return {**body, "projectionId": state.identity(body)}
