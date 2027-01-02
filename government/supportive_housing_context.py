"""Public aggregate provincial announcement; reported openings and plans remain distinct."""
import json
from government import city_state as state, population_evidence

PATH="government/evidence/ns-supportive-housing-halifax-20261202/transcription.json"
BLOB="b718cecfcca1692a5226db8adbc40e9f7b9d28c8"
SIZE=1633
KNOWN="2026-12-02"
VERSION="reported-supportive-housing-context-v1"
CLASSIFICATION="reported_supportive_housing_opening_and_plan"
GEO="Halifax as named in provincial announcement; HRM boundary unverified"
EXPECTED=[("Adsum for Women and Children","2026-11","reported_opened",11),("YWCA Halifax","2026-12","planned_opening",5)]
URL="https://news.novascotia.ca/en/2026/12/02/new-supportive-housing-units-opening-across-nova-scotia"

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact supportive housing transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical supportive housing transcription")
    state.require(d["schemaVersion"]=="ns-supportive-housing-announcement-transcription-v1"
                  and d["observedOn"]==KNOWN and d["classification"]==CLASSIFICATION
                  and d["publisher"]=="Government of Nova Scotia" and d["geography"]==GEO
                  and d["originalSourceBytesRetained"] is False and d["originalSourceSha256"] is None
                  and d["broadReuseLicenceEstablished"] is False and d["automatedCollectionAuthorized"] is False
                  and d["independentMeasurementCorroboration"] is False,"Supportive housing source scope mismatch")
    state.require([(f["provider"],f["month"],f["stage"],f["units"]) for f in d["facts"]]==EXPECTED
                  and all(type(f["units"]) is int and f["sourceIds"]==["ns-2026-12-02"] for f in d["facts"])
                  and len(d["sources"])==1 and d["sources"][0]["url"]==URL
                  and d["sources"][0]["id"]=="ns-2026-12-02"
                  and d["sources"][0]["publishedOn"]==KNOWN,"Exact opening and planned unit facts required")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    base=state.verify_snapshot(wrapper);cutoff=base["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact snapshot after announcement availability required")
    d,digest=transcription(root)
    facts=[{**f,"id":d["entityId"]+":"+f["stage"],"unit":"supportive_housing_units","measure":f["stage"],"knownOn":KNOWN} for f in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"publisher":d["publisher"],"geography":d["geography"],
          "officialGeographicBoundaryVerified":False,"facts":facts,"factCount":len(facts),
          "currentStock":None,"currentOccupancy":None,"netStockIncrease":None,"currentHousingNeed":None,
          "localExpenditure":None,"districtAllocationVerified":False,
          "source":{"sources":d["sources"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest,
                    "originalSourceBytesRetained":False,"broadReuseLicenceEstablished":False,"independentMeasurementCorroboration":False},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},
          "limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-supportive-housing-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"supportive-housing:context":state.identity(context),**{"supportive-housing:fact:"+f["id"]:state.identity(f) for f in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
