"""Historical provincial programme reporting; no current stock or model admission."""
import json
from government import city_state as state, population_evidence

PATH="government/evidence/housing-spa-2026-06/transcription.json"
BLOB="54cf01050fc0a8c41c3e13d19efa2b87d5b0d80b"
SIZE=2019
KNOWN="2026-12-02"
VERSION="reported-housing-spa-context-v1"
LABELS={
    "designated_areas":"Designated special planning areas",
    "areas_with_development_agreements":"Areas with development agreement approvals",
    "units_approved_to_advance":"Units approved to advance via development agreements",
    "proposed_capacity":"Proposed housing capacity",
    "underway_or_complete":"Units underway or complete (combined)",
    "suburban_policy_enabled":"Units enabled by Suburban Plan policy",
}

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact housing transcription bytes required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical housing transcription")
    state.require(d["schemaVersion"]=="housing-spa-transcription-v1" and d["observedOn"]==KNOWN and
                  d["referenceDate"]=="2026-06-30" and d["originalSourceBytesRetained"] is False and
                  d["automatedCollectionAuthorized"] is False and d["broadReuseLicenceEstablished"] is False and
                  d["independentMeasurementCorroboration"] is False,"Housing context scope mismatch")
    state.require([f["id"] for f in d["facts"]]==list(LABELS) and all(type(f["value"]) is int and f["value"]>0 for f in d["facts"]),"Housing fact identity mismatch")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    base=state.verify_snapshot(wrapper);cutoff=base["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact snapshot after housing evidence availability required")
    d,digest=transcription(root)
    facts=[{**f,"id":d["entityId"]+":"+f["id"],"measure":f["id"],"label":LABELS[f["id"]],
            "knownOn":KNOWN,"referenceDate":d["referenceDate"]} for f in d["facts"]]
    body={"schemaVersion":VERSION,"classification":"reported_historical_housing_programme_not_stock_or_forecast",
          "snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,"assumptions":{"transcriptionGitBlob":BLOB},
          "entityId":d["entityId"],"authorityPerimeter":"nova-scotia","geography":"Halifax Regional Municipality",
          "publisher":d["publisher"],"source":{"reportURL":d["reportURL"],"newsURL":d["newsURL"],
          "reportPublishedOn":d["reportPublishedOn"],"inspectedPages":d["inspectedPages"],
          "transcriptionSha256":digest,"transcriptionGitBlob":BLOB,"originalSourceBytesRetained":False,
          "broadReuseLicenceEstablished":False,"independentMeasurementCorroboration":False},
          "facts":facts,"factCount":len(facts),"combinedStageReporting":d["combinedStageReporting"],
          "currentHousingStock":None,"currentHousingNeed":None,"completedUnitsAlone":None,
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,
          "actualLedgerPostings":[],"decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},
          "limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-housing-spa-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
