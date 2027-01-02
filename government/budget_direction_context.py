"""Bounded cross-reported preliminary fiscal direction, not admitted fiscal actuals."""
import json
from government import city_state as state, population_evidence

PATH = "government/evidence/hrm-budget-direction-2027-28/transcription.json"
BLOB = "1babad13715befc149bbd74a4c198a451856844a"
SIZE = 3578
FLAGS = ("originalSourceBytesRetained", "primaryResolutionVerified", "collectionAuthorized",
         "modelAdmissionAllowed", "realWorldActionAllowed")
EXPECTED = [("initial-bill-increase", 680, "basis_points", "reported_initial_forecast"),
            ("target-bill-increase", 540, "basis_points", "reported_approximate_target"),
            ("relative-reduction-request", 20, "percent", "reported_request"),
            ("additional-net-expenditure", 46200000, "displayed_source_dollars", "reported_forecast_pressure"),
            ("savings-gap", 12000000, "displayed_source_dollars", "reported_approximate_requirement"),
            ("community-sessions", 9, "sessions", "reported_engagement_count"),
            ("survey-responses", 875, "responses", "reported_strict_lower_bound")]

def transcription(root=state.ROOT):
    raw = population_evidence.read(root, PATH, 8192)
    state.require(len(raw) == SIZE and state.git_blob_hash(raw) == BLOB, "Exact budget direction record required")
    d = json.loads(raw)
    state.require(raw == state.canonical(d) + b"\n", "Noncanonical budget direction record")
    state.require(d["schemaVersion"] == "hrm-2027-28-budget-direction-transcription-v1"
                  and d["classification"] == "cross_reported_preliminary_budget_direction_not_adopted_budget"
                  and d["knownOn"] == "2026-12-03" and d["meetingOn"] == "2026-11-24"
                  and d["fiscalLabel"] == "2027/28" and all(d[k] is False for k in FLAGS)
                  and all(d[k] is None for k in ("finalTaxRate", "currentAuditedPosition", "verifiedSavings", "currencyCode"))
                  and d["actualLedgerPostings"] == [] and d["sourceCurrencySymbol"] == "$",
                  "Budget direction scope mismatch")
    state.require([(f["id"], f["value"], f["unit"], f["stage"]) for f in d["facts"]] == EXPECTED,
                  "Budget direction facts mismatch")
    sources = {s["id"] for s in d["sources"]}
    state.require(len(sources) == len(d["sources"]) == 5 and all(
        len(f["sourceIds"]) >= 2 and len(set(f["sourceIds"])) == len(f["sourceIds"])
        and set(f["sourceIds"]) <= sources for f in d["facts"]), "Budget source references mismatch")
    return d, raw

def public_projection(root=state.ROOT):
    d, raw = transcription(root)
    facts = {f["id"]: f["value"] for f in d["facts"]}
    derived = {"unroundedRequestedIncreaseBp": facts["initial-bill-increase"] *
               (100 - facts["relative-reduction-request"]) // 100,
               "reportedDisplayedGapBp": facts["initial-bill-increase"] - facts["target-bill-increase"]}
    body = {"schemaVersion": "public-budget-direction-context-v1", "availableByDate": d["knownOn"],
            "sourceGitBlob": BLOB, "sourceRecordSha256": state.digest(raw), "record": d,
            "derived": derived, "collectionAuthorized": False, "modelAdmissionAllowed": False,
            "realWorldActionAllowed": False, "actualLedgerPostings": [], "monitoringEstablished": False}
    return {**body, "projectionId": state.identity(body)}
