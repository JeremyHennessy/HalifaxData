"""Bounded ten-program citywide experiment; four automated oversight functions.

This is an additional one-year experiment, not a replacement for the accepted
three-program decision or five-year trajectories. The seven additional programs
have explicit synthetic workload, cost, capacity and realization assumptions.
"""
import json
import re
from itertools import product
from pathlib import Path
from government import autonomous_simulation as core, longitudinal_simulation as long, city_state as state, cycle, shared_resources

VERSION="public-citywide-experiment-v1"
CLASSIFICATION="synthetic_citywide_portfolio_not_actual_government"
MODES=("realistic","integrated")
CORE_DOMAINS=("works","mobility","planning")
EXTRA=("economy","safety","wellbeing","environment","water","culture","procurement")
DOMAINS=CORE_DOMAINS+EXTRA
OVERSIGHT=("treasury","governance","audit","science")
POOLS=tuple(sorted(shared_resources.POOLS))
CHOICES=("no_additional_program","half_envelope","full_envelope")
UNITS={
 "works":"facility assessments",
 "mobility":"corrected timepoint equivalents",
 "planning":"supported housing completions",
 "economy":"business-support case reviews",
 "safety":"preparedness plan reviews",
 "wellbeing":"service-navigation packages",
 "environment":"energy-efficiency screenings",
 "water":"utility-coordination work packages",
 "culture":"accessible program sessions prepared",
 "procurement":"procurement file assessments"
}
SCOPES={
 "works":"Historical facility assessment cohort, not current asset condition.",
 "mobility":"Synthetic equivalent timepoint correction, not actual reliability.",
 "planning":"Conditional housing support, not actual housing construction.",
 "economy":"Administrative business support, not jobs or GDP created.",
 "safety":"Preparedness planning only, never emergency dispatch or policing.",
 "wellbeing":"Aggregate planning and service navigation, not clinical care or individual scoring.",
 "environment":"Screening and planning, not measured emissions avoided.",
 "water":"Coordination and planning, no utility control, rates, or real expenditures.",
 "culture":"Program preparation, not observed attendance or participation.",
 "procurement":"File assessment, no award, vendor scoring, payment or contract."
}
def require(ok,message):
    state.require(ok,message)

def profile(root=state.ROOT):
    return cycle.parse((Path(root)/"government/citywide-profile.json").read_bytes())

def validate_profile(raw):
    p=cycle.exact_keys(raw,("schemaVersion","classification","budgetCents","resourceCapacities","weights","programs"),"citywide profile")
    require(p["schemaVersion"]=="citywide-synthetic-profile-v1" and p["classification"]=="explicit_synthetic_experiment_parameters","Synthetic profile required")
    state.integer(p["budgetCents"],0,state.MAX_CENTS)
    cycle.exact_keys(p["resourceCapacities"],POOLS,"citywide resource capacities")
    for q in p["resourceCapacities"].values():shared_resources.quantity(q)
    cycle.exact_keys(p["weights"],DOMAINS,"citywide weights")
    for w in p["weights"].values():state.integer(w,0,100)
    require(sum(p["weights"].values())>0,"Positive objective weight required")
    cycle.exact_keys(p["programs"],EXTRA,"supplemental programs")
    for v in p["programs"].values():
        cycle.exact_keys(v,("need","budgetCents","costCents","capacities","realizationBp","resourcePerAttempt"),"program assumptions")
        state.integer(v["need"],0,1_000_000)
        state.integer(v["budgetCents"],0,state.MAX_CENTS)
        state.integer(v["costCents"],1,state.MAX_CENTS)
        state.integer(v["realizationBp"],0,10_000)
        cycle.exact_keys(v["capacities"],MODES,"mode capacities")
        for q in v["capacities"].values():
            if q is not None:state.integer(q,0,1_000_000)
        if None not in v["capacities"].values():
            require(v["capacities"]["integrated"]>=v["capacities"]["realistic"],"Integrated capacity cannot decrease")
        cycle.exact_keys(v["resourcePerAttempt"],POOLS,"program resource coefficients")
        for q in v["resourcePerAttempt"].values():shared_resources.quantity(q)
    return json.loads(state.canonical(p))

def validated_core(raw,initial):
    p=core.validate(raw)
    cycle.exact_keys(initial,("facilityRemaining","transitOnTime","housingEligible"),"initial modeled state")
    state.integer(initial["facilityRemaining"],0,1_000_000)
    a,m,h=p["assessment"],p["mobility"],p["housing"]
    for x in (a,m,h):state.integer(x["budgetCents"],0,state.MAX_CENTS)
    for v in (a["unitCostCents"],m["costPerAttemptCents"],h["supportPerUnitCents"]):state.integer(v,1,state.MAX_CENTS)
    state.integer(a["staffCapacity"],0,1_000_000)
    state.integer(m["observations"],1,10_000_000)
    state.integer(m["onTime"],0,m["observations"])
    state.integer(m["targetBasisPoints"],0,10_000)
    state.integer(m["attemptCapacity"],0,10_000_000)
    for k in ("eligibleUnits","planningCapacity","servicingCapacity","constructionCapacity"):state.integer(h[k],0,1_000_000)
    state.integer(initial["transitOnTime"],0,m["observations"])
    state.integer(initial["housingEligible"],0,1_000_000)
    require(initial["transitOnTime"]==m["onTime"] and initial["housingEligible"]==h["eligibleUnits"],"Core opening state mismatch")
    return p

def bp(outcome,need):
    return 0 if not need else min(outcome,need)*10000//need

def reservation(budget,alternative):
    return budget if alternative=="full_envelope" else budget//2 if alternative=="half_envelope" else 0

def entry(domain,alternative,need,attempts,completed,reserved,allocated,resources,valid=True):
    require(0<=completed<=attempts<=need or domain=="mobility" and 0<=completed<=attempts,"Modeled workload bound")
    require(0<=allocated<=reserved,"Program budget bound")
    require(set(resources)==set(POOLS),"Program resource keys")
    valid=bool(valid and all(type(v) is int and 0<=v<=shared_resources.MAX_QUANTITY for v in resources.values()))
    return {"domain":domain,"alternative":alternative,"unit":UNITS[domain],"scope":SCOPES[domain],
            "modeledNeed":need,"attempts":attempts,"completed":completed,
            "attainmentBp":bp(completed,need),"reservedCents":reserved,"allocatedCents":allocated,
            "resourceDemands":resources,"eligible":valid}

def supplemental(domain,assumptions,mode):
    a=assumptions
    options=[]
    for alt in CHOICES:
        reserved=reservation(a["budgetCents"],alt)
        cap=a["capacities"][mode]
        # A positive program with an unknown capacity is ineligible; its output
        # is not inferred. Explicit no-program remains an exact zero.
        known=alt==CHOICES[0] or cap is not None
        attempts=min(a["need"],cap or 0,reserved//a["costCents"])
        demands={k:0 if attempts==0 else None if q is None else attempts*q for k,q in a["resourcePerAttempt"].items()}
        options.append(entry(domain,alt,a["need"],attempts,attempts*a["realizationBp"]//10000,
                             reserved,attempts*a["costCents"],demands,known))
    return options

def core_entries(row,p,initial):
    needs=long.needs(initial,p)
    outcomes=row["modeledOutcomes"]
    completed=(outcomes["assessmentsCompleted"],outcomes["transitCorrectedObservations"],outcomes["supportedHousingCompletions"])
    result=[]
    for domain,d,b,n,g in zip(CORE_DOMAINS,core.DEPTS,(p["assessment"],p["mobility"],p["housing"]),needs,completed):
        alternative=row["alternativeIds"][d]
        result.append(entry(domain,alternative,n,row["modeledActivity"][d],g,reservation(b["budgetCents"],alternative),
                            row["departmentAllocationCents"][d],row["resourceDemands"][d]))
    require(sum(x["reservedCents"] for x in result)==row["reservedCents"] and
            sum(x["allocatedCents"] for x in result)==row["allocatedCents"],"Core budget parity")
    return result

def aggregate(rows,weights,allowed=True):
    resources=tuple(sum(x["resourceDemands"][k] or 0 for x in rows) for k in POOLS)
    return (bool(allowed and all(x["eligible"] for x in rows)),sum(x["reservedCents"] for x in rows),
            sum(x["allocatedCents"] for x in rows),resources,
            sum(x["attainmentBp"]*weights[x["domain"]] for x in rows),tuple(x["alternative"] for x in rows),rows)

def solve(p,core_rows,core_profile,initial,mode):
    cores=[aggregate(core_entries(row,core_profile,initial),p["weights"],row["eligible"]) for row in core_rows]
    extras=[aggregate(rows,p["weights"]) for rows in product(*(supplemental(d,p["programs"][d],mode) for d in EXTRA))]
    caps=tuple(p["resourceCapacities"][k] for k in POOLS)
    best=None;winner=None;count=0;eligible_count=0
    for a in cores:
        for b in extras:
            count+=1
            if not a[0] or not b[0] or a[1]+b[1]>p["budgetCents"]:continue
            if any(c is None or x+y>c for c,x,y in zip(caps,a[3],b[3])):continue
            eligible_count+=1
            rank=(-(a[4]+b[4]),a[1]+b[1],a[2]+b[2],a[5]+b[5])
            if best is None or rank<best:best=rank;winner=(a,b)
    require(count==3**len(DOMAINS),"Incomplete citywide enumeration")
    denominator=sum(p["weights"].values())*10000
    result={"mode":mode,"portfoliosEvaluated":count,"eligiblePortfolios":eligible_count,
            "status":"simulated_implemented" if winner else "simulated_deferred",
            "routineHumanReviewRequired":False,"actualDecisionAdopted":False,
            "budget":{"assumedEnvelopeCents":p["budgetCents"],"reservedCents":0,"allocatedCents":0,"unassignedCents":p["budgetCents"],"unallocatedReservedCents":0},
            "resources":{k:{"capacity":p["resourceCapacities"][k],"demand":0} for k in POOLS},
            "selected":None,"objective":{"weightedAttainment":0,"denominator":denominator},
            "simulatedLedger":[],"oversight":{"treasury":"no feasible allocation","governance":"simulation only",
            "audit":"exhaustive enumeration; no feasible portfolio","science":"synthetic assumptions; empirical validity unestablished"}}
    if winner is None:return result
    a,b=winner;rows=list(a[6])+list(b[6]);reserved=a[1]+b[1];allocated=a[2]+b[2]
    require(tuple(x["domain"] for x in rows)==DOMAINS,"Program identity mismatch")
    # Re-sum the chosen detail rows rather than trust the optimized aggregates.
    require(sum(x["reservedCents"] for x in rows)==reserved<=p["budgetCents"] and
            sum(x["allocatedCents"] for x in rows)==allocated<=reserved,"Treasury conservation failed")
    for i,k in enumerate(POOLS):
        actual=sum(x["resourceDemands"][k] for x in rows)
        require(actual==a[3][i]+b[3][i]<=caps[i],"Shared resource conservation failed")
        result["resources"][k]["demand"]=actual
    require(sum(x["attainmentBp"]*p["weights"][x["domain"]] for x in rows)==-best[0],"Objective conservation failed")
    result["selected"]=rows
    result["budget"].update(reservedCents=reserved,allocatedCents=allocated,unassignedCents=p["budgetCents"]-reserved,
                            unallocatedReservedCents=reserved-allocated)
    result["objective"]["weightedAttainment"]=-best[0]
    result["simulatedLedger"]=[{"domain":x["domain"],"world":"simulation","currency":"CAD","allocatedCents":x["allocatedCents"]}
                               for x in rows if x["allocatedCents"]]
    require(sum(x["allocatedCents"] for x in result["simulatedLedger"])==allocated,"Simulated ledger mismatch")
    result["oversight"].update(treasury="reservation and allocation conserved",audit="complete search and selected arithmetic checked")
    return result

def compute(raw,core_raw,initial,baseline_id,snapshot_id):
    p=validate_profile(raw)
    c=validated_core(core_raw,initial)
    for i in (baseline_id,snapshot_id):require(type(i) is str and re.fullmatch(r"[a-f0-9]{64}",i),"Invalid evidence or decision identity")
    rows=long.portfolio_rows(initial,c,c["weights"])
    worlds={m:solve(p,rows,c,initial,m) for m in MODES}
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"baselineDecisionId":baseline_id,"snapshotId":snapshot_id,
          "cutoff":c["cutoff"],"window":c["window"],"profile":p,"coreProfile":c,"initialCoreState":initial,
          "coreAlternativesSha256":state.identity(rows),"worlds":worlds,
          "programDomains":list(DOMAINS),"oversightDomains":list(OVERSIGHT),
          "actualOutcomes":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,
          "empiricalModelValidated":False,"collectionAuthorized":False,"privateHistoryPublished":False,"persisted":False,
          "limitations":["Additional seven workloads, unit costs, capacity and outcomes are synthetic, not city observations.",
                         "Core alternatives retain their original budget and resource feasibility constraints.",
                         "All programs share one experimental budget and the three shared resource pools; no separate utility or provincial ledger is merged.",
                         "Integrated mode relaxes only declared supplemental planning capacities, not actual legal authority.",
                         "The score is a weighted floor of within-program completion ratios in basis points, not a measured quality-of-life index.",
                         "The experiment optimizes only the declared 3^10 alternatives for one window; it does not establish multi-year citywide feasibility.",
                         "Machine oversight checks are arithmetic and scope checks, not independent professional review or empirical validation."]}
    return {**body,"citywideId":state.identity(body)}

def public_projection(root=state.ROOT):
    c=core.profile(root);records=core.prepare(c,root=root)
    initial=long.initial_state(records,c)
    first=records[-1][1]
    require(long.portfolio_rows(initial,c,c["weights"])==first["proposal"]["alternatives"],"Original 27 core alternatives differ")
    return compute(profile(root),c,initial,first["id"],records[0][1]["id"])

def validate_result(result):
    require(type(result) is dict and result.get("schemaVersion")==VERSION and result.get("classification")==CLASSIFICATION,"Citywide schema mismatch")
    expected=compute(result["profile"],result["coreProfile"],result["initialCoreState"],result["baselineDecisionId"],result["snapshotId"])
    require(state.canonical(result)==state.canonical(expected),"Citywide semantic replay mismatch")
    return result

if __name__=="__main__":print(json.dumps(public_projection(),indent=2))
