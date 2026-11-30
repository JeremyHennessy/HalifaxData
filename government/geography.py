"""Offline structural validation of a supplied, privacy-minimized district candidate.

This is not a collector, boundary authority, topology certificate, or publication gate.
No geometry or arbitrary properties are returned by the report.
"""
import hashlib
import json
import math

MAX_BYTES=32*1024*1024
MAX_VERTICES=500_000

def require(ok,msg):
    if not ok:raise ValueError(msg)

def strict_object(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,"Duplicate JSON property")
        out[k]=v
    return out

def district_structure(raw,*,id_field,name_field,expected_sha256):
    require(isinstance(raw,bytes) and 0<len(raw)<=MAX_BYTES,"Invalid bounded candidate bytes")
    actual=hashlib.sha256(raw).hexdigest()
    require(actual==expected_sha256,"Supplied candidate SHA-256 mismatch")
    require(isinstance(id_field,str) and isinstance(name_field,str) and id_field!=name_field,"Explicit distinct field mappings required")
    def invalid_constant(_):raise ValueError("Non-finite JSON number")
    doc=json.loads(raw,object_pairs_hook=strict_object,parse_constant=invalid_constant)
    require(isinstance(doc,dict) and doc.get("type")=="FeatureCollection" and "crs" not in doc,"Expected RFC 7946 FeatureCollection; legacy CRS requires separate review")
    fs=doc.get("features")
    require(isinstance(fs,list) and len(fs)==16,"Require exactly 16 district features")
    seen=set();names=set();stats=[];vertices=0
    for f in fs:
        require(isinstance(f,dict) and f.get("type")=="Feature","Invalid feature")
        p=f.get("properties");g=f.get("geometry")
        require(isinstance(p,dict) and isinstance(g,dict),"Missing properties or geometry")
        rid=p.get(id_field);name=p.get(name_field)
        if isinstance(rid,str) and rid in {str(i) for i in range(1,17)}:rid=int(rid)
        require(type(rid) is int and 1<=rid<=16 and rid not in seen,"Invalid or duplicate district ID")
        require(isinstance(name,str) and name.strip()==name and 0<len(name)<=160 and not any(ord(c)<32 for c in name) and name not in names,"Invalid or duplicate district name")
        seen.add(rid);names.add(name)
        kind=g.get("type");coords=g.get("coordinates")
        require(kind in ("Polygon","MultiPolygon") and isinstance(coords,list) and coords,"District geometry must be polygonal")
        polygons=[coords] if kind=="Polygon" else coords
        local=0
        for polygon in polygons:
            require(isinstance(polygon,list) and polygon,"Empty polygon")
            for ring in polygon:
                require(isinstance(ring,list) and len(ring)>=4,"Invalid ring")
                positions=[]
                for q in ring:
                    require(isinstance(q,list) and len(q)==2 and all(type(v) in (int,float) and math.isfinite(v) for v in q),"Require finite two-dimensional coordinates")
                    require(-180<=q[0]<=180 and -90<=q[1]<=90,"Coordinate outside longitude/latitude bounds")
                    positions.append(tuple(q));vertices+=1;local+=1
                    require(vertices<=MAX_VERTICES,"Vertex limit exceeded")
                require(positions[0]==positions[-1] and len(set(positions[:-1]))>=3,"Ring not closed or degenerate")
                twice=sum(x1*y2-x2*y1 for (x1,y1),(x2,y2) in zip(positions,positions[1:]))
                require(math.isfinite(twice) and twice!=0,"Zero signed ring area")
        stats.append({"districtNumberCandidate":rid,"polygonCount":len(polygons),"vertexCount":local})
    require(seen==set(range(1,17)),"Incomplete district identity set")
    return {"classification":"structural_candidate_only","candidateSha256":actual,"districtFeatureCount":16,
            "districtStatistics":sorted(stats,key=lambda x:x["districtNumberCandidate"]),"totalVertices":vertices,
            "sourceIdentityVerified":False,"captureAuthorizedVerified":False,"boundaryVersionVerified":False,
            "legalEffectiveDatesVerified":False,"topologyValidated":False,"geographicFitVerified":False,
            "independentCrossSourceReview":False,"publicationAllowed":False,"modelAdmissionAllowed":False,
            "limitations":["No source authorization, publisher identity, temporal validity, geometry topology, overlaps, gaps, containment or HRM geographic fit established.","Coordinate bounds are structural, not evidence of a correct district location.","Properties, names and geometry are not emitted or published. Synthetic test geometry is never city evidence."]}
