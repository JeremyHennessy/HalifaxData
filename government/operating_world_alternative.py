"""Advance the integrated-authority alternative to the retained realistic world.

This private, explicitly bounded experiment shares the exact archived genesis,
evidence and assumptions, except for the declared hypothetical authority mode.
It never rewrites the realistic history or advances real time.
"""
import argparse
import json
from government import city_state as state, operating_world as world, operating_world_recovery as recovery

VERSION="private-integrated-alternative-v1"

def inspect(db,expected,projection,cfg,root):
    history=state.check_history(db,root=root)
    rows=db.execute("SELECT kind,record_id,body FROM records ORDER BY seq").fetchall()
    n=len(expected)
    state.require(len(rows)>=n,"Recover complete realistic archive before advancing alternative")
    for row,(kind,obj) in zip(rows[:n],expected):
        state.require(row==(kind,obj["id"],state.canonical(obj).decode()),"Original realistic archive prefix differs")
    tail=[]
    for i,(kind,rid,body) in enumerate(rows[n:],1):
        obj=json.loads(body)
        p=obj.get("proposal",{})
        state.require(kind=="proposal" and obj["id"]==rid and p.get("schemaVersion")==world.VERSION
                      and p.get("campaignId")==state.identity(cfg) and p.get("mode")=="integrated"
                      and p.get("period")==i and p.get("cutoff")==projection["evidenceCutoff"]
                      and p["assumptions"]["configuration"]==cfg
                      and p["snapshotId"]==projection["periods"][i-1]["snapshotId"]
                      and p["agendaId"]==projection["periods"][i-1]["agendaId"],
                      "Unrelated or inconsistent alternative history")
        tail.append(obj)
    state.require(len(tail)<=len(projection["periods"]) and history["recordCount"]==len(rows),
                  "Alternative exceeds retained matched comparison horizon")
    return history,tail

def advance(db,period,*,root=state.ROOT):
    """Advance a specific alternative period; replaying it is an exact no-op.

    Caller must coordinate exclusive access. Existing state is replayed before
    writing and checked after. No implicit next period or wall-clock inference.
    """
    expected,projection=recovery.canonical_records(root)
    cfg=json.loads(state.canonical(projection["registeredAssumptions"]))
    state.require(cfg["mode"]==cfg["coreProfile"]["mode"]=="realistic","Realistic archive required")
    cfg["mode"]=cfg["coreProfile"]["mode"]="integrated"
    cfg,_,_=world.configuration(cfg,root)
    period=state.integer(period,1,len(projection["periods"]))
    before,tail=inspect(db,expected,projection,cfg,root)
    state.require(period<=len(tail)+1,"Advance one contiguous alternative period")
    actual=world.execute(db,cfg,projection["evidenceCutoff"],period,root=root)
    after,updated=inspect(db,expected,projection,cfg,root)
    state.require(updated[:len(tail)]==tail and actual["record"]==updated[period-1],
                  "Alternative record replay mismatch")
    created=period>len(tail)
    state.require(actual["created"]==created and len(updated)==len(tail)+int(created)
                  and after["recordCount"]==before["recordCount"]+int(created)
                  and (created or after==before),"Unexpected alternative history mutation")
    alt=actual["record"]["proposal"]
    real=projection["periods"][period-1]
    state.require(alt["window"]==real["window"] and alt["snapshotId"]==real["snapshotId"]
                  and alt["agendaId"]==real["agendaId"] and
                  alt["actualOutcomes"] is None and alt["actualLedgerPostings"]==[] and
                  alt["realWorldActionAllowed"] is False,"Matched alternative comparison boundary")
    return {"schemaVersion":VERSION,"classification":"matched_synthetic_authority_alternative_not_actual_effect",
            "sourceArchiveCommit":projection["archiveCommit"],"realisticCampaignId":projection["campaignId"],
            "integratedCampaignId":state.identity(cfg),"period":period,"window":alt["window"],
            "realisticPeriodId":real["periodId"],"integratedPeriodId":actual["record"]["id"],
            "realisticClosingState":real["closingState"],"integratedClosingState":alt["closingState"],
            "realisticSimulatedBudget":real["simulatedBudget"],"integratedSimulatedBudget":alt["simulatedBudget"],
            "created":created,"privateHistoryRecordCount":after["recordCount"],"privateHistoryHead":after["head"],
            "originalRealisticRecordIds":[obj["id"] for _,obj in expected],
            "actualOutcomes":None,"actualLedgerPostings":[],"realWorldActionAllowed":False,
            "empiricalModelValidated":False,"scheduledCycleExecutionEstablished":False,
            "privateHistoryPublished":False,
            "limitations":["Only hypothetical authority mode differs at genesis; subsequent synthetic state may diverge.",
                           "Identical evidence cutoff, period and registered assumptions do not establish actual causation or policy efficacy.",
                           "This is a bounded private alternative, not a new realistic period or scheduled city operation."]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True)
    parser.add_argument("--period",type=int,required=True)
    args=parser.parse_args()
    db=state.connect(args.db)
    try:print(json.dumps(advance(db,args.period),indent=2))
    finally:db.close()

if __name__=="__main__":main()
