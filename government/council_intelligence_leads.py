"""Pinned, bounded research navigation; not a source acquisition or admission path."""
import json
from government import city_state as state, population_evidence

PATH = "government/research/20261203/council-intelligence-leads.json"
BLOB = "f354ca80ab0e081b2f692be051cfc0876e21e183"
SIZE = 2870
FLAGS = ("collectionAuthorized", "modelAdmissionAllowed", "realWorldActionAllowed",
         "sourceContentPublicationAllowed", "originalSourceBytesRetained",
         "primaryCouncilResolutionVerified", "representativeEngagementEstablished")
IDS = ("council-2026-12-01-15-2-1", "council-2026-12-01-15-2-2",
       "engagement-peninsula-south-2026-10-11", "engagement-young-district-2026-11-13",
       "finance-2026-09-29-actuals")

def read_transcription(root=state.ROOT):
    raw = population_evidence.read(root, PATH, 8192)
    if len(raw) != SIZE or state.git_blob_hash(raw) != BLOB:
        raise ValueError("Council discovery identity mismatch")
    d = json.loads(raw)
    if raw != state.canonical(d) + b"\n":
        raise ValueError("Noncanonical discovery record")
    if (d["schemaVersion"] != "council-intelligence-discovery-v1"
            or d["classification"] != "research_navigation_only_not_admitted_evidence"
            or d["knownOn"] != "2026-12-03"
            or any(d[k] is not False for k in FLAGS)
            or tuple(e["id"] for e in d["entries"]) != IDS):
        raise ValueError("Council discovery boundary mismatch")
    for e in d["entries"]:
        if (e["outcome"] is not None
                or e["sourceRole"] not in ("secondary_agenda_index", "publisher_public_notice",
                                           "publisher_project_catalogue")
                or (e["eventOn"] is not None and state.date(e["eventOn"]) > state.date(d["knownOn"]))):
            raise ValueError("Unsupported research lead outcome or chronology")
    return d, raw

def public_projection(root=state.ROOT):
    d, raw = read_transcription(root)
    body = {"schemaVersion": "public-council-intelligence-leads-v1",
            "availableByDate": d["knownOn"], "classification": d["classification"],
            "sourceGitBlob": BLOB, "sourceRecordSha256": state.digest(raw),
            "entries": d["entries"], "monitoringEstablished": False,
            **{k: d[k] for k in FLAGS}}
    return {**body, "projectionId": state.identity(body)}
