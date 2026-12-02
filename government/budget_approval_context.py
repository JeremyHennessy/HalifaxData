"""Bounded reported original HRM budget approval; not audited actual accounts."""
import json
from government import city_state as state, population_evidence

PATH="government/evidence/hrm-budget-approval-2026-27/transcription.json"
BLOB="aef6ad72accfa7bfc14ca7e8ca0253c93cc2c2bc"
SIZE=2833
KNOWN="2026-12-02"
VERSION="reported-hrm-budget-approval-context-v1"
LABELS={"operating-budget":"Operating budget","capital-budget":"Capital budget",
        "municipal-average-tax-bill-change":"Average municipal portion of property-tax bill increase",
        "votes-for":"Votes in favour","votes-against":"Votes against"}

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact budget transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical budget transcription")
    state.require(d["schemaVersion"]=="hrm-budget-approval-transcription-v1" and d["observedOn"]==KNOWN
                  and d["decisionDate"]=="2026-03-31" and d["fiscalLabel"]=="2026/27"
                  and d["originalSourceBytesRetained"] is False and d["originalSourceSha256"] is None
                  and d["broadReuseLicenceEstablished"] is False and d["automatedCollectionAuthorized"] is False
                  and d["exactLegalResolutionVerified"] is False and d["currentAmendedBudgetVerified"] is False
                  and d["currencyCode"] is None and d["sourceCurrencySymbol"]=="$","Budget reporting boundary mismatch")
    state.require([x["id"] for x in d["facts"]]==list(LABELS) and
                  [x["displayedValue"] for x in d["facts"]]==["1.45","316.7","9.5","14","3"] and
                  all(len(x["sourceIds"])==2 and len(set(x["sourceIds"]))==2 and
                      set(x["sourceIds"])<=set(y["id"] for y in d["sources"]) for x in d["facts"]),
                  "Exact corroborated fact set required")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    base=state.verify_snapshot(wrapper);cutoff=base["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact snapshot after budget evidence availability required")
    d,digest=transcription(root)
    facts=[{**f,"id":d["entityId"]+":"+f["id"],"measure":f["id"],"label":LABELS[f["id"]],"knownOn":KNOWN} for f in d["facts"]]
    body={"schemaVersion":VERSION,"classification":"reported_original_budget_approval_not_actual_expenditure",
          "snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,"assumptions":{"transcriptionGitBlob":BLOB},
          "entityId":d["entityId"],"authorityPerimeter":"hrm","fiscalLabel":d["fiscalLabel"],"decisionDate":d["decisionDate"],
          "stage":"original_approval_as_reported","facts":facts,"factCount":len(facts),
          "currencyCode":None,"sourceCurrencySymbol":"$","exactLegalResolutionVerified":False,
          "currentAmendedBudget":None,"actualExpenditure":None,"currentFinancialPosition":None,
          "source":{"sources":d["sources"],"transcriptionSha256":digest,"transcriptionGitBlob":BLOB,
                    "originalSourceBytesRetained":False,"broadReuseLicenceEstablished":False},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,
          "actualLedgerPostings":[],"decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},
          "limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-hrm-budget-approval-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
