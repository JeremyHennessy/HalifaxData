"""Reproducible estimate-series benchmark, not an empirically validated forecast.

Every input is re-extracted from the append-only qualified population archive.
Retrospective folds share a revised source vintage. A final holdout is not used
to tune the challenger. Reconstructed later comparisons are not represented as
proof that a prediction was independently timestamped before the observation.
"""
from fractions import Fraction
import json
import re
from government import city_state as state, population_evidence as evidence, statcan_journal as journal, statcan_population as source, cycle

VERSION="public-population-benchmark-v1"
CLASSIFICATION="population_estimate_benchmark_not_current_population_or_validated_forecast"
METHODS=("persistence","mean_increment","latest_increment","linear_least_squares")
HORIZONS=(1,5,10,25)

def require(ok,msg):state.require(ok,msg)
def sha(x):require(type(x) is str and re.fullmatch(r"[0-9a-f]{64}",x),"Exact population evidence identity required")

def forecast(method,values):
    require(method in METHODS and type(values) is list and 2<=len(values)<=5,"Bounded annual model required")
    for v in values:state.integer(v,1,100_000_000)
    n=len(values)
    if method=="persistence":v=Fraction(values[-1])
    elif method=="mean_increment":v=values[-1]+Fraction(values[-1]-values[0],n-1)
    elif method=="latest_increment":v=Fraction(2*values[-1]-values[-2])
    else:
        mean=Fraction(sum(values),n);middle=Fraction(n-1,2)
        slope=sum((i-middle)*(v-mean) for i,v in enumerate(values))/sum((i-middle)**2 for i in range(n))
        v=mean+slope*(n-middle)
    return max(0,round(v))

def capture_inputs(root=state.ROOT):
    checkpoint,files=evidence.load_checkpoint(root)
    qualified=evidence.qualify(checkpoint,files,source.policy(root))
    captures=[]
    for path in sorted(p for p in files if p.startswith("attempts/") and p.endswith("/outcome.json")):
        o=journal.load_json(files,path)
        if o["status"]!="captured_candidate":continue
        c=o["capture"]
        rows=evidence.second_extract(files,c)
        captures.append({"attemptId":o["attemptId"],"reservationId":o["reservationId"],"capturedAt":o["finishedAt"],
                         "sourceReleaseTimeAsReported":c["geography"]["releaseTime"],"rawSha256":c["rawSha256"],
                         "observations":[{k:x[k] for k in ("referenceDate","persons","releaseTimeAsReported")} for x in rows]})
    require(captures and captures[-1]["attemptId"]==qualified["attemptId"],"Latest qualified capture missing")
    require(captures[-1]["observations"]==[{k:x[k] for k in ("referenceDate","persons","releaseTimeAsReported")} for x in qualified["observations"]],"Qualified estimate series mismatch")
    return qualified,captures

def validate_captures(captures):
    require(type(captures) is list and 1<=len(captures)<=journal.MAX_ATTEMPTS,"Bounded capture history required")
    last=0;when=None
    for c in captures:
        cycle.exact_keys(c,("attemptId","reservationId","capturedAt","sourceReleaseTimeAsReported","rawSha256","observations"),"benchmark capture")
        require(type(c["attemptId"]) is str and re.fullmatch(r"[0-9]{6}",c["attemptId"]) and int(c["attemptId"])>last,"Capture order mismatch")
        last=int(c["attemptId"]);sha(c["reservationId"])
        t=journal.timestamp(c["capturedAt"])
        require(when is None or t>when,"Capture chronology mismatch")
        when=t
        require(type(c["sourceReleaseTimeAsReported"]) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?",c["sourceReleaseTimeAsReported"]),"Source release time required")
        require(state.date(c["sourceReleaseTimeAsReported"][:10])<=t.date(),"Capture precedes reported release")
        cycle.exact_keys(c["rawSha256"],source.METHODS,"source hash keys")
        for h in c["rawSha256"].values():sha(h)
        rows=c["observations"];require(type(rows) is list and len(rows)==5,"Five annual estimates required")
        prev=None
        for row in rows:
            cycle.exact_keys(row,("referenceDate","persons","releaseTimeAsReported"),"benchmark observation")
            d=state.date(row["referenceDate"]);state.integer(row["persons"],1,100_000_000)
            require((d.month,d.day)==(7,1) and d<=t.date() and (prev is None or d.year==prev+1),"Annual date continuity mismatch")
            prev=d.year
            rt=row["releaseTimeAsReported"]
            require(type(rt) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?",rt),"Reported observation release time required")
            require(d<=state.date(rt[:10])<=t.date(),"Observation release chronology mismatch")
        require(prev<=9974,"Projection horizon outside calendar range")
    return json.loads(state.canonical(captures))

def evaluate(rows):
    values=[r["persons"] for r in rows]
    scores={}
    for m in METHODS:
        folds=[]
        for i in (2,3):
            predicted=forecast(m,values[:i]);actual=values[i]
            folds.append({"trainingThrough":rows[i-1]["referenceDate"],"targetDate":rows[i]["referenceDate"],
                          "predictedPersons":predicted,"observedEstimatePersons":actual,"absoluteError":abs(predicted-actual)})
        scores[m]={"validationFolds":folds,"absoluteErrorSum":sum(f["absoluteError"] for f in folds)}
    # Final year is excluded from all tuning. Persistence is the conservative
    # fallback unless the tuned challenger strictly beats it on the holdout.
    challenger=min(METHODS,key=lambda m:(scores[m]["absoluteErrorSum"],METHODS.index(m)))
    i=4;actual=values[i]
    baseline=forecast("persistence",values[:i]);candidate=forecast(challenger,values[:i])
    gate=challenger!="persistence" and abs(candidate-actual)<abs(baseline-actual)
    selected=challenger if gate else "persistence"
    return {"methodOrder":list(METHODS),"tuningFoldCount":2,"scores":scores,"tunedMethod":challenger,
            "heldOut":{"trainingThrough":rows[i-1]["referenceDate"],"targetDate":rows[i]["referenceDate"],
                       "observedEstimatePersons":actual,"persistencePrediction":baseline,"persistenceAbsoluteError":abs(baseline-actual),
                       "challengerPrediction":candidate,"challengerAbsoluteError":abs(candidate-actual),
                       "challengerStrictlyBeatsPersistence":gate},"selectedBenchmark":selected,
            "limitedHistoricalGatePassed":gate,"empiricalPredictiveValidityEstablished":False}

def origin(c):
    rows=c["observations"];values=[x["persons"] for x in rows];evaluation=evaluate(rows)
    vintage=state.identity({"sourceReleaseTimeAsReported":c["sourceReleaseTimeAsReported"],"observations":rows})
    year=state.date(rows[-1]["referenceDate"]).year
    body={"vintageId":vintage,"attemptId":c["attemptId"],"capturedAt":c["capturedAt"],
          "trainingThrough":rows[-1]["referenceDate"],"targetDate":f"{year+1:04d}-07-01",
          "selectedBenchmark":evaluation["selectedBenchmark"],"tunedMethod":evaluation["tunedMethod"],
          "persistencePersons":forecast("persistence",values),"challengerPersons":forecast(evaluation["tunedMethod"],values),
          "benchmarkPersons":forecast(evaluation["selectedBenchmark"],values)}
    return {**body,"forecastId":state.identity(body)}

def compute(captures,source_projection_id,journal_head):
    captures=validate_captures(captures);sha(source_projection_id)
    require(type(journal_head) is str and journal.SHA.fullmatch(journal_head),"Exact journal head required")
    seen=set();origins=[]
    for i,c in enumerate(captures):
        prediction=origin(c)
        if prediction["vintageId"] in seen:continue
        seen.add(prediction["vintageId"]);comparison=None
        for later in captures[i+1:]:
            matching=[x for x in later["observations"] if x["referenceDate"]==prediction["targetDate"]]
            if not matching:continue
            observed=matching[0]
            comparison={"attemptId":later["attemptId"],"capturedAt":later["capturedAt"],"observation":observed,
                        "sourceReleaseAfterOrigin":state.date(observed["releaseTimeAsReported"][:10])>journal.timestamp(c["capturedAt"]).date(),
                        "benchmarkAbsoluteError":abs(prediction["benchmarkPersons"]-observed["persons"]),
                        "challengerAbsoluteError":abs(prediction["challengerPersons"]-observed["persons"]),
                        "persistenceAbsoluteError":abs(prediction["persistencePersons"]-observed["persons"]),
                        "independentlyTimestampedBeforeRelease":False}
            break
        origins.append({"forecast":prediction,"firstLaterSourceComparison":comparison})
    latest=captures[-1];rows=latest["observations"];values=[r["persons"] for r in rows]
    # A repeated capture of a previously seen vintage is not a new forecast.
    # Preserve the first acquisition identity, even if that vintage reappears.
    latest_vintage=origin(latest)["vintageId"]
    latest_forecast=next(x["forecast"] for x in origins if x["forecast"]["vintageId"]==latest_vintage)
    increments=[b-a for a,b in zip(values,values[1:])]
    assumptions={"no_change":Fraction(0),"observed_min_increment":Fraction(min(increments)),
                 "observed_mean_increment":Fraction(sum(increments),len(increments)),"observed_max_increment":Fraction(max(increments))}
    year=state.date(rows[-1]["referenceDate"]).year
    sensitivity=[]
    for horizon in HORIZONS:
        sensitivity.append({"horizonYears":horizon,"targetDate":f"{year+horizon:04d}-07-01",
                            "scenarios":{k:max(0,round(values[-1]+horizon*v)) for k,v in assumptions.items()}})
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"sourceProjectionId":source_projection_id,
          "journalHead":journal_head,"geography":{"type":"census subdivision","sgc2021":"1209034","boundaryVintage":2021},
          "availableByDate":journal.timestamp(latest["capturedAt"]).date().isoformat(),"captures":captures,
          "retrospective":evaluate(rows),"latestForecast":latest_forecast,"forecastHistory":origins,
          "laterSourceComparisonCount":sum(x["firstLaterSourceComparison"] is not None for x in origins),
          "independentlyVerifiedProspectiveCount":0,"horizonScenarios":sensitivity,"thirtyDayScenario":None,
          "currentPopulation":None,"districtPopulation":None,"empiricalModelValidated":False,"realWorldActionAllowed":False,
          "limitations":["Revised common-vintage annual estimates: the historical folds are retrospective, not true real-time forecasts.",
                         "Two tuning folds and one final holdout cannot establish general predictive validity.",
                         "The tuned challenger must strictly beat persistence on the held-out year; otherwise persistence is the benchmark.",
                         "Next estimate reference date can precede acquisition; the target is the next reported annual estimate, not a live population.",
                         "Later-source comparisons reconstructed from immutable captures do not themselves prove an independently timestamped prospective forecast.",
                         "Sensitivity scenarios are constant absolute annual increments from the observed series, not probabilities, confidence intervals or forecasts.",
                         "No 30-day estimate, district allocation, service demand or municipal action is inferred."]}
    return {**body,"benchmarkId":state.identity(body)}

def public_projection(root=state.ROOT):
    q,captures=capture_inputs(root)
    return compute(captures,q["projectionId"],q["journalHead"])

def validate_result(result):
    require(type(result) is dict and result.get("schemaVersion")==VERSION and result.get("classification")==CLASSIFICATION,"Population benchmark schema mismatch")
    expected=compute(result["captures"],result["sourceProjectionId"],result["journalHead"])
    require(state.canonical(result)==state.canonical(expected),"Population benchmark semantic replay mismatch")
    return result

def preserve_prior(previous,current):
    # Archived published forecasts cannot be re-written by a later capture.
    validate_result(previous);validate_result(current)
    old=previous["captures"];new=current["captures"]
    require(len(new)>=len(old) and new[:len(old)]==old,"Population benchmark capture prefix changed")
    by_id={x["forecast"]["forecastId"]:x for x in current["forecastHistory"]}
    for row in previous["forecastHistory"]:
        retained=by_id.get(row["forecast"]["forecastId"])
        require(retained is not None and retained["forecast"]==row["forecast"],"Published benchmark forecast changed")
        if row["firstLaterSourceComparison"] is not None:
            require(retained["firstLaterSourceComparison"]==row["firstLaterSourceComparison"],"First later comparison changed")

if __name__=="__main__":print(json.dumps(public_projection(),indent=2))
