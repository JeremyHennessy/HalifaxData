"""Offline, candidate-only district vintage selection; no source access or admission."""
from datetime import date
import hashlib
import json
import re

FIELDS = {"geometrySha256", "metadataSha256", "effectiveFrom", "effectiveUntil", "knownAt"}
MAX_VERSIONS = 64

def day(value, nullable=False):
    if value is None and nullable:
        return None
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("Require explicit ISO calendar date")
    return date.fromisoformat(value)

def sha(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("Require lowercase SHA-256")
    return value

def version(record):
    if not isinstance(record, dict) or set(record) != FIELDS:
        raise ValueError("Require exact candidate metadata fields")
    sha(record["geometrySha256"])
    sha(record["metadataSha256"])
    start = day(record["effectiveFrom"], True)
    end = day(record["effectiveUntil"], True)
    known = day(record["knownAt"], True)
    if start is not None and end is not None and start >= end:
        raise ValueError("Invalid effective interval")
    identity = hashlib.sha256(json.dumps(record, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return identity, start, end, known

def select_vintage(records, *, observed_from, observed_until, as_of):
    """Select a candidate covering a whole half-open observation period.

    All dates and hash claims are caller supplied, not authenticated. Null end is
    unknown, not perpetuity. Future-known evidence is excluded. Unknown timing
    blocks selection unless the known bounds prove nonintersection.
    """
    left, right, cutoff = day(observed_from), day(observed_until), day(as_of)
    if left >= right or right > cutoff:
        raise ValueError("Require completed nonempty observation interval")
    if not isinstance(records, list) or len(records) > MAX_VERSIONS:
        raise ValueError("Invalid bounded candidate list")
    parsed = [version(r) for r in records]
    ids = [p[0] for p in parsed]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate candidate version")
    intersecting, covering, uncertain = [], [], []
    for identity, start, end, known in parsed:
        if known is not None and known > cutoff:
            continue
        if (start is not None and start >= right) or (end is not None and end <= left):
            continue
        if None in (start, end, known):
            uncertain.append(identity)
            continue
        intersecting.append(identity)
        if start <= left and end >= right:
            covering.append(identity)
    selected = None
    if uncertain:
        status = "unknown_timing"
    elif len(intersecting) > 1:
        status = "multiple_intersecting_versions"
    elif len(covering) == 1:
        status = "single_covering_candidate"
        selected = covering[0]
    elif intersecting:
        status = "partial_coverage"
    else:
        status = "no_covering_candidate"
    return {
        "classification": "temporal_candidate_only",
        "observationFrom": observed_from, "observationUntil": observed_until,
        "asOf": as_of, "status": status, "selectedCandidateId": selected,
        "intersectingCandidateIds": sorted(intersecting),
        "uncertainCandidateIds": sorted(uncertain),
        "sourceIdentityVerified": False, "effectiveDatesVerified": False,
        "knownAtVerified": False, "geometryValidated": False,
        "crosswalkVerified": False, "modelAdmissionAllowed": False,
        "publicationAllowed": False,
    }
