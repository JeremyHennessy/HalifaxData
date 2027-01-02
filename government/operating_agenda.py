"""Evidence-led government operating agenda, not an actual or synthetic policy adoption.

Compose the existing pinned city snapshot and context constructors. A frozen
agenda is replayable in the existing private history. Public projection contains
only bounded historical evidence summaries and non-executing evidence tasks.
"""
import argparse
import datetime as dt
import json
from government import city_state as state, context_extension, population_context, population_evidence, statcan_journal, statcan_population, boc_overnight_evidence, operational_source_status, eccc_climate_hold

VERSION="evidence-operating-agenda-v1"
CLASSIFICATION="evidence_dependency_agenda_not_current_conditions_or_policy"
PUBLIC_VERSION="public-evidence-agenda-timeline-v1"

def need(ok,msg):state.require(ok,msg)

def available_population(root,cutoff):
    _,files=population_evidence.load_checkpoint(root)
    statcan_journal.inspect(files,statcan_population.policy(root))
    candidates=[]
    for path in sorted(p for p in files if p.startswith("attempts/") and p.endswith("/outcome.json")):
        outcome=statcan_journal.load_json(files,path)
        if outcome["status"]=="captured_candidate" and statcan_journal.timestamp(outcome["finishedAt"]).date()<=state.date(cutoff):
            candidates.append(outcome["attemptId"])
    return candidates[-1] if candidates else None

def extension(wrapper, *, population_attempt_id, include_boc, include_labour, include_climate, root=state.ROOT):
    base=state.verify_snapshot(wrapper)
    cutoff=base["cutoff"]
    need(wrapper==state.snapshot(root,cutoff),"Exact accepted snapshot required")
    need(all(type(x) is bool for x in (include_boc,include_labour,include_climate)),"Explicit frozen evidence selection required")
    contexts={"historicalSupplement":context_extension.extension(wrapper,root=root)}
    if population_attempt_id is not None:
        contexts["population"]=population_context.extension(wrapper,attempt_id=population_attempt_id,root=root)
    if include_boc:contexts["nationalRate"]=boc_overnight_evidence.extension(wrapper,root=root)
    held=[]
    for include,loader in ((include_labour,operational_source_status.hold),(include_climate,eccc_climate_hold.hold)):
        if include:
            h=loader(root)
            need(state.date(h["availableByDate"])<=state.date(cutoff),"Held attempt not known at cutoff")
            held.append(h)
    entries=[]
    def item(key,tier,dept,title,classification,summary,action,route,ids=()):
        entries.append({"id":key,"tier":tier,"department":dept,"title":title,"classification":classification,
                        "summary":summary,"nextAction":action,"route":route,"evidenceIds":list(ids),
                        "currentSeverity":None,"actualAffectedPersons":None,"estimatedPolicyEffect":None,
                        "policyAdoption":"not_evaluated","realWorldActionAllowed":False})
    # These are evidence dependencies, not estimates of civic urgency. A
    # missing observation must never become a zero or a confirmed problem.
    need(base["currentFinancialPosition"] is None and base["currentPopulation"] is None,"Current state contract changed")
    item("finance-baseline",1,"treasury","Establish the current audited fiscal baseline","required_evidence_gap",
         "Current audited financial position and available appropriations are unestablished.",
         "Qualify comparable approved budget, audited accounts, debt, reserves and financial perimeters.","money")
    item("housing-baseline",1,"planning","Establish housing supply, need and affordability","required_evidence_gap",
         "No qualified current housing stock, household need, affordability or delivery baseline.",
         "Qualify housing starts, completions, stock, rents, household need and servicing capacity; then evaluate constrained interventions.","territory")
    need(all(d["geometry"] is None for d in base["districts"]),"District qualification contract changed")
    item("district-baseline",1,"governance","Establish official district geography","required_evidence_gap",
         "Official boundary geometry, effective dates and district assignments are unestablished.",
         "Qualify official boundaries and identifiers before district allocation or comparisons.","territory")
    facts={f["id"]:f for f in base["facts"]}
    for issue in base["issues"]:
        refs=issue["evidenceIds"];need(all(x in facts for x in refs),"Historical issue missing exact fact")
        key=issue["id"]
        if key=="transit-historical-reliability-gap":
            actual,target=(int(facts[x]["rawValue"]) for x in refs)
            need(target-actual==issue["gapPercentagePoints"],"Transit comparison mismatch")
            item(key,2,"mobility","Transit reliability follow-up","derived_historical_comparison",
                 f"{actual}% / {target}% reported annual result / target; {target-actual} percentage-point historical gap. Current performance unknown.",
                 issue["nextAction"],"evidence/transit",refs)
        elif key=="facility-assessment-evidence-gap":
            count=int(facts[refs[0]]["rawValue"])
            item(key,2,"works","Facility assessment follow-up","historical_review_question",
                 f"{count} buildings in the reported never-assessed historical group; current status and observation date unknown.",
                 issue["nextAction"],"evidence/facilities",refs)
        elif key.startswith("capital-documentation-"):
            f=facts[refs[0]]
            item(key,2,"treasury","Capital workplan documentation follow-up","historical_review_question",
                 f"{f['rawValue']} of {f['sourceLocator']['denominator']} sampled workplans in the historical documentation test; no citywide extrapolation.",
                 issue["nextAction"],"evidence/capital-sample",refs)
        else:raise ValueError("Unmapped retained issue: "+key)
    if "population" in contexts:
        p=contexts["population"]["proposal"];rows=p["facts"]
        first,last=rows[0],rows[-1]
        item("population-housing-context",2,"planning","Reassess housing and service evidence against demographic history",
             "qualified_historical_estimate_context",
             f"{last['value']-first['value']:,} additional estimated persons from {first['observationDate']} to {last['observationDate']} in the 2021-boundary Halifax census subdivision; not a current population or household count.",
             "Qualify comparable household formation, housing stock and service evidence; do not convert the population change directly into a housing shortage.",
             "territory",[first["id"],last["id"]])
    if "nationalRate" in contexts:
        b=contexts["nationalRate"]["proposal"];first,last=b["facts"][0],b["facts"][-1]
        item("monetary-context",3,"treasury","Review financing sensitivity using historical national context",
             "qualified_historical_national_context",
             f"Bank of Canada overnight target: {first['valueAsReported']}% on {first['observationDate']} and {last['valueAsReported']}% on {last['observationDate']}; not HRM borrowing costs.",
             "Qualify municipal debt terms and financing assumptions before linking national rate scenarios to municipal projections.",
             "money",[first["id"],last["id"]])
    for h in held:
        item("held-"+h["sourceId"],3,"science","Resolve retained source qualification hold",
             "retained_source_hold",f"{h['sourceId']}: {h['sourceRequests']} retained request; {h['observationsAdmitted']} admitted observations. Precise failure cause unestablished.",
             h["nextAction"],"assurance",[h["journalHead"]])
    entries.sort(key=lambda x:(x["tier"],x["id"]))
    need(len({x["id"] for x in entries})==len(entries),"Duplicate agenda identity")
    summary={"baseHistoricalFactCount":len(base["facts"]),
             "supplementalHistoricalFactCount":len(contexts["historicalSupplement"]["proposal"]["facts"]),
             "populationEstimateCount":len(contexts["population"]["proposal"]["facts"]) if "population" in contexts else 0,
             "nationalRateObservationCount":len(contexts["nationalRate"]["proposal"]["facts"]) if "nationalRate" in contexts else 0,
             "retainedHoldCount":len(held)}
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"populationAttemptId":population_attempt_id,"includeBoc":include_boc,"includeLabour":include_labour,"includeClimate":include_climate},
          "contextIds":{k:v["id"] for k,v in contexts.items()},"evidenceCoverage":summary,"entries":entries,
          "decision":{"status":"evidence_agenda_only","simulatedDecisionAdopted":False,"actualDecisionAdopted":False,"routineHumanReviewRequired":False,
                      "reason":"This agenda identifies evidence dependencies and historical follow-up; it does not establish present need, costs or feasible policy outcomes."},
          "selectedAlternative":None,"currentFinancialPosition":None,"currentHousingNeed":None,"currentPopulation":None,
          "actualLedgerPostings":[],"actualLedgerBalances":{k:None for k in state.PERIMETERS},"realWorldActionAllowed":False,
          "collectionAuthorized":False,"publicationAllowed":False,
          "limits":["Rank tiers express evidence dependency order, not civic severity or budget priority.",
                    "Explicit context selection preserves the old agenda if later captures are added; a count of zero means no selected records, not a zero city value.",
                    "Historical review questions are not current incidents. No actual or synthetic policy is adopted by this agenda."]}
    return {"id":state.identity(body),"proposal":body}

def at_cutoff(root,cutoff):
    wrapper=state.snapshot(root,cutoff)
    macro=boc_overnight_evidence.public_projection(root)
    labour=operational_source_status.hold(root);climate=eccc_climate_hold.hold(root)
    return wrapper,extension(wrapper,population_attempt_id=available_population(root,cutoff),
                             include_boc=macro["availableByDate"]<=cutoff,include_labour=labour["availableByDate"]<=cutoff,
                             include_climate=climate["availableByDate"]<=cutoff,root=root)

def public_projection(root=state.ROOT):
    # Emit only the distinct calendar checkpoints at which retained evidence
    # can become available. No wall-clock dates or imaginary recurring runs.
    dates={(state.date(pin[4])+dt.timedelta(days=1)).isoformat() for pin in state.PINS.values()}
    dates.update((state.date(pin[4])+dt.timedelta(days=1)).isoformat() for pin in context_extension.PINS.values())
    _,files=population_evidence.load_checkpoint(root)
    statcan_journal.inspect(files,statcan_population.policy(root))
    for path in sorted(p for p in files if p.startswith("attempts/") and p.endswith("/outcome.json")):
        o=statcan_journal.load_json(files,path)
        if o["status"]=="captured_candidate":dates.add(statcan_journal.timestamp(o["finishedAt"]).date().isoformat())
    dates.update([boc_overnight_evidence.public_projection(root)["availableByDate"],operational_source_status.hold(root)["availableByDate"],
                  eccc_climate_hold.hold(root)["availableByDate"]])
    need(0<len(dates)<=128,"Agenda timeline exceeds bounded projection")
    checkpoints=[]
    for cutoff in sorted(dates):
        _,a=at_cutoff(root,cutoff);p=a["proposal"]
        checkpoints.append({"agendaId":a["id"],**{k:p[k] for k in ("snapshotId","cutoff","contextIds","evidenceCoverage","entries","decision")}})
    body={"schemaVersion":PUBLIC_VERSION,"classification":CLASSIFICATION,"checkpoints":checkpoints,
          "actualLedgerPostings":[],"realWorldActionAllowed":False,"collectionAuthorized":False,"privateHistoryPublished":False,
          "scheduledCycleExecutionEstablished":False,"persisted":False}
    return {**body,"projectionId":state.identity(body)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff",required=True)
    parser.add_argument("--db",help="Explicit private SQLite path outside checkout; omit for read-only agenda")
    args=parser.parse_args()
    wrapper,agenda=at_cutoff(state.ROOT,args.cutoff)
    result={"agenda":agenda,"persisted":False}
    if args.db:
        db=state.connect(args.db)
        try:
            state.append(db,"snapshot",wrapper);result["record"]=state.append(db,"proposal",agenda)
            result["persisted"]=True
        finally:db.close()
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
