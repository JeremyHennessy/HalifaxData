"""Offline mobility feasibility bounds, not a forecast or service plan.

Historical staff-reported timepoint performance is context only. Synthetic
counts, budgets and target are explicit assumptions, never current city data.
No collection, scheduling, allocation, dispatch or publication occurs.
"""
from government import city_state as state

VERSION="mobility-feasibility-v1"
MAX_OBSERVATIONS=10_000_000

def proposal(wrapper, *, mode, observations, on_time, target_basis_points,
             budget_cents, cost_per_attempt_cents, attempt_capacity, root=state.ROOT):
    s=state.verify_snapshot(wrapper)
    state.require(wrapper==state.snapshot(root,s["cutoff"]),"Snapshot does not reproduce from pinned evidence")
    state.require(mode in ("realistic","integrated"),"Unknown authority mode")
    n=state.integer(observations,1,MAX_OBSERVATIONS)
    k=state.integer(on_time,0,n)
    target=state.integer(target_basis_points,0,10_000)
    budget=state.integer(budget_cents,0,state.MAX_CENTS)
    cost=state.integer(cost_per_attempt_cents,1,state.MAX_CENTS)
    capacity=state.integer(attempt_capacity,0,MAX_OBSERVATIONS)
    issue=[i for i in s["issues"] if i["id"]=="transit-historical-reliability-gap"]
    state.require(len(issue)==1,"Historical timepoint comparison not admitted at cutoff")
    evidence_ids=issue[0]["evidenceIds"]
    facts={f["id"]:f for f in s["facts"]}
    state.require(len(evidence_ids)==2 and all(i in facts for i in evidence_ids),"Historical pairing missing")
    actual, reported_target=(facts[i] for i in evidence_ids)
    state.require(actual["collection"]==reported_target["collection"]=="transit" and
                  actual["periodLabel"]==reported_target["periodLabel"] and
                  reported_target["measure"]=="on_time_target","Historical pairing mismatch")
    # Required integer numerator for a user-selected target. No rounded
    # historical percentage is converted into a count.
    required=(target*n+9_999)//10_000
    shortfall=max(0,required-k)
    alternatives=[]
    for name,envelope,cap in (("no_additional_work",0,0),("half_envelope",budget//2,capacity),
                              ("full_envelope",budget,capacity)):
        attempted=min(n-k,cap,envelope//cost)
        allocation=attempted*cost
        best=k+attempted
        # Conditional bounds assume no deterioration, a fixed denominator, and
        # at most one corrected late observation per attempted opportunity.
        # No observed intervention effect or success probability is supplied.
        alternatives.append({"id":name,"assumedEnvelopeCents":envelope,
          "assumedAttemptCapacity":cap,"attemptOpportunities":attempted,
          "hypotheticalAllocationCents":allocation,"unallocatedCents":envelope-allocation,
          "conditionalOnTimeCountLower":k,"conditionalOnTimeCountUpper":best,
          "conditionalShareLower":{"numerator":k,"denominator":n},
          "conditionalShareUpper":{"numerator":best,"denominator":n},
          "remainingTargetShortfallBestCase":max(0,required-best),
          "remainingTargetShortfallZeroEffect":shortfall,
          "targetWithinConditionalBounds":best>=required,
          "targetMetAtAssumedBaseline":k>=required,
          "predictedEffect":None,"realServiceOutcome":None})
    body={"schemaVersion":VERSION,"classification":"exploratory_conditional_bounds_not_predictive",
      "snapshotId":wrapper["id"],"cutoff":s["cutoff"],"mode":mode,"authorityId":"hrm-transit",
      "historicalContext":{"evidenceIds":evidence_ids,"period":actual["periodLabel"],
       "reportedActualPercent":actual["rawValue"],"reportedTargetPercent":reported_target["rawValue"],
       "reportedGapPercentagePoints":issue[0]["gapPercentagePoints"],"historicalObservationCount":None,
       "currentPerformance":None},
      "assumptions":{"observations":n,"onTime":k,"targetBasisPoints":target,
       "budgetCents":budget,"costPerAttemptCents":cost,"attemptCapacity":capacity,
       "fixedObservationDenominator":True,"noDeterioration":True,
       "atMostOneCorrectionPerOpportunity":True,"interventionEffectKnown":False},
      "requiredOnTimeCount":required,"baselineTargetShortfall":shortfall,
      "alternatives":alternatives,"selectedAlternative":None,"actualLedgerPostings":[],
      "independentReview":{"legal":"not_completed","finance":"not_completed","science":"not_completed","audit":"not_completed"},
      "decision":{"status":"blocked_pending_review","reason":"No current operating baseline, causal response, legal or budget approval."},
      "realWorldActionAllowed":False,
      "limitations":["Timepoint observations are not trips, riders or people.",
       "Hypothetical counts are not derived from historical rounded percentages.",
       "No-effect and perfect-effect endpoints are conditional arithmetic, not confidence intervals or forecast.",
       "No actual funding, recognized expense, staffing or dispatch is inferred.",
       "The integrated mode does not confer extra legal power or change the HRM perimeter."]}
    return {"id":state.identity(body),"proposal":body}
