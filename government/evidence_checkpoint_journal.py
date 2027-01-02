"""Append-only, offline evidence check-ins for the existing government state.

These are execution receipts, not policy decisions or new source acquisitions.
The dedicated branch stores only public-safe hashes, counts and source receipt
identities. A missing journal is an error, never authority to reset history.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import tempfile
from government import city_state as state, evidence_cycle, operating_agenda, operational_source_status, reported_entity_context, housing_spa_context, budget_approval_context, community_wellbeing_context, homelessness_count_context, supportive_housing_context, planning_requirements_context, development_pipeline_context, planning_decision_review, building_permit_context, housing_construction_context, housing_transit_access_context, labour_market_context, utility_rate_context, development_value_context, price_index_context
from government import council_grade_checkpoint
from government.simulation_receipts import git
from government.statcan_journal import timestamp

REF="refs/heads/operations/evidence-checkpoints-v1"
VERSION="retained-evidence-checkpoint-execution-v1"
VERSION_V2="retained-evidence-checkpoint-execution-v2"
SCOPE={"schemaVersion":"retained-evidence-checkpoint-journal-v1",
       "classification":"offline_evidence_operations_no_policy_or_acquisition",
       "repository":"JeremyHennessy/HalifaxData","ref":REF,
       "sourceRequestsAuthorized":False,"actualGovernmentActionAuthorized":False,
       "privateHistoryPublicationAuthorized":False}
EVENTS=("push","schedule","workflow_dispatch")
SHA=re.compile(r"^[0-9a-f]{40}$")
HEX=re.compile(r"^[0-9a-f]{64}$")
RUN=re.compile(r"^[1-9][0-9]{0,19}$")
SOURCE=re.compile(r"^[a-z0-9][a-z0-9-]{0,100}$")
MAX_RECORDS=4096
MAX_FILE=16384
MAX_TOTAL=64*1024*1024
def need(ok,msg):state.require(ok,msg)
def encode(x):return state.canonical(x)+b"\n"
def digest(x):return state.identity(x)

def housing_components(root, wrapper):
    """Hash the admitted housing facts and their stable source/limits, not the cutoff wrapper."""
    if state.verify_snapshot(wrapper)["cutoff"] < housing_spa_context.KNOWN:
        return {}
    p=housing_spa_context.extension(wrapper,root=root)["proposal"]
    context={k:p[k] for k in ("classification","entityId","authorityPerimeter","geography","publisher","source",
                              "combinedStageReporting","currentHousingStock","currentHousingNeed","completedUnitsAlone",
                              "modelAdmissionAllowed","collectionAuthorized","realWorldActionAllowed","limitations")}
    result={"housing-spa:context":digest(context)}
    for fact in p["facts"]:
        key="housing-spa:fact:"+fact["id"]
        need(key not in result,"Duplicate housing fact component")
        result[key]=digest(fact)
    need(len(result)==p["factCount"]+1,"Housing checkpoint component count mismatch")
    return result

def budget_approval_components(root, wrapper):
    """Bind bounded historical facts without changing the frozen agenda or ledger."""
    if state.verify_snapshot(wrapper)["cutoff"] < budget_approval_context.KNOWN:
        return {}
    p=budget_approval_context.extension(wrapper,root=root)["proposal"]
    context={k:p[k] for k in ("classification","entityId","authorityPerimeter","fiscalLabel","decisionDate","stage",
                              "source","currencyCode","sourceCurrencySymbol","exactLegalResolutionVerified",
                              "currentAmendedBudget","actualExpenditure","currentFinancialPosition",
                              "modelAdmissionAllowed","collectionAuthorized","realWorldActionAllowed","limitations")}
    result={"budget-approval:context":digest(context)}
    for fact in p["facts"]:
        key="budget-approval:fact:"+fact["id"]
        need(key not in result,"Duplicate budget approval fact component")
        result[key]=digest(fact)
    need(len(result)==p["factCount"]+1,"Budget approval component count mismatch")
    return result

def checkpoint(root, observed_at):
    """Reuse frozen evidence and agenda components, not a second city model."""
    observed=timestamp(observed_at);cutoff=observed.date().isoformat()
    wrapper,a=operating_agenda.at_cutoff(root,cutoff)
    c=evidence_cycle.components(wrapper,a,root=root)
    facts={k:v for k,v in c.items() if not k.startswith("agenda:")}
    agenda={k:v for k,v in c.items() if k.startswith("agenda:")}
    # Date-sensitive derived review tasks, not added source observations or a rewrite of the v1 agenda.
    for key,value in planning_decision_review.stable_components(root,cutoff).items():
        need(key not in agenda,"Duplicate planning review task component")
        agenda[key]=value
    # Add the explicit historical entity context without changing any v1
    # snapshot, frozen agenda, or local evidence-cycle replay contract.
    reported=reported_entity_context.stable_components(root,cutoff)
    for key,rows in reported.items():
        for row in rows:
            identity="reported:"+key+":"+row["id"]
            need(identity not in facts,"Duplicate reported context component")
            facts[identity]=digest(row)
    for key,value in housing_components(root,wrapper).items():
        need(key not in facts,"Duplicate housing checkpoint component")
        facts[key]=value
    for key,value in budget_approval_components(root,wrapper).items():
        need(key not in facts,"Duplicate budget approval checkpoint component")
        facts[key]=value
    for key,value in community_wellbeing_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate community checkpoint component")
        facts[key]=value
    for key,value in homelessness_count_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate homelessness count component")
        facts[key]=value
    for key,value in supportive_housing_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate supportive housing component")
        facts[key]=value
    for key,value in planning_requirements_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate planning requirements component")
        facts[key]=value
    for key,value in development_pipeline_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate development pipeline component")
        facts[key]=value
    for key,value in price_index_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate price-index component")
        facts[key]=value
    for key,value in development_value_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate development value component")
        facts[key]=value
    for key,value in utility_rate_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate utility charge component")
        facts[key]=value
    for key,value in labour_market_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate labour market component")
        facts[key]=value
    for key,value in housing_transit_access_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate housing-transit component")
        facts[key]=value
    for key,value in housing_construction_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate housing construction component")
        facts[key]=value
    for key,value in building_permit_context.stable_components(root,wrapper).items():
        need(key not in facts,"Duplicate permit component")
        facts[key]=value
    # Register bounded council-grade research packets, never model-facing inputs.
    for key,value in council_grade_checkpoint.stable_components(root,observed_at).items():
        need(key not in facts,"Duplicate council-grade checkpoint component")
        facts[key]=value
    report=operational_source_status.report(root)
    need(report["sourceRequestsDuringReport"]==0 and report["unrestrictedCollectionAuthorized"] is False
         and report["realWorldActionAllowed"] is False and report["actualLedgerPostings"]==[],
         "Unsafe source report")
    scopes=[]
    for q in report["qualifiedSources"]+report["heldSources"]:
        if q["availableByDate"]>cutoff:continue
        if "registrationNotBefore" in q and timestamp(q["registrationNotBefore"])>observed:continue
        need(timestamp(q["finishedAt"])<=observed,"Same-day future source receipt")
        scopes.append({k:q[k] for k in ("sourceId","journalHead","attemptId","status","observationsAdmitted","availableByDate")})
    scopes.sort(key=lambda q:q["sourceId"])
    later=council_grade_checkpoint.restrictions_at(report["laterResearchRestrictions"],observed_at)
    source_status={"scopes":scopes,"legacyRestrictionURLCount":report["inventory"]["retainedRestrictionURLCount"],
                   "laterResearchRestrictionCount":len(later),"laterResearchRestrictionsIdentity":digest(later)}
    return {"snapshotId":wrapper["id"],"agendaId":a["id"],
            "reportedContextIdentity":digest(reported),"reportedEntityCount":len(reported["entities"]),
            "reportedFactCount":len(reported["facts"]),
            "evidenceIdentity":digest(facts),"evidenceComponentCount":len(facts),
            "agendaIdentity":digest(agenda),"agendaComponentCount":len(agenda),
            "sourceStatusIdentity":digest(source_status),"sourceStatus":source_status,
            "qualifiedSourceCount":sum(q["status"]=="qualified_historical_context" for q in scopes),
            "heldSourceCount":sum(q["status"]=="held" for q in scopes)}

def compare(current,previous):
    if previous is None:return "initial_retained_evidence_checkpoint",None
    old=previous["body"]["checkpoint"]
    changes={k:current[field]!=old[field] for k,field in
             (("retainedEvidence","evidenceIdentity"),("agenda","agendaIdentity"),("sourceStatus","sourceStatusIdentity"))}
    status=("retained_evidence_changed" if changes["retainedEvidence"] else
            "source_or_agenda_changed" if any(changes.values()) else "no_change_in_retained_evidence_or_source_status")
    return status,changes

def make(current,commit,run_id,event,observed_at,previous=None):
    status,changes=compare(current,previous)
    version=VERSION_V2 if "reportedContextIdentity" in current else VERSION
    body={"schemaVersion":version,"classification":SCOPE["classification"],
          "sequence":1 if previous is None else previous["body"]["sequence"]+1,
          "previousReceiptId":None if previous is None else previous["receiptId"],
          "sourceCommit":commit,"workflowRunId":run_id,"workflowEvent":event,
          "observedAt":observed_at,"cutoff":timestamp(observed_at).date().isoformat(),
          "checkpoint":current,"status":status,"changes":changes,
          "sourceRequestsDuringCheck":0,"observationsAdmittedDuringCheck":0,
          "actualDecisionAdopted":False,"simulatedDecisionAdopted":False,
          "actualLedgerPostings":[],"privateHistoryPublished":False,
          "realWorldActionAllowed":False}
    result={"receiptId":digest(body),"body":body}
    validate(result,previous)
    return result

def validate(record,previous):
    need(type(record) is dict and set(record)=={"receiptId","body"},"Invalid execution receipt")
    b=record["body"]
    need(set(b)=={"schemaVersion","classification","sequence","previousReceiptId","sourceCommit",
         "workflowRunId","workflowEvent","observedAt","cutoff","checkpoint","status","changes",
         "sourceRequestsDuringCheck","observationsAdmittedDuringCheck","actualDecisionAdopted",
         "simulatedDecisionAdopted","actualLedgerPostings","privateHistoryPublished","realWorldActionAllowed"}
         and b["schemaVersion"] in (VERSION,VERSION_V2) and b["classification"]==SCOPE["classification"]
         and record["receiptId"]==digest(b),"Execution receipt identity mismatch")
    need(type(b["sequence"]) is int and b["sequence"]==(1 if previous is None else previous["body"]["sequence"]+1)
         and b["previousReceiptId"]==(None if previous is None else previous["receiptId"]),"Broken receipt chain")
    need(SHA.fullmatch(b["sourceCommit"]) and RUN.fullmatch(b["workflowRunId"]) and b["workflowEvent"] in EVENTS,
         "Invalid execution identity")
    when=timestamp(b["observedAt"])
    need(b["cutoff"]==when.date().isoformat() and
         (previous is None or when>=timestamp(previous["body"]["observedAt"])),"Invalid execution chronology")
    need(type(b["sourceRequestsDuringCheck"]) is int and b["sourceRequestsDuringCheck"]==0
         and type(b["observationsAdmittedDuringCheck"]) is int and b["observationsAdmittedDuringCheck"]==0
         and b["actualLedgerPostings"]==[] and all(b[k] is False for k in
          ("actualDecisionAdopted","simulatedDecisionAdopted","privateHistoryPublished","realWorldActionAllowed")),
         "Evidence check-in cannot acquire evidence or adopt policy")
    c=b["checkpoint"];v2=b["schemaVersion"]==VERSION_V2
    need(previous is None or previous["body"]["schemaVersion"]!=VERSION_V2 or v2,"Checkpoint schema cannot downgrade")
    expected={"snapshotId","agendaId","evidenceIdentity","evidenceComponentCount","agendaIdentity",
              "agendaComponentCount","sourceStatusIdentity","sourceStatus","qualifiedSourceCount","heldSourceCount"}
    if v2:expected|={"reportedContextIdentity","reportedEntityCount","reportedFactCount"}
    need(set(c)==expected,"Unexpected checkpoint fields")
    if v2:
        need(HEX.fullmatch(c["reportedContextIdentity"]) and all(type(c[k]) is int and 0<=c[k]<=1000000 for k in ("reportedEntityCount","reportedFactCount"))
             and c["reportedFactCount"]<=c["evidenceComponentCount"] and c["reportedEntityCount"]<=c["reportedFactCount"],"Reported context checkpoint mismatch")
    need(all(HEX.fullmatch(c[k]) for k in ("snapshotId","agendaId","evidenceIdentity","agendaIdentity","sourceStatusIdentity"))
         and all(type(c[k]) is int and 0<=c[k]<=1000000 for k in
                 ("evidenceComponentCount","agendaComponentCount","qualifiedSourceCount","heldSourceCount")),
         "Invalid checkpoint identities or counts")
    s=c["sourceStatus"]
    source_fields={"scopes","legacyRestrictionURLCount"}
    if v2:
        source_fields|={"laterResearchRestrictionCount","laterResearchRestrictionsIdentity"}
        need(type(s.get("laterResearchRestrictionCount")) is int and 0<=s["laterResearchRestrictionCount"]<=256 and
             type(s.get("laterResearchRestrictionsIdentity")) is str and HEX.fullmatch(s["laterResearchRestrictionsIdentity"]),"Later research checkpoint mismatch")
    need(set(s)==source_fields and type(s["legacyRestrictionURLCount"]) is int
         and s["legacyRestrictionURLCount"]>=0 and type(s["scopes"]) is list
         and len(s["scopes"])<=256 and c["sourceStatusIdentity"]==digest(s),"Invalid source status")
    ids=[]
    for q in s["scopes"]:
        need(set(q)=={"sourceId","journalHead","attemptId","status","observationsAdmitted","availableByDate"}
             and SOURCE.fullmatch(q["sourceId"]) and SHA.fullmatch(q["journalHead"])
             and re.fullmatch(r"[0-9]{6}",q["attemptId"])
             and type(q["observationsAdmitted"]) is int and q["observationsAdmitted"]>=0
             and q["status"] in ("held","qualified_historical_context")
             and state.date(q["availableByDate"])<=when.date(),"Invalid source scope")
        need(q["status"]!="held" or q["observationsAdmitted"]==0,"Held observations forbidden")
        ids.append(q["sourceId"])
    need(ids==sorted(set(ids)) and c["qualifiedSourceCount"]==sum(q["status"]=="qualified_historical_context" for q in s["scopes"])
         and c["heldSourceCount"]==sum(q["status"]=="held" for q in s["scopes"]),"Source scope counts mismatch")
    need((b["status"],b["changes"])==compare(c,previous),"Misrepresented evidence change")
    return record

def inspect(files):
    need(files.get("scope.json")==encode(SCOPE),"Exact initialized scope required; never reset journal")
    paths=sorted(k for k in files if k!="scope.json")
    need(len(paths)<=MAX_RECORDS and paths==[f"receipts/{i+1:06d}.json" for i in range(len(paths))],
         "Unexpected or missing receipt path")
    records=[];runs=set();total=len(files["scope.json"])
    for path in paths:
        raw=files[path];total+=len(raw)
        need(0<len(raw)<=MAX_FILE and total<=MAX_TOTAL,"Checkpoint archive size limit")
        r=json.loads(raw)
        need(raw==encode(r),"Noncanonical receipt")
        validate(r,records[-1] if records else None)
        run=r["body"]["workflowRunId"]
        need(run not in runs,"Duplicate workflow run");runs.add(run);records.append(r)
    return records

def remote_tip(root,ref=REF):
    lines=git(root,"ls-remote","--heads","origin",ref).decode("ascii").splitlines()
    need(len(lines)==1,"Exact initialized remote journal required")
    fields=lines[0].split("\t")
    need(len(fields)==2 and SHA.fullmatch(fields[0]) and fields[1]==ref,"Invalid remote ref")
    return fields[0]

def read_tree(root,parent):
    entries=git(root,"ls-tree","-r","-z",parent).split(b"\0")
    need(entries.pop()==b"" and len(entries)<=MAX_RECORDS+1,"Journal path count limit")
    files={};total=0
    for entry in entries:
        meta,path=entry.decode("ascii").split("\t");mode,kind,blob=meta.split(" ")
        need(mode=="100644" and kind=="blob" and SHA.fullmatch(blob)
             and (path=="scope.json" or re.fullmatch(r"receipts/[0-9]{6}\.json",path)),"Unexpected journal object")
        size=int(git(root,"cat-file","-s",blob));total+=size
        need(0<size<=MAX_FILE and total<=MAX_TOTAL,"Journal size limit")
        raw=git(root,"cat-file","blob",blob);need(len(raw)==size,"Journal byte mismatch")
        files[path]=raw
    inspect(files)
    return files

def append(root,parent,files,record):
    prior=inspect(files);validate(record,prior[-1] if prior else None)
    need(len(prior)<MAX_RECORDS and not any(x["body"]["workflowRunId"]==record["body"]["workflowRunId"] for x in prior),
         "Duplicate or exhausted journal")
    raw=encode(record);path=f"receipts/{record['body']['sequence']:06d}.json"
    expected={**files,path:raw};inspect(expected)
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/"index"),
                 GIT_AUTHOR_NAME="HalifaxData evidence operations",GIT_AUTHOR_EMAIL="halifaxdata-operations@users.noreply.github.com",
                 GIT_COMMITTER_NAME="HalifaxData evidence operations",GIT_COMMITTER_EMAIL="halifaxdata-operations@users.noreply.github.com")
        git(root,"read-tree",parent,env=env)
        blob=git(root,"hash-object","-w","--stdin",data=raw).decode().strip()
        git(root,"update-index","--add","--cacheinfo","100644,"+blob+","+path,env=env)
        tree=git(root,"write-tree",env=env).decode().strip()
        commit=git(root,"commit-tree",tree,"-p",parent,"-m","Append retained evidence checkpoint "+record["receiptId"],env=env).decode().strip()
    need(remote_tip(root)==parent,"Journal advanced before append")
    need(remote_tip(root,"refs/heads/main")==record["body"]["sourceCommit"],"Main advanced before append")
    git(root,"push","origin",commit+":"+REF)
    need(remote_tip(root)==commit and read_tree(root,commit)==expected,"Journal readback mismatch")
    return commit

def execute(root,commit,run_id,event,observed_at):
    need(remote_tip(root,"refs/heads/main")==commit,"Refuse stale main execution")
    parent=remote_tip(root)
    git(root,"fetch","--no-tags","--depth=1","origin",REF)
    need(git(root,"rev-parse","FETCH_HEAD").decode().strip()==parent,"Journal changed before fetch")
    files=read_tree(root,parent);records=inspect(files)
    for existing in records:
        b=existing["body"]
        if b["workflowRunId"]==run_id:
            need(b["sourceCommit"]==commit and b["workflowEvent"]==event
                 and b["checkpoint"]==checkpoint(root,b["observedAt"]),"Existing workflow receipt mismatch")
            need(remote_tip(root)==parent,"Journal changed during duplicate readback")
            return {"created":False,"journalHead":parent,"recordCount":len(records),"receipt":existing}
    current=checkpoint(root,observed_at)
    need(current==checkpoint(root,observed_at),"Checkpoint did not replay deterministically")
    record=make(current,commit,run_id,event,observed_at,records[-1] if records else None)
    head=append(root,parent,files,record)
    return {"created":True,"journalHead":head,"recordCount":len(records)+1,"receipt":record}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args();root=state.ROOT
    when=dt.datetime.now(dt.timezone.utc).isoformat()
    if not args.apply:
        print(json.dumps(checkpoint(root,when),sort_keys=True));return
    commit=git(root,"rev-parse","HEAD").decode().strip()
    need(os.environ.get("GITHUB_REPOSITORY")==SCOPE["repository"] and os.environ.get("GITHUB_REF")=="refs/heads/main"
         and os.environ.get("GITHUB_WORKFLOW")=="Autonomous synthetic government receipts"
         and os.environ.get("GITHUB_SHA")==commit and os.environ.get("GITHUB_EVENT_NAME") in EVENTS
         and RUN.fullmatch(os.environ.get("GITHUB_RUN_ID","")),"Restricted to verified own-repository main workflow")
    need(git(root,"remote","get-url","origin").decode().strip() in
         ("https://github.com/JeremyHennessy/HalifaxData","https://github.com/JeremyHennessy/HalifaxData.git")
         and git(root,"status","--porcelain","--untracked-files=normal")==b"","Require clean exact checkout")
    result=execute(root,commit,os.environ["GITHUB_RUN_ID"],os.environ["GITHUB_EVENT_NAME"],when)
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":main()
