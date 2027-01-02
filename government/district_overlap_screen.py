"""Bounded exact planar positive-area overlap screening of district parts.

Requires simple rings and strict intra-polygon holes. Proper crossings imply
positive-area interior overlap locally. Without proper crossings, vertical
vertex slabs preserve boundary order; midpoint slices detect interior overlap.
Shared edges and point contacts are allowed. Not a legal or coverage certificate.
"""
from fractions import Fraction
from itertools import combinations
import json
from government import district_hole_screen as holes
from government.district_ring_review import orientation
from government.geography import require, strict_object

MAX_OVERLAP_CHECKS=2_000_000

class Budget:
    def __init__(self):self.used=0
    def step(self):
        self.used+=1
        require(self.used<=MAX_OVERLAP_CHECKS,"Cross-polygon overlap review exceeds bound; no partial pass")

def parts(doc):
    result=[]
    for f in doc["features"]:
        g=f["geometry"]
        polygons=[g["coordinates"]] if g["type"]=="Polygon" else g["coordinates"]
        for polygon in polygons:
            rings=[[tuple(Fraction(x) for x in p) for p in ring] for ring in polygon]
            shell=rings[0]
            bounds=(min(p[0] for p in shell),max(p[0] for p in shell),min(p[1] for p in shell),max(p[1] for p in shell))
            segments=[(a,b) for ring in rings for a,b in zip(ring,ring[1:])]
            result.append((bounds,segments))
    return result

def slice_intervals(segments,x,budget):
    hits=[]
    for a,b in segments:
        budget.step()
        if min(a[0],b[0])<x<max(a[0],b[0]):
            hits.append(a[1]+(x-a[0])*(b[1]-a[1])/(b[0]-a[0]))
    hits.sort()
    require(len(hits)%2==0 and all(a<b for a,b in zip(hits,hits[1:])),"Unexpected coincident or odd slice crossings")
    return list(zip(hits[::2],hits[1::2]))

def positive_interval_overlap(first,second,budget):
    i=j=0
    while i<len(first) and j<len(second):
        budget.step()
        a,b=first[i];c,d=second[j]
        if max(a,c)<min(b,d):return True
        if b<=d:i+=1
        else:j+=1
    return False

def screen_pair(first,second,budget):
    u,a=first;v,b=second
    budget.step()
    left=max(u[0],v[0]);right=min(u[1],v[1])
    if left>=right or max(u[2],v[2])>=min(u[3],v[3]):return
    for x,y in a:
        for c,d in b:
            budget.step()
            if max(x[0],y[0])<min(c[0],d[0]) or max(c[0],d[0])<min(x[0],y[0]) or max(x[1],y[1])<min(c[1],d[1]) or max(c[1],d[1])<min(x[1],y[1]):continue
            require(not (orientation(x,y,c)*orientation(x,y,d)<0 and orientation(c,d,x)*orientation(c,d,y)<0),"Positive-area polygon interior overlap: proper crossing")
    xs={left,right}
    for segments in (a,b):
        for x,y in segments:
            budget.step()
            if left<x[0]<right:xs.add(x[0])
            if left<y[0]<right:xs.add(y[0])
    xs=sorted(xs)
    for lo,hi in zip(xs,xs[1:]):
        budget.step()
        mid=(lo+hi)/2
        require(not positive_interval_overlap(slice_intervals(a,mid,budget),slice_intervals(b,mid,budget),budget),
                "Positive-area polygon interior overlap: filled slice")

def review(raw,*,id_field,name_field,expected_sha256):
    report=holes.review(raw,id_field=id_field,name_field=name_field,expected_sha256=expected_sha256)
    doc=json.loads(raw,object_pairs_hook=strict_object,parse_float=holes.exact_number,parse_int=holes.exact_number)
    polygons=parts(doc);budget=Budget();pairs=0
    require(len(polygons)==report["polygonsReviewed"],"Polygon count mismatch")
    for a,b in combinations(polygons,2):
        screen_pair(a,b,budget);pairs+=1
    return {**report,"classification":"bounded_planar_nonoverlap_candidate_only","strictInteriorOverlapScreenPassed":True,
            "polygonPairsReviewed":pairs,"overlapChecks":budget.used,"overlapCheckLimit":MAX_OVERLAP_CHECKS,
            "limitations":report["limitations"]+[
                "Exact planar positive-area overlap excluded among supplied polygon parts, including parts of the same district.",
                "Shared edges and point contacts permitted. No gap, coverage, adjacency, projection, geographic fit or legal certificate.",
                "Work limit exhaustion is failure, not partial pass."]}
