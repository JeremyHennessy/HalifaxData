"""Exact policy trade-offs over the accepted citywide alternative space.

Retains the original weighted-sum decision. The comparison is not a geographic
or individual equity model, actual authority, or an empirical welfare measure.
"""
import json
from itertools import product
from government import citywide_policy as city, longitudinal_simulation as long, city_state as state

VERSION="public-citywide-frontier-v1"
CLASSIFICATION="synthetic_program_balance_not_actual_policy_or_geographic_equity"

def require(ok,message):state.require(ok,message)

def pick(a,b):
    rows=list(a[6])+list(b[6])
    positive=[x["attainmentBp"] for x in rows if x["modeledNeed"]>0]
    return {"selected":rows,"weightedAttainment":a[4]+b[4],"minimumPositiveNeedAttainmentBp":min(positive) if positive else None,
            "positiveNeedDomains":len(positive),"unservedPositiveNeedDomains":sum(v==0 for v in positive),
            "reservedCents":a[1]+b[1],"allocatedCents":a[2]+b[2],
            "resources":{k:a[3][i]+b[3][i] for i,k in enumerate(city.POOLS)},
            "housingCompletions":rows[2]["completed"]}

def frontier(baseline,mode,core_rows):
    p=baseline["profile"];c=baseline["coreProfile"];initial=baseline["initialCoreState"]
    cores=[city.aggregate(city.core_entries(row,c,initial),p["weights"],row["eligible"]) for row in core_rows]
    extras=[city.aggregate(rows,p["weights"]) for rows in product(*(city.supplemental(d,p["programs"][d],mode) for d in city.EXTRA))]
    caps=tuple(p["resourceCapacities"][k] for k in city.POOLS)
    thresholds=sorted({0}|{a[6][2]["completed"] for a in cores})
    best_by_floor={h:None for h in thresholds}
    best_balanced=None;balanced_rank=None
    counts={h:0 for h in thresholds};evaluated=0;eligible=0
    # The minimum is a service-program proxy over positive modeled need only.
    # It deliberately does not weight people, districts, or actual deprivation.
    mins=lambda a: min((x["attainmentBp"] for x in a[6] if x["modeledNeed"]>0),default=10001)
    am=[mins(a) for a in cores];bm=[mins(b) for b in extras]
    for i,a in enumerate(cores):
        for j,b in enumerate(extras):
            evaluated+=1
            if not a[0] or not b[0] or a[1]+b[1]>p["budgetCents"]:continue
            if any(q is None or x+y>q for q,x,y in zip(caps,a[3],b[3])):continue
            eligible+=1
            rank=(-(a[4]+b[4]),a[1]+b[1],a[2]+b[2],a[5]+b[5])
            h=a[6][2]["completed"]
            for floor in thresholds:
                if h<floor:continue
                counts[floor]+=1
                prior=best_by_floor[floor]
                if prior is None or rank<prior[0]:best_by_floor[floor]=(rank,a,b)
            minimum=min(am[i],bm[j])
            # If all modeled needs are zero, the secondary weighted/cost
            # ranking still yields the no-program alternative.
            key=(-minimum,)+rank
            if balanced_rank is None or key<balanced_rank:
                balanced_rank=key;best_balanced=(a,b)
    old=baseline["worlds"][mode]
    require(evaluated==old["portfoliosEvaluated"]==3**len(city.DOMAINS)
            and eligible==old["eligiblePortfolios"],"Original citywide feasibility count mismatch")
    zero=best_by_floor[0]
    require((zero is not None)==(old["status"]=="simulated_implemented"),"Original adoption parity")
    original=pick(zero[1],zero[2]) if zero else None
    if original:
        require(original["selected"]==old["selected"] and original["weightedAttainment"]==old["objective"]["weightedAttainment"]
                and original["reservedCents"]==old["budget"]["reservedCents"] and original["allocatedCents"]==old["budget"]["allocatedCents"],
                "Original citywide selection mismatch")
    rows=[]
    for h in thresholds:
        option=best_by_floor[h]
        chosen=pick(option[1],option[2]) if option else None
        rows.append({"minimumHousingCompletions":h,"eligiblePortfolios":counts[h],
                     "best":chosen,"weightedAttainmentLoss":None if chosen is None else original["weightedAttainment"]-chosen["weightedAttainment"]})
    balanced=pick(*best_balanced) if best_balanced else None
    if balanced:
        require(balanced["reservedCents"]<=p["budgetCents"] and balanced["allocatedCents"]<=balanced["reservedCents"],"Balanced budget invalid")
        require(all(balanced["resources"][k]<=p["resourceCapacities"][k] for k in city.POOLS),"Balanced resource invalid")
        require(balanced["weightedAttainment"]<=original["weightedAttainment"],"Weighted optimum violated")
        if balanced["minimumPositiveNeedAttainmentBp"] is not None:
            require(balanced["minimumPositiveNeedAttainmentBp"]>=original["minimumPositiveNeedAttainmentBp"],"Max-min optimum violated")
    return {"mode":mode,"portfoliosEvaluated":evaluated,"eligiblePortfolios":eligible,"weightedOptimum":original,
            "balancedOptimum":balanced,"housingFloors":rows,
            "weightedAttainmentLossForBalance":None if balanced is None else original["weightedAttainment"]-balanced["weightedAttainment"],
            "objectiveDenominator":old["objective"]["denominator"]}

def compute(baseline):
    # Replay the accepted underlying experiment; do not trust its selection or
    # declare a new baseline by rewriting its hashes.
    city.validate_result(baseline)
    c=baseline["coreProfile"];initial=baseline["initialCoreState"]
    core_rows=long.portfolio_rows(initial,c,c["weights"])
    require(state.identity(core_rows)==baseline["coreAlternativesSha256"],"Core alternatives identity mismatch")
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"citywideId":baseline["citywideId"],
          "baselineDecisionId":baseline["baselineDecisionId"],"snapshotId":baseline["snapshotId"],"cutoff":baseline["cutoff"],
          "baseline":baseline,"worlds":{m:frontier(baseline,m,core_rows) for m in city.MODES},
          "decisionRule":"comparison_only_weighted_optimum_vs_maximum_minimum_program_attainment_then_weighted_optimum",
          "routineHumanReviewRequired":False,"actualOutcomes":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,
          "empiricalModelValidated":False,"geographicFairnessMeasured":False,"persisted":False,
          "limitations":["All workload targets, program capacities and budget constraints are inherited from the synthetic citywide experiment.",
                         "The minimum is computed across positive modeled need program domains, not residents or districts.",
                         "The balanced rule maximizes the minimum attainment, then weighted attainment, then minimizes reservation and allocation, then uses stable IDs.",
                         "Housing floors are derived from attainable core alternative outputs, not asserted actual housing needs or policy commitments.",
                         "Every candidate uses identical original resource, budget and core constraints. The existing weighted-sum decision remains unchanged.",
                         "A feasible portfolio does not prove actual implementation, geographic fairness, equity or predictive validity."]}
    return {**body,"frontierId":state.identity(body)}

def public_projection(root=state.ROOT):return compute(city.public_projection(root))

def validate_result(r):
    require(type(r) is dict and r.get("schemaVersion")==VERSION and r.get("classification")==CLASSIFICATION,"Frontier schema mismatch")
    require(state.canonical(compute(r["baseline"]))==state.canonical(r),"Frontier semantic replay mismatch")
    return r

if __name__=="__main__":print(json.dumps(public_projection(),indent=2))
