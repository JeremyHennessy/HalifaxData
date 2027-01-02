"""Conservative intra-polygon hole screening, offline and non-authorizing."""
import json
from decimal import Decimal
from fractions import Fraction
from itertools import combinations
from government.district_ring_review import review as simple_review, intersects, within, orientation
from government.geography import require, strict_object

MAX_CROSS_CHECKS = 1_000_000

def exact_number(token):
    value = Decimal(token)
    require(value.is_finite() and len(value.as_tuple().digits) <= 64
            and abs(value.as_tuple().exponent) <= 64, "Coordinate precision exceeds offline review bound")
    return value

class Budget:
    def __init__(self):
        self.used = 0

    def step(self):
        self.used += 1
        require(self.used <= MAX_CROSS_CHECKS, "Cross-ring review exceeds bound; no partial pass")

def point_location(point, ring, budget):
    """Return -1 outside, 0 on boundary, 1 strictly inside a simple ring."""
    inside = False
    x, y = point
    for a, b in zip(ring, ring[1:]):
        budget.step()
        if orientation(a, b, point) == 0 and within(a, b, point):
            return 0
        if (a[1] > y) != (b[1] > y):
            crossing = a[0] + (y-a[1])*(b[0]-a[0])/(b[1]-a[1])
            if crossing > x:
                inside = not inside
    return 1 if inside else -1

def disjoint_boundaries(first, second, budget):
    for a, b in zip(first, first[1:]):
        for c, d in zip(second, second[1:]):
            budget.step()
            if (max(a[0], b[0]) < min(c[0], d[0]) or max(c[0], d[0]) < min(a[0], b[0])
                    or max(a[1], b[1]) < min(c[1], d[1]) or max(c[1], d[1]) < min(a[1], b[1])):
                continue
            require(not intersects(a, b, c, d), "Polygon rings touch or cross; strict screen rejected")

def screen_polygon(polygon, budget):
    rings = [[tuple(Fraction(v) for v in point) for point in ring] for ring in polygon]
    shell, holes = rings[0], rings[1:]
    for hole in holes:
        disjoint_boundaries(shell, hole, budget)
        require(point_location(hole[0], shell, budget) == 1, "Hole outside shell")
    for first, second in combinations(holes, 2):
        disjoint_boundaries(first, second, budget)
        require(point_location(first[0], second, budget) == -1
                and point_location(second[0], first, budget) == -1, "Nested or overlapping holes")
    return len(holes)

def review(raw, *, id_field, name_field, expected_sha256):
    # Structural and exact simple-ring gates run first; no partial success on exhaustion.
    report = simple_review(raw, id_field=id_field, name_field=name_field,
                           expected_sha256=expected_sha256)
    doc = json.loads(raw, object_pairs_hook=strict_object,
                     parse_float=exact_number, parse_int=exact_number)
    budget = Budget()
    polygons = holes = 0
    for feature in doc["features"]:
        geom = feature["geometry"]
        parts = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for polygon in parts:
            holes += screen_polygon(polygon, budget)
            polygons += 1
    return {**report, "classification": "bounded_strict_intra_polygon_hole_candidate_only",
            "strictHoleScreenPassed": True, "polygonsReviewed": polygons,
            "holesReviewed": holes, "crossRingChecks": budget.used,
            "crossRingCheckLimit": MAX_CROSS_CHECKS,
            "limitations": report["limitations"] + [
                "Only strict containment and disjoint ring boundaries within individual polygons checked.",
                "Touches rejected conservatively; not a general OGC validity decision.",
                "No cross-polygon or cross-district overlap, gaps, shared boundaries, projection or official geography certified."]}
