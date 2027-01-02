"""Recover canonical executed government records into an explicit private SQLite history.

The original archive retains proposal content and the reported execution head,
not private SQLite event timestamps. Recovery creates a new local event chain
with the same canonical record identities; it never advances simulated time.
"""
import argparse
import json
from government import city_state as state, operating_world as world, operating_world_public as public

VERSION="private-executed-world-recovery-v1"

def canonical_records(root=state.ROOT):
    # Complete exact byte, semantic, predecessor and authority verification
    # before performing any writes to the caller's database.
    projection=public.public_projection(root)
    files=public.archive(root)
    manifest=json.loads(files["manifest.json"])
    expected=[]
    seen=set()
    def include(kind,obj):
        if obj["id"] not in seen:
            expected.append((kind,obj))
            seen.add(obj["id"])
        else:
            state.require(any(k==kind and r==obj for k,r in expected),"Archived record identity collision")
    for i,period in enumerate(projection["periods"],1):
        raw=files[f"periods/{i:06d}.json"]
        record=json.loads(raw)
        p=record["proposal"]
        wrapper=state.snapshot(root,p["cutoff"])
        agenda=world.frozen_agenda(wrapper,p["assumptions"]["agenda"],root)
        state.require(record["id"]==period["periodId"] and p["snapshotId"]==wrapper["id"]
                      and p["agendaId"]==agenda["id"],"Archive recovery record binding mismatch")
        include("snapshot",wrapper)
        include("proposal",agenda)
        include("proposal",record)
    state.require(len(expected)==manifest["localHistoryRecordCount"]==projection["execution"]["localHistoryRecordCount"],
                  "Archive recovery coverage mismatch")
    return expected,projection

def require_exact_prefix(db,expected,root):
    history=state.check_history(db,root=root)
    rows=db.execute("SELECT kind,record_id,body FROM records ORDER BY seq").fetchall()
    state.require(len(rows)<=len(expected),"Recovery refuses to replace an existing longer history")
    for row,(kind,obj) in zip(rows,expected):
        state.require(row==(kind,obj["id"],state.canonical(obj).decode()),
                      "Recovery requires an empty database or exact canonical archive prefix")
    state.require(history["recordCount"]==len(rows),"Recovery history changed during inspection")
    return history

def restore(db,*,root=state.ROOT):
    """Caller must coordinate exclusive writes to this private DB during recovery.

    Each canonical append is independently checked and committed. An interrupted
    recovery is resumed only from an exact verified prefix; no rows are removed.
    A concurrent or unrelated history is rejected rather than reset.
    """
    expected,projection=canonical_records(root)
    before=require_exact_prefix(db,expected,root)
    start=before["recordCount"]
    added=0
    for index,(kind,obj) in enumerate(expected[start:],start):
        current=require_exact_prefix(db,expected,root)
        state.require(current["recordCount"]==index,"Unexpected concurrent recovery write")
        result=state.append(db,kind,obj,root=root)
        state.require(result["created"] and result["id"]==obj["id"],"Recovery append did not create exact record")
        added+=1
        after=require_exact_prefix(db,expected,root)
        state.require(after["recordCount"]==index+1,"Unexpected recovery append coverage")
    final=require_exact_prefix(db,expected,root)
    ids=[obj["id"] for _,obj in expected]
    state.require(final["recordCount"]==len(expected) and [x["id"] for x in final["records"]]==ids,
                  "Incomplete canonical recovery")
    return {"schemaVersion":VERSION,"classification":"private_reconstructed_historical_records_not_new_execution",
            "sourceArchiveCommit":projection["archiveCommit"],"sourceProjectionId":projection["projectionId"],
            "originalExecutionHeadAsRecorded":projection["execution"]["recordedLocalHistoryHead"],
            "restoredLocalHead":final["head"],"originalPrivateEventChainReproduced":False,
            "canonicalRecordIds":ids,"previousRecordCount":start,"addedRecordCount":added,
            "restoredRecordCount":final["recordCount"],"restoredHistoricalPeriods":len(projection["periods"]),
            "canonicalReplayPassed":True,"newSimulatedPeriods":0,"newPolicyDecisions":0,
            "simulatedDecisionAdoptedDuringRestore":False,"actualLedgerPostings":[],
            "realWorldActionAllowed":False,"privateHistoryPublished":False,
            "scheduledCycleExecutionEstablished":False,
            "limitations":["Recovery reproduces canonical record content and identities, not the original private storage-event timestamps.",
                           "A new local storage-event chain is distinct from the recorded original execution head.",
                           "No new model execution, decision, simulated period or recurring operation is established."]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True,help="Explicit private database path outside checkout")
    args=parser.parse_args()
    db=state.connect(args.db)
    try:print(json.dumps(restore(db),indent=2))
    finally:db.close()

if __name__=="__main__":main()
