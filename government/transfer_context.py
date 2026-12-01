"""Read-only historical transfer comparisons, not current municipal finances."""
import argparse
from collections import Counter
import datetime as dt
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
PINS={
 "data/transfers/records.json":"435378cc7cc0d196fbac6c5dbea58a1c697632b71e96cde1ed51b408b9aa4804",
 "data/transfers/publication-review.json":"d9bdf1e8a27d8ef46a4dc18310bd75e836ea6a9e2dcc7006bbb55a742c635911",
 "data/transfers/links.json":"f02408efd4af24583643890e25eed3a006ffddd62cd9ea863ea538e03d2021e4",
 "data/transfers/links-review.json":"e0635d974c444e7f0523c3d519e5e5a85c5e5a62ca289f594aec326068ec1767",
 "data/budget-tables/records.json":"549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07",
 "data/budget-tables/publication-review.json":"96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9",
}
YEARS=("2023-24","2024-25","2025-26","2026-27")
PRIMARY=("CHT","CST","EQ")
OTHER=("TFF","CHT_REIMBURSEMENT","CHT_DEDUCTION")
KNOWN_FROM="2026-10-29"

def need(ok,msg):
    if not ok:
        raise ValueError(msg)

def day(s):
    d=dt.date.fromisoformat(s)
    need(d.isoformat()==s,"Canonical date required")
    return d

def load(root,path):
    p=Path(root)
    for part in path.split("/"):
        p=p/part
        need(not p.is_symlink(),"Symlink evidence")
    need(p.is_file() and 0<p.stat().st_size<=2**21,"Missing or oversized evidence")
    with p.open("rb") as f:
        raw=f.read(2**21+1)
    need(len(raw)<=2**21 and hashlib.sha256(raw).hexdigest()==PINS[path],"Exact retained evidence required: "+path)
    return json.loads(raw)

def amount(r):
    x=r["rawValue"]
    if r["presence"]=="blank":
        need(x is None and r["rawToken"]=="","Blank is not zero")
        return None
    need(r["presence"]=="present" and type(x) is str and re.fullmatch(r"-?[0-9]+",x) and len(x)<=18 and
         r["rawToken"].replace(",","")==x,"Exact source integer required")
    return int(x)

def stats(rows):
    values=[v for r in rows if (v:=amount(r)) is not None]
    return {"slots":len(rows),"reportedSlots":len(values),"blankSlots":len(rows)-len(values),
            "reportedOnlySum":sum(values) if values else None,"observationIds":sorted(r["id"] for r in rows)}

def report(root=ROOT,cutoff="2026-11-30"):
    out={"schemaVersion":"provincial-transfer-context-v1","cutoff":cutoff,
         "classification":"historical_context_not_current_city_state","payerPerimeter":"canada",
         "recipientPerimeter":"nova-scotia","currencyContext":"CAD","currencyExplicitlySpecified":False,
         "unit":"source_dollars","currentHrmAllocation":None,"currentHrmRevenue":None,
         "actualLedgerPostings":[],"accountingReconciliationEstablished":False,"netChtTotal":None,
         "annualizationAllowed":False,"policyEffectVerified":False,"collectionAuthorized":False,
         "publicationAllowed":False,"realWorldActionAllowed":False,"matchedWindows":[],
         "primaryFiscalSummaries":[],"otherColumns":[],"forecastMappings":[],"evidence":{},
         "limits":["Federal disclosures are not provincial accrued revenue or HRM funds.",
                   "October may include prior-year allocation adjustments; no net CHT inference.",
                   "All retained observations were reviewed together, not historical as-of forecasts.",
                   "Equal month windows do not identify causal effects or constant policy."]}
    if day(cutoff)<day(KNOWN_FROM):
        return {**out,"status":"not_yet_available_at_cutoff"}
    docs={p:load(root,p) for p in PINS}
    for path,receipt,review_id in [
        ("data/transfers/records.json","data/transfers/publication-review.json","federal-transfer-facts-independent-review-20261028"),
        ("data/transfers/links.json","data/transfers/links-review.json","transfer-budget-links-independent-review-20261028"),
        ("data/budget-tables/records.json","data/budget-tables/publication-review.json","independent-budget-addendum-tables-review-20261028")]:
        r=docs[receipt]
        need(r["status"]=="accepted" and r["reviewedOn"]=="2026-10-28" and
             r["bundleSha256"]==PINS[path] and r["evidenceId"]==review_id,"Exact review identity required")
        out["evidence"][path]={"sha256":PINS[path],"receiptSha256":PINS[receipt],"reviewId":review_id,"availableFrom":KNOWN_FROM}
    t=docs["data/transfers/records.json"]
    rows=t["records"]
    need(len(rows)==len({r["id"] for r in rows})==len({(r["programCode"],r["paymentDate"]) for r in rows})==358 and
         len({r["paymentDate"] for r in rows})==86,"Source observation identity")
    for r in rows:
        d=day(r["paymentDate"])
        y=d.year if d.month>=4 else d.year-1
        need(r["fiscalYear"]==f"{y}-{(y+1)%100:02d}" and r["fiscalYear"] in YEARS and r["programCode"] in PRIMARY+OTHER and
             d<=day("2026-10-28") and r["futurePayment"] is False and r["recipientJurisdictionCode"]=="CA-NS" and
             r["stage"]=="source_reported_payment" and r["currency"]=="CAD" and r["currencyExplicitlySpecified"] is False and
             r["sourceUnit"]=="dollars" and r["multiplier"]==1,"Source scope mismatch")
    need(sum(amount(r) is not None for r in rows)==268,"Source numeric coverage")
    groups={(y,p):[r for r in rows if r["fiscalYear"]==y and r["programCode"]==p] for y in YEARS for p in PRIMARY+OTHER}
    summaries={(s["fiscalYear"],s["programCode"]):s for s in t["summaries"]}
    need(len(summaries)==len(t["summaries"])==12,"Summary identity")
    previous={}
    for y in YEARS:
        for p in PRIMARY:
            g=groups[y,p]
            s=stats(g)
            full=y!="2026-27"
            expected=range(1,13) if full else range(4,11)
            need(Counter(day(r["paymentDate"]).month for r in g)==Counter({m:2 for m in expected}) and
                 s["slots"]==s["reportedSlots"],"Primary date coverage")
            source=summaries[y,p]
            need(int(source["sourceReportedSum"])==s["reportedOnlySum"] and source["paymentDateCount"]==s["slots"] and
                 source["fullFiscalYearDatesPresent"]==full,"Primary summary mismatch")
            out["primaryFiscalSummaries"].append({"fiscalYear":y,"program":p,**s,"allTwelveMonthsRepresented":full})
            w=stats([r for r in g if 4<=day(r["paymentDate"]).month<=10])
            need(w["slots"]==w["reportedSlots"]==14,"Matched window coverage")
            prior=previous.get(p)
            out["matchedWindows"].append({"fiscalYear":y,"program":p,"months":list(range(4,11)),**w,
                "priorWindowFiscalYear":prior[0] if prior else None,
                "differenceFromPriorWindow":w["reportedOnlySum"]-prior[1] if prior else None})
            previous[p]=(y,w["reportedOnlySum"])
        for p in OTHER:
            s=stats(groups[y,p])
            out["otherColumns"].append({"fiscalYear":y,"program":p,**s,"columnPresent":s["slots"]>0,
                                        "completeAdjustmentCoverageVerified":False})
    b=docs["data/budget-tables/records.json"]["records"]
    by_id={r["id"]:r for r in b}
    links=docs["data/transfers/links.json"]["links"]
    need(len(by_id)==len(b)==219 and len(links)==3 and {l["programCode"] for l in links}==set(PRIMARY),"Link scope")
    for l in links:
        p=l["programCode"]
        s=stats(groups["2025-26",p])
        row=by_id[l["budget"]["observationId"]]
        need(l["fiscalYear"]=="2025-26" and l["recipientJurisdictionCode"]=="CA-NS" and
             l["programMapping"]["sourceOwnedSharedTransactionId"] is None and l["comparison"]["accountingReconciliationEstablished"] is False and
             row["fiscalYearLabel"]=="2025-26" and row["label"]=={"CHT":"Canada Health Transfer","CST":"Canada Social Transfer","EQ":"Equalization Payments"}[p] and
             row["stage"]=="forecast_as_presented_in_addendum" and row["paymentEvidence"] is False and row["presence"]=="present" and
             row["multiplier"]==1000 and row["currency"]=="CAD" and l["budget"]["rawValue"]==row["rawValue"] and
             sorted(l["payments"]["observationIds"])==s["observationIds"],"Exact mapping scope")
        forecast=int(row["rawValue"])*1000
        total=s["reportedOnlySum"]
        c=l["comparison"]
        need(int(c["scaledBudgetNumber"])==forecast and int(c["reportedPrimaryPaymentSum"])==total and
             c["equalNumericValues"]==(forecast==total),"Mapping arithmetic")
        out["forecastMappings"].append({"program":p,"fiscalYear":"2025-26","linkId":l["id"],
             "budgetObservationId":row["id"],"paymentObservationIds":s["observationIds"],
             "historicalForecastCad":forecast,"reportedPrimaryPaymentSourceDollars":total,
             "numericDifferencePaymentLessForecast":total-forecast,"accountingReconciliationEstablished":False,
             "actualRecipientBooking":None,"hrmAllocation":None,"lossOrOverpaymentFinding":None})
    return {**out,"status":"historical_context_replayed","sourceSlots":358,"numericSlots":268,"blankSlots":90}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cutoff",default="2026-11-30")
    print(json.dumps(report(cutoff=p.parse_args().cutoff),indent=2))
