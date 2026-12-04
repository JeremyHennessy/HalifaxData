"""Offline structure and one-to-one join check for selected traffic sections.

The caller must supply explicit field mappings, independently reviewed bytes
and a preselected comparable cohort. This never collects, publishes or admits
source data. A structural match is not a validated road network or AADT series.
"""
import hashlib
import json
import math
import re
from decimal import Decimal
from government.geography import require, strict_object

MAX_BYTES = 4 * 1024 * 1024
MAX_ROWS = 1000
MAX_VERTICES = 100000


def decode(raw, expected):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, "Bounded exact bytes required")
    require(hashlib.sha256(raw).hexdigest() == expected, "Candidate SHA-256 mismatch")
    def invalid(_):
        raise ValueError("Nonfinite JSON constant")
    return json.loads(raw, object_pairs_hook=strict_object, parse_constant=invalid)


def section_id(v):
    if type(v) is int:
        v = str(v)
    require(type(v) is str and re.fullmatch(r"[1-9][0-9]{0,11}", v) is not None,
            "Unambiguous positive section ID required")
    return v


def direction(v):
    # Compare exact source codes, without mapping their meaning or imputing nulls.
    require(v is None or type(v) is str and 0 < len(v) <= 32 and v == v.strip()
            and all(ord(c) >= 32 for c in v), "Invalid source direction code")
    return v


def volume(v):
    require(type(v) in (int, str) and re.fullmatch(r"(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?", str(v)),
            "Nonnegative finite exact decimal candidate volume required")
    return Decimal(str(v))


def compare_candidates(counts_raw, lines_raw, *, counts_sha256, lines_sha256,
                       count_fields, geometry_fields):
    require(type(count_fields) is dict and set(count_fields) == {"id", "direction", "volume"}
            and type(geometry_fields) is dict and set(geometry_fields) == {"id", "direction"},
            "Explicit count and geometry field mappings required")
    for mapping in (count_fields, geometry_fields):
        require(all(type(v) is str and 0 < len(v) <= 100 for v in mapping.values())
                and len(set(mapping.values())) == len(mapping), "Distinct nonempty field mappings required")
    counts = decode(counts_raw, counts_sha256)
    lines = decode(lines_raw, lines_sha256)
    require(type(counts) is list and 0 < len(counts) <= MAX_ROWS, "Expected bounded selected count rows")
    require(type(lines) is dict and lines.get("type") == "FeatureCollection" and "crs" not in lines,
            "Expected RFC 7946 FeatureCollection; other CRS requires review")
    features = lines.get("features")
    require(type(features) is list and 0 < len(features) <= MAX_ROWS, "Expected bounded selected line features")
    a, b = {}, {}
    for row in counts:
        require(type(row) is dict and all(f in row for f in count_fields.values()), "Missing count field")
        key = (section_id(row[count_fields["id"]]), direction(row[count_fields["direction"]]))
        require(key not in a, "Duplicate count section/direction; resolve observation periods first")
        a[key] = volume(row[count_fields["volume"]])
    vertices = 0
    for feature in features:
        require(type(feature) is dict and feature.get("type") == "Feature", "Invalid line feature")
        p, g = feature.get("properties"), feature.get("geometry")
        require(type(p) is dict and type(g) is dict and all(f in p for f in geometry_fields.values()),
                "Missing geometry field")
        key = (section_id(p[geometry_fields["id"]]), direction(p[geometry_fields["direction"]]))
        require(key not in b, "Duplicate geometry section/direction")
        kind, coords = g.get("type"), g.get("coordinates")
        require(kind in ("LineString", "MultiLineString") and type(coords) is list and coords,
                "Line geometry required")
        parts = [coords] if kind == "LineString" else coords
        for part in parts:
            require(type(part) is list and len(part) >= 2, "Short line segment")
            positions = []
            for v in part:
                require(type(v) is list and len(v) == 2 and all(type(x) in (int, float) and math.isfinite(x) for x in v)
                        and -180 <= v[0] <= 180 and -90 <= v[1] <= 90, "Invalid longitude/latitude candidate")
                positions.append(tuple(v))
                vertices += 1
                require(vertices <= MAX_VERTICES, "Vertex bound exceeded")
            require(len(set(positions)) >= 2, "Degenerate line segment")
        b[key] = True
    matched = a.keys() & b.keys()
    return {"classification": "structural_candidate_join_only", "countsSha256": counts_sha256,
            "geometrySha256": lines_sha256, "countRows": len(a), "geometryFeatures": len(b),
            "matchedKeys": len(matched), "unmatchedCountKeys": len(a.keys() - b.keys()),
            "unmatchedGeometryKeys": len(b.keys() - a.keys()), "vertices": vertices,
            "completeOneToOneStructuralJoin": a.keys() == b.keys(),
            "matchedNullDirectionKeys": sum(key[1] is None for key in matched),
            "sourceIdentityVerified": False, "observationYearVerified": False,
            "directionMeaningVerified": False, "aadtDefinitionVerified": False,
            "networkTopologyValidated": False, "geographicFitVerified": False,
            "empiricalPredictionValidated": False, "publicationAllowed": False,
            "modelAdmissionAllowed": False, "realWorldActionAllowed": False,
            "sourceRequestsMade": 0, "actualLedgerPostings": []}
