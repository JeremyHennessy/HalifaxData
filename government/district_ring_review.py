"""Offline bounded simple-ring review; not a district topology or admission certificate."""
import json
from decimal import Decimal
from fractions import Fraction
from government.geography import district_structure, strict_object, require

MAX_PAIR_CHECKS = 1_000_000

def orientation(a, b, c):
    value = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    return (value > 0)-(value < 0)

def within(a, b, p):
    return all(min(a[i],b[i]) <= p[i] <= max(a[i],b[i]) for i in (0,1))

def intersects(a, b, c, d):
    x,y,z,w = orientation(a,b,c),orientation(a,b,d),orientation(c,d,a),orientation(c,d,b)
    return (x*y < 0 and z*w < 0 or
            x == 0 and within(a,b,c) or y == 0 and within(a,b,d) or
            z == 0 and within(c,d,a) or w == 0 and within(c,d,b))

def ring_checks(ring, remaining):
    # Exact rational predicates on decoded decimal coordinate tokens.
    pts = [tuple(Fraction(v) for v in p) for p in ring]
    require(pts[0]==pts[-1], "Ring not exactly closed")
    require(all(-180<=x<=180 and -90<=y<=90 for x,y in pts), "Exact coordinate outside bounds")
    n = len(pts)-1
    require(len(set(pts[:-1])) == n, "Repeated ring vertex")
    require(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:])) != 0,
            "Zero exact signed ring area")
    segments=[]
    for i,(a,b) in enumerate(zip(pts,pts[1:])):
        require(a != b, "Zero length ring edge")
        # Adjacent collinear edges may continue, but may not backtrack.
        c=pts[(i+2)%n]
        if orientation(a,b,c)==0:
            require(not within(a,b,c) and not within(b,c,a), "Adjacent ring edges overlap")
        segments.append((min(a[0],b[0]),max(a[0],b[0]),min(a[1],b[1]),max(a[1],b[1]),i,a,b))
    segments.sort(key=lambda s:(s[0],s[4]))
    active=[]; checks=0
    for s in segments:
        kept=[]
        for t in active:
            checks+=1
            require(checks<=remaining, "Ring pair review exceeds bound; no partial pass")
            if t[1]<s[0]:
                continue
            kept.append(t)
            if abs(s[4]-t[4]) in (1,n-1) or t[3]<s[2] or s[3]<t[2]:
                continue
            require(not intersects(s[5],s[6],t[5],t[6]), "Nonadjacent ring edges intersect")
        kept.append(s)
        active=kept
    return checks

def review(raw, *, id_field, name_field, expected_sha256):
    report=district_structure(raw,id_field=id_field,name_field=name_field,expected_sha256=expected_sha256)
    def number(token):
        value=Decimal(token)
        # Limit exponent and coefficient before exact rational conversion.
        require(value.is_finite() and len(value.as_tuple().digits)<=64 and
                abs(value.as_tuple().exponent)<=64,"Coordinate precision exceeds offline review bound")
        return value
    doc=json.loads(raw,object_pairs_hook=strict_object,parse_float=number,parse_int=number)
    rings=checks=0
    for feature in doc["features"]:
        geom=feature["geometry"]
        polygons=[geom["coordinates"]] if geom["type"]=="Polygon" else geom["coordinates"]
        for polygon in polygons:
            for ring in polygon:
                checks+=ring_checks(ring,MAX_PAIR_CHECKS-checks)
                rings+=1
    return {**report,"classification":"bounded_simple_ring_candidate_only",
            "simpleRingChecksPassed":True,"ringsReviewed":rings,"segmentPairChecks":checks,
            "segmentPairCheckLimit":MAX_PAIR_CHECKS,
            "limitations":report["limitations"]+[
                "Only individual ring simplicity was checked in a planar longitude/latitude representation.",
                "No cross-ring containment, polygon overlap, shared boundary, coverage, projection or legal boundary certificate."] }
