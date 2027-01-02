"""Dated planning review from retained sources, not a new observation or policy.

Calendar thresholds are experimental review rules, not additional legal deadlines.
The immutable original government agenda, evidence and period histories remain intact.
"""
from government import city_state as state, planning_requirements_context as requirements
from government import development_pipeline_context as projects

VERSION="planning-decision-readiness-v1"
PUBLIC_VERSION="public-planning-decision-readiness-v1"
KNOWN="2026-12-03"
REVIEW_WINDOW_DAYS=30
CLASSIFICATION="experimental_planning_readiness_review_not_policy_adoption"
ACTIONS={
    "residential-permissions":("planning","Confirm enacted planning amendments and their applicable areas."),
    "mass-timber":("planning","Confirm enacted height and stepback provisions, applicable zones and exceptions."),
    "conservation-design":("planning","Confirm adopted conservation design density and eligibility provisions."),
    "subdivision-connectivity":("mobility","Confirm applicable connectivity study, emergency access requirements and adopted amendments.")
}
UNKNOWN=("approvedUnits","currentInfrastructureCapacity","projectFundingCommitted","currentMunicipalExpenditure")

def calendar_status(deadline,cutoff):
    day=state.date(cutoff)
    if deadline is None:return "expected_window_no_exact_deadline"
    days=(state.date(deadline)-day).days
    if days<0:return "reported_deadline_elapsed_compliance_unknown"
    if days==0:return "reported_deadline_on_selected_date"
    if days<=REVIEW_WINDOW_DAYS:return "within_review_window"
    return "upcoming"

def review(root,cutoff):
    state.require(state.date(cutoff)>=state.date(KNOWN),"Planning sources not yet known")
    r,rhash=requirements.transcription(root)
    p,phash=projects.transcription(root)
    tasks=[]
    for row in r["facts"]:
        if row["stage"]!="reported_requirement_deadline":continue
        key=row["key"];dept,action=ACTIONS[key]
        tasks.append({"id":"planning-review:"+key,"topic":row["topic"],"department":dept,
                      "deadline":row["date"],"reportedWindow":None,"scope":"HRM planning requirements",
                      "evidenceFactIds":[r["entityId"]+":"+key],"nextAction":action,
                      "currentCompliance":None,"calendarStatus":calendar_status(row["date"],cutoff)})
    state.require([x["id"] for x in tasks]==["planning-review:"+key for key in ACTIONS],"Exact four reported deadlines required")
    project={x["key"]:x for x in p["facts"]}
    target=project["servicing-plan-target"]
    state.require(target["stage"]=="anticipated_milestone" and target["qualifier"]=="anticipated","Expected plan is not an exact deadline")
    tasks.append({"id":"planning-review:servicing","topic":"Integrated infrastructure servicing plan","department":"works",
                  "supportingDepartments":["planning","mobility","water","treasury"],
                  "deadline":None,"reportedWindow":target["value"],"scope":target["geography"],
                  "evidenceFactIds":[p["entityId"]+":"+key for key in ("servicing-review","servicing-plan-target","annapolis-total","stevens-total")],
                  "nextAction":"Obtain the servicing study and reconcile infrastructure scope, capacity, cost, approval and funding before evaluating capital alternatives.",
                  "currentCompliance":None,"calendarStatus":calendar_status(None,cutoff)})
    readiness={"currentCompliance":None,**dict.fromkeys(UNKNOWN),"officialGeographicBoundaryVerified":False,
               "actualFinancialPosition":None,"modelAdmissionAllowed":False}
    options=[
        {"id":"evidence_reconciliation","description":"Review the applicable amendments and obtain the integrated servicing plan.","status":"selected_next_evidence_task","estimatedCostCents":None,"estimatedOutcome":None},
        {"id":"capital_commitment","description":"Adopt a new simulated capital commitment for the development corridor.","status":"withheld_missing_cost_capacity_funding_and_authority_evidence","estimatedCostCents":None,"estimatedOutcome":None},
        {"id":"no_new_commitment","description":"Retain existing simulated allocations pending qualified project inputs.","status":"protect_existing_simulated_state","estimatedCostCents":None,"estimatedOutcome":None}
    ]
    return {"classification":CLASSIFICATION,"knownOn":KNOWN,"reviewWindowDays":REVIEW_WINDOW_DAYS,
            "sources":{"planning":{"transcriptionGitBlob":requirements.BLOB,"sha256":rhash},
                       "development":{"transcriptionGitBlob":projects.BLOB,"sha256":phash}},
            "tasks":tasks,"taskCount":len(tasks),"readiness":readiness,"options":options,
            "selectedNextTask":"evidence_reconciliation","newCapitalCommitmentAllowed":False,
            "decision":{"status":"evidence_followup_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False,"routineHumanReviewRequired":False},
            "actualLedgerPostings":[],"simulatedLedgerPostings":[],"realWorldActionAllowed":False,"collectionAuthorized":False,
            "limitations":["Calendar statuses compare the selected date with reported deadlines only; they do not establish implementation, noncompliance, exemptions or legal applicability.",
                           "The 30-day window is an experimental review threshold, not a statutory requirement.",
                           "Early 2027 is a reported expectation, not an exact due date.",
                           "No actual or hypothetical capital allocation, modeled effect or scheduled policy adoption is established by this review."]}

def extension(wrapper,*,root=state.ROOT):
    cutoff=state.verify_snapshot(wrapper)["cutoff"]
    state.require(wrapper==state.snapshot(root,cutoff),"Exact city snapshot required")
    body={"schemaVersion":VERSION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"reviewWindowDays":REVIEW_WINDOW_DAYS},**review(root,cutoff)}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":PUBLIC_VERSION,"availableByDate":KNOWN,"record":r,
          "persisted":False,"privateHistoryPublished":False,"realWorldActionAllowed":False,"collectionAuthorized":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,cutoff):
    if state.date(cutoff)<state.date(KNOWN):return {}
    body=review(root,cutoff)
    context={k:v for k,v in body.items() if k not in ("tasks","taskCount")}
    return {"agenda:planning-review:context":state.identity(context),
            **{"agenda:"+x["id"]:state.identity(x) for x in body["tasks"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);record=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    result=state.append(db,"proposal",record,root=root)
    return {"record":record,"created":result["created"],"history":state.check_history(db,root=root)}
