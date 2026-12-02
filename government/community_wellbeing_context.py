"""Bounded publisher-reported survey and housing-affordability context, not population estimates."""
import json
from government import city_state as state, population_evidence

PATH="government/evidence/halifax-index-community-2026/transcription.json"
BLOB="040bae7dfe6849572317d70e722b821c0d033e04"
SIZE=3726
KNOWN="2026-12-02"
VERSION="reported-community-wellbeing-context-v1"
CLASSIFICATION="reported_survey_and_affordability_context_not_current_population"
LABELS={"low-life-satisfaction":"Life satisfaction 0–4",
        "high-life-satisfaction":"Life satisfaction 7–10",
        "mean-life-satisfaction":"Mean life satisfaction",
        "average-rent-income-ratio":"Average rent / average after-tax household income"}
EXPECTED=[("low-life-satisfaction",2022,144),("low-life-satisfaction",2023,128),
          ("low-life-satisfaction",2024,221),("low-life-satisfaction",2025,191),
          ("low-life-satisfaction",2026,199),("high-life-satisfaction",2025,628),
          ("high-life-satisfaction",2026,589),("mean-life-satisfaction",2025,66),
          ("mean-life-satisfaction",2026,64),("average-rent-income-ratio",2024,306),
          ("average-rent-income-ratio",2025,314)]
UNITS={"low-life-satisfaction":"percent_of_survey_respondents","high-life-satisfaction":"percent_of_survey_respondents",
       "mean-life-satisfaction":"score_out_of_ten","average-rent-income-ratio":"percent_of_average_after_tax_household_income"}

def transcription(root=state.ROOT):
    raw=population_evidence.read(root,PATH,8192)
    state.require(len(raw)==SIZE and state.git_blob_hash(raw)==BLOB,"Exact community transcription required")
    d=json.loads(raw)
    state.require(raw==state.canonical(d)+b"\n","Noncanonical community transcription")
    state.require(d["schemaVersion"]=="halifax-index-community-context-transcription-v1" and d["observedOn"]==KNOWN
                  and d["editionReleasedOn"]=="2026-06-04" and d["publisher"]=="Halifax Partnership"
                  and d["surveyProvider"]=="MQO Research" and d["originalSourceBytesRetained"] is False
                  and d["originalSourceSha256"] is None and d["broadReuseLicenceEstablished"] is False
                  and d["automatedCollectionAuthorized"] is False and d["independentMeasurementCorroboration"] is False,
                  "Community reporting boundary mismatch")
    state.require([(f["measure"],f["year"],f["tenths"]) for f in d["facts"]]==EXPECTED
                  and all(type(f["tenths"]) is int and f["unit"]==UNITS[f["measure"]] and
                          0<=f["tenths"]<=(100 if f["unit"]=="score_out_of_ten" else 1000) and
                          bool(f["sourceIds"]) and len(f["sourceIds"])==len(set(f["sourceIds"])) and
                          set(f["sourceIds"])<=set(s["id"] for s in d["sources"]) for f in d["facts"]),
                  "Exact community fact scope mismatch")
    return d,state.digest(raw)

def extension(wrapper,*,root=state.ROOT):
    base=state.verify_snapshot(wrapper);cutoff=base["cutoff"]
    state.require(cutoff>=KNOWN and wrapper==state.snapshot(root,cutoff),"Exact snapshot after community evidence availability required")
    d,digest=transcription(root)
    facts=[{**f,"id":d["entityId"]+":"+f["measure"]+":"+str(f["year"]),
            "label":LABELS[f["measure"]],"knownOn":KNOWN} for f in d["facts"]]
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"transcriptionGitBlob":BLOB},"entityId":d["entityId"],"publisher":d["publisher"],
          "surveyProvider":d["surveyProvider"],"geography":d["geography"],"officialGeographicBoundaryVerified":False,
          "facts":facts,"factCount":len(facts),"currentPopulationWellbeing":None,"currentHousingNeed":None,
          "currentHousingAffordability":None,"sampleSizeVerified":False,"confidenceIntervalsVerified":False,
          "source":{"sources":d["sources"],"editionReleaseURL":d["editionReleaseURL"],"editionReleasedOn":d["editionReleasedOn"],
                    "geographyNoteURL":d["geographyNoteURL"],"transcriptionGitBlob":BLOB,"transcriptionSha256":digest,
                    "originalSourceBytesRetained":False,"broadReuseLicenceEstablished":False,"independentMeasurementCorroboration":False},
          "modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False,
          "actualLedgerPostings":[],"decision":{"status":"historical_context_only","actualDecisionAdopted":False,"simulatedDecisionAdopted":False},
          "limitations":d["limitations"]}
    return {"id":state.identity(body),"proposal":body}

def public_projection(root=state.ROOT):
    r=extension(state.snapshot(root,KNOWN),root=root)
    body={"schemaVersion":"public-community-wellbeing-context-v1","record":r,"availableByDate":KNOWN,
          "privateHistoryPublished":False,"persisted":False,"modelAdmissionAllowed":False,"collectionAuthorized":False,"realWorldActionAllowed":False}
    return {**body,"projectionId":state.identity(body)}

def stable_components(root,wrapper):
    if state.verify_snapshot(wrapper)["cutoff"]<KNOWN:return {}
    p=extension(wrapper,root=root)["proposal"]
    context={k:v for k,v in p.items() if k not in ("snapshotId","cutoff","facts","factCount")}
    return {"community:context":state.identity(context),**{"community:fact:"+f["id"]:state.identity(f) for f in p["facts"]}}

def execute(db,cutoff,*,root=state.ROOT):
    wrapper=state.snapshot(root,cutoff);r=extension(wrapper,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    written=state.append(db,"proposal",r,root=root)
    return {"record":r,"created":written["created"],"history":state.check_history(db,root=root)}
