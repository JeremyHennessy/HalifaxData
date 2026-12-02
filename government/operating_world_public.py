"""Exact executed synthetic campaign archive; independently replay each period.

Database head and reopen/idempotence checks are runner evidence, not a private
database export. Only bounded, read-only synthetic outcomes are projected.
"""
from pathlib import Path
import json
from government import city_state as state, operating_world as world, population_evidence, statcan_journal as journal

VERSION="public-executed-government-history-v1"
CLASSIFICATION="executed_bounded_synthetic_history_not_actual_city_or_recurring_cycle"
ARCHIVE_COMMIT="0397907482a6f5a3213512f25984e22403dab39a"
SOURCE_COMMIT="ed5e08339d8ce51cd6532431eb1667b4d520e9ba"
RUN="46889277925"
PINS={
    "manifest.json":("8dfd94a338f2e3fb9a3c1a01a92e08db66d942f2",1341),
    "periods/000001.json":("ad7aaefacd5d411db1af3629821bbda1c5834121",28507),
    "periods/000002.json":("7f83b3016a22e59c713e41e491f43295da29b33a",28792),
    "periods/000003.json":("010199956bc848f2ef561cd5c22872076685b249",28450),
}
def need(ok,message):state.require(ok,message)
def archive(root):
    files={}
    for path,(blob,size) in PINS.items():
        raw=population_evidence.read(root,world.FOLDER+"/"+path,65536)
        need(len(raw)==size and state.git_blob_hash(raw)==blob,"Executed archive byte identity mismatch")
        files[path]=raw
    seen=set()
    for p in (Path(root)/world.FOLDER).rglob("*"):
        need(not p.is_symlink(),"Symlink in executed archive")
        if p.is_file():seen.add(p.relative_to(Path(root)/world.FOLDER).as_posix())
        else:need(p.is_dir(),"Unexpected executed archive entry")
    need(seen==set(PINS),"Unlisted executed archive entry")
    return files

def public_projection(root=state.ROOT):
    files=archive(root);m=json.loads(files["manifest.json"])
    need(world.encode(m)==files["manifest.json"],"Manifest encoding mismatch")
    started=journal.timestamp(m["startedAt"]);finished=journal.timestamp(m["finishedAt"])
    need(m["schemaVersion"]==world.ARCHIVE_VERSION and m["classification"]==CLASSIFICATION
         and m["sourceCommit"]==SOURCE_COMMIT and m["workflowRunId"]==RUN and m["event"]=="push"
         and m["evidenceCutoff"]=="2026-12-02" and started<=finished
         and finished.date().isoformat()==m["evidenceCutoff"]
         and m["localHistoryRecordCount"]==5 and m["localReplayPassed"] is True
         and m["databaseReopenedBetweenPeriods"] is True and m["idempotentDuplicateVerified"] is True
         and m["privateDatabaseExported"] is False and m["actualLedgerPostings"]==[]
         and m["realWorldActionAllowed"] is False and m["empiricalModelValidated"] is False
         and m["scheduledCycleExecutionEstablished"] is False,"Executed manifest boundary mismatch")
    paths=sorted(set(files)-{"manifest.json"})
    need(len(paths)==len(m["periodIds"])==3 and set(m["periodSha256"])==set(paths),"Executed period coverage mismatch")
    prior={};periods=[];configuration=None
    fields=("period","priorPeriodId","cutoff","window","mode","snapshotId","agendaId","contextIds","evidenceCoverage",
            "censusHoldJournalHead","actualEvidenceGates","priorClosingState","openingState","exogenousChanges","closingState",
            "objectives","decision","simulatedBudget","simulatedLedger","resources","programs","audit","reassessAtSimulatedDate","limitations")
    for i,path in enumerate(paths,1):
        raw=files[path];record=json.loads(raw);p=record["proposal"]
        need(world.encode(record)==raw and state.digest(raw)==m["periodSha256"][path]
             and record["id"]==m["periodIds"][i-1]==state.identity(p)
             and p["period"]==i and p["campaignId"]==m["campaignId"] and p["cutoff"]==m["evidenceCutoff"],
             "Executed period binding mismatch")
        wrapper=state.snapshot(root,p["cutoff"])
        need(world.rebuild(wrapper,p,root=root)==record,"Executed period semantic replay mismatch")
        agenda=world.frozen_agenda(wrapper,p["assumptions"]["agenda"],root)
        prior[agenda["id"]]=agenda
        world.require_prior_records(p,prior)
        prior[record["id"]]=record
        if configuration is None:configuration=p["assumptions"]["configuration"]
        need(configuration==p["assumptions"]["configuration"] and state.identity(configuration)==m["campaignId"]
             and p["actualOutcomes"] is None and p["actualLedgerPostings"]==[]
             and p["realWorldActionAllowed"] is False and p["collectionAuthorized"] is False
             and p["empiricalModelValidated"] is False and p["actualEvidenceGates"]["actualPolicyEligible"] is False,
             "Executed period authority boundary mismatch")
        alternatives={}
        for name,a in p["alternatives"].items():
            selection=a["selection"]
            alternatives[name]={**{k:a[k] for k in ("portfoliosEvaluated","eligiblePortfolios","feasibleSelection","selected","rationale")},
                                **{k:selection[k] for k in ("allocatedCents","reservedCents","housingCompletions","weightedAttainment",
                                                          "minimumPositiveNeedAttainmentBp","unservedPositiveNeedDomains")}}
        periods.append({"periodId":record["id"],**{k:p[k] for k in fields},"alternatives":alternatives})
    body={"schemaVersion":VERSION,"classification":CLASSIFICATION,"campaignId":m["campaignId"],"evidenceCutoff":m["evidenceCutoff"],
          "availableByDate":finished.date().isoformat(),"archiveCommit":ARCHIVE_COMMIT,"manifestSha256":state.digest(files["manifest.json"]),
          "execution":{k:m[k] for k in ("sourceCommit","workflowRunId","event","startedAt","finishedAt","recordedLocalHistoryHead","localHistoryRecordCount",
                                         "localReplayPassed","idempotentDuplicateVerified","databaseReopenedBetweenPeriods","privateDatabaseExported")},
          "archiveRetained":True,"periodSemanticReplayPassed":True,"registeredAssumptions":configuration,"periods":periods,
          "actualOutcomes":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,"empiricalModelValidated":False,
          "collectionAuthorized":False,"privateHistoryPublished":False,"scheduledCycleExecutionEstablished":False,
          "limitations":["Executed three-period synthetic experiment, not three elapsed calendar years or actual service delivery.",
                         "Pinned archive and exact period replay verified. Reopening and duplicate checks are recorded execution evidence, not a private database export.",
                         "Public historical projection is read-only. No persistent hosted private database or scheduled cycle is established."]}
    return {**body,"projectionId":state.identity(body)}

if __name__=="__main__":print(json.dumps(public_projection(),indent=2))
