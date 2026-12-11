"""Bounded new 2026 Bank of Canada observation window, not a retry of any held source.
Research warehouse only. Retain exact response, normalized observations and receipt.
"""
import datetime as dt
from decimal import Decimal
import hashlib,json,os,re,sqlite3,sys
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError
from government import evidence_recovery
from government.boc_overnight_capture import decode

URL="https://www.bankofcanada.ca/valet/observations/V39079/json?start_date=2026-01-01&end_date=2026-12-10"
TERMS="https://www.bankofcanada.ca/terms/"
SERIES="V39079"
START=dt.date(2026,1,1)
END=dt.date(2026,12,10)
SOURCE="boc-overnight-2026-through-dec10"
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def run(database,out):
    out.mkdir(parents=True,exist_ok=False)
    r={"schemaVersion":"boc-new-window-research-intake-v1","sourceId":SOURCE,"sourceURL":URL,"series":SERIES,"publisher":"Bank of Canada","terms":TERMS,"attribution":"Bank of Canada; HalifaxData normalizes source dates and retains exact reported value tokens; no endorsement.","checkedOn":"2026-12-11","apiGuide":"https://www.bankofcanada.ca/valet-api-how-to/","startDate":START.isoformat(),"endDate":END.isoformat(),"unit":"percent","geography":"Canada","frequency":"business_daily","classification":"national_monetary_policy_context_not_provincial_borrowing_rate","runId":os.environ.get("GITHUB_RUN_ID"),"commit":os.environ.get("GITHUB_SHA"),"requests":0,"httpStatus":None,"startedAt":now(),"rawBytesRetained":False,"publicationAllowed":False,"modelAdmissionAllowed":False,"retryAllowed":False,"independentReviewCompleted":False,"status":"not_started"}
    try:
        need(os.environ.get("GITHUB_RUN_ATTEMPT")=="1","One initial run only")
        need(dt.datetime.now(dt.timezone.utc).date()==dt.date(2026,12,11),"Fixed source review date")
        # Respect both original and later known source restriction records.
        restrictions=evidence_recovery.inspect()
        held=set(restrictions["allResearchRestrictionURLs"])|set(restrictions["restrictions"]["reviewRequiredBeforeAnyRetryURLs"])
        for u in held:
            h=(urlsplit(u).hostname or "").lower()
            need(not any(h==d or h.endswith("."+d) for d in ("bankofcanada.ca","banqueducanada.ca")),"Related publisher restriction")
        req=Request(URL,headers={"Accept":"application/json","Accept-Encoding":"identity","User-Agent":"HalifaxData-historical-macro-context/1.0"})
        r["requests"]=1
        with build_opener(NoRedirect).open(req,timeout=40) as resp:
            r["httpStatus"]=resp.status
            need(resp.status==200 and resp.geturl()==URL,"Unexpected response")
            need(resp.headers.get_content_type()=="application/json" and resp.headers.get("Content-Encoding","identity")=="identity","Unexpected representation")
            raw=resp.read(262145)
        need(0<len(raw)<=262144,"Response size")
        (out/"source-original.json").write_bytes(raw)
        r.update(rawBytesRetained=True,rawBytes=len(raw),rawSha256=sha(raw),status="captured_pending_validation")
        d=decode(raw)
        need(type(d) is dict and set(d)=={"terms","seriesDetail","observations"} and d["terms"]=={"url":TERMS},"Exact response/terms schema")
        need(set(d["seriesDetail"])=={SERIES},"Series mismatch")
        m=d["seriesDetail"][SERIES]
        need("target" in (m["label"]+" "+m["description"]).lower() and "overnight rate" in (m["label"]+" "+m["description"]).lower(),"Measure identity")
        if "metadata" in m:
            need(m["metadata"].get("unit")=="Percent" and m["metadata"].get("frequency")=="Business daily","Unit/frequency")
        obs=d["observations"];need(type(obs) is list and 0<len(obs)<=261,"Observation count")
        rows=[];seen=set()
        for row in obs:
            need(type(row) is dict and set(row)=={"d",SERIES},"Observation schema")
            date=dt.date.fromisoformat(row["d"]);need(START<=date<=END and date.weekday()<5 and date not in seen,"Date scope/duplicate");seen.add(date)
            need(type(row[SERIES]) is dict and set(row[SERIES])=={"v"},"Value schema")
            value=row[SERIES]["v"]
            need(type(value) is str and re.fullmatch(r"\d{1,2}(?:\.\d{1,6})?",value) is not None and 0<=Decimal(value)<=25,"Value representation")
            rows.append((date.isoformat(),value))
        rows.sort()
        missing=[(START+dt.timedelta(days=i)).isoformat() for i in range((END-START).days+1) if (START+dt.timedelta(days=i)).weekday()<5 and START+dt.timedelta(days=i) not in seen]
        captured=now();db=sqlite3.connect(database)
        db.execute("PRAGMA foreign_keys=ON")
        baseline={t:db.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for (t,) in db.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        need(len(baseline)==25 and baseline["fiscal_facts"]==29,"Exact retained warehouse scope")
        db.executescript("""
        CREATE TABLE research_boc_captures(source_id TEXT PRIMARY KEY,source_url TEXT NOT NULL,series_id TEXT NOT NULL,observation_start TEXT NOT NULL,observation_end TEXT NOT NULL,captured_at TEXT NOT NULL,raw_sha256 TEXT NOT NULL,raw_bytes INTEGER NOT NULL,terms_url TEXT NOT NULL,geography TEXT NOT NULL,unit TEXT NOT NULL,model_admission_allowed INTEGER NOT NULL CHECK(model_admission_allowed=0));
        CREATE TABLE research_boc_overnight_rate(source_id TEXT NOT NULL REFERENCES research_boc_captures(source_id),observation_date TEXT NOT NULL,rate_percent_as_reported TEXT NOT NULL,PRIMARY KEY(source_id,observation_date));
        """)
        db.execute("INSERT INTO research_boc_captures VALUES(?,?,?,?,?,?,?,?,?,?,?,0)",(SOURCE,URL,SERIES,START.isoformat(),END.isoformat(),captured,sha(raw),len(raw),TERMS,"Canada","percent"))
        db.executemany("INSERT INTO research_boc_overnight_rate VALUES(?,?,?)",[(SOURCE,date,value) for date,value in rows])
        need(db.execute("SELECT observation_date,rate_percent_as_reported FROM research_boc_overnight_rate ORDER BY observation_date").fetchall()==rows,"Exact row readback")
        for t,n in baseline.items():need(db.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0]==n,"Prior table row count changed")
        need(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall(),"Warehouse integrity")
        db.commit();db.close()
        fields={"research_boc_captures":{"source_id":"Stable fixed-window capture identity; PK.","source_url":"Exact source request URL.","series_id":"Publisher Valet series identifier V39079.","observation_start":"Requested first observation date.","observation_end":"Requested last observation date; not capture date.","captured_at":"Acquisition timestamp.","raw_sha256":"Exact original response digest.","raw_bytes":"Length of original response bytes.","terms_url":"Publisher terms link.","geography":"Canada, national policy measure.","unit":"Percent, not a fraction.","model_admission_allowed":"False until independent review."},"research_boc_overnight_rate":{"source_id":"Foreign key to capture.","observation_date":"Reported business-day date, not capture date; composite key with source_id.","rate_percent_as_reported":"Exact source numeric text in percent; national target for overnight rate, not a provincial borrowing or contractual interest rate."}}
        projection={"schemaVersion":"boc-overnight-2026-research-v1","sourceId":SOURCE,"sourceURL":URL,"terms":TERMS,"rawSha256":sha(raw),"capturedAt":captured,"unit":"percent","geography":"Canada","classification":r["classification"],"reportedDays":len(rows),"missingWeekdays":missing,"observations":[{"observationDate":date,"ratePercentAsReported":value} for date,value in rows],"fields":fields,"modelAdmissionAllowed":False,"publicationAllowed":False}
        (out/"normalized-projection.json").write_text(json.dumps(projection,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        r.update(status="normalized_research_ingested",capturedAt=captured,observations=len(rows),firstObservation=rows[0][0],lastObservation=rows[-1][0],missingWeekdays=missing,originalTablesPreserved=len(baseline),exactReadbackPassed=True,integrityPassed=True,foreignKeysPassed=True,databaseSha256=sha(database.read_bytes()),newTables=2,newColumns=15)
    except Exception as e:
        if isinstance(e,HTTPError):r["httpStatus"]=e.code
        r.update(status="held",failureType=type(e).__name__,failureMessage=str(e)[:250])
        raise
    finally:
        r["finishedAt"]=now()
        (out/"acquisition-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(r,ensure_ascii=False))
if __name__=="__main__":run(Path(sys.argv[1]),Path(sys.argv[2]))
