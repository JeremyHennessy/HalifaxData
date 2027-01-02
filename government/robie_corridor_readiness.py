"""Exact dated Robie research readiness; no actual project or policy decision."""
import json
from government import city_state as state, population_evidence, council_decision_briefs

PATH="government/research/20261204/robie-corridor-options-readiness.json"
BLOB="3c5b6958b6432a66a7066e47cb1a78a0962b130b"
SIZE=10128
RAW_SHA="e4d1ae607b8fd5e65dc81a283485a04d85695243fd8861eac557ddf6ee2773ea"
CANONICAL_SHA="661669eed65b0e5281528facd77b61cb36ebafddbe0d45f90693846f676778e6"
KNOWN="2026-12-04"
FLAGS=("collectionAuthorized","modelAdmissionAllowed","originalSourceBytesRetained","realWorldActionAllowed","simulatedPolicyAdopted","nativePublicationEstablished")
INPUTS=("approved_design","existing_commitments","remaining_capex","avoidable_land_and_mitigation","operations_renewal","residual_value","funding_and_authority","passenger_counts_by_period_direction","matched_travel_times","other_mode_and_diversion","safety_and_accessibility","housing_heritage_tree_impacts","tenant_support_and_engagement","real_discount_rate_and_horizon")
OPTIONS=("A0","A1","A2","A3")
CLAIMS=("engagement-concern","property-transactions","household-impact","reported-project-estimate","stakeholder-cost-estimate")

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,16384)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB and state.digest(raw)==RAW_SHA,"Exact Robie research record required")
    d=json.loads(raw)
    state.require(state.digest(state.canonical(d))==CANONICAL_SHA,"Robie canonical identity mismatch")
    state.require(d["schemaVersion"]=="halifaxdata-robie-options-research-v1" and d["classification"]=="unadmitted_research_successor_not_a_decision" and d["id"]=="robie-corridor-options-readiness-2026-12-04" and d["knownOn"]==KNOWN and all(d[k] is False for k in FLAGS) and d["actualLedgerPostings"]==[],"Robie research authority mismatch")
    old,_=council_decision_briefs.transcription(root)
    p=d["predecessor"]
    state.require(p=={"id":"robie-transit-engagement-2026-12-03","revision":1,"path":council_decision_briefs.PATH,"blob":council_decision_briefs.BLOB} and any(x["id"]==p["id"] and x["revision"]==p["revision"] for x in old["briefs"]),"Robie predecessor mismatch")
    h=d["hold"]
    state.require(h["status"]=="retained_existing_no_retry" and h["retried"] is False and h["indexedExtractAdmitted"] is False and any(x["url"]==h["url"] and x["retryAllowed"] is False for x in old["holds"]),"Robie original hold must remain held")
    state.require(tuple(x["id"] for x in d["inputs"])==INPUTS and all(x["required"] is True and x["value"] is None for x in d["inputs"]) and tuple(x["id"] for x in d["alternatives"])==OPTIONS,"Robie readiness inputs mismatch")
    sources={x["id"] for x in d["sources"]}
    state.require(sources=={"global-robie","gazette-robie"} and len(d["sources"])==2 and all(x["publishedOn"]=="2026-12-03" for x in d["sources"]) and tuple(x["id"] for x in d["claims"])==CLAIMS and all(set(x["sourceIds"])<=sources and x["sourceIds"] and x.get("useInModel",False) is False for x in d["claims"]),"Robie source or claim scope mismatch")
    state.require(d["readiness"]=={"alternativesSpecified":4,"requiredInputs":14,"qualifiedInputs":0,"empiricalModelValidated":False,"actualDecisionAuthenticated":False,"costedComparisonEstablished":False,"preferredOption":None},"Robie decision readiness mismatch")
    return d,raw

def public_projection(root=state.ROOT):
    d,raw=transcription(root)
    body={"schemaVersion":"public-robie-corridor-readiness-v1","availableByDate":KNOWN,"sourceGitBlob":BLOB,"sourceRecordSha256":state.digest(raw),"canonicalRecordSha256":CANONICAL_SHA,"record":d,"collectionAuthorized":False,"modelAdmissionAllowed":False,"realWorldActionAllowed":False,"sourceContentPublicationAllowed":False,"actualLedgerPostings":[]}
    return {**body,"projectionId":state.identity(body)}
