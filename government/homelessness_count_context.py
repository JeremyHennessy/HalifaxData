"""Retained historical HRM homelessness counts, not a current prevalence estimate."""
import json
from government import city_state as state, population_evidence

PATH="government/evidence/ahans-hrm-pit-counts/transcription.json"
BLOB="5ce66a4f5d691918c61397218b87abeea221324d"
SIZE=3135
KNOWN="2026-12-02"
VERSION="reported-homelessness-count-context-v1"
CLASSIFICATION="reported_minimum_single_night_homelessness_enumeration"
EXPECTED=[(2022,None,586),(2024,"2024-11-25",1132),(2025,"2025-10-15",1150),(2026,"2026-10-14",1078)]
SOURCE_IDS=[["ahans-2024"],["ahans-2024"],["ahans-2025","ahans-2026","citynews-2025"],["ahans-2026"]]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact AHANS count transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical count transcription")
    state.require(d["schemaVersion"]=="ahans-hrm-pit-count-transcription-v1" and d["observedOn"]==KNOWN
                  and d["classification"]==CLASSIFICATION and d["publisher"]=="Affordable Housing Association of Nova Scotia"
                  and d["geography"]=="Halifax Regional Municipality as reported"
                  and d["originalSourceBytesRetained"] is False and d["originalSourceSha256"] is None
                  and d["broadReuseLicenceEstablished"] is False and d["automatedCollectionAuthorized"] is False
                  and d["independentMeasurementCorroboration"] is False,"Count reporting boundary mismatch")
    state.require([(f["year"],f["countDate"],f["count"]) for f in d["facts"]]==EXPECTED
                  and [f["sourceIds"] for f in d["facts"]]==SOURCE_IDS
                  and len(d["sources"])==len({s["id"] for s in d["sources"]})==4
                  and all(type(f["count"]) is int and f["count"]>0 and set(f["sourceIds"])<=set(s["id"] for s in d["sources"])
                          for f in d["facts"]),"Exact historical count scope mismatch")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    base=state.verify_snapshot(wrapper);cutoff=base["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact snapshot after count evidence availability required")
    d,digest=transcription(root)
    facts=[{**f,"id":d["entityId"]+":"+str(f["year"]),"measure":"minimum_people_enumerated","unit":"people_counted",
            "label":"Minimum people enumerated","knownOn":KNOWN} for f in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"publisher":d["publisher"],
          "geography":d["geography"],"officialGeographicBoundaryVerified":False,"facts":facts,"factCount":len(facts),
          "currentHomelessnessPopulation":None,"currentHousingNeed":None,"enumerationCompletenessVerified":False,
          "methodComparabilityVerified":False,"districtAllocationVerified":False,
          "source":{"sources":d["sources"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest,
                    "originalSourceBytesRetained":False,"broadReuseLicenceEstablished":False,"independentMeasurementCorroboration":False},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},
          "limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-homelessness-count-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"homelessness:context":state.identity(context),**{"homelessness:fact:"+f["id"]:state.identity(f) for f in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
