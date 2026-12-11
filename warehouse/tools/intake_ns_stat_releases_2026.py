"""Retain two exact new provincial statistics releases and ingest scoped numerical facts.
No source retries, redirects, publication or model admission. Prior research warehouse stays intact.
"""
import datetime as dt
import hashlib,json,os,re,sqlite3,sys
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError
from government import evidence_recovery

TERMS="https://www.novascotia.ca/copyright"
PUBLISHER="Government of Nova Scotia, Department of Finance and Treasury Board, Economics and Statistics"
SOURCES=[
 {"id":"ns-population-quarterly-2026-07-release-2026-09-23","url":"https://novascotia.ca/finance/statistics/news.asp?id=22372","title":"NOVA SCOTIA QUARTERLY POPULATION ESTIMATES AS OF JULY 1, 2026","releaseDate":"2026-09-23","scope":"Nova Scotia, July 1 population and second-quarter demographic changes; historical estimates as reported in this release, not current December population."},
 {"id":"ns-gdp-2025-release-2026-11-05","url":"https://novascotia.ca/finance/statistics/archive_news.asp?df=&dg=&dti=3&dto=0&id=22479","title":"PROVINCIAL GDP BY INCOME AND EXPENDITURE ACCOUNTS 2025","releaseDate":"2026-11-05","scope":"Nova Scotia calendar-year nominal GDP levels and real/nominal growth; this release includes historical revisions, not a fiscal-year forecast."}]
BASE_SHA="93c874f572f3c6d2995fe7303e09e5e2c3bb11d6b524e594db3015e68cd5bde4"
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
def norm(s):return re.sub(r"\s+"," ",s.replace("\u2019","'").replace("\u2018","'")).strip()
class HTMLText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"):self.skip+=1
    def handle_endtag(self,tag):
        if tag in ("script","style") and self.skip:self.skip-=1
    def handle_data(self,data):
        if not self.skip:self.parts.append(data)
def htmltext(raw,charset):
    p=HTMLText();p.feed(raw.decode(charset or "utf-8",errors="strict"));return norm(" ".join(p.parts))
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def parse(source,text):
    need(source["title"] in text,"Exact release title missing")
    date=dt.date.fromisoformat(source["releaseDate"])
    need(date.strftime("%B %d, %Y").replace(" 0"," ") in text or date.strftime("%B %d, %Y") in text,"Exact release date missing")
    facts=[]
    def extract(pattern):
        m=re.search(pattern,text,re.I)
        need(m is not None,"Required source pattern absent: "+pattern[:120])
        return m.groups(),m.group(0)
    def fact(metric,period,start,end,token,unit,excerpt,stage="reported_estimate"):
        clean=token.replace(",","").replace("+","")
        need(re.fullmatch(r"-?\d+(?:\.\d+)?",clean) is not None,"Numeric token")
        Decimal(clean)
        facts.append({"sourceId":source["id"],"metric":metric,"periodLabel":period,"periodStart":start,"periodEnd":end,"rawToken":token,"decimalText":clean,"unit":unit,"geography":"CA-NS","stage":stage,"sourceExcerpt":excerpt})
    if source["id"].startswith("ns-population"):
        g,e=extract(r"Nova Scotia's population was ([\d,]+) as of July 1, 2026, a gain of ([\d,]+) \(\+?([\d.]+)%\) from April 1, 2026")
        fact("population_estimate","2026-07-01","2026-07-01","2026-07-01",g[0],"persons",e)
        fact("quarterly_population_change","2026-Q2","2026-04-01","2026-06-30",g[1],"persons",e)
        fact("quarterly_population_growth","2026-Q2","2026-04-01","2026-06-30",g[2],"percent",e)
        specs=[
            (r"deaths \(([\d,]+)\) outnumber births \(([\d,]+)\)",["deaths","births"]),
            (r"immigrants \(([\d,]+)\) substantially outnumbered net emigrants \(([\d,]+)\)",["immigrants","net_emigrants"]),
            (r"non-permanent residents leaving Nova Scotia \(([\d,]+)\)\s+was outpaced by the number entering the province \(([\d,]+)\), leading to a net increase of ([\d,]+)",["non_permanent_residents_leaving","non_permanent_residents_entering","net_non_permanent_resident_change"]),
            (r"another province or territory \(([\d,]+)\) exceeded the number of Nova Scotians moving away to another province \(([\d,]+)\), resulting in a net interprovincial inflow of\s*([\d,]+)",["interprovincial_inflow","interprovincial_outflow","net_interprovincial_migration"])]
        for pattern,names in specs:
            g,e=extract(pattern)
            for name,token in zip(names,g):fact(name,"2026-Q2","2026-04-01","2026-06-30",token,"persons",e)
        g,e=extract(r"Nova Scotia's population grew ([\d.]+)% \(\+?([\d,]+)\) from July 1, 2025 to June 30, 2026")
        fact("annual_population_growth","2025-07-01–2026-06-30","2025-07-01","2026-06-30",g[0],"percent",e)
        fact("annual_population_change","2025-07-01–2026-06-30","2025-07-01","2026-06-30",g[1],"persons",e)
        vals={f["metric"]:Decimal(f["decimalText"]) for f in facts}
        need(vals["non_permanent_residents_entering"]-vals["non_permanent_residents_leaving"]==vals["net_non_permanent_resident_change"],"Non-permanent resident bridge")
        need(vals["interprovincial_inflow"]-vals["interprovincial_outflow"]==vals["net_interprovincial_migration"],"Interprovincial bridge")
        need(vals["births"]-vals["deaths"]+vals["immigrants"]-vals["net_emigrants"]+vals["net_non_permanent_resident_change"]+vals["net_interprovincial_migration"]==vals["quarterly_population_change"],"Quarterly population bridge")
        need(len(facts)==15,"Population fact count")
    else:
        g,e=extract(r"Nova Scotia's real GDP grew by ([\d.]+)% in 2025 following a revised ([\d.]+)% increase in 2024")
        for year,token,stage in [(2025,g[0],"reported_estimate"),(2024,g[1],"revised_estimate")]:fact("real_gdp_growth",str(year),f"{year}-01-01",f"{year}-12-31",token,"percent",e,stage)
        g,e=extract(r"growth in 2023 was revised down from [\d.]+% to ([\d.]+)%")
        fact("real_gdp_growth","2023","2023-01-01","2023-12-31",g[0],"percent",e,"revised_estimate")
        g,e=extract(r"Nominal GDP growth was revised from [\d.]+% in 2024 to ([\d.]+)% and from [\d.]+% in 2023 to ([\d.]+)%")
        for year,token in [(2024,g[0]),(2023,g[1])]:fact("nominal_gdp_growth",str(year),f"{year}-01-01",f"{year}-12-31",token,"percent",e,"revised_estimate")
        g,e=extract(r"nominal GDP in 2023 was revised down from the previous estimate of \$[\d.]+ billion to \$([\d.]+) billion")
        fact("nominal_gdp","2023","2023-01-01","2023-12-31",g[0],"CAD_billion",e,"revised_estimate")
        g,e=extract(r"Nominal GDP was \$([\d.]+) billion in 2024 and \$([\d.]+) billion in 2025")
        for year,token,stage in [(2024,g[0],"revised_estimate"),(2025,g[1],"reported_estimate")]:fact("nominal_gdp",str(year),f"{year}-01-01",f"{year}-12-31",token,"CAD_billion",e,stage)
        g,e=extract(r"Nova Scotia's nominal GDP growth was ([\d.]+)% in 2025")
        fact("nominal_gdp_growth","2025","2025-01-01","2025-12-31",g[0],"percent",e)
        need(len(facts)==9,"GDP fact count")
    need(len({(f["metric"],f["periodLabel"]) for f in facts})==len(facts),"Duplicate metric/period")
    return facts

FIELDS={
 "research_ns_stat_releases":{"source_id":"Stable release identity; primary key.","source_url":"Exact official release URL.","title":"Official release title.","publisher":"Provincial publishing department.","release_date":"Reported release date; vintage, not observation or capture date.","captured_at":"UTC download timestamp.","raw_sha256":"SHA-256 of unchanged source HTML bytes.","raw_bytes":"Length of unchanged HTML.","copyright_url":"Publisher copyright conditions.","scope":"Observation scope and use limits.","publication_allowed":"Always false for this research intake."},
 "research_ns_stat_facts":{"source_id":"Foreign key to release; part of composite primary key.","metric":"Controlled statistical measure; part of composite primary key.","period_label":"Reporting period/date, not release or capture date; part of composite primary key.","period_start":"Calendar period start; point-in-time measures use same start and end.","period_end":"Calendar period end; not fiscal-year end unless explicitly stated.","raw_token":"Numeric token as printed, without unit symbol; comma and original precision retained.","decimal_text":"Exact decimal text without thousands separators, no floating point conversion.","unit":"Persons, percentage points expressed as percent, or CAD billions as reported. GDP levels and growth cannot be added.","geography":"CA-NS, province; not HRM or Halifax CMA.","stage":"Reported or revised estimate from this vintage; not audited fiscal actual.","source_excerpt":"Matched official text for private research provenance; not approved for public reproduction."}
}
def main(database,out):
    need(os.environ.get("GITHUB_RUN_ATTEMPT")=="1","No rerun")
    need(dt.datetime.now(dt.timezone.utc).date()==dt.date(2026,12,11),"Fixed review date")
    need(sha(database.read_bytes())==BASE_SHA,"Exact prior 27-table warehouse hash required")
    out.mkdir(parents=True,exist_ok=False)
    r={"schemaVersion":"ns-stat-releases-research-batch-v1","runId":os.environ.get("GITHUB_RUN_ID"),"commit":os.environ.get("GITHUB_SHA"),"startedAt":now(),"priorDatabaseSha256":BASE_SHA,"requests":0,"sources":[],"publicationAllowed":False,"modelAdmissionAllowed":False,"recurringCollectionEstablished":False}
    db=sqlite3.connect(database);db.execute("PRAGMA foreign_keys=ON")
    prior={t:db.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for (t,) in db.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    need(len(prior)==27 and prior["research_boc_overnight_rate"]==245,"Prior capture missing")
    db.executescript("""
    CREATE TABLE research_ns_stat_releases(source_id TEXT PRIMARY KEY,source_url TEXT NOT NULL,title TEXT NOT NULL,publisher TEXT NOT NULL,release_date TEXT NOT NULL,captured_at TEXT NOT NULL,raw_sha256 TEXT NOT NULL,raw_bytes INTEGER NOT NULL,copyright_url TEXT NOT NULL,scope TEXT NOT NULL,publication_allowed INTEGER NOT NULL CHECK(publication_allowed=0));
    CREATE TABLE research_ns_stat_facts(source_id TEXT NOT NULL REFERENCES research_ns_stat_releases(source_id),metric TEXT NOT NULL,period_label TEXT NOT NULL,period_start TEXT NOT NULL,period_end TEXT NOT NULL,raw_token TEXT NOT NULL,decimal_text TEXT NOT NULL,unit TEXT NOT NULL,geography TEXT NOT NULL,stage TEXT NOT NULL,source_excerpt TEXT NOT NULL,PRIMARY KEY(source_id,metric,period_label));
    """)
    try:
        restrictions=evidence_recovery.inspect()
        held=set(restrictions["allResearchRestrictionURLs"])|set(restrictions["restrictions"]["reviewRequiredBeforeAnyRetryURLs"])
        # No same endpoint family retry; a new path is not automatically safe.
        need(not any("/finance/statistics/" in (urlsplit(u).path or "").lower() and (urlsplit(u).hostname or "").endswith("novascotia.ca") for u in held),"Existing provincial statistics endpoint hold")
        failed=False
        for source in SOURCES:
            rec={**source,"requests":0,"httpStatus":None,"rawBytesRetained":False,"status":"not_started","retryAllowed":False}
            r["sources"].append(rec)
            if failed:
                rec["status"]="withheld_after_related_failure";continue
            try:
                need(source["url"] not in held,"Held source")
                req=Request(source["url"],headers={"Accept":"text/html","Accept-Encoding":"identity","User-Agent":"HalifaxData/1.0 (bounded noncommercial research)"})
                rec["requests"]=1;r["requests"]+=1
                with build_opener(NoRedirect).open(req,timeout=25) as resp:
                    rec["httpStatus"]=resp.status
                    need(resp.status==200 and resp.geturl()==source["url"],"Unexpected response")
                    need(resp.headers.get_content_type()=="text/html" and resp.headers.get("Content-Encoding","identity").lower()=="identity","Unexpected representation")
                    charset=resp.headers.get_content_charset() or "utf-8"
                    raw=resp.read(1048577)
                need(0<len(raw)<=1048576,"Invalid byte count")
                (out/(source["id"]+".html")).write_bytes(raw)
                rec.update(rawBytesRetained=True,rawBytes=len(raw),rawSha256=sha(raw),capturedAt=now(),charset=charset,status="captured_pending_semantics")
                facts=parse(source,htmltext(raw,charset))
                with db:
                    db.execute("INSERT INTO research_ns_stat_releases VALUES(?,?,?,?,?,?,?,?,?,?,0)",(source["id"],source["url"],source["title"],PUBLISHER,source["releaseDate"],rec["capturedAt"],rec["rawSha256"],len(raw),TERMS,source["scope"]))
                    vals=[tuple(f[k] for k in ("sourceId","metric","periodLabel","periodStart","periodEnd","rawToken","decimalText","unit","geography","stage","sourceExcerpt")) for f in facts]
                    db.executemany("INSERT INTO research_ns_stat_facts VALUES(?,?,?,?,?,?,?,?,?,?,?)",vals)
                    need(db.execute("SELECT * FROM research_ns_stat_facts WHERE source_id=? ORDER BY metric,period_label",(source["id"],)).fetchall()==sorted(vals,key=lambda x:(x[1],x[2])),"Fact readback")
                (out/(source["id"]+"-facts.json")).write_text(json.dumps({"source":source,"facts":facts,"fields":FIELDS,"rights":{"copyright":TERMS,"attribution":PUBLISHER+"; Crown copyright acknowledged; unofficial research; no endorsement.","publicationAllowed":False,"commercialReuseAllowed":False}},ensure_ascii=False,indent=2)+"\n")
                rec.update(status="normalized_research_ingested",facts=len(facts),exactReadbackPassed=True)
            except Exception as e:
                if isinstance(e,HTTPError):rec["httpStatus"]=e.code
                rec.update(status="held",failureType=type(e).__name__,failureMessage=str(e)[:250]);failed=True
            finally:rec["finishedAt"]=now()
        for t,n in prior.items():need(db.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0]==n,"Previous table count changed")
        need(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall(),"Database integrity")
        r.update(priorTablesPreserved=len(prior),sourcesIngested=db.execute("SELECT count(*) FROM research_ns_stat_releases").fetchone()[0],factsIngested=db.execute("SELECT count(*) FROM research_ns_stat_facts").fetchone()[0],integrityPassed=True,foreignKeysPassed=True)
        db.commit()
    finally:
        db.close()
        r.update(finishedAt=now(),databaseSha256=sha(database.read_bytes()))
        (out/"batch-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
        (out/"field-dictionary.json").write_text(json.dumps(FIELDS,indent=2)+"\n")
        print(json.dumps(r,ensure_ascii=False))
    need(r.get("sourcesIngested",0)>0,"No normalized source admitted to research warehouse")
if __name__=="__main__":main(Path(sys.argv[1]),Path(sys.argv[2]))
