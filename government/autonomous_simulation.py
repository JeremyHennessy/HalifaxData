"""Autonomous selection and execution inside an explicitly hypothetical city.

No source transport, external vote, actual expenditure or empirical forecast.
All outcomes are deterministic model realizations under declared assumptions.
"""
import argparse
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from government import city_state as state, cycle, mobility, housing, council, prospective, shared_resources

VERSION = "autonomous-simulation-decision-v1"
PROFILE_VERSION = "autonomous-synthetic-profile-v1"
PROFILE_KIND = "explicit_synthetic_experiment_parameters"
DEPTS = ("hrm-facilities", "hrm-transit", "hrm-planning")
SCHEMAS = ("assessment-proposal-v1", mobility.VERSION, housing.VERSION)
POOLS = tuple(sorted(shared_resources.POOLS))
CAP = shared_resources.MAX_QUANTITY

def keys(obj, expected, label):
    return cycle.exact_keys(obj, expected, label)

def profile(root=state.ROOT):
    with (Path(root)/"government/autonomous-profile.json").open("rb") as f:
        return cycle.parse(f.read(cycle.MAX_INPUT_BYTES+1))

def validate(p):
    keys(p, ("schemaVersion","classification","cutoff","mode","window","assessment","mobility","housing",
             "sharedEnvelopeCents","weights","resourceCapacities","resourcePerUnit","realizationBasisPoints"), "autonomous profile")
    state.require(p["schemaVersion"]==PROFILE_VERSION and p["classification"]==PROFILE_KIND, "Synthetic profile required")
    state.date(p["cutoff"])
    state.require(p["mode"] in ("realistic","integrated"),"Unknown experiment mode")
    w=keys(p["window"],("startInclusive","endExclusive"),"window")
    start,end=state.date(w["startInclusive"]),state.date(w["endExclusive"])
    state.require(start>state.date(p["cutoff"]) and 365<=(end-start).days<=366,"Explicit one-year experiment window required")
    keys(p["assessment"],("budgetCents","unitCostCents","staffCapacity"),"assessment")
    keys(p["mobility"],("observations","onTime","targetBasisPoints","budgetCents","costPerAttemptCents","attemptCapacity"),"mobility")
    keys(p["housing"],("eligibleUnits","planningCapacity","servicingCapacity","constructionCapacity","budgetCents","supportPerUnitCents"),"housing")
    state.integer(p["sharedEnvelopeCents"],0,state.MAX_CENTS)
    weights=keys(p["weights"],DEPTS,"weights")
    for value in weights.values():state.integer(value,0,100)
    state.require(sum(weights.values())>0,"At least one objective weight required")
    capacities=keys(p["resourceCapacities"],POOLS,"resource capacities")
    per_unit=keys(p["resourcePerUnit"],DEPTS,"resource coefficients")
    for value in capacities.values():shared_resources.quantity(value)
    for row in per_unit.values():
        keys(row,POOLS,"department resource coefficients")
        for value in row.values():shared_resources.quantity(value)
    rates=keys(p["realizationBasisPoints"],("hrm-transit","hrm-planning"),"synthetic realization rates")
    for value in rates.values():state.integer(value,0,10000)
    # Detach and canonicalize inputs before evaluating or storing.
    return json.loads(state.canonical(p))

def departments(wrapper,p,root):
    a,m,h=p["assessment"],p["mobility"],p["housing"]
    return (
        state.assessment_proposal(wrapper,p["mode"],a["budgetCents"],a["unitCostCents"],a["staffCapacity"]),
        mobility.proposal(wrapper,mode=p["mode"],observations=m["observations"],on_time=m["onTime"],
            target_basis_points=m["targetBasisPoints"],budget_cents=m["budgetCents"],
            cost_per_attempt_cents=m["costPerAttemptCents"],attempt_capacity=m["attemptCapacity"],root=root),
        housing.proposal(wrapper,mode=p["mode"],eligible_units=h["eligibleUnits"],planning_capacity=h["planningCapacity"],
            servicing_capacity=h["servicingCapacity"],construction_capacity=h["constructionCapacity"],
            budget_cents=h["budgetCents"],support_per_unit_cents=h["supportPerUnitCents"],root=root)
    )

def ratio(n,d):
    return Fraction(min(n,d),d) if d else Fraction(0)

def candidate(alts,p,proposals):
    a,m,h=alts
    activity={DEPTS[0]:a["completed"],DEPTS[1]:m["attemptOpportunities"],DEPTS[2]:h["conditionalSupportedCompletionUpper"]}
    corrected=activity[DEPTS[1]]*p["realizationBasisPoints"][DEPTS[1]]//10000
    completed=activity[DEPTS[2]]*p["realizationBasisPoints"][DEPTS[2]]//10000
    historic_n=a["completed"]+a["remainingHistoricalCohort"]
    gap=proposals[1]["proposal"]["baselineTargetShortfall"]
    gains=(ratio(activity[DEPTS[0]],historic_n),ratio(corrected,gap),ratio(completed,p["housing"]["eligibleUnits"]))
    score=sum((p["weights"][d]*g for d,g in zip(DEPTS,gains)),Fraction(0))/sum(p["weights"].values())
    allocations=(a["allocationCents"],m["hypotheticalAllocationCents"],h["hypotheticalReservationCents"])
    reserve=sum(x["assumedEnvelopeCents"] for x in alts)
    allocate=sum(allocations)
    state.require(0<=allocate<=reserve,"Department allocation must conserve envelope")
    demands={}
    over_bound=False
    for dept in DEPTS:
        demands[dept]={}
        for pool in POOLS:
            rate=p["resourcePerUnit"][dept][pool]
            demand=0 if activity[dept]==0 else (None if rate is None else activity[dept]*rate)
            if demand is not None and demand>CAP:over_bound=True
            demands[dept][pool]=demand
    resource_checks={}
    for pool in POOLS:
        cap=p["resourceCapacities"][pool]
        vals=[demands[d][pool] for d in DEPTS]
        lower=sum(x for x in vals if x is not None)
        demand=lower if None not in vals else None
        status=("shortfall" if cap is not None and lower>cap else
                "unknown" if cap is None or demand is None else "fits")
        resource_checks[pool]={"capacity":cap,"knownDemandLowerBound":lower,"demand":demand,"status":status}
    budget_fits=reserve<=p["sharedEnvelopeCents"]
    fits=budget_fits and not over_bound and all(x["status"]=="fits" for x in resource_checks.values())
    return {"alternativeIds":dict(zip(DEPTS,[x["id"] for x in alts])),
            "reservedCents":reserve,"allocatedCents":allocate,"budgetFits":budget_fits,
            "resourceChecks":resource_checks,"resourceDemands":demands,"resourceBoundExceeded":over_bound,
            "eligible":fits,"objectiveScore":{"numerator":score.numerator,"denominator":score.denominator},
            "modeledActivity":activity,"modeledOutcomes":{
                "assessmentsCompleted":activity[DEPTS[0]],
                "transitAttempts":activity[DEPTS[1]],"transitCorrectedObservations":corrected,
                "transitOnTimeObservations":p["mobility"]["onTime"]+corrected,
                "transitObservationDenominator":p["mobility"]["observations"],
                "supportedHousingCompletions":completed},
            "departmentAllocationCents":dict(zip(DEPTS,allocations))}

def rank(row):
    s=row["objectiveScore"]
    return (-Fraction(s["numerator"],s["denominator"]),row["reservedCents"],row["allocatedCents"],
            tuple(row["alternativeIds"][d] for d in DEPTS))

def construct(wrapper,raw_profile,*,root=state.ROOT):
    p=validate(raw_profile)
    s=state.verify_snapshot(wrapper)
    state.require(s["cutoff"]==p["cutoff"] and wrapper==state.snapshot(root,p["cutoff"]),"Exact evidence snapshot required")
    props=departments(wrapper,p,root)
    options=[r["proposal"]["alternatives"] for r in props]
    state.require(all(len(a)==3 for a in options),"Unexpected department alternative set")
    rows=[candidate(alts,p,props) for alts in product(*options)]
    state.require(len(rows)==27 and len({tuple(r["alternativeIds"][d] for d in DEPTS) for r in rows})==27,
                  "Incomplete portfolio enumeration")
    eligible=[r for r in rows if r["eligible"]]
    baseline=[r for r in rows if all(r["alternativeIds"][d]==x for d,x in zip(DEPTS,("no_additional_work","no_additional_work","no_additional_program")))]
    state.require(len(baseline)==1,"Missing zero-additional-program comparator")
    chosen=min(eligible,key=rank) if eligible else baseline[0]
    adopted=bool(eligible)
    # Reconstruct with existing immutable model contracts instead of inventing
    # a second financial or resource model for the adopted portfolio.
    port=council.proposal(wrapper,mode=p["mode"],envelope_cents=p["sharedEnvelopeCents"],
                         members=[{"record":r,"alternativeId":chosen["alternativeIds"][d]} for d,r in zip(DEPTS,props)],root=root)
    proto=prospective.protocol(wrapper,portfolio=port,start=p["window"]["startInclusive"],end=p["window"]["endExclusive"],root=root)
    res=shared_resources.diagnostic(wrapper,protocol=proto,capacities=p["resourceCapacities"],demands=chosen["resourceDemands"],root=root)
    b=port["proposal"]["budgetCheck"]
    state.require(b["requestedDepartmentEnvelopesCents"]==chosen["reservedCents"] and
                  b["conditionalAllocationCents"]==chosen["allocatedCents"] and
                  b["fitsAssumedEnvelope"]==chosen["budgetFits"],"Existing budget model disagreement")
    resource_rows={r["poolId"]:r for r in res["proposal"]["poolChecks"]}
    for pool,v in chosen["resourceChecks"].items():
        r=resource_rows[pool]
        state.require(r["assumedCapacity"]==v["capacity"] and r["knownAssumedDemandLowerBound"]==v["knownDemandLowerBound"] and
                      r["exactAssumedDemand"]==v["demand"] and
                      r["status"]=={"fits":"fits_assumed_pool","unknown":"unknown","shortfall":"assumed_shortfall"}[v["status"]],
                      "Existing resource model disagreement")
    state.require(adopted==(b["fitsAssumedEnvelope"] and res["proposal"]["assumedPoolStatus"]=="fits_assumed_pools"
                           and not chosen["resourceBoundExceeded"]),"Adoption gate disagreement")
    # Budgetary memo only. Reserving envelopes and allocating their capacity are
    # distinct from recognized real expenditure, and all actual ledgers stay null.
    journal=[]
    if adopted:
        for d in DEPTS:
            amount=chosen["departmentAllocationCents"][d]
            if amount:journal.append({"world":"simulation","perimeter":"hrm","currency":"CAD","stage":"modeled_allocation",
                                      "department":d,"debit":"simulated_program_allocation","credit":"simulated_available_capacity","cents":amount})
        state.require(sum(j["cents"] for j in journal)==chosen["allocatedCents"],"Simulation allocation conservation failed")
    parents=(*props,port,proto,res)
    body={"schemaVersion":VERSION,"snapshotId":wrapper["id"],"cutoff":p["cutoff"],"mode":p["mode"],
          "classification":"autonomous_experiment_not_actual_municipal_government",
          "assumptions":{"profile":p},"prerequisiteProposalIds":{r["proposal"]["schemaVersion"]:r["id"] for r in parents},
          "decision":{"status":"simulated_implemented" if adopted else "simulated_deferred",
                      "method":"exact_weighted_normalized_outcomes_then_lower_reservation_allocation_and_stable_ids",
                      "routineHumanReviewRequired":False,"simulatedDecisionAdopted":adopted,"actualDecisionAdopted":False,
                      "simulatedCouncilRule":"deterministic_experiment_policy_not_a_council_vote"},
          "automaticChecks":{"snapshotReproduced":True,"portfoliosEvaluated":len(rows),"eligiblePortfolios":len(eligible),
                             "existingBudgetArithmeticMatched":True,"existingResourceArithmeticMatched":True,
                             "selectedPortfolioEligible":adopted,"independentExternalReviewClaimed":False},
          "alternatives":rows,"simulationSelection":chosen["alternativeIds"] if adopted else None,
          "noAdditionalProgramComparator":baseline[0],"consideredPortfolio":chosen,
          "simulatedBudget":{"assumedEnvelopeCents":p["sharedEnvelopeCents"],
                             "reservedCents":chosen["reservedCents"] if adopted else 0,
                             "allocatedCents":chosen["allocatedCents"] if adopted else 0,
                             "unassignedCents":p["sharedEnvelopeCents"]-(chosen["reservedCents"] if adopted else 0),
                             "unallocatedReservedCents":chosen["reservedCents"]-chosen["allocatedCents"] if adopted else 0},
          "simulatedLedger":journal,"simulatedOutcomes":chosen["modeledOutcomes"] if adopted else None,
          "actualOutcomes":None,"actualFundingVerified":False,"empiricalModelValidated":False,
          "selectedAlternative":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,
          "collectionAuthorized":False,"operationalSchedulingAuthorized":False,
          "independentReview":{k:"not_completed" for k in ("legal","finance","science","audit")},
          "limitations":["All budget, unit costs, resource coefficients and realization rates are explicit synthetic assumptions.",
                         "The facility cohort is historical; model activity does not describe current city need or actual service delivery.",
                         "Scores compare normalized within-department objectives, not sums of unlike service units.",
                         "A selected portfolio is implemented in the model only; no actual votes, procurement, dispatch, expenditure or causal claims.",
                         "One modeled window, not continuous scheduling, future observations or empirical validation. Unknown capacities block adoption."]}
    body=json.loads(state.canonical(body))
    obj={"id":state.identity(body),"proposal":body}
    return [("snapshot",wrapper)]+[("proposal",r) for r in parents]+[("proposal",obj)]

def prepare(raw_profile,*,root=state.ROOT):
    p=validate(raw_profile)
    return construct(state.snapshot(root,p["cutoff"]),p,root=root)

def rebuild(wrapper,p,*,root=state.ROOT):
    return construct(wrapper,p["assumptions"]["profile"],root=root)[-1][1]

def require_prior_records(p,prior):
    if p["schemaVersion"]!=VERSION:return
    ids=p["prerequisiteProposalIds"]
    expected=set(SCHEMAS)|{council.VERSION,prospective.VERSION,shared_resources.VERSION}
    state.require(set(ids)==expected,"Incomplete autonomous prerequisite set")
    for version,rid in ids.items():
        record=prior.get(rid)
        state.require(record is not None and record["id"]==rid and record["proposal"]["schemaVersion"]==version,
                      "Exact prior autonomous prerequisite must already be stored")

def execute(db,raw_profile,*,root=state.ROOT):
    records=prepare(raw_profile,root=root)
    before=state.check_history(db,root=root)
    results=[state.append(db,kind,obj,root=root) for kind,obj in records]
    after=state.check_history(db,root=root)
    state.require(set(r["id"] for _,r in records)<={r["id"] for r in after["records"]},"Incomplete autonomous history")
    return {"record":records[-1][1],"persisted":True,"localReplayPassed":True,"externallyAnchored":False,
            "beforeRecordCount":before["recordCount"],"afterRecordCount":after["recordCount"],
            "createdRecords":sum(r["created"] for r in results),"historyHead":after["head"],"atomicCycle":False}

def public_projection(root=state.ROOT):
    """Only the versioned synthetic experiment; never read a private DB/profile."""
    records=prepare(profile(root),root=root)
    snap=records[0][1]
    obj=records[-1][1]
    p=obj["proposal"]
    state.require(p["classification"]=="autonomous_experiment_not_actual_municipal_government"
                  and p["actualOutcomes"] is None and p["actualLedgerPostings"]==[]
                  and p["decision"]["actualDecisionAdopted"] is False
                  and p["realWorldActionAllowed"] is False and p["empiricalModelValidated"] is False
                  and p["collectionAuthorized"] is False and p["operationalSchedulingAuthorized"] is False,
                  "Public experiment boundary mismatch")
    evidence=[{k:v[k] for k in ("artifactPath","artifactSha256","receiptSha256","reviewId")}
              for _,v in sorted(snap["state"]["evidence"].items())]
    # Fixed safe projection: not raw state, arbitrary file paths, or private record contents.
    return {"schemaVersion":"public-autonomous-experiment-v1","classification":p["classification"],
            "recordId":obj["id"],"snapshotId":snap["id"],"cutoff":p["cutoff"],"evidence":evidence,
            "profile":p["assumptions"]["profile"],"decision":p["decision"],"checks":p["automaticChecks"],
            "selection":p["simulationSelection"],"budget":p["simulatedBudget"],"outcomes":p["simulatedOutcomes"],
            "comparatorOutcomes":p["noAdditionalProgramComparator"]["modeledOutcomes"],
            "selectedResources":p["consideredPortfolio"]["resourceChecks"],
            "portfolios":[{k:r[k] for k in ("alternativeIds","reservedCents","allocatedCents","budgetFits","eligible","objectiveScore","resourceBoundExceeded")}
                          for r in p["alternatives"]],
            "actualOutcomes":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,
            "empiricalModelValidated":False,"collectionAuthorized":False,"operationalSchedulingAuthorized":False,
            "privateHistoryPublished":False,"persisted":False,"limitations":p["limitations"]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",type=Path,help="Optional explicitly synthetic JSON profile; default is the versioned repository experiment")
    parser.add_argument("--db",help="Optional private simulation DB outside repository; no actual source collection state")
    args=parser.parse_args()
    p=profile()
    if args.profile:
        with args.profile.open("rb") as f:p=cycle.parse(f.read(cycle.MAX_INPUT_BYTES+1))
    if args.db is None:
        result={"record":prepare(p)[-1][1],"persisted":False,"externallyAnchored":False}
    else:
        prepare(p) # Reject malformed or unqualified inputs before creating state.
        db=state.connect(args.db)
        try:result=execute(db,p)
        finally:db.close()
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
