"""Bounded project facts, not approvals, construction, expenditure or model admission."""
import json
from government import city_state as state, population_evidence
PATH="government/evidence/hrm-development-pipeline-2026/transcription.json"
BLOB="0732c3072cfafa2c3df440ae192090478c7aab1e"
SIZE=4582
KNOWN="2026-12-03"
VERSION="reported-development-pipeline-context-v1"
CLASSIFICATION="reported_development_proposals_and_servicing_milestones"
EXPECTED=[["designation","reported_designation","2025-05-16","date","as_reported","Highway 102 West Corridor SPA"],["area","reported_area",255,"hectares","approximate","Highway 102 West Corridor SPA"],["annapolis-total","developer_proposal",9972,"dwellings","as_reported","Highway 102 West Corridor SPA"],["annapolis-multi","proposal_component",9172,"dwellings","as_reported","Highway 102 West Corridor SPA"],["annapolis-low","proposal_component",800,"dwellings","as_reported","Highway 102 West Corridor SPA"],["stevens-total","developer_proposal",8800,"dwellings","approximate","Highway 102 West Corridor SPA"],["two-area-request","provincial_planning_request",19500,"dwellings","upper_bound","Highway 102 West Corridor and Sandy Lake SPAs"],["consultation","reported_milestone","2026-06-16","date","as_reported","Highway 102 West Corridor SPA"],["servicing-review","reported_milestone","2026-09-22","update_date","as_reported","Highway 102 West Corridor, Sandy Lake and Bedford West 12 & 1 SPAs"],["servicing-plan-target","anticipated_milestone","Early 2027","publisher_time_window","anticipated","Highway 102 West Corridor, Sandy Lake and Bedford West 12 & 1 SPAs"]]
URLS=["https://engagehalifax.ca/highway-102-special-planning-area","https://news.novascotia.ca/en/2025/05/16/minister-designates-new-special-planning-area-two-major-studies-complete","https://novascotia.ca/just/regulations/regs/spahighway102wc.htm"]
UNKNOWN=("approvedUnits","housingStarts","completedUnits","currentHousingStock","currentHousingNeed","currentInfrastructureCapacity","currentMunicipalExpenditure","projectFundingCommitted")

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact development transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical development transcription")
    state.require(d["schemaVersion"]=="hrm-development-pipeline-transcription-v1" and d["observedOn"]==KNOWN
                  and d["classification"]==CLASSIFICATION and d["entityId"]=="hrm-spa-highway-102-west-corridor"
                  and d["regulationReference"]=="N.S. Reg. 101/2025" and [s["url"] for s in d["sources"]]==URLS
                  and d["originalSourceBytesRetained"] is False and d["originalSourceSha256"] is None
                  and all(d[k] is False for k in ("broadReuseLicenceEstablished","automatedCollectionAuthorized","officialInstrumentBytesVerified","officialGeographicBoundaryVerified")),"Development scope mismatch")
    rows=d["facts"]
    state.require([[x[k] for k in ("key","stage","value","unit","qualifier","geography")] for x in rows]==EXPECTED
                  and len({x["key"] for x in rows})==len(rows)
                  and all(x["sourceIds"] and set(x["sourceIds"])<=set(s["id"] for s in d["sources"]) and
                          (x["referenceDate"] is None or state.date(x["referenceDate"])<=state.date(KNOWN)) for x in rows),"Development fact identity mismatch")
    v={x["key"]:x["value"] for x in rows}
    state.require(v["annapolis-total"]==v["annapolis-multi"]+v["annapolis-low"],"Proposal components do not reconcile")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    base=state.verify_snapshot(wrapper);cutoff=base["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact snapshot after development evidence availability required")
    d,digest=transcription(root)
    facts=[{**x,"id":d["entityId"]+":"+x["key"],"knownOn":KNOWN} for x in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"geography":d["geography"],
          "regulationReference":d["regulationReference"],"facts":facts,"factCount":len(facts),
          "servicingDependencies":d["servicingDependencies"],**dict.fromkeys(UNKNOWN),
          "officialGeographicBoundaryVerified":False,
          "source":{"sources":d["sources"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest,
                    "originalSourceBytesRetained":False,"broadReuseLicenceEstablished":False,"officialInstrumentBytesVerified":False},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,"actualLedgerPostings":[],
          "decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},"limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-development-pipeline-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"development-pipeline:context":state.identity(context),**{"development-pipeline:fact:"+x["id"]:state.identity(x) for x in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
