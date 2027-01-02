"""Persistent local evidence-led government check-ins, not source transport.

Record actual evidence-set transitions without mistaking a new cutoff for a
new observation or government decision. Retain the v1 agenda and snapshot
identities. Explicit local private storage only; no hosted or cron claim.
"""
import argparse
import json
from government import city_state as state, operating_agenda as agenda

VERSION = "evidence-cycle-v1"

def frozen_agenda(wrapper, selection, *, root=state.ROOT):
    state.require(type(selection) is dict and set(selection) ==
                  {"populationAttemptId","includeBoc","includeLabour","includeClimate"},
                  "Exact frozen agenda selection required")
    return agenda.extension(wrapper, population_attempt_id=selection["populationAttemptId"],
                            include_boc=selection["includeBoc"], include_labour=selection["includeLabour"],
                            include_climate=selection["includeClimate"], root=root)

def components(wrapper, a, *, root=state.ROOT):
    """Hash actual admitted content, not cutoff-dependent wrapper identities."""
    p=a["proposal"]
    base=state.verify_snapshot(wrapper)
    state.require(a==frozen_agenda(wrapper,p["assumptions"],root=root),"Agenda mismatch")
    result={}
    def add(name, value):
        state.require(name not in result,"Duplicate evidence component")
        result[name]=state.identity(value)
    for key,receipt in base["evidence"].items():
        add("base:"+key,receipt)
    for fact in base["facts"]:
        add("fact:"+fact["id"],fact)
    from government import context_extension, population_context, boc_overnight_evidence
    supplemental=context_extension.extension(wrapper,root=root)["proposal"]
    for key,receipt in supplemental["evidence"].items():
        add("supplement:"+key,receipt)
    for fact in supplemental["facts"]:
        add("fact:"+fact["id"],fact)
    selection=p["assumptions"]
    if selection["populationAttemptId"] is not None:
        c=population_context.extension(wrapper,attempt_id=selection["populationAttemptId"],root=root)["proposal"]
        add("population:receipt",c["sourceReceipt"])
        for fact in c["facts"]:add("fact:"+fact["id"],fact)
    if selection["includeBoc"]:
        c=boc_overnight_evidence.extension(wrapper,root=root)["proposal"]
        add("nationalRate:receipt",c["sourceReceipt"])
        for fact in c["facts"]:add("fact:"+fact["id"],fact)
    for item in p["entries"]:
        add("agenda:"+item["id"],item)
    return result

def proposal(wrapper, *, selection, previous=None, root=state.ROOT):
    a=frozen_agenda(wrapper,selection,root=root)
    current=components(wrapper,a,root=root)
    cutoff=a["proposal"]["cutoff"]
    before={}
    if previous is not None:
        state.require(type(previous) is dict and set(previous)=={"cycleId","cutoff","selection"},
                      "Exact predecessor reference required")
        state.require(state.date(previous["cutoff"])<state.date(cutoff),"Cycle cutoff must advance")
        old=state.snapshot(root,previous["cutoff"])
        prior_agenda=frozen_agenda(old,previous["selection"],root=root)
        before=components(old,prior_agenda,root=root)
    added=sorted(current.keys()-before.keys())
    removed=sorted(before.keys()-current.keys())
    changed=sorted(k for k in current.keys()&before.keys() if current[k]!=before[k])
    status="initial_evidence_baseline" if previous is None else (
        "evidence_changed" if added or removed or changed else "no_change_in_retained_evidence")
    body={"schemaVersion":VERSION,"classification":"local_evidence_cycle_not_policy_adoption",
          "snapshotId":wrapper["id"],"cutoff":cutoff,"mode":None,
          "assumptions":{"selection":selection,"previous":previous},
          "agendaId":a["id"],"evidenceComponentCount":len(current),
          "evidenceIdentity":state.identity(current),
          "previousEvidenceIdentity":None if previous is None else state.identity(before),
          "delta":{"added":added,"removed":removed,"changed":changed},
          "decision":{"status":status,"actualDecisionAdopted":False,"simulatedDecisionAdopted":False},
          "actualLedgerPostings":[],"actualLedgerBalances":{k:None for k in state.PERIMETERS},
          "selectedAlternative":None,"realWorldActionAllowed":False,"collectionAuthorized":False,
          "publicationAllowed":False,"scheduledExecutionEstablished":False,
          "limitations":["Change refers to retained evidence and agenda components, not current city conditions.",
                         "New capture provenance can change even when reported values do not.",
                         "No policy, cost, urgency, actual ledger or service outcome is inferred."]}
    return {"id":state.identity(body),"proposal":body}

def rebuild(wrapper,p,*,root=state.ROOT):
    args=p["assumptions"]
    return proposal(wrapper,selection=args["selection"],previous=args["previous"],root=root)

def require_prior_records(p, prior):
    if p["schemaVersion"]!=VERSION:return
    aid=p["agendaId"]
    state.require(aid in prior,"Current exact agenda must already be stored")
    ap=prior[aid]["proposal"]
    state.require(ap["schemaVersion"]==agenda.VERSION and ap["snapshotId"]==p["snapshotId"]
                  and ap["assumptions"]==p["assumptions"]["selection"],"Wrong current agenda")
    own=state.identity(p)
    if own in prior:
        state.require(prior[own]["proposal"]==p,"Existing cycle identity collision")
        return # The complete prior history has already been replayed.
    cycles=[obj for obj in prior.values() if obj["proposal"]["schemaVersion"]==VERSION]
    ref=p["assumptions"]["previous"]
    if not cycles:
        state.require(ref is None,"First cycle cannot cite an absent predecessor")
    else:
        latest=max(cycles,key=lambda obj:obj["proposal"]["cutoff"])
        lp=latest["proposal"]
        expected={"cycleId":latest["id"],"cutoff":lp["cutoff"],"selection":lp["assumptions"]["selection"]}
        state.require(ref==expected and state.date(lp["cutoff"])<state.date(p["cutoff"]),
                      "Cycle must extend latest stored cycle with increasing cutoff")
        state.require(p["previousEvidenceIdentity"]==lp["evidenceIdentity"],"Previous evidence identity mismatch")

def execute(db, cutoff, *, root=state.ROOT):
    """Resume through atomic append events; no transaction across all three."""
    state.check_history(db,root=root)
    wrapper,a=agenda.at_cutoff(root,cutoff)
    existing=[json.loads(row[0]) for row in db.execute("SELECT body FROM records WHERE kind='proposal'")]
    cycles=[obj for obj in existing if obj["proposal"]["schemaVersion"]==VERSION]
    same=[obj for obj in cycles if obj["proposal"]["cutoff"]==cutoff]
    if same:
        state.require(len(same)==1 and same[0]["proposal"]["agendaId"]==a["id"],
                      "Same-date evidence changed; preserve earlier cycle, use a later cutoff")
        return {"cycle":same[0],"created":False,"history":state.check_history(db,root=root)}
    previous=None
    if cycles:
        latest=max(cycles,key=lambda obj:obj["proposal"]["cutoff"])
        lp=latest["proposal"]
        previous={"cycleId":latest["id"],"cutoff":lp["cutoff"],"selection":lp["assumptions"]["selection"]}
    record=proposal(wrapper,selection=a["proposal"]["assumptions"],previous=previous,root=root)
    state.append(db,"snapshot",wrapper,root=root)
    state.append(db,"proposal",a,root=root)
    result=state.append(db,"proposal",record,root=root)
    return {"cycle":record,"created":result["created"],"history":state.check_history(db,root=root)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff",required=True)
    parser.add_argument("--db",required=True,help="Private database outside repository")
    args=parser.parse_args()
    db=state.connect(args.db)
    try:print(json.dumps(execute(db,args.cutoff),indent=2))
    finally:db.close()

if __name__=="__main__":main()
