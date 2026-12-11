"""Append two distinct provincial statistical releases to the cumulative research warehouse.
One request per reviewed URL; no redirects/retries, no raw publication or production admission.
"""
import datetime as dt
import hashlib,json,os,re,sqlite3,sys
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request,build_opener
from government import evidence_recovery
from warehouse.tools.intake_ns_stat_releases_2026 import HTMLText,htmltext,NoRedirect,PUBLISHER,TERMS

BASE_SHA="d743f4b797b05a67d085a339ecd3a430b2884ee8409f81ba10aa6370d2ee2c28"
SOURCES=[
 {"id":"ns-ccofog-2025-release-2026-11-26","url":"https://novascotia.ca/finance/statistics/news.asp?id=22528","title":"GOVERNMENT EXPENDITURE BY FUNCTION, 2025","releaseDate":"2026-11-26","scope":"Consolidated provincial-local CCOFOG government expenditure per capita; 2025 reference year, not provincial Public Accounts. Population denominator July 1, 2025 per release. Rounded published values, not payments."},
 {"id":"ns-housing-stock-q3-2026-release-2026-11-30","url":"https://novascotia.ca/finance/statistics/archive_news.asp?df=&dg=&dti=36&dto=0&id=22534","title":"HOUSING STOCK, Q3 2026","releaseDate":"2026-11-30","scope":"Province-wide residential housing stock, Q3 2026 release vintage. Stock, tenure and dwelling-type classifications overlap; private/occupied breakdown unavailable."}]
# Each selector is an exact text-context pattern checked against an independent
# reading of the release. Values are parsed from captured source, not these expectations.
N=r"([\d,]+(?:\.\d+)?)"
D=r"\$"+N
TOP=[
 ("total",r"Total per capita expenditures by provincial-local government function added up to "+D+r" in Nova Scotia","19189"),
 ("health",r"Nova Scotia's health expenditures of "+D+r" per capita","7658"),
 ("education",r"Nova Scotia's education spending of "+D+r" per capita","3423"),
 ("social_protection",r"expenditures on social protection amounted to "+D+r" per capita in Nova Scotia","1553"),
 ("general_public_service",r"General public service expenditures \(consolidated provincial-local\) were "+D+r" per capita in Nova Scotia","2197"),
 ("economic_affairs",r"Overall per capita spending on economic affairs in Nova Scotia was "+D,"1535"),
 ("public_order_safety",r"Expenditures on public order and safety were \$1,026 per capita in Canada and "+D+r" per capita in Nova Scotia","983"),
 ("recreation_culture",r"Spending on recreation and cultural services was \$479 per capita across Canada and "+D+r" per capita in Nova Scotia","451"),
 ("environmental_protection",r"Nova Scotia's expenditures on environmental protection were "+D+r" per capita","429"),
 ("housing_community_amenities",r"spending on housing and community amenities amounted to \$296 per capita nationally and "+D+r" per capita in Nova Scotia","960"),
]
SUB=[
 ("health","hospitals",r"hospitals \("+D+r" per capita\)","5368"),
 ("health","outpatient_services",r"outpatient services \("+D+r" per capita","729"),
 ("health","public_health_services",r"public health services \("+D+r" per capita\)","325"),
 ("health","medical_equipment_appliances",r"medical equipment and appliances \("+D+r" per capita\)","426"),
 ("education","universities",r"spending on universities \("+D+r" per capita\)","1126"),
 ("education","primary_secondary",r"expenditures for primary/secondary education \("+D+r" per capita\)","1941"),
 ("social_protection","sickness_disability",r"sickness/disability \("+D+r" per capita\)","478"),
 ("social_protection","social_exclusion",r"social exclusion \("+D+r" per capita\)","59"),
 ("social_protection","old_age",r"old age \("+D+r" per capita\)","27"),
 ("social_protection","housing",r"housing \("+D+r" per capita\)","262"),
 ("social_protection","family_children",r"family/children \("+D+r" per capita\)","236"),
 ("social_protection","unemployment",r"expenditures per capita on unemployment were "+D+r" per capita","492"),
 ("general_public_service","public_debt_transactions",D+r" per capita in public debt transactions","810"),
 ("general_public_service","general_government_services",D+r" per capita in general provincial-local government services","683"),
 ("general_public_service","executive_legislative_financial_fiscal",D+r" per capita in executive/legislative/financial/fiscal affairs","672"),
 ("general_public_service","basic_research",D+r" per capita in basic research","11"),
 ("economic_affairs","transportation",r"Nova Scotia's expenditures on transportation \("+D+r" per capita\)","748"),
 ("public_order_safety","police",r"Police services \("+D+r" per capita","387"),
 ("public_order_safety","law_courts",r"law courts \("+D+r" per capita","145"),
 ("public_order_safety","fire_protection",r"fire protection services \("+D+r" per capita","114"),
 ("public_order_safety","prisons",r"expenditures on prisons \("+D+r" per capita\)","49"),
 ("environmental_protection","biodiversity",r"expenditures on protection of biodiversity \("+D+r" per capita\)","47"),
 ("environmental_protection","waste_water_management",r"waste water management \("+D+r" per capita\)","132"),
 ("environmental_protection","pollution_abatement",r"pollution abatement \("+D+r" per capita\)","40"),
 ("environmental_protection","waste_management",r"waste management \("+D+r" per capita\)","84"),
 ("housing_community_amenities","unclassified",r"unclassified activities \("+D+r" per capita\)","767"),
 ("housing_community_amenities","water_supply",r"expenditures on water supply \("+D+r" per capita\)","90"),
 ("housing_community_amenities","housing_community_development",r"housing/community development \("+D+r" per capita\)","68"),
 ("housing_community_amenities","street_lighting",r"expenditures on street lighting among provinces \("+D+r" per capita\)","36"),
]
NATIONAL=[
 ("total",r"national average of "+D+r" per capita","19004"),
 ("health",r"national average for health expenditures was "+D+r" per capita","6617"),
 ("education",r"national average among provincial-local governments \("+D+r" per capita\)","3236"),
 ("social_protection",r"national average provincial-local expenditure on social protection was "+D+r" per capita","2641"),
 ("general_public_service",r"national average of "+D+r" per capita","2243"),
 ("economic_affairs",r"national average spending on economic affairs was "+D+r" in 2025","2061"),
 ("public_order_safety",r"Expenditures on public order and safety were "+D+r" per capita in Canada","1026"),
 ("recreation_culture",r"Spending on recreation and cultural services was "+D+r" per capita across Canada","479"),
 ("environmental_protection",r"National consolidated provincial-local spending on environmental protection was "+D+r" per capita","405"),
 ("housing_community_amenities",r"spending on housing and community amenities amounted to "+D+r" per capita nationally","296"),
]
HOUSING=[
 ("housing_stock",r"Nova Scotia had a housing stock of "+N+r" units","506844","dwellings"),
 ("housing_stock_qoq_growth",r"Nova Scotia had a housing stock of [\d,]+ units, up "+N+r"% from Q2 2026","0.32","percent"),
 ("housing_stock_yoy_growth",r"Nova Scotia's housing stock has grown by "+N+r"%","1.4","percent"),
 ("housing_stock_per_1000",r"Nova Scotia's housing stock amounts to "+N+r" units per 1,000 residents","459.3","dwellings_per_1000_residents"),
 ("owned_stock_per_1000",r"housing stock includes "+N+r" units per 1,000 residents of owned stock","299.8","dwellings_per_1000_residents"),
 ("rented_stock_per_1000",N+r" units per 1,000 residents of rented stock","155.9","dwellings_per_1000_residents"),
 ("band_stock_per_1000",N+r" units per 1,000 residents in band housing stock","3.7","dwellings_per_1000_residents"),
 ("single_houses_per_1000",r"single houses \("+N+r" units per 1,000 residents\)","287.0","dwellings_per_1000_residents"),
 ("apartments_per_1000",r"apartments \("+N+r" units per 1,000 residents\)","120.6","dwellings_per_1000_residents"),
 ("mobile_home_share",r"though this is only "+N+r"% of the province's housing stock","3.7","percent"),
 ("privately_held_stock_share",r"Privately-held housing amounted to "+N+r"% of Nova Scotia's housing stock","96.6","percent")
]
FIELDS={"research_ns_functional_expenditure":{
 "source_id":"Foreign key to captured release; composite key.",
 "geography":"CA-NS or CA provincial-local comparison, excluding federal government; not municipal-only.",
 "reference_year":"CCOFOG reference year as published; fiscal-year mapping follows source convention.",
 "function_id":"Stable local category identifier; not an official CCOFOG classification code.",
 "parent_function_id":"Local parent category or null for total. Subfunctions are partial and not additive with parent.",
 "level":"total, function or selected_subfunction. Use only non-overlapping levels.",
 "raw_token":"Exact numeric text matched in the source without dollar symbol.",
 "decimal_text":"Exact decimal text with commas removed, no floating-point conversion.",
 "unit":"CAD per capita as displayed, rounded to whole dollars.",
 "reporting_perimeter":"Consolidated provincial-territorial and local government, not Public Accounts or vendor payment ledger.",
 "accounting_basis":"International government financial statistical standard, CCOFOG.",
 "source_excerpt":"Short source context retained for private verification; not cleared for republication."
}}
METRICS={
 "housing_stock":"Reported total dwelling stock, not completions, vacant units or available listings.",
 "housing_stock_qoq_growth":"Q3 2026 stock change versus Q2 2026, percent as published.",
 "housing_stock_yoy_growth":"Q3 2026 stock change versus Q3 2025, percent as published.",
 "housing_stock_per_1000":"Reported total stock divided by source population denominator and scaled to 1,000 residents.",
 "owned_stock_per_1000":"Source tenure classification owned housing per 1,000 residents.",
 "rented_stock_per_1000":"Source tenure classification rented housing per 1,000 residents.",
 "band_stock_per_1000":"Source reported band housing category per 1,000 residents; not a count of individuals or households.",
 "single_houses_per_1000":"Single houses per 1,000 residents; dwelling type overlaps tenure.",
 "apartments_per_1000":"Apartments per 1,000 residents; dwelling type overlaps tenure.",
 "mobile_home_share":"Mobile homes as share of all provincial housing stock, percent.",
 "privately_held_stock_share":"Privately-held housing share of all provincial housing stock, percent; not occupancy or homeownership rate."
}
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def find(text,pattern,expected):
    matches=list(re.finditer(pattern,text,re.I))
    # Require the independently reviewed token at the exact source context.
    valid=[m for m in matches if Decimal(m.group(1).replace(",",""))==Decimal(expected)]
    need(len(valid)==1,"Missing/ambiguous verified token for "+pattern[:140])
    m=valid[0];token=m.group(1)
    return token,token.replace(",",""),m.group(0)
def functional(s,text):
    rows=[]
    for geo,top in [("CA-NS",TOP),("CA",NATIONAL)]:
        for k,pat,expected in top:
            token,value,excerpt=find(text,pat,expected)
            rows.append((s["id"],geo,2025,k,None if k=="total" else "total","total" if k=="total" else "function",token,value,"CAD_per_capita","consolidated_provincial_local","CCOFOG_government_finance_statistics",excerpt))
    for parent,k,pat,expected in SUB:
        token,value,excerpt=find(text,pat,expected)
        rows.append((s["id"],"CA-NS",2025,k,parent,"selected_subfunction",token,value,"CAD_per_capita","consolidated_provincial_local","CCOFOG_government_finance_statistics",excerpt))
    totals={r[1]:Decimal(r[7]) for r in rows if r[5]=="total"}
    components={g:sum(Decimal(r[7]) for r in rows if r[1]==g and r[5]=="function") for g in totals}
    need(totals["CA-NS"]==components["CA-NS"],"Nova Scotia nine-function total mismatch")
    # National figures are rounded; retain any rounding difference rather than altering data.
    need(abs(totals["CA"]-components["CA"])<=5,"National total outside rounding tolerance")
    return rows,{g:{"reported":str(totals[g]),"sumFunctions":str(components[g]),"roundingResidual":str(totals[g]-components[g])} for g in totals}
def housing(s,text):
    rows=[]
    for key,pat,expected,unit in HOUSING:
        token,value,excerpt=find(text,pat,expected)
        rows.append((s["id"],key,"2026-Q3","2026-07-01","2026-09-30",token,value,unit,"CA-NS","reported_estimate",excerpt))
    d={r[1]:Decimal(r[6]) for r in rows}
    residual=d["owned_stock_per_1000"]+d["rented_stock_per_1000"]+d["band_stock_per_1000"]-d["housing_stock_per_1000"]
    need(abs(residual)<=Decimal("0.2"),"Tenure rounding residual")
    return rows,{"tenureRoundedResidualUnitsPer1000":str(residual)}
def capture(database,out):
    need(os.environ.get("GITHUB_RUN_ATTEMPT")=="1","No rerun")
    need(dt.datetime.now(dt.timezone.utc).date()==dt.date(2026,12,11),"Fixed review date")
    need(sha(database.read_bytes())==BASE_SHA,"Exact cumulative database required")
    out.mkdir(parents=True,exist_ok=False)
    r={"schemaVersion":"ns-functional-housing-research-batch-v1","runId":os.environ.get("GITHUB_RUN_ID"),"commit":os.environ.get("GITHUB_SHA"),"startedAt":now(),"priorDatabaseSha256":BASE_SHA,"sources":[],"requests":0,"publicationAllowed":False,"modelAdmissionAllowed":False,"recurringCollectionEstablished":False}
    db=sqlite3.connect(database);db.execute("PRAGMA foreign_keys=ON")
    tables=[t[0] for t in db.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    oldcounts={t:db.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0] for t in tables}
    need(len(tables)==29 and oldcounts["research_ns_stat_facts"]==24 and oldcounts["research_boc_overnight_rate"]==245,"Prior source counts")
    prior_source_ids={x[0] for x in db.execute("SELECT source_id FROM research_ns_stat_releases")}
    try:
        holds=evidence_recovery.inspect()
        held=set(holds["allResearchRestrictionURLs"])|set(holds["restrictions"]["reviewRequiredBeforeAnyRetryURLs"])
        need(not any("/finance/statistics/" in (urlsplit(u).path or "").lower() and (urlsplit(u).hostname or "").endswith("novascotia.ca") for u in held),"Existing statistics endpoint hold")
        failed=False
        for s in SOURCES:
            rec={**s,"requests":0,"httpStatus":None,"rawBytesRetained":False,"status":"not_started","retryAllowed":False}
            r["sources"].append(rec)
            if failed:rec["status"]="withheld_after_related_failure";continue
            try:
                need(s["url"] not in held and s["id"] not in prior_source_ids,"Existing source or hold")
                req=Request(s["url"],headers={"Accept":"text/html","Accept-Encoding":"identity","User-Agent":"HalifaxData/1.0 (bounded noncommercial research)"})
                r["requests"]+=1;rec["requests"]=1
                with build_opener(NoRedirect).open(req,timeout=25) as resp:
                    rec["httpStatus"]=resp.status
                    need(resp.status==200 and resp.geturl()==s["url"],"Unexpected response")
                    need(resp.headers.get_content_type()=="text/html" and resp.headers.get("Content-Encoding","identity").lower()=="identity","Unexpected representation")
                    charset=resp.headers.get_content_charset() or "utf-8"
                    raw=resp.read(1048577)
                need(0<len(raw)<=1048576,"Response size")
                (out/(s["id"]+".html")).write_bytes(raw)
                rec.update(rawBytesRetained=True,rawSha256=sha(raw),rawBytes=len(raw),capturedAt=now(),charset=charset,status="captured_pending_semantics")
                text=htmltext(raw,charset)
                date=dt.date.fromisoformat(s["releaseDate"]).strftime("%B %d, %Y").replace(" 0"," ")
                need(s["title"] in text and date in text,"Release identity")
                if s["id"].startswith("ns-ccofog"):
                    need("Canadian Classification of Functions of Government" in text and "international government financial statistical standard" in text and "July 1, 2025" in text,"CCOFOG perimeter/denominator context")
                    rows,checks=functional(s,text)
                    table="research_ns_functional_expenditure"
                else:
                    rows,checks=housing(s,text);table="research_ns_stat_facts"
                with db:
                    db.execute("INSERT INTO research_ns_stat_releases VALUES(?,?,?,?,?,?,?,?,?,?,0)",(s["id"],s["url"],s["title"],PUBLISHER,s["releaseDate"],rec["capturedAt"],rec["rawSha256"],len(raw),TERMS,s["scope"]))
                    if table=="research_ns_functional_expenditure":
                        db.execute("""CREATE TABLE research_ns_functional_expenditure(source_id TEXT NOT NULL REFERENCES research_ns_stat_releases(source_id),geography TEXT NOT NULL,reference_year INTEGER NOT NULL,function_id TEXT NOT NULL,parent_function_id TEXT,level TEXT NOT NULL,raw_token TEXT NOT NULL,decimal_text TEXT NOT NULL,unit TEXT NOT NULL,reporting_perimeter TEXT NOT NULL,accounting_basis TEXT NOT NULL,source_excerpt TEXT NOT NULL,PRIMARY KEY(source_id,geography,reference_year,function_id,parent_function_id))""")
                    placeholders=",".join("?" for _ in rows[0])
                    db.executemany("INSERT INTO "+table+" VALUES("+placeholders+")",rows)
                    actual=db.execute("SELECT * FROM "+table+" WHERE source_id=?",(s["id"],)).fetchall()
                    need(sorted(map(repr,actual))==sorted(map(repr,rows)),"Exact source row readback")
                (out/(s["id"]+"-facts.json")).write_text(json.dumps({"source":s,"table":table,"rows":rows,"checks":checks,"columns":[x[1] for x in db.execute("PRAGMA table_info("+table+")")],"publicationAllowed":False,"modelAdmissionAllowed":False},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
                rec.update(status="normalized_research_ingested",facts=len(rows),table=table,exactReadbackPassed=True,checks=checks)
            except Exception as e:
                if isinstance(e,HTTPError):rec["httpStatus"]=e.code
                rec.update(status="held",failureType=type(e).__name__,failureMessage=str(e)[:250]);failed=True
            finally:rec["finishedAt"]=now()
        accepted=[x for x in r["sources"] if x["status"]=="normalized_research_ingested"]
        extra={"research_ns_stat_releases":len(accepted),"research_ns_stat_facts":sum(x["facts"] for x in accepted if x["table"]=="research_ns_stat_facts")}
        for t,n in oldcounts.items():need(db.execute('SELECT count(*) FROM "'+t.replace('"','""')+'"').fetchone()[0]==n+extra.get(t,0),"Unexpected existing table change")
        need(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall(),"Database integrity")
        db.commit()
        r.update(sourcesIngested=len(accepted),factsIngested=sum(x["facts"] for x in accepted),previousTablesPreserved=len(tables),integrityPassed=True,foreignKeysPassed=True,tableCount=db.execute("SELECT count(*) FROM sqlite_schema WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0])
    finally:
        db.close();r.update(finishedAt=now(),databaseSha256=sha(database.read_bytes()))
        (out/"batch-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        (out/"field-dictionary.json").write_text(json.dumps({"fields":FIELDS,"housingMetrics":METRICS,"relationshipLimits":["Functional expenditures: parent and child overlap, selected subfunctions do not exhaust parent. No join to provincial Public Accounts without perimeter reconciliation.","Housing per 1,000 values use source denominator; no mechanical division by separately sourced quarterly population.","Existing housing tenure/dwelling-type categories overlap; no summed cross-classification totals."],"rights":"Private noncommercial research; Crown copyright acknowledged; no publication clearance."},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(r,ensure_ascii=False))
    need(r.get("sourcesIngested",0)>0,"No source ingested")
if __name__=="__main__":capture(Path(sys.argv[1]),Path(sys.argv[2]))
