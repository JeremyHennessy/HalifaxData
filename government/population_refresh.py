"""Stage and publish only new, independently qualified StatCan journal checkpoints.

No new source transport. The workflow tests the isolated staging checkout
before non-force promotion. Pages publication has its separate full CI gate.
"""
import argparse
import json
import os
from pathlib import Path
from government import population_evidence as evidence, statcan_journal as journal, statcan_population as source, city_state as state
from government.simulation_receipts import git

FOLDER=evidence.FOLDER
CHECKPOINT=FOLDER+"/checkpoint.json"
MAIN="refs/heads/main"
def need(ok,msg):state.require(ok,msg)

def descriptor(head,files):
    need(type(head) is str and journal.SHA.fullmatch(head),"Exact journal commit required")
    return {"schemaVersion":"statcan-population-journal-checkpoint-v1","journalHead":head,
            "files":{path:{"gitBlob":state.git_blob_hash(raw),"bytes":len(raw)} for path,raw in sorted(files.items())}}

def plan(previous,old_files,head,new_files,policy):
    need(previous==descriptor(previous["journalHead"],old_files),"Previous archived checkpoint identity mismatch")
    prior=evidence.qualify(previous,old_files,policy)
    need(all(new_files.get(path)==raw for path,raw in old_files.items()),"Source journal prefix changed; no refresh")
    next_checkpoint=descriptor(head,new_files)
    projection=evidence.qualify(next_checkpoint,new_files,policy)
    if head==previous["journalHead"]:
        need(old_files==new_files and projection==prior,"Same-head checkpoint changed")
        return {"changed":False,"checkpoint":previous,"projection":prior,"newPaths":[]}
    additions=sorted(set(new_files)-set(old_files))
    need(additions and int(projection["attemptId"])>int(prior["attemptId"]),"No new successful acquisition; no refresh")
    need(journal.timestamp(projection["capturedAt"])>journal.timestamp(prior["capturedAt"]),"Capture clock not increasing")
    return {"changed":True,"checkpoint":next_checkpoint,"projection":projection,"newPaths":additions}

def stage_files(root,previous,old_files,head,new_files,policy):
    result=plan(previous,old_files,head,new_files,policy)
    if result["changed"]:
        folder=Path(root)/FOLDER/"journal"
        for path in result["newPaths"]:
            target=folder
            for part in path.split("/")[:-1]:
                target=target/part;target.mkdir(exist_ok=True)
                need(not target.is_symlink() and target.is_dir(),"Unsafe staging directory")
            target=folder/path
            need(not target.exists() and not target.is_symlink(),"Archive path already exists")
            with target.open("xb") as f:f.write(new_files[path])
        target=Path(root)/CHECKPOINT
        need(target.is_file() and not target.is_symlink(),"Existing checkpoint required")
        target.write_bytes((json.dumps(result["checkpoint"],indent=2,ensure_ascii=True)+"\n").encode())
    actual=evidence.public_projection(root)
    need(actual==result["projection"],"Staged projection readback mismatch")
    return result

def read_remote_journal(root,head):
    need(journal.SHA.fullmatch(head) and journal.tip(root)==head,"Source journal moved")
    git(root,"fetch","--no-tags","--depth=1","origin",journal.REF)
    need(git(root,"rev-parse","FETCH_HEAD").decode().strip()==head,"Exact journal fetch mismatch")
    return journal.read_tree(root,head)

def stage(root,head):
    need(git(root,"status","--porcelain","--untracked-files=normal")==b"","Clean exact checkout required")
    prior,old_files=evidence.load_checkpoint(root)
    new_files=read_remote_journal(root,head)
    result=stage_files(root,prior,old_files,head,new_files,source.policy(root))
    return {"changed":result["changed"],"journalHead":head,"projectionId":result["projection"]["projectionId"],
            "newFileCount":len(result["newPaths"])}

def main_tip(root):
    lines=git(root,"ls-remote","--heads","origin",MAIN).decode("ascii").splitlines()
    need(len(lines)==1,"Main ref unavailable")
    sha,ref=lines[0].split("\t")
    need(ref==MAIN and journal.SHA.fullmatch(sha),"Invalid main ref")
    return sha

def git_paths(raw):
    return {x.decode("utf-8") for x in raw.split(b"\0") if x}

def prior_from_git(root,base):
    prior=json.loads(git(root,"show",base+":"+CHECKPOINT))
    need(type(prior.get("files")) is dict,"Previous checkpoint missing")
    files={}
    for path in prior["files"]:
        need(path=="scope.json" or path.startswith(("attempts/","raw/")),"Unexpected prior archive path")
        files[path]=git(root,"show",base+":"+FOLDER+"/journal/"+path)
    return prior,files

def publish(root,base,head,expected):
    need(journal.SHA.fullmatch(base) and git(root,"rev-parse","HEAD").decode().strip()==base,"Exact staged base required")
    previous,old_files=prior_from_git(root,base)
    current,new_files=evidence.load_checkpoint(root)
    need(current["journalHead"]==head,"Staged journal identity mismatch")
    result=plan(previous,old_files,head,new_files,source.policy(root))
    need(result["changed"] and result["projection"]["projectionId"]==expected and current==result["checkpoint"],
         "Unverified or unchanged population projection")
    expected_paths={CHECKPOINT}|{FOLDER+"/journal/"+p for p in result["newPaths"]}
    changed=git_paths(git(root,"diff","--name-only","-z","HEAD"))|git_paths(git(root,"ls-files","--others","--exclude-standard","-z"))
    need(changed==expected_paths,"Unexpected staging changes outside population checkpoint")
    git(root,"add","--",FOLDER)
    need(git_paths(git(root,"diff","--cached","--name-only","-z"))==expected_paths,"Unexpected staged paths")
    tree=git(root,"write-tree").decode().strip()
    env=dict(os.environ,GIT_AUTHOR_NAME="HalifaxData evidence refresh",GIT_AUTHOR_EMAIL="halifaxdata-source@users.noreply.github.com",
             GIT_COMMITTER_NAME="HalifaxData evidence refresh",GIT_COMMITTER_EMAIL="halifaxdata-source@users.noreply.github.com")
    commit=git(root,"commit-tree",tree,"-p",base,"-m","Refresh qualified StatCan population checkpoint "+head,env=env).decode().strip()
    # Re-read every prior/new archive blob from the candidate Git tree before
    # publication; the exact tested staging contents, not a new source request.
    archived,archived_files=prior_from_git(root,commit)
    need(archived==current and archived_files==new_files,"Candidate archive differs from tested staging")
    need(main_tip(root)==base and journal.tip(root)==head,"Main or journal moved; no publication")
    git(root,"push","origin",commit+":"+MAIN)
    need(main_tip(root)==commit,"Main readback mismatch")
    return {"created":True,"commit":commit,"journalHead":head,"projectionId":expected}

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--stage",action="store_true");a.add_argument("--publish",action="store_true")
    a.add_argument("--journal-head",required=True);a.add_argument("--expect")
    args=a.parse_args();need(args.stage!=args.publish,"Select stage or publish")
    root=state.ROOT;base=git(root,"rev-parse","HEAD").decode().strip()
    need(os.environ.get("GITHUB_REPOSITORY")=="JeremyHennessy/HalifaxData" and os.environ.get("GITHUB_REF")==MAIN
         and os.environ.get("GITHUB_EVENT_NAME") in ("push","schedule","workflow_dispatch") and os.environ.get("GITHUB_SHA")==base,
         "Own-main exact workflow required")
    need(git(root,"remote","get-url","origin").decode().strip() in
         ("https://github.com/JeremyHennessy/HalifaxData","https://github.com/JeremyHennessy/HalifaxData.git"),"Unexpected remote")
    if args.stage:result=stage(root,args.journal_head)
    else:result=publish(root,base,args.journal_head,args.expect)
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":main()
