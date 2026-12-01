"""Replayable multi-period synthetic city trajectories; no actual city actions."""
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from government import autonomous_simulation as one, city_state as state, cycle, housing, shared_resources

VERSION = "public-longitudinal-experiment-v1"
CLASSIFICATION = "synthetic_longitudinal_experiment_not_actual_government"
PROFILE_VERSION = "longitudinal-synthetic-profile-v1"
PROFILE_KIND = "explicit_synthetic_transition_parameters"
DEPTS, POOLS = one.DEPTS, one.POOLS
WORLDS = ("adaptive", "fixed", "no_additional_program")
BASELINE = ("no_additional_work", "no_additional_work", "no_additional_program")
MAX_PERIODS = 20
FIELDS = {"schemaVersion","classification","trajectoryId","baselineDecisionId","snapshotId","cutoff","profile",
          "transitionParameters","initialState","worlds","checks","actualOutcomes","actualLedgerPostings",
          "realWorldActionAllowed","empiricalModelValidated","collectionAuthorized","privateHistoryPublished",
          "persisted","limitations"}

def settings(root=state.ROOT):
    with (Path(root)/"government/longitudinal-profile.json").open("rb") as f:
        return cycle.parse(f.read(cycle.MAX_INPUT_BYTES+1))

def validate_settings(raw,p):
    t=cycle.exact_keys(raw,("schemaVersion","classification","periods","annualHousingEntrants","annualTransitOnTimeLoss",
                            "facilityCohortRule","budgetRule","adaptiveRule"),"longitudinal settings")
    state.require(t["schemaVersion"]==PROFILE_VERSION and t["classification"]==PROFILE_KIND
                  and t["facilityCohortRule"]=="fixed_historical_no_new_entries"
                  and t["budgetRule"]=="renew_each_period_without_carryover"
                  and t["adaptiveRule"]=="remaining_need_relative_to_initial_need","Unsupported transition rule")
    periods=state.integer(t["periods"],1,MAX_PERIODS)
    entrants=state.integer(t["annualHousingEntrants"],0,housing.MAX_UNITS)
    state.integer(t["annualTransitOnTimeLoss"],0,p["mobility"]["observations"])
    state.require(p["housing"]["eligibleUnits"]+entrants*(periods-1)<=housing.MAX_UNITS,"Potential housing stock exceeds model bound")
    return json.loads(state.canonical(t))

def annual_end(start):
    try:return start.replace(year=start.year+1)
    except ValueError:raise ValueError("Longitudinal experiment requires a valid annual anniversary") from None

def initial_state(records,p):
    facts=[f for f in records[0][1]["state"]["facts"] if f["id"]=="hrm-facilities:never-assessed:reported_group_count"]
    state.require(len(facts)==1,"Exact historical facility cohort unavailable")
    return {"facilityRemaining":state.integer(int(facts[0]["rawValue"]),0,1_000_000),
            "transitOnTime":p["mobility"]["onTime"],"housingEligible":p["housing"]["eligibleUnits"]}

def needs(opening,p):
    target=(p["mobility"]["targetBasisPoints"]*p["mobility"]["observations"]+9999)//10000
    return (opening["facilityRemaining"],max(0,target-opening["transitOnTime"]),opening["housingEligible"])

def weights(opening,initial,p,adaptive):
    original=p["weights"]
    if not adaptive:return dict(original)
    maximum=max(original.values());result={}
    for d,n,ref in zip(DEPTS,needs(opening,p),needs(initial,p)):
        q=max(1,ref)
        exact=Fraction(100*original[d]*min(n,q),maximum*q)
        result[d]=(exact.numerator+exact.denominator-1)//exact.denominator
    return result if sum(result.values()) else dict(original)

def portfolio_rows(opening,p,w):
    a,m,h=p["assessment"],p["mobility"],p["housing"]
    n=m["observations"];on_time=opening["transitOnTime"]
    state.integer(opening["facilityRemaining"],0,1_000_000)
    state.integer(on_time,0,n);state.integer(opening["housingEligible"],0,housing.MAX_UNITS)
    option_ids=[(b,"half_envelope","full_envelope") for b in BASELINE]
    envelopes=[(0,x["budgetCents"]//2,x["budgetCents"]) for x in (a,m,h)]
    rows=[]
    for choices in product(range(3),repeat=3):
        f,t,k=choices
        ids=dict(zip(DEPTS,(option_ids[i][j] for i,j in enumerate(choices))))
        env=[envelopes[i][j] for i,j in enumerate(choices)]
        activity=[min(opening["facilityRemaining"],a["staffCapacity"] if f else 0,env[0]//a["unitCostCents"]),
                  min(n-on_time,m["attemptCapacity"] if t else 0,env[1]//m["costPerAttemptCents"]),
                  min(opening["housingEligible"],h["planningCapacity"],h["servicingCapacity"],h["constructionCapacity"],env[2]//h["supportPerUnitCents"])]
        gain=(activity[0],activity[1]*p["realizationBasisPoints"][DEPTS[1]]//10000,
              activity[2]*p["realizationBasisPoints"][DEPTS[2]]//10000)
        score=sum((w[d]*one.ratio(g,need) for d,g,need in zip(DEPTS,gain,needs(opening,p))),Fraction(0))/sum(w.values())
        amounts=[activity[0]*a["unitCostCents"],activity[1]*m["costPerAttemptCents"],activity[2]*h["supportPerUnitCents"]]
        reserved=sum(env);allocated=sum(amounts)
        state.require(all(0<=v<=e for v,e in zip(amounts,env)),"Annual departmental allocation exceeds envelope")
        demands={d:{pool:0 if q==0 else None if p["resourcePerUnit"][d][pool] is None else q*p["resourcePerUnit"][d][pool]
                    for pool in POOLS} for d,q in zip(DEPTS,activity)}
        resource_bound=any(v is not None and v>shared_resources.MAX_QUANTITY for r in demands.values() for v in r.values())
        checks={}
        for pool in POOLS:
            cap=p["resourceCapacities"][pool];values=[demands[d][pool] for d in DEPTS]
            lower=sum(v for v in values if v is not None);exact=None if None in values else lower
            status="shortfall" if cap is not None and lower>cap else "unknown" if cap is None or exact is None else "fits"
            checks[pool]={"capacity":cap,"knownDemandLowerBound":lower,"demand":exact,"status":status}
        budget_fits=reserved<=p["sharedEnvelopeCents"]
        rows.append({"alternativeIds":ids,"reservedCents":reserved,"allocatedCents":allocated,"budgetFits":budget_fits,
                     "resourceChecks":checks,"resourceDemands":demands,"resourceBoundExceeded":resource_bound,
                     "eligible":budget_fits and not resource_bound and all(v["status"]=="fits" for v in checks.values()),
                     "objectiveScore":{"numerator":score.numerator,"denominator":score.denominator},
                     "modeledActivity":dict(zip(DEPTS,activity)),
                     "modeledOutcomes":{"assessmentsCompleted":gain[0],"transitAttempts":activity[1],
                       "transitCorrectedObservations":gain[1],"transitOnTimeObservations":on_time+gain[1],
                       "transitObservationDenominator":n,"supportedHousingCompletions":gain[2]},
                     "departmentAllocationCents":dict(zip(DEPTS,amounts))})
    state.require(len(rows)==27 and len({tuple(r["alternativeIds"][d] for d in DEPTS) for r in rows})==27,
                  "Incomplete annual portfolio enumeration")
    return rows

def run_world(name,p,t,initial,first_start,first_rows,baseline_decision):
    opening=dict(initial);prior=None;periods=[];start=first_start
    for i in range(t["periods"]):
        entrants=t["annualHousingEntrants"] if i else 0
        loss=min(opening["transitOnTime"],t["annualTransitOnTimeLoss"]) if i else 0
        opening={**opening,"housingEligible":opening["housingEligible"]+entrants,"transitOnTime":opening["transitOnTime"]-loss}
        w=weights(opening,initial,p,name=="adaptive" and i>0)
        rows=portfolio_rows(opening,p,w);eligible=[r for r in rows if r["eligible"]]
        zero=next(r for r in rows if tuple(r["alternativeIds"][d] for d in DEPTS)==BASELINE)
        chosen=zero if name=="no_additional_program" or not eligible else min(eligible,key=one.rank)
        adopted=name!="no_additional_program" and bool(eligible)
        if i==0:
            state.require(rows==first_rows,"First-period alternatives disagree with established engine")
            if name!="no_additional_program":
                state.require(chosen==baseline_decision["consideredPortfolio"] and adopted==baseline_decision["decision"]["simulatedDecisionAdopted"],"First-period adoption parity failure")
        outcome=chosen["modeledOutcomes"]
        after={"facilityRemaining":opening["facilityRemaining"]-outcome["assessmentsCompleted"],
               "transitOnTime":outcome["transitOnTimeObservations"],
               "housingEligible":opening["housingEligible"]-outcome["supportedHousingCompletions"]}
        state.require(0<=after["facilityRemaining"]<=opening["facilityRemaining"] and
                      0<=after["housingEligible"]<=opening["housingEligible"] and
                      opening["transitOnTime"]<=after["transitOnTime"]<=p["mobility"]["observations"],"Modeled stock conservation failed")
        budget={"annualEnvelopeCents":p["sharedEnvelopeCents"],"reservedCents":chosen["reservedCents"],
                "allocatedCents":chosen["allocatedCents"],"unassignedCents":p["sharedEnvelopeCents"]-chosen["reservedCents"],
                "unallocatedReservedCents":chosen["reservedCents"]-chosen["allocatedCents"]}
        state.require(budget["allocatedCents"]+budget["unallocatedReservedCents"]+budget["unassignedCents"]==budget["annualEnvelopeCents"]
                      and budget["unassignedCents"]>=0 and budget["unallocatedReservedCents"]>=0,"Annual budget conservation failed")
        if adopted:state.require(chosen["eligible"],"Ineligible simulated adoption")
        else:state.require(chosen==zero and budget["allocatedCents"]==0,"Deferred/comparator action prohibited")
        end=annual_end(start)
        body={"world":name,"period":i+1,"startInclusive":start.isoformat(),"endExclusive":end.isoformat(),
              "previousPeriodId":prior,"exogenous":{"newEligibleHousingUnits":entrants,"lostOnTimeEquivalent":loss},
              "openingState":opening,"weights":w,"portfoliosEvaluated":27,"eligiblePortfolios":len(eligible),
              "status":"simulated_implemented" if adopted else "no_additional_program_comparator" if name=="no_additional_program" else "simulated_deferred",
              "selection":chosen["alternativeIds"] if adopted or name=="no_additional_program" else None,
              "objectiveScore":chosen["objectiveScore"],"resourceChecks":chosen["resourceChecks"],"budget":budget,
              "modeledOutcomes":outcome,"closingState":after}
        prior=state.identity(body);periods.append({**body,"periodId":prior});opening=after;start=end
    assessments=sum(x["modeledOutcomes"]["assessmentsCompleted"] for x in periods)
    completions=sum(x["modeledOutcomes"]["supportedHousingCompletions"] for x in periods)
    arrivals=sum(x["exogenous"]["newEligibleHousingUnits"] for x in periods)
    state.require(assessments+opening["facilityRemaining"]==initial["facilityRemaining"] and
                  completions+opening["housingEligible"]==initial["housingEligible"]+arrivals,"Whole-trajectory stock conservation failed")
    return {"periods":periods,"head":prior,"summary":{"facilityAssessments":assessments,"facilityRemaining":opening["facilityRemaining"],
            "supportedHousingCompletions":completions,"housingEligibleRemaining":opening["housingEligible"],"newEligibleHousingUnits":arrivals,
            "finalTransitOnTime":opening["transitOnTime"],"transitObservationDenominator":p["mobility"]["observations"],
            "totalAllocatedCents":sum(x["budget"]["allocatedCents"] for x in periods),
            "totalAnnualEnvelopesCents":sum(x["budget"]["annualEnvelopeCents"] for x in periods)}}

def simulate(raw_profile=None,raw_settings=None,*,root=state.ROOT):
    p=one.validate(one.profile(root) if raw_profile is None else raw_profile)
    t=validate_settings(settings(root) if raw_settings is None else raw_settings,p)
    start=state.date(p["window"]["startInclusive"])
    state.require(annual_end(start)==state.date(p["window"]["endExclusive"]),"First window must be one calendar year")
    records=one.prepare(p,root=root);obj=records[-1][1];first=obj["proposal"];initial=initial_state(records,p)
    worlds={name:run_world(name,p,t,initial,start,first["alternatives"],first) for name in WORLDS}
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"baselineDecisionId":obj["id"],"snapshotId":records[0][1]["id"],
          "cutoff":p["cutoff"],"profile":p,"transitionParameters":t,"initialState":initial,"worlds":worlds,
          "checks":{"firstPeriodAll27Matched":True,"annualBudgetAndStockConservation":True,"trajectoryStockConservation":True,
                    "portfoliosEvaluated":27*t["periods"]*len(WORLDS),"policyUsesOnlyPriorModeledState":True},
          "actualOutcomes":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,"empiricalModelValidated":False,
          "collectionAuthorized":False,"privateHistoryPublished":False,"persisted":False,
          "limitations":["All transitions and annual funding are synthetic assumptions, not forecasts or municipal budgets.",
                         "The historical facility cohort is fixed and cannot be counted again after a modeled assessment.",
                         "Housing entrants are explicit synthetic program-eligible units; housing completions are not actual net additions.",
                         "Transit uses a fixed synthetic observation denominator and assumed persistence/deterioration, not repeated actual observations.",
                         "Adaptive priorities respond to modeled remaining need, not empirical learning; the fixed-policy and no-program worlds are comparators.",
                         "The complete trajectory is computed in one execution. A repeated run does not imply elapsed real or simulated time."]}
    return validate_result({**body,"trajectoryId":state.identity(body)})

def validate_result(r):
    state.require(type(r) is dict and set(r)==FIELDS and r["schemaVersion"]==VERSION and r["classification"]==CLASSIFICATION,
                  "Invalid public longitudinal projection")
    state.require(r["actualOutcomes"] is None and r["actualLedgerPostings"]==[] and
                  all(r[k] is False for k in ("realWorldActionAllowed","empiricalModelValidated","collectionAuthorized","privateHistoryPublished","persisted")),
                  "Actual or private state prohibited")
    state.require(r["trajectoryId"]==state.identity({k:v for k,v in r.items() if k!="trajectoryId"}),"Trajectory identity mismatch")
    p=one.validate(r["profile"]);t=validate_settings(r["transitionParameters"],p)
    state.require(r["cutoff"]==p["cutoff"] and set(r["worlds"])==set(WORLDS),"Trajectory baseline/world mismatch")
    for name,world in r["worlds"].items():
        state.require(set(world)=={"periods","head","summary"} and len(world["periods"])==t["periods"],"Trajectory period count mismatch")
        prior=None;previous=None
        for i,x in enumerate(world["periods"]):
            state.require(x["periodId"]==state.identity({k:v for k,v in x.items() if k!="periodId"}) and
                          x["world"]==name and x["period"]==i+1 and x["previousPeriodId"]==prior,"Broken trajectory chain")
            if previous is not None:state.require(x["startInclusive"]==previous["endExclusive"],"Noncontiguous trajectory")
            prior=x["periodId"];previous=x
        state.require(world["head"]==prior,"Trajectory head mismatch")
    # Hash chains detect accidental byte drift, not a self-consistent rewrite.
    # Replay the frozen synthetic parameters and require the exact modeled worlds.
    # This does not independently authenticate the historical facility cohort,
    # snapshot identity, source commit or actual municipal outcomes.
    initial=cycle.exact_keys(r["initialState"],("facilityRemaining","transitOnTime","housingEligible"),"trajectory initial state")
    state.integer(initial["facilityRemaining"],0,1_000_000)
    state.require(type(initial["transitOnTime"]) is int and initial["transitOnTime"]==p["mobility"]["onTime"] and
                  type(initial["housingEligible"]) is int and initial["housingEligible"]==p["housing"]["eligibleUnits"],
                  "Trajectory initial state disagrees with profile")
    start=state.date(p["window"]["startInclusive"])
    state.require(annual_end(start)==state.date(p["window"]["endExclusive"]),"First window must be one calendar year")
    first_rows=portfolio_rows(initial,p,p["weights"])
    eligible=[x for x in first_rows if x["eligible"]]
    zero=next(x for x in first_rows if tuple(x["alternativeIds"][d] for d in DEPTS)==BASELINE)
    baseline={"consideredPortfolio":min(eligible,key=one.rank) if eligible else zero,
              "decision":{"simulatedDecisionAdopted":bool(eligible)}}
    for name in WORLDS:
        expected=run_world(name,p,t,initial,start,first_rows,baseline)
        state.require(state.canonical(r["worlds"][name])==state.canonical(expected),"Trajectory semantic replay mismatch")
    expected_checks={"firstPeriodAll27Matched":True,"annualBudgetAndStockConservation":True,"trajectoryStockConservation":True,
                     "portfoliosEvaluated":27*t["periods"]*len(WORLDS),"policyUsesOnlyPriorModeledState":True}
    state.require(state.canonical(r["checks"])==state.canonical(expected_checks),"Trajectory check claims mismatch")
    return r

def public_projection(root=state.ROOT):
    return simulate(root=root)

if __name__=="__main__":
    print(json.dumps(public_projection(),indent=2))
