"""One bounded publisher request, exact-byte retention and lossless structural CSV intake.
Never publishes or admits source facts to the model. No retry or redirect.
"""
import csv, hashlib, io, json, os, sqlite3, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[2]
POLICY=ROOT/"warehouse/intake/discovery/20261211-federal-transfer-policy.json"
def now(): return datetime.now(timezone.utc).isoformat()
def sha(b): return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok: raise ValueError(msg)
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
def run(database,out):
    policy=json.loads(POLICY.read_text(encoding="utf-8"))
    out.mkdir(parents=True,exist_ok=False)
    r={"schemaVersion":"ns-bounded-acquisition-receipt-v1","sourceId":policy["id"],"sourceURL":policy["resourceURL"],"policySha256":sha(POLICY.read_bytes()),"startedAt":now(),"runId":os.environ.get("GITHUB_RUN_ID"),"commit":os.environ.get("GITHUB_SHA"),"requests":0,"rawBytesRetained":False,"httpStatus":None,"status":"not_started","publicationAllowed":False,"modelAdmissionAllowed":False,"retryAllowed":False,"independentReviewCompleted":False}
    try:
        require(os.environ.get("GITHUB_RUN_ATTEMPT")=="1","One initial run only; rerun prohibited")
        require(policy["requestLimit"]==1 and not policy["redirectAllowed"] and not policy["automaticRetryAllowed"],"Exact single-request policy required")
        require(policy["resourceURL"]=="https://open.canada.ca/data/dataset/4eee1558-45b7-4484-9336-e692897d393f/resource/bcd4035b-e4e4-4b51-868f-ca482e46ba76/download/equalization-entitlements.csv","Exact resource required")
        req=Request(policy["resourceURL"],headers={"User-Agent":"HalifaxData/1.0 (independent public finance research; bounded CSV intake)","Accept":"text/csv, application/octet-stream, text/plain","Accept-Encoding":"identity"})
        r["requests"]=1
        with build_opener(NoRedirect).open(req,timeout=policy["timeoutSeconds"]) as response:
            r["httpStatus"]=response.status
            require(response.status==200,"Unexpected response status")
            require(response.geturl()==policy["resourceURL"],"Unexpected response URL")
            r["contentType"]=response.headers.get("Content-Type")
            r["lastModified"]=response.headers.get("Last-Modified")
            r["etag"]=response.headers.get("ETag")
            require(response.headers.get("Content-Encoding","identity").lower()=="identity","Unexpected content encoding")
            raw=response.read(policy["maxBytes"]+1)
        require(0<len(raw)<=policy["maxBytes"],"Empty or oversized response")
        require(not raw.lstrip().lower().startswith((b"<!doctype html",b"<html",b"<?xml")),"Response is markup, not CSV")
        (out/"source-original.csv").write_bytes(raw)
        r.update(rawBytesRetained=True,rawBytes=len(raw),sha256=sha(raw),status="captured_pending_parse")
        text=raw.decode("utf-8-sig",errors="strict")
        require("\x00" not in text,"NUL in CSV")
        rows=list(csv.reader(io.StringIO(text,newline=""),strict=True))
        require(0<len(rows)<=20000 and all(len(row)<=500 for row in rows),"Invalid or excessive CSV dimensions")
        require(any(len(row)>1 for row in rows),"No comma-separated fields")
        # No header/units/grain guessed. Preserve every exact token including empty cells.
        db=sqlite3.connect(database)
        db.execute("PRAGMA foreign_keys=ON")
        require(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok","Baseline database integrity")
        existing={name:db.execute('SELECT count(*) FROM "'+name.replace('"','""')+'"').fetchone()[0] for (name,) in db.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        require(len(existing)==25 and existing["fiscal_facts"]==29 and existing["tender_observations"]==33670,"Unexpected warehouse baseline")
        db.executescript("""
        CREATE TABLE research_source_capture(source_id TEXT PRIMARY KEY,source_url TEXT NOT NULL,resource_id TEXT NOT NULL,licence TEXT NOT NULL,captured_at TEXT NOT NULL,sha256 TEXT NOT NULL,byte_count INTEGER NOT NULL,parse_status TEXT NOT NULL,publication_allowed INTEGER NOT NULL CHECK(publication_allowed=0),model_admission_allowed INTEGER NOT NULL CHECK(model_admission_allowed=0));
        CREATE TABLE research_csv_records(source_id TEXT NOT NULL REFERENCES research_source_capture(source_id),record_number INTEGER NOT NULL,field_count INTEGER NOT NULL,PRIMARY KEY(source_id,record_number));
        CREATE TABLE research_csv_cells(source_id TEXT NOT NULL,record_number INTEGER NOT NULL,field_number INTEGER NOT NULL,raw_token TEXT NOT NULL,PRIMARY KEY(source_id,record_number,field_number),FOREIGN KEY(source_id,record_number) REFERENCES research_csv_records(source_id,record_number));
        """)
        sid=policy["id"];captured=now()
        db.execute("INSERT INTO research_source_capture VALUES(?,?,?,?,?,?,?,?,0,0)",(sid,policy["resourceURL"],policy["resourceId"],policy["licence"],captured,sha(raw),len(raw),"structural_only_semantics_unreviewed"))
        db.executemany("INSERT INTO research_csv_records VALUES(?,?,?)",[(sid,i,len(row)) for i,row in enumerate(rows,1)])
        db.executemany("INSERT INTO research_csv_cells VALUES(?,?,?,?)",[(sid,i,j,token) for i,row in enumerate(rows,1) for j,token in enumerate(row,1)])
        for i,row in enumerate(rows,1):
            readback=[v[0] for v in db.execute("SELECT raw_token FROM research_csv_cells WHERE source_id=? AND record_number=? ORDER BY field_number",(sid,i))]
            require(readback==row,"CSV token readback mismatch")
        for table,count in existing.items():
            require(db.execute('SELECT count(*) FROM "'+table.replace('"','""')+'"').fetchone()[0]==count,"Baseline count changed")
        require(not db.execute("PRAGMA foreign_key_check").fetchall(),"Foreign key check")
        require(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok","Final integrity check")
        db.commit();db.close()
        # Profile is a source structure review aid, not automatic semantic definitions.
        widths={}
        for row in rows: widths[str(len(row))]=widths.get(str(len(row)),0)+1
        profile={"sourceId":sid,"recordCountIncludingHeadersAndFootnotes":len(rows),"cellCountIncludingHeadersAndFootnotes":sum(map(len,rows)),"rowWidths":widths,"firstRecords":rows[:8],"lastRecords":rows[-3:],"headerEstablished":False,"unitsEstablished":False,"periodCoverageEstablished":False,"semanticReview":"pending","columns":{"research_source_capture":{"source_id":"Stable research source ID.","source_url":"Exact request URL.","resource_id":"Publisher resource identifier.","licence":"Licence recorded by catalogue.","captured_at":"Acquisition timestamp, not reporting period.","sha256":"Original response SHA-256.","byte_count":"Original response byte length.","parse_status":"Structural ingestion state.","publication_allowed":"Publication authorization; false.","model_admission_allowed":"Model admission; false."},"research_csv_records":{"source_id":"Foreign key to source capture.","record_number":"One-based CSV logical record position, including metadata and blank records.","field_count":"Number of parsed fields in this logical record."},"research_csv_cells":{"source_id":"Source capture ID.","record_number":"CSV logical record position.","field_number":"One-based field position in record.","raw_token":"Exact decoded CSV field, empty retained; not necessarily a numeric observation."}}}
        (out/"source-profile.json").write_text(json.dumps(profile,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        r.update(status="structurally_ingested_research_only",capturedAt=captured,recordsIncludingHeaderAndNotes=len(rows),cellsIncludingHeaderAndNotes=sum(map(len,rows)),originalTablesPreserved=len(existing),roundTripPassed=True,foreignKeysPassed=True,integrityPassed=True,databaseSha256=sha(database.read_bytes()),semanticReviewRequired=True)
        print(json.dumps({"receipt":r,"profile":profile},ensure_ascii=False))
    except Exception as e:
        if isinstance(e,HTTPError): r["httpStatus"]=e.code
        r.update(status="held",failureType=type(e).__name__,failureMessage=str(e)[:250])
        raise
    finally:
        r["finishedAt"]=now()
        (out/"acquisition-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(r,ensure_ascii=False))
if __name__=="__main__":run(Path(sys.argv[1]),Path(sys.argv[2]))
