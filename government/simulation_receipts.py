"""Durable public receipts of the versioned synthetic experiment only.

The isolated ledger branch contains no source archive, private state or actual
municipal action. The scheduler checks for a new projection, not elapsed
simulation time. Repeated identical projections are idempotent.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from government import autonomous_simulation as model, city_state as state, longitudinal_simulation as longitudinal, citywide_policy as citywide, citywide_frontier as frontier, citywide_trajectory as city_trajectory

REF = "refs/heads/simulation/receipts"
SCHEMA = "public-synthetic-simulation-receipt-v1"
KIND = "synthetic_experiment_receipt_not_actual_government"
TRAJECTORY_SCHEMA = "public-synthetic-trajectory-receipt-v1"
CITYWIDE_SCHEMA = "public-synthetic-citywide-receipt-v1"
BENCHMARK_SCHEMA = "public-population-benchmark-receipt-v1"
FRONTIER_SCHEMA = "public-citywide-frontier-receipt-v1"
CITY_TRAJECTORY_SCHEMA = "public-citywide-trajectory-receipt-v1"
MAX_RECEIPTS = 256
MAX_FILE = 262144
MAX_TOTAL = 32*1024*1024
HEX = re.compile(r"^[0-9a-f]{64}$")
SHA = re.compile(r"^[0-9a-f]{40}$")
FIELDS = {"schemaVersion","classification","recordId","snapshotId","cutoff","evidence","profile","decision",
          "checks","selection","budget","outcomes","comparatorOutcomes","selectedResources","portfolios",
          "actualOutcomes","actualLedgerPostings","realWorldActionAllowed","empiricalModelValidated",
          "collectionAuthorized","operationalSchedulingAuthorized","privateHistoryPublished","persisted","limitations"}

def validate_projection(p):
    state.require(type(p) is dict and set(p)==FIELDS,"Unexpected public projection fields")
    state.require(p["schemaVersion"]=="public-autonomous-experiment-v1" and
                  p["classification"]=="autonomous_experiment_not_actual_municipal_government" and
                  p["profile"]["classification"]=="explicit_synthetic_experiment_parameters","Wrong experiment classification")
    state.require(p["actualOutcomes"] is None and p["actualLedgerPostings"]==[] and
                  p["decision"]["actualDecisionAdopted"] is False and
                  all(p[k] is False for k in ("realWorldActionAllowed","empiricalModelValidated","collectionAuthorized",
                                              "operationalSchedulingAuthorized","privateHistoryPublished","persisted")),
                  "Actual or private state prohibited in public receipt")
    state.require(type(p["recordId"]) is str and HEX.fullmatch(p["recordId"]) and
                  type(p["snapshotId"]) is str and HEX.fullmatch(p["snapshotId"]) and
                  p["checks"]["portfoliosEvaluated"]==len(p["portfolios"])==27,"Incomplete experiment identity")
    return p

def make(source_commit,projection):
    state.require(type(source_commit) is str and SHA.fullmatch(source_commit),"Exact source commit required")
    p=validate_projection(projection)
    return {"schemaVersion":SCHEMA,"classification":KIND,"sourceCommit":source_commit,
            "decisionId":p["recordId"],"receiptId":state.identity(p),"projection":p}

def make_trajectory(source_commit,projection):
    state.require(type(source_commit) is str and SHA.fullmatch(source_commit),"Exact source commit required")
    p=longitudinal.validate_result(projection)
    return {"schemaVersion":TRAJECTORY_SCHEMA,"classification":KIND,"sourceCommit":source_commit,
            "decisionId":p["trajectoryId"],"receiptId":state.identity(p),"projection":p}

def make_citywide(source_commit,projection):
    state.require(type(source_commit) is str and SHA.fullmatch(source_commit),"Exact source commit required")
    p=citywide.validate_result(projection)
    return {"schemaVersion":CITYWIDE_SCHEMA,"classification":KIND,"sourceCommit":source_commit,
            "decisionId":p["citywideId"],"receiptId":state.identity(p),"projection":p}

def make_benchmark(source_commit,projection):
    from government import population_benchmark as benchmark
    state.require(type(source_commit) is str and SHA.fullmatch(source_commit),"Exact source commit required")
    p=benchmark.validate_result(projection)
    return {"schemaVersion":BENCHMARK_SCHEMA,"classification":"population_benchmark_not_actual_current_estimate",
            "sourceCommit":source_commit,"decisionId":p["benchmarkId"],"receiptId":state.identity(p),"projection":p}

def make_frontier(source_commit,projection):
    state.require(type(source_commit) is str and SHA.fullmatch(source_commit),"Exact source commit required")
    p=frontier.validate_result(projection)
    return {"schemaVersion":FRONTIER_SCHEMA,"classification":KIND,"sourceCommit":source_commit,
            "decisionId":p["frontierId"],"receiptId":state.identity(p),"projection":p}

def make_city_trajectory(source_commit,projection):
    state.require(type(source_commit) is str and SHA.fullmatch(source_commit),"Exact source commit required")
    p=city_trajectory.validate_result(projection)
    return {"schemaVersion":CITY_TRAJECTORY_SCHEMA,"classification":KIND,"sourceCommit":source_commit,
            "decisionId":p["trajectoryId"],"receiptId":state.identity(p),"projection":p}

def receipt_bundle(source_commit,root=state.ROOT):
    from government import population_benchmark as benchmark
    first=model.public_projection(root);trajectory=longitudinal.public_projection(root)
    state.require(trajectory["baselineDecisionId"]==first["recordId"] and trajectory["snapshotId"]==first["snapshotId"],"Receipt baseline mismatch")
    city=citywide.public_projection(root)
    state.require(city["baselineDecisionId"]==first["recordId"] and city["snapshotId"]==first["snapshotId"],"Citywide receipt baseline mismatch")
    return [make(source_commit,first),make_trajectory(source_commit,trajectory),make_citywide(source_commit,city),
            make_benchmark(source_commit,benchmark.public_projection(root)),make_frontier(source_commit,frontier.compute(city)),
            make_city_trajectory(source_commit,city_trajectory.compute(city,city_trajectory.profile(root)))]

def bundle_identity(receipts):
    return state.identity([r["receiptId"] for r in receipts])

def encode(r):
    body=state.canonical(r)+b"\n"
    state.require(len(body)<=MAX_FILE,"Receipt size limit")
    return body

def decode(body):
    state.require(type(body) is bytes and 0<len(body)<=MAX_FILE,"Receipt size limit")
    r=json.loads(body)
    state.require(type(r) is dict and set(r)=={"schemaVersion","classification","sourceCommit","decisionId","receiptId","projection"}
                  and r==({"public-synthetic-simulation-receipt-v1":make,TRAJECTORY_SCHEMA:make_trajectory,CITYWIDE_SCHEMA:make_citywide,BENCHMARK_SCHEMA:make_benchmark,FRONTIER_SCHEMA:make_frontier,CITY_TRAJECTORY_SCHEMA:make_city_trajectory}.get(r["schemaVersion"],lambda *_:None))(r["sourceCommit"],r["projection"]) and body==encode(r),"Receipt identity or canonical encoding mismatch")
    return r

def git(root,*args,data=None,env=None):
    # Argument vectors only; no shell or credential printing.
    result=subprocess.run(["git","-C",str(root),*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          env=env,timeout=90)
    if result.returncode:
        raise RuntimeError("Git operation failed: "+args[0]+" (exit "+str(result.returncode)+")")
    return result.stdout

def tip(root):
    lines=git(root,"ls-remote","--heads","origin",REF).decode("ascii").splitlines()
    if not lines:return None
    state.require(len(lines)==1,"Ambiguous receipt branch")
    fields=lines[0].split("\t")
    state.require(len(fields)==2 and SHA.fullmatch(fields[0]) and fields[1]==REF,"Invalid receipt branch identity")
    return fields[0]

def existing_receipts(root,parent):
    if parent is None:return {}
    entries=git(root,"ls-tree","-r","-z",parent).split(b"\0")
    state.require(entries.pop()==b"" and len(entries)<=MAX_RECEIPTS,"Receipt count limit")
    result={};total=0
    for entry in entries:
        meta,path=entry.decode("ascii").split("\t")
        mode,kind,blob=meta.split(" ")
        match=re.fullmatch(r"receipts/([0-9a-f]{64})\.json",path)
        state.require(mode=="100644" and kind=="blob" and SHA.fullmatch(blob) and match,"Unexpected receipt branch entry")
        size=int(git(root,"cat-file","-s",blob))
        total+=size
        state.require(0<size<=MAX_FILE and total<=MAX_TOTAL,"Receipt archive size limit")
        raw=git(root,"cat-file","blob",blob)
        r=decode(raw)
        state.require(len(raw)==size and r["receiptId"]==match.group(1) and r["receiptId"] not in result,"Receipt path identity mismatch")
        result[r["receiptId"]]=r
    return result

def append(root,r):
    r=decode(encode(r))
    parent=tip(root)
    if parent is not None:
        git(root,"fetch","--no-tags","--depth=1","origin",REF)
        state.require(git(root,"rev-parse","FETCH_HEAD").decode().strip()==parent,"Receipt branch moved before fetch")
    known=existing_receipts(root,parent)
    rid=r["receiptId"]
    if rid in known:
        state.require(known[rid]["projection"]==r["projection"],"Existing projection identity collision")
        state.require(tip(root)==parent,"Receipt branch moved during readback")
        return {"created":False,"receiptId":rid,"branchHead":parent,"receiptCount":len(known)}
    if r["schemaVersion"]==BENCHMARK_SCHEMA:
        from government import population_benchmark as benchmark
        for prior in known.values():
            if prior["schemaVersion"]==BENCHMARK_SCHEMA:benchmark.preserve_prior(prior["projection"],r["projection"])
    raw=encode(r)
    state.require(len(known)<MAX_RECEIPTS and sum(len(encode(x)) for x in known.values())+len(raw)<=MAX_TOTAL,"Receipt archive capacity exhausted")
    with tempfile.TemporaryDirectory() as tmp:
        env=dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/"index"),
                 GIT_AUTHOR_NAME="HalifaxData simulation",GIT_AUTHOR_EMAIL="halifaxdata-simulation@users.noreply.github.com",
                 GIT_COMMITTER_NAME="HalifaxData simulation",GIT_COMMITTER_EMAIL="halifaxdata-simulation@users.noreply.github.com")
        git(root,"read-tree",parent if parent else "--empty",env=env)
        blob=git(root,"hash-object","-w","--stdin",data=raw).decode().strip()
        git(root,"update-index","--add","--cacheinfo","100644,"+blob+",receipts/"+rid+".json",env=env)
        tree=git(root,"write-tree",env=env).decode().strip()
        args=["commit-tree",tree]+(["-p",parent] if parent else [])+["-m","Append synthetic decision receipt "+rid]
        commit=git(root,*args,env=env).decode().strip()
    # No force, no arbitrary branch, and no reset of previous receipts.
    state.require(tip(root)==parent,"Receipt branch moved before push")
    git(root,"push","origin",commit+":"+REF)
    state.require(tip(root)==commit,"Receipt branch readback mismatch")
    after=existing_receipts(root,commit)
    state.require(after=={**known,rid:r},"Receipt archive append verification failed")
    return {"created":True,"receiptId":rid,"branchHead":commit,"receiptCount":len(after)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--print-id",action="store_true")
    p.add_argument("--apply",action="store_true")
    p.add_argument("--expect")
    args=p.parse_args()
    state.require(not(args.apply and args.print_id),"Choose one output mode")
    root=state.ROOT
    commit=git(root,"rev-parse","HEAD").decode().strip()
    receipts=receipt_bundle(commit,root)
    bundle_id=bundle_identity(receipts)
    if args.print_id:
        print(bundle_id);return
    if args.apply:
        state.require(os.environ.get("GITHUB_REPOSITORY")=="JeremyHennessy/HalifaxData" and
                      os.environ.get("GITHUB_REF")=="refs/heads/main" and
                      os.environ.get("GITHUB_EVENT_NAME") in ("push","schedule","workflow_dispatch"),
                      "Publication is restricted to the own-repository main workflow")
        state.require(args.expect==bundle_id and os.environ.get("GITHUB_SHA")==commit,"Verified receipt/source commit mismatch")
        state.require(git(root,"remote","get-url","origin").decode().strip() in
                      ("https://github.com/JeremyHennessy/HalifaxData","https://github.com/JeremyHennessy/HalifaxData.git"),
                      "Unexpected repository remote")
        state.require(git(root,"status","--porcelain","--untracked-files=normal")==b"","Require clean exact checkout")
        # Preserve existing v1 receipts. A partial append can resume idempotently.
        results=[append(root,r) for r in receipts]
        print(json.dumps({"bundleId":bundle_id,"receipts":results},sort_keys=True))
    else:print(json.dumps({"bundleId":bundle_id,"receipts":receipts},sort_keys=True))

if __name__=="__main__":main()
