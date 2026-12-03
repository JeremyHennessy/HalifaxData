"""Incremental, durable synthetic government implementation on the existing city state.

A finite, explicitly simulated calendar is advanced one period at a time.
Actual evidence and the government agenda are frozen per decision; they are
not converted into unqualified costs, demand or causal predictions.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
from government import city_state as state, autonomous_simulation as core, citywide_policy as city, citywide_trajectory as trajectory, longitudinal_simulation as long, operating_agenda, census_housing_hold, cycle
from government.simulation_receipts import git

VERSION="incremental-government-period-v1"
CLASSIFICATION="implemented_synthetic_government_period_not_actual_city_outcome"
CONFIG_VERSION="registered-incremental-government-experiment-v1"
ARCHIVE_VERSION="executed-synthetic-government-history-v1"
FOLDER="government/evidence/operating-world-20261202"
BRANCH="refs/heads/government/dec2-persistent-world"
MAX_PERIODS=5
def need(ok,msg):state.require(ok,msg)
def canonical(v):return state.canonical(v)
def encode(v):return canonical(v)+b"\n"

def registered_config(root=state.ROOT):
    p=core.profile(root)
    p["cutoff"]="2026-12-02"
    p["window"]={"startInclusive":"2026-12-03","endExclusive":"2027-12-03"}
    t=trajectory.profile(root);t["periods"]=3
    return {"schemaVersion":CONFIG_VERSION,"classification":"explicit_synthetic_experiment_parameters",
            "experimentName":"December 2 persistent government experiment","mode":"realistic","rule":"balanced",
            "coreProfile":p,"citywideProfile":city.profile(root),"transitionProfile":t}

def configuration(raw,root=state.ROOT,*,max_periods=MAX_PERIODS):
    p=cycle.exact_keys(raw,("schemaVersion","classification","experimentName","mode","rule","coreProfile","citywideProfile","transitionProfile"),"operating-world configuration")
    need(p["schemaVersion"]==CONFIG_VERSION and p["classification"]=="explicit_synthetic_experiment_parameters"
         and p["experimentName"]=="December 2 persistent government experiment" and p["mode"] in city.MODES
         and p["rule"] in ("balanced","weighted"),"Explicit bounded synthetic experiment required")
    cp=core.validate(p["coreProfile"]);c=city.validate_profile(p["citywideProfile"])
    need(cp["mode"]==p["mode"],"Mode identity mismatch")
    initial=state.snapshot(root,cp["cutoff"])
    opened=long.initial_state([("snapshot",initial)],cp)
    city.validated_core(cp,opened)
    base={"profile":c,"coreProfile":cp,"initialCoreState":opened}
    t=trajectory.validate_settings(p["transitionProfile"],base)
    state.integer(t["periods"],1,max_periods)
    cfg=json.loads(canonical({**p,"coreProfile":cp,"citywideProfile":c,"transitionProfile":t}))
    return cfg,base,t

def window(cfg,period):
    start=state.date(cfg["coreProfile"]["window"]["startInclusive"])
    for _ in range(period-1):start=long.annual_end(start)
    return start,long.annual_end(start)

def frozen_agenda(wrapper,a,root):
    cycle.exact_keys(a,("populationAttemptId","includeBoc","includeLabour","includeClimate"),"frozen agenda assumptions")
    return operating_agenda.extension(wrapper,population_attempt_id=a["populationAttemptId"],include_boc=a["includeBoc"],
                                      include_labour=a["includeLabour"],include_climate=a["includeClimate"],root=root)

def stock(previous,base):
    cycle.exact_keys(previous,("core","supplemental"),"previous modeled state")
    c=cycle.exact_keys(previous["core"],("facilityRemaining","transitOnTime","housingEligible"),"previous core state")
    state.integer(c["facilityRemaining"],0,base["initialCoreState"]["facilityRemaining"])
    state.integer(c["transitOnTime"],0,base["coreProfile"]["mobility"]["observations"])
    state.integer(c["housingEligible"],0,1_000_000)
    for n in cycle.exact_keys(previous["supplemental"],city.EXTRA,"previous supplemental state").values():
        state.integer(n,0,1_000_000)
    return json.loads(canonical(previous))

def evaluate(wrapper,*,config,agenda_assumptions,include_census_hold,period,previous_id,previous_closing,root=state.ROOT,max_periods=MAX_PERIODS):
    s=state.verify_snapshot(wrapper)
    need(wrapper==state.snapshot(root,s["cutoff"]),"Exact snapshot required")
    cfg,base,t=configuration(config,root,max_periods=max_periods)
    period=state.integer(period,1,t["periods"])
    start,end=window(cfg,period)
    need(state.date(cfg["coreProfile"]["cutoff"])<=state.date(s["cutoff"])<start,"Evidence must precede simulated period")
    agenda=frozen_agenda(wrapper,agenda_assumptions,root)
    need(type(include_census_hold) is bool,"Explicit frozen hold selection required")
    held=None
    if include_census_hold:
        held=census_housing_hold.hold(root)
        need(state.date(held["availableByDate"])<=state.date(s["cutoff"]),"Census hold not known at cutoff")
    initial=trajectory.opening(base)
    if period==1:
        need(previous_id is None and previous_closing is None and s["cutoff"]==cfg["coreProfile"]["cutoff"],"First period requires registered genesis")
        prior=initial
    else:
        need(type(previous_id) is str and len(previous_id)==64 and all(x in "0123456789abcdef" for x in previous_id),"Exact prior period required")
        prior=stock(previous_closing,base)
    opened,changes=trajectory.advance(prior,t,period)
    stock(opened,base)
    evaluated={k:trajectory.search(base,opened,cfg["mode"],k) for k in ("weighted","balanced","no_program")}
    chosen=evaluated[cfg["rule"]];sel=chosen["selection"]
    rows={x["domain"]:x for x in sel["selected"]}
    p=base["profile"];c=base["coreProfile"]
    need(tuple(rows)==city.DOMAINS and all(evaluated[k]["evaluated"]==3**len(city.DOMAINS) for k in ("weighted","balanced")),"Incomplete policy comparison")
    need(0<=sel["allocatedCents"]<=sel["reservedCents"]<=p["budgetCents"],"Annual budget bound")
    need(sum(x["reservedCents"] for x in rows.values())==sel["reservedCents"] and sum(x["allocatedCents"] for x in rows.values())==sel["allocatedCents"],"Budget detail conservation")
    for k in city.POOLS:
        n=sum(x["resourceDemands"][k] or 0 for x in rows.values())
        need(n==sel["resources"][k] and (n==0 or p["resourceCapacities"][k] is not None and n<=p["resourceCapacities"][k]),"Shared resource conservation")
    if chosen["adopted"]:need(all(x["eligible"] for x in rows.values()),"Ineligible implementation")
    else:need(sel["allocatedCents"]==sel["reservedCents"]==0 and all(x["completed"]==0 for x in rows.values()),"Deferred implementation")
    closed={"core":{"facilityRemaining":opened["core"]["facilityRemaining"]-rows["works"]["completed"],
                    "transitOnTime":opened["core"]["transitOnTime"]+rows["mobility"]["completed"],
                    "housingEligible":opened["core"]["housingEligible"]-rows["planning"]["completed"]},
            "supplemental":{d:opened["supplemental"][d]-rows[d]["completed"] for d in city.EXTRA}}
    stock(closed,base)
    need(all(0<=closed["supplemental"][d]<=opened["supplemental"][d] for d in city.EXTRA) and
         0<=closed["core"]["facilityRemaining"]<=opened["core"]["facilityRemaining"] and
         0<=closed["core"]["housingEligible"]<=opened["core"]["housingEligible"] and
         opened["core"]["transitOnTime"]<=closed["core"]["transitOnTime"]<=c["mobility"]["observations"],"Stock conservation")
    ledger=[{"world":"simulation","perimeter":"hrm_experimental_envelope","currency":"CAD","stage":"modeled_allocation","domain":d,
             "debit":"simulated_program_allocation","credit":"simulated_available_capacity","cents":x["allocatedCents"]}
            for d,x in rows.items() if x["allocatedCents"]]
    need(sum(x["cents"] for x in ledger)==sel["allocatedCents"],"Ledger allocation mismatch")
    alternatives={}
    for name,x in evaluated.items():
        q=x["selection"]
        alternatives[name]={"portfoliosEvaluated":x["evaluated"],"eligiblePortfolios":x["eligible"],"feasibleSelection":x["adopted"],
          "selection":q,"selected":name==cfg["rule"],
          "rationale":"Declared experiment objective selected." if name==cfg["rule"] else
            "No additional programme comparator; not selected by the declared objective." if name=="no_program" else
            "Alternative objective retained for comparison; not the registered policy rule."}
    adoption=bool(chosen["adopted"] and sel["allocatedCents"]>0)
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":s["cutoff"],"mode":cfg["mode"],
          "assumptions":{"configuration":cfg,"agenda":agenda_assumptions,"includeCensusHold":include_census_hold,
                         "period":period,"previousRecordId":previous_id,"previousClosingState":previous_closing},
          "campaignId":state.identity(cfg),"period":period,"priorPeriodId":previous_id,
          "window":{"startInclusive":start.isoformat(),"endExclusive":end.isoformat(),"calendar":"simulated_not_elapsed_real_time"},
          "agendaId":agenda["id"],"contextIds":agenda["proposal"]["contextIds"],"evidenceCoverage":agenda["proposal"]["evidenceCoverage"],
          "censusHoldJournalHead":held["journalHead"] if held else None,
          "actualEvidenceGates":{"currentFinancialPosition":None,"currentHousingNeed":None,"currentDistrictGeometry":None,
                                 "actualPolicyEligible":False,"reason":"Required actual baselines and authority are unestablished."},
          "priorClosingState":prior,"openingState":opened,"exogenousChanges":changes,"closingState":closed,
          "objectives":{"rule":cfg["rule"],"weights":p["weights"],"interpretation":"within-program attainment proxy; not actual welfare or geographic fairness"},
          "alternatives":alternatives,
          "decision":{"status":"simulated_implemented" if adoption else "simulated_no_additional_allocation",
                      "simulatedDecisionAdopted":adoption,"actualDecisionAdopted":False,"routineHumanReviewRequired":False,
                      "method":"deterministic exhaustive synthetic policy evaluation; not a real council vote"},
          "simulatedBudget":{"annualEnvelopeCents":p["budgetCents"],"reservedCents":sel["reservedCents"],"allocatedCents":sel["allocatedCents"],
                             "unassignedCents":p["budgetCents"]-sel["reservedCents"],"unallocatedReservedCents":sel["reservedCents"]-sel["allocatedCents"]},
          "simulatedLedger":ledger,"resources":{k:{"capacity":p["resourceCapacities"][k],"demand":sel["resources"][k]} for k in city.POOLS},
          "programs":{d:{**x,"unit":city.UNITS[d],"scope":city.SCOPES[d]} for d,x in rows.items()},
          "audit":{"exactSnapshotReproduced":True,"frozenAgendaReproduced":True,"budgetAndResourceConservation":True,"stockConservation":True,
                   "externalIndependentReviewClaimed":False,"modelVersions":[core.VERSION,city.VERSION,trajectory.VERSION]},
          "reassessAtSimulatedDate":end.isoformat(),"actualOutcomes":None,"actualLedgerPostings":[],
          "actualLedgerBalances":{k:None for k in state.PERIMETERS},"realWorldActionAllowed":False,"empiricalModelValidated":False,
          "collectionAuthorized":False,"publicationAllowed":False,"selectedAlternative":None,
          "limitations":["A bounded explicit synthetic experiment. Actual evidence informs the agenda but does not calibrate these program inputs.",
                         "All costs, capacities, entrants and realization rates are the registered experimental assumptions. Outcomes are not delivered services.",
                         "The annual envelope renews without carryover; no actual HRM or utility expenditure or fiscal position is inferred.",
                         "Each period begins from its recorded predecessor; simulated time is not real elapsed time or proof of scheduled operation."]}
    return {"id":state.identity(body),"proposal":body}

def rebuild(wrapper,p,*,root=state.ROOT):
    a=p["assumptions"]
    return evaluate(wrapper,config=a["configuration"],agenda_assumptions=a["agenda"],include_census_hold=a["includeCensusHold"],
                    period=a["period"],previous_id=a["previousRecordId"],previous_closing=a["previousClosingState"],root=root)

def require_prior_records(p,prior):
    if p["schemaVersion"]!=VERSION:return
    a=prior.get(p["agendaId"])
    need(a is not None and a["proposal"]["schemaVersion"]==operating_agenda.VERSION and a["proposal"]["snapshotId"]==p["snapshotId"]
         and a["proposal"]["contextIds"]==p["contextIds"],"Exact frozen agenda must precede implementation")
    rid=state.identity(p)
    previous=[x for x in prior.values() if x["proposal"]["schemaVersion"]==VERSION and x["proposal"]["campaignId"]==p["campaignId"]]
    if p["period"]>1:
        parent=prior.get(p["priorPeriodId"])
        need(parent is not None and parent["proposal"]["schemaVersion"]==VERSION and parent["proposal"]["campaignId"]==p["campaignId"]
             and parent["proposal"]["period"]==p["period"]-1 and parent["proposal"]["closingState"]==p["priorClosingState"]==p["assumptions"]["previousClosingState"]
             and parent["proposal"]["window"]["endExclusive"]==p["window"]["startInclusive"] and parent["proposal"]["cutoff"]<=p["cutoff"],"Exact predecessor state required")
    else:need(p["priorPeriodId"] is None,"Unexpected genesis predecessor")
    if rid not in prior:
        need(len(previous)==p["period"]-1 and sorted(x["proposal"]["period"] for x in previous)==list(range(1,p["period"])),"Noncontiguous or conflicting campaign period")

def execute(db,config,cutoff,period,*,root=state.ROOT):
    cfg,_,t=configuration(config,root);state.integer(period,1,t["periods"])
    history=state.check_history(db,root=root)
    prior={r:json.loads(b) for r,b in db.execute("SELECT record_id,body FROM records WHERE kind='proposal'")}
    records=[x for x in prior.values() if x["proposal"]["schemaVersion"]==VERSION and x["proposal"]["campaignId"]==state.identity(cfg)]
    existing=[x for x in records if x["proposal"]["period"]==period]
    if existing:
        need(len(existing)==1 and existing[0]["proposal"]["cutoff"]==cutoff,"Existing period cannot be rewritten")
        return {"record":existing[0],"created":False,"history":history}
    parents=[x for x in records if x["proposal"]["period"]==period-1]
    need((period==1 and not records) or (period>1 and len(parents)==1 and len(records)==period-1),"Advance exactly one contiguous period")
    parent=parents[0] if parents else None
    wrapper,agenda=operating_agenda.at_cutoff(root,cutoff)
    a=agenda["proposal"]["assumptions"]
    obj=evaluate(wrapper,config=cfg,agenda_assumptions=a,include_census_hold=census_housing_hold.hold(root)["availableByDate"]<=cutoff,
                 period=period,previous_id=parent["id"] if parent else None,previous_closing=parent["proposal"]["closingState"] if parent else None,root=root)
    state.append(db,"snapshot",wrapper,root=root);state.append(db,"proposal",agenda,root=root)
    written=state.append(db,"proposal",obj,root=root)
    checked=state.check_history(db,root=root)
    need(written["id"]==obj["id"] and any(x["id"]==obj["id"] for x in checked["records"]),"Implementation was not retained")
    return {"record":obj,"created":written["created"],"history":checked}

def execute_campaign(root=state.ROOT):
    """Actually write and replay each separate period, then return a public-safe archive."""
    cfg=registered_config(root);cutoff=cfg["coreProfile"]["cutoff"]
    started=dt.datetime.now(dt.timezone.utc).isoformat()
    period_files={};ids=[]
    with tempfile.TemporaryDirectory(prefix="halifaxdata-private-operating-world-") as tmp:
        dbpath=Path(tmp)/"state.sqlite"
        for period in range(1,cfg["transitionProfile"]["periods"]+1):
            db=state.connect(dbpath,root=root)
            try:
                x=execute(db,cfg,cutoff,period,root=root);need(x["created"],"Expected new simulated period")
                a=x["record"];ids.append(a["id"]);period_files[f"periods/{period:06d}.json"]=encode(a)
            finally:db.close()
        db=state.connect(dbpath,root=root)
        try:
            replay=state.check_history(db,root=root)
            again=execute(db,cfg,cutoff,cfg["transitionProfile"]["periods"],root=root)
            need(not again["created"] and again["history"]==replay,"Duplicate period changed history")
            need(replay["recordCount"]==2+len(ids),"Unexpected private history count")
        finally:db.close()
    finished=dt.datetime.now(dt.timezone.utc).isoformat()
    source=git(root,"rev-parse","HEAD").decode().strip()
    manifest={"schemaVersion":ARCHIVE_VERSION,"classification":"executed_bounded_synthetic_history_not_actual_city_or_recurring_cycle",
              "campaignId":state.identity(cfg),"sourceCommit":source,"workflowRunId":os.environ.get("GITHUB_RUN_ID"),
              "event":os.environ.get("GITHUB_EVENT_NAME"),"startedAt":started,"finishedAt":finished,"evidenceCutoff":cutoff,
              "periodIds":ids,"periodSha256":{path:state.digest(raw) for path,raw in period_files.items()},
              "recordedLocalHistoryHead":replay["head"],"localHistoryRecordCount":replay["recordCount"],
              "localReplayPassed":True,"idempotentDuplicateVerified":True,"databaseReopenedBetweenPeriods":True,
              "privateDatabaseExported":False,"actualLedgerPostings":[],"realWorldActionAllowed":False,
              "empiricalModelValidated":False,"scheduledCycleExecutionEstablished":False}
    return {"manifest.json":encode(manifest),**period_files}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-registered-campaign",action="store_true")
    parser.add_argument("--db")
    parser.add_argument("--period",type=int)
    parser.add_argument("--cutoff")
    args=parser.parse_args()
    if args.write_registered_campaign:
        need(not args.db and args.period is None and args.cutoff is None,"Use isolated registered campaign only")
        commit=git(state.ROOT,"rev-parse","HEAD").decode().strip()
        need(os.environ.get("GITHUB_REPOSITORY")=="JeremyHennessy/HalifaxData" and os.environ.get("GITHUB_EVENT_NAME")=="push"
             and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("GITHUB_SHA")==commit,"Exact isolated campaign workflow required")
        need(git(state.ROOT,"status","--porcelain","--untracked-files=normal")==b"","Clean checkout required")
        folder=state.ROOT/FOLDER;need(not folder.exists(),"Never overwrite existing campaign archive")
        archive=execute_campaign()
        for name,raw in archive.items():
            p=folder/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        print(archive["manifest.json"].decode())
    else:
        need(args.db and args.period is not None and args.cutoff,"Explicit local database, period and evidence cutoff required")
        db=state.connect(args.db)
        try:print(json.dumps(execute(db,registered_config(),args.cutoff,args.period),indent=2))
        finally:db.close()
if __name__=="__main__":main()
