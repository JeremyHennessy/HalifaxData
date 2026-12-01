"""Read-only, explicitly selected private simulation history; no collection state."""
import contextlib
import json
import os
import sqlite3
from pathlib import Path
from government import city_state as state, audit_prefix

MAX_FILE_BYTES=64*1024*1024
MAX_RECORDS=64
MAX_BODY_BYTES=32*1024*1024
COLUMNS=("seq","kind","record_id","body","prior_hash","event_hash","stored_at")
OBJECTS={("table","records"),("trigger","records_no_update"),("trigger","records_no_delete")}

def private_path(path,root=state.ROOT):
    p=Path(path).expanduser().absolute()
    state.require(p.is_file() and not any(x.is_symlink() for x in (p,*p.parents)),"Existing regular private simulation DB required")
    p=p.resolve()
    state.require(not p.is_relative_to(Path(root).resolve()),"Simulation history must be outside checkout")
    state.require(0<p.stat().st_size<=MAX_FILE_BYTES,"Private history file exceeds inspection bound")
    if os.name=="posix":
        state.require(p.stat().st_mode&0o077==0 and p.parent.stat().st_mode&0o077==0,"Private file and directory permissions required")
    return p

@contextlib.contextmanager
def open_readonly(path,root=state.ROOT):
    p=private_path(path,root)
    db=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=5,isolation_level=None)
    try:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,MAX_BODY_BYTES)
        objects={(kind,name) for kind,name in db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
        state.require(objects==OBJECTS,"Not the exact private simulation-history schema")
        sql=db.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='records'").fetchone()[0]
        state.require(sql.upper().startswith("CREATE TABLE RECORDS("),"Unexpected records table type")
        state.require(tuple(row[1] for row in db.execute("PRAGMA table_info(records)"))==COLUMNS,"History column identity mismatch")
        yield db
    finally:
        db.close()

def bounded(db):
    count,total=db.execute("SELECT count(*),coalesce(sum(length(CAST(body AS BLOB))),0) FROM records").fetchone()
    state.require(count<=MAX_RECORDS and total<=MAX_BODY_BYTES,"History exceeds full replay inspection bound; no truncated result")

def inspect(path,*,root=state.ROOT):
    with open_readonly(path,root) as db:
        db.execute("BEGIN")
        try:
            bounded(db)
            h=state.check_history(db,root=root)
            rows=[]
            for seq,kind,rid,body in db.execute("SELECT seq,kind,record_id,body FROM records ORDER BY seq"):
                obj=json.loads(body)
                if kind=="snapshot":
                    record={"seq":seq,"kind":kind,"id":rid,"cutoff":obj["state"]["cutoff"],"schemaVersion":obj["state"]["schemaVersion"],"mode":None,"decisionStatus":None}
                else:
                    p=obj["proposal"]
                    record={"seq":seq,"kind":kind,"id":rid,"cutoff":p.get("cutoff"),"schemaVersion":p["schemaVersion"],"mode":p.get("mode"),"decisionStatus":p.get("decision",{}).get("status")}
                rows.append(record)
            state.require(len(rows)==h["recordCount"],"History snapshot changed")
            result={"schemaVersion":"private-simulation-history-summary-v1","classification":h["classification"],
                    "recordCount":h["recordCount"],"historyHead":h["head"],"records":rows,"fullLocalReplayPassed":True,
                    "readOnly":True,"privatePathExposed":False,"rawRecordBodiesExposed":False,
                    "externallyAnchored":False,"independentReviewCompleted":False,"actualLedgerPostings":[],
                    "realWorldActionAllowed":False,"collectionAuthorized":False,"operationalSchedulingAuthorized":False}
            db.execute("COMMIT")
            return result
        except BaseException:
            db.execute("ROLLBACK")
            raise

def compare(path,*,expected_count,expected_head,root=state.ROOT):
    with open_readonly(path,root) as db:
        # Use one locked read snapshot through the existing independent prefix
        # checker. A progress handler bounds an unexpectedly expensive query.
        bounded(db)
        return audit_prefix.verify(db,expected_count=expected_count,expected_head=expected_head,root=root)
