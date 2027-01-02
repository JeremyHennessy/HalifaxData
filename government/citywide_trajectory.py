"""Bounded citywide multi-year synthetic state transitions.

This experiment compares policy rules without replacing the existing one-year
decisions. Every annual feasible set is enumerated exactly; no actual city
outcome, municipal authority, geographic fairness or empirical claim follows.
"""
import json
from itertools import product
from pathlib import Path
from government import citywide_policy as city, citywide_frontier as frontier, longitudinal_simulation as long, city_state as state, cycle

VERSION="public-citywide-trajectory-v1"
CLASSIFICATION="synthetic_citywide_trajectories_not_actual_government"
WORLDS=("realistic_weighted","realistic_balanced","integrated_weighted","integrated_balanced","no_additional_program")
HORIZONS=(1,5,10,25)
MAX_PERIODS=25
def need(ok,msg):state.require(ok,msg)

def profile(root=state.ROOT):
    return cycle.parse((Path(root)/"government/citywide-trajectory-profile.json").read_bytes())

def validate_settings(raw,base):
    p=cycle.exact_keys(raw,("schemaVersion","classification","periods","annualHousingEntrants","annualTransitOnTimeLoss","annualSupplementalEntrants","budgetRule","facilityCohortRule"),"citywide transition settings")
    need(p["schemaVersion"]=="citywide-synthetic-trajectory-profile-v1" and p["classification"]=="explicit_synthetic_transition_parameters"
         and p["budgetRule"]=="renew_each_period_without_carryover" and p["facilityCohortRule"]=="fixed_historical_no_new_entries","Unsupported transition assumptions")
    periods=state.integer(p["periods"],1,MAX_PERIODS)
    core=base["coreProfile"];programs=base["profile"]["programs"]
    entrants=state.integer(p["annualHousingEntrants"],0,1_000_000)
    state.integer(p["annualTransitOnTimeLoss"],0,core["mobility"]["observations"])
    need(base["initialCoreState"]["housingEligible"]+entrants*(periods-1)<=1_000_000,"Housing stock bound")
    cycle.exact_keys(p["annualSupplementalEntrants"],city.EXTRA,"annual supplemental entrants")
    for d,n in p["annualSupplementalEntrants"].items():
        state.integer(n,0,1_000_000)
        need(programs[d]["need"]+n*(periods-1)<=1_000_000,"Supplemental stock bound")
    return json.loads(state.canonical(p))

def opening(base):
    return {"core":dict(base["initialCoreState"]),"supplemental":{d:base["profile"]["programs"][d]["need"] for d in city.EXTRA}}

def advance(previous,t,year):
    entrants=t["annualHousingEntrants"] if year>1 else 0
    loss=min(previous["core"]["transitOnTime"],t["annualTransitOnTimeLoss"]) if year>1 else 0
    extra={d:t["annualSupplementalEntrants"][d] if year>1 else 0 for d in city.EXTRA}
    core={**previous["core"],"housingEligible":previous["core"]["housingEligible"]+entrants,"transitOnTime":previous["core"]["transitOnTime"]-loss}
    return {"core":core,"supplemental":{d:previous["supplemental"][d]+extra[d] for d in city.EXTRA}},{"housingEntrants":entrants,"transitOnTimeLoss":loss,"supplementalEntrants":extra}

def search(base,opened,mode,rule):
    p=base["profile"];c=base["coreProfile"];initial=opened["core"]
    core_rows=long.portfolio_rows(initial,c,c["weights"])
    core_options=[city.aggregate(city.core_entries(row,c,initial),p["weights"],row["eligible"]) for row in core_rows]
    extras=[city.aggregate(rows,p["weights"]) for rows in product(*(city.supplemental(d,{**p["programs"][d],"need":opened["supplemental"][d]},mode) for d in city.EXTRA))]
    zero=(core_options[0],extras[0])
    need(all(x["attempts"]==x["completed"]==x["allocatedCents"]==x["reservedCents"]==0 for a in zero for x in a[6]),"No-program comparator not zero")
    if rule=="no_program":
        return {"evaluated":0,"eligible":None,"selection":frontier.pick(*zero),"adopted":False}
    caps=tuple(p["resourceCapacities"][k] for k in city.POOLS)
    minima=lambda a:min((x["attainmentBp"] for x in a[6] if x["modeledNeed"]>0),default=10001)
    cm=[minima(a) for a in core_options];em=[minima(a) for a in extras]
    best=None;winner=None;eligible=0;count=0
    for i,a in enumerate(core_options):
        for j,b in enumerate(extras):
            count+=1
            if not a[0] or not b[0] or a[1]+b[1]>p["budgetCents"]:continue
            if any(k is None or x+y>k for k,x,y in zip(caps,a[3],b[3])):continue
            eligible+=1
            rank=(-(a[4]+b[4]),a[1]+b[1],a[2]+b[2],a[5]+b[5])
            if rule=="balanced":rank=(-min(cm[i],em[j]),)+rank
            if best is None or rank<best:best=rank;winner=(a,b)
    need(count==59049,"Incomplete citywide portfolio search")
    return {"evaluated":count,"eligible":eligible,"selection":frontier.pick(*winner) if winner else frontier.pick(*zero),"adopted":winner is not None}

def world(base,t,name,prior_frontier):
    mode="integrated" if name.startswith("integrated") else "realistic"
    rule="no_program" if name=="no_additional_program" else name.split("_")[1]
    current=opening(base);original=opening(base);start=state.date(base["window"]["startInclusive"])
    p=base["profile"];c=base["coreProfile"];periods=[];previous_id=None
    totals={d:0 for d in city.DOMAINS}
    annual_entrants={d:0 for d in city.EXTRA};housing_entrants=0;transit_loss=0
    for year in range(1,t["periods"]+1):
        opened,changes=advance(current,t,year)
        chosen=search(base,opened,mode,rule);s=chosen["selection"]
        if year==1 and rule!="no_program":
            expect=prior_frontier["worlds"][mode][rule+"Optimum"]
            need((expect is not None)==chosen["adopted"] and (expect is None or expect==s),"First-year exact prior policy parity failed")
        rows={x["domain"]:x for x in s["selected"]}
        need(tuple(rows)==city.DOMAINS,"Program order mismatch")
        if chosen["adopted"]:
            need(all(x["eligible"] for x in rows.values()) and all(p["resourceCapacities"][k] is not None and v<=p["resourceCapacities"][k] for k,v in s["resources"].items()),"Citywide shared resource bound")
        else:need(s["allocatedCents"]==s["reservedCents"]==0 and all(x["completed"]==0 for x in rows.values()),"Deferred or comparator action prohibited")
        need(0<=s["allocatedCents"]<=s["reservedCents"]<=p["budgetCents"],"Citywide annual budget bound")
        closed={"core":{"facilityRemaining":opened["core"]["facilityRemaining"]-rows["works"]["completed"],
                        "transitOnTime":opened["core"]["transitOnTime"]+rows["mobility"]["completed"],
                        "housingEligible":opened["core"]["housingEligible"]-rows["planning"]["completed"]},
                "supplemental":{d:opened["supplemental"][d]-rows[d]["completed"] for d in city.EXTRA}}
        need(0<=closed["core"]["facilityRemaining"]<=opened["core"]["facilityRemaining"]
             and 0<=closed["core"]["housingEligible"]<=opened["core"]["housingEligible"]
             and opened["core"]["transitOnTime"]<=closed["core"]["transitOnTime"]<=c["mobility"]["observations"],"Core annual state conservation")
        need(all(0<=v<=opened["supplemental"][d] for d,v in closed["supplemental"].items()),"Supplemental state conservation")
        for d,x in rows.items():totals[d]+=x["completed"]
        for d,n in changes["supplementalEntrants"].items():annual_entrants[d]+=n
        housing_entrants+=changes["housingEntrants"];transit_loss+=changes["transitOnTimeLoss"]
        need(totals["works"]+closed["core"]["facilityRemaining"]==original["core"]["facilityRemaining"]
             and totals["planning"]+closed["core"]["housingEligible"]==original["core"]["housingEligible"]+housing_entrants
             and original["core"]["transitOnTime"]+totals["mobility"]-transit_loss==closed["core"]["transitOnTime"],"Core cumulative conservation")
        need(all(totals[d]+closed["supplemental"][d]==original["supplemental"][d]+annual_entrants[d] for d in city.EXTRA),"Supplemental cumulative conservation")
        end=long.annual_end(start)
        body={"world":name,"period":year,"startInclusive":start.isoformat(),"endExclusive":end.isoformat(),"previousPeriodId":previous_id,
              "exogenous":changes,"openingState":opened,"closingState":closed,"evaluated":chosen["evaluated"],"eligible":chosen["eligible"],
              "status":"simulated_implemented" if chosen["adopted"] else "no_program_comparator" if rule=="no_program" else "simulated_deferred",
              "programs":{d:{k:x[k] for k in ("alternative","modeledNeed","attempts","completed","attainmentBp","reservedCents","allocatedCents","resourceDemands")} for d,x in rows.items()},
              "budget":{"annualEnvelopeCents":p["budgetCents"],"reservedCents":s["reservedCents"],"allocatedCents":s["allocatedCents"],
                        "unassignedCents":p["budgetCents"]-s["reservedCents"],"unallocatedReservedCents":s["reservedCents"]-s["allocatedCents"]},
              "resources":s["resources"],"weightedAttainment":s["weightedAttainment"],
              "minimumPositiveNeedAttainmentBp":s["minimumPositiveNeedAttainmentBp"],"unservedPositiveNeedDomains":s["unservedPositiveNeedDomains"],
              "cumulativeCompleted":dict(totals),"cumulativeEntrants":{"housing":housing_entrants,"supplemental":dict(annual_entrants)}}
        previous_id=state.identity(body);periods.append({**body,"periodId":previous_id});current=closed;start=end
    summaries=[]
    for i in sorted(set(h for h in HORIZONS if h<=len(periods))|{len(periods)}):
        x=periods[i-1]
        summaries.append({"periods":i,"endExclusive":x["endExclusive"],"closingState":x["closingState"],"completed":x["cumulativeCompleted"],
                          "entrants":x["cumulativeEntrants"],"allocatedCents":sum(p["budget"]["allocatedCents"] for p in periods[:i]),
                          "envelopeCents":sum(p["budget"]["annualEnvelopeCents"] for p in periods[:i])})
    return {"mode":mode,"rule":rule,"periods":periods,"head":previous_id,"horizonSummaries":summaries}

def compute(base,raw):
    # The one-year baseline is semantically replayed, not merely hash checked.
    f=frontier.compute(base);t=validate_settings(raw,base)
    worlds={name:world(base,t,name,f) for name in WORLDS}
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"citywideId":base["citywideId"],"frontierId":f["frontierId"],
          "baselineDecisionId":base["baselineDecisionId"],"snapshotId":base["snapshotId"],"cutoff":base["cutoff"],
          "baseline":base,"transitionParameters":t,"initialState":opening(base),"worlds":worlds,
          "checks":{"firstPeriodExactPolicyParity":True,"annualBudgetAndStockConservation":True,"wholeTrajectoryConservation":True,
                    "portfoliosEvaluated":sum(p["evaluated"] for w in worlds.values() for p in w["periods"]),
                    "usesOnlyPriorModeledState":True},
          "actualOutcomes":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,"empiricalModelValidated":False,
          "geographicFairnessMeasured":False,"persisted":False,"routineHumanReviewRequired":False,
          "limitations":["Annual new workload, funding and performance loss are explicit synthetic assumptions, not observed municipal demand.",
                         "The historic assessment cohort cannot regenerate. Housing supports and administrative programs do not establish actual delivered services.",
                         "Separate program units are never summed into persons or a physical total. Transit uses a fixed synthetic denominator.",
                         "Each active world reoptimizes from its own prior modeled state; balanced and weighted comparisons are separate experiments.",
                         "Annual budget renews without carryover; no current municipal finances, empirical forecasts or geographic equity are inferred.",
                         "The complete trajectory is calculated at once; repeated execution does not imply elapsed real or simulated time."]}
    return {**body,"trajectoryId":state.identity(body)}

def public_projection(root=state.ROOT):return compute(city.public_projection(root),profile(root))
def validate_result(r):
    need(type(r) is dict and r.get("schemaVersion")==VERSION and r.get("classification")==CLASSIFICATION,"Citywide trajectory schema")
    need(state.canonical(compute(r["baseline"],r["transitionParameters"]))==state.canonical(r),"Citywide trajectory semantic replay mismatch")
    return r

if __name__=="__main__":print(json.dumps(public_projection(),indent=2))
