"""Bounded publisher-reported project scope; no measured effect or fiscal admission."""
import json
from government import city_state as state, population_evidence

PATH = "government/evidence/macdonald-adaptive-signals-2026/transcription.json"
BLOB = "73ec7184b4f035c2bd53e4d405e02bd45a88cee4"
SIZE = 6005
UNKNOWN = ("actualCommissioningDate", "actualTotalCost", "actualAnnualOperatingCost",
           "actualTravelTimeEffect", "actualTrafficCounts", "qualifiedGeometry", "currencyCode")
FLAGS = ("modelAdmissionAllowed", "collectionAuthorized", "realWorldActionAllowed",
         "originalSourceBytesRetained")
SITES = ("nantucket-victoria", "nantucket-sportsplex", "nantucket-wyse", "north-gottingen",
         "north-agricola", "north-robie", "north-windsor", "north-oxford")

def transcription(root=state.ROOT):
    raw = population_evidence.read(root, PATH, 8192)
    state.require(len(raw) == SIZE and state.git_blob_hash(raw) == BLOB, "Exact signal project transcription required")
    d = json.loads(raw)
    state.require(raw == state.canonical(d) + b"\n", "Noncanonical signal project transcription")
    state.require(d["schemaVersion"] == "macdonald-signal-announcement-transcription-v1"
                  and d["classification"] == "reported_project_scope_not_measured_outcomes"
                  and d["knownOn"] == "2026-12-03" and d["announcedOn"] == "2026-05-25"
                  and d["latestDatedUpdateInspected"] == "2026-08-24"
                  and d["projectId"] == "macdonald-corridor-adaptive-signals"
                  and all(d[k] is None for k in UNKNOWN) and all(d[k] is False for k in FLAGS)
                  and d["actualLedgerPostings"] == [], "Signal project boundary mismatch")
    state.require([(x["id"], x["amountSourceDollars"], x["stage"]) for x in d["funding"]] ==
                  [("corridor-contribution", 700000, "announced_contribution_not_total_cost"),
                   ("other-corridors", 1000000, "separate_reported_budget_not_this_project")],
                  "Funding scopes must remain separate")
    state.require(tuple(x["id"] for x in d["sites"]) == SITES and
                  [x["area"] for x in d["sites"]] == ["Dartmouth"] * 3 + ["Halifax"] * 5 and
                  all(x["geometry"] is None and x["commissioningDate"] is None for x in d["sites"]),
                  "Site scope mismatch")
    access = d["accessObservation"]
    state.require(access["retryAllowed"] is False and access["collectionAuthorized"] is False and
                  access["httpStatus"] is None and access["sourceBytesRetained"] is False and
                  access["result"] == "research_renderer_unavailable", "Source hold boundary")
    state.require(len(d["sources"]) == 4 and len(d["concurrentChanges"]) == 4 and
                  all(x["siteId"] in SITES and x["sourceId"] == "link-aug" for x in d["concurrentChanges"]) and
                  d["evaluation"]["classification"] == "proposed_protocol_not_empirical_validation",
                  "Evaluation boundary mismatch")
    return d, raw

def public_projection(root=state.ROOT):
    d, raw = transcription(root)
    body = {"schemaVersion": "public-adaptive-signal-context-v1", "availableByDate": d["knownOn"],
            "sourceGitBlob": BLOB, "sourceRecordSha256": state.digest(raw), "record": d,
            "collectionAuthorized": False, "modelAdmissionAllowed": False,
            "realWorldActionAllowed": False, "actualLedgerPostings": [],
            "empiricalValidationEstablished": False}
    return {**body, "projectionId": state.identity(body)}
