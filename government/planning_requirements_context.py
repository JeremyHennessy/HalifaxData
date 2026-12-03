"""Bounded reported planning requirements and dated implementation milestones."""
import json
from government import city_state as state, population_evidence

PATH="government/evidence/hrm-planning-requirements-2026/transcription.json"
BLOB="1a2a9338520081e9c1753bf5a833a973ffabd6ef"
SIZE=4484
KNOWN="2026-12-03"
VERSION="reported-planning-requirements-context-v1"
CLASSIFICATION="reported_planning_requirements_and_implementation_milestones"
EXPECTED=[("residential-permissions","reported_requirement_deadline","2027-01-15"),("mass-timber","reported_requirement_deadline","2027-01-15"),("conservation-design","reported_requirement_deadline","2027-06-30"),("subdivision-connectivity","reported_requirement_deadline","2027-06-30"),("consultation","reported_consultation_closed","2026-11-30"),("council-approach","reported_implementation_initiated","2026-12-01"),("prior-requirements","reported_prior_amendments_in_effect","2026-02-02")]
URLS=["https://novascotia.ca/just/Regulations/regs/hrmminimum.htm","https://news.novascotia.ca/en/2026/10/28/province-strengthens-planning-rules-support-housing-community-growth-hrm","https://engagehalifax.ca/minimum-planning-requirements"]

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact planning requirements transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical planning transcription")
    state.require(d["schemaVersion"]=="hrm-planning-requirements-transcription-v1" and d["observedOn"]==KNOWN
                  and d["classification"]==CLASSIFICATION and d["amendmentReference"]=="N.S. Reg. 256/2026"
                  and d["amendmentEffectiveAsReported"]=="2026-10-28"
                  and [s["url"] for s in d["sources"]]==URLS
                  and d["originalSourceBytesRetained"] is False and d["originalSourceSha256"] is None
                  and d["officialInstrumentBytesVerified"] is False and d["broadReuseLicenceEstablished"] is False
                  and d["automatedCollectionAuthorized"] is False,"Planning source scope mismatch")
    state.require([(f["key"],f["stage"],f["date"]) for f in d["facts"]]==EXPECTED
                  and all(f["sourceIds"] and set(f["sourceIds"])<=set(s["id"] for s in d["sources"]) for f in d["facts"]),
                  "Exact planning requirements and milestone facts required")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    base=state.verify_snapshot(wrapper);cutoff=base["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact snapshot after planning evidence availability required")
    d,digest=transcription(root)
    facts=[{**f,"id":d["entityId"]+":"+f["key"],"knownOn":KNOWN} for f in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"geography":d["geography"],
          "amendmentReference":d["amendmentReference"],"amendmentEffectiveAsReported":d["amendmentEffectiveAsReported"],
          "facts":facts,"factCount":len(facts),"currentCompliance":None,"currentHousingStock":None,"currentHousingNeed":None,
          "currentMunicipalExpenditure":None,"officialGeographicBoundaryVerified":False,
          "source":{"sources":d["sources"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest,
                    "originalSourceBytesRetained":False,"broadReuseLicenceEstablished":False,"officialInstrumentBytesVerified":False},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},
          "limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-planning-requirements-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"planning-requirements:context":state.identity(context),**{"planning-requirements:fact:"+f["id"]:state.identity(f) for f in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
