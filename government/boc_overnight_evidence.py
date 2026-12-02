"""Exact fixed historical national monetary context; no live or municipal rate inference."""
import argparse
import datetime as dt
from decimal import Decimal
import json
from pathlib import Path
from government import city_state as state, boc_overnight_capture as source, population_evidence as archive, statcan_journal as journal

FOLDER="government/evidence/boc-overnight-2025"
HEAD="d20d5bd3d8e3abccb20490ae48d69d4fa5d13d28"
RAW="88259545ffc1011a20680d98ce294e9b63783c280cc736ca9ea4ab94ba3196ab"
PINS={"scope.json":("e7d00dd17a3903ef2e047c02f2fa67b74f304a3f",944),
      "attempts/000001/reservation.json":("27712ee5bdba5b4d4acecc072520645fbfef7305",409),
      "attempts/000001/outcome.json":("00365b9933b76ecb854cbe6de06aed4cf8290826",562),
      "raw/"+RAW+".json":("e24a754797e1f4f0bcba750a3b379fbd7d6b22ad",31118)}
VERSION="qualified-boc-overnight-context-v1"
ENTITY="boc:canada:V39079"
def need(ok,msg):state.require(ok,msg)
def load_checkpoint(root=state.ROOT):
    files={}
    for path,(pin,size) in PINS.items():
        b=archive.read(root,FOLDER+"/journal/"+path,source.LIMIT)
        need(state.git_blob_hash(b)==pin and len(b)==size,"Exact BoC archived byte identity mismatch")
        files[path]=b
    folder=Path(root)/FOLDER/"journal";actual=set()
    for p in folder.rglob("*"):
        need(not p.is_symlink(),"Symlink in BoC archive")
        if p.is_file():actual.add(p.relative_to(folder).as_posix())
        else:need(p.is_dir(),"Unexpected BoC archive entry")
    need(actual==set(PINS),"Unlisted BoC archive file")
    return files
def second_extract(raw):
    # Direct extraction of the source series, independent from the capture adapter.
    d=json.loads(raw);m=d["seriesDetail"]["V39079"]
    need(d["terms"]=={"url":"https://www.bankofcanada.ca/terms/"} and set(d["seriesDetail"])=={"V39079"} and
         m["label"]=="Target for the overnight rate (business daily)" and
         m["dimension"]=={"key":"d","name":"Date"} and m["dateFormat"]=="daily" and
         m["metadata"]=={"unit":"Percent","frequency":"Business daily"},"Second extraction series or unit mismatch")
    dates={}
    for row in d["observations"]:
        day=dt.date.fromisoformat(row["d"]);value=row["V39079"]["v"]
        need(day.year==2025 and day.weekday()<5 and day not in dates and type(value) is str,"Second extraction date or value mismatch")
        n=Decimal(value);need(n.is_finite() and 0<=n<=25,"Second extraction rate invalid")
        dates[day]=value
    rows=[{"observationDate":day.isoformat(),"ratePercentAsReported":dates[day]} for day in sorted(dates)]
    need(len(rows)==258,"Exact captured observation count mismatch")
    return rows
def public_projection(root=state.ROOT):
    files=load_checkpoint(root);scope,policy=source.policy(root)
    need(source.inspect(files,scope)=="captured_candidate","Exact successful journal required")
    r=journal.load_json(files,source.RES);o=journal.load_json(files,source.OUT)
    raw=files["raw/"+RAW+".json"];need(state.digest(raw)==RAW and o["rawSha256"]==RAW,"Exact raw SHA-256 mismatch")
    candidate=source.normalize(raw);rows=second_extract(raw)
    need(rows==candidate["observations"],"Independent extraction mismatch")
    changes=[]
    for row in rows:
        if not changes or Decimal(row["ratePercentAsReported"])!=Decimal(changes[-1]["ratePercentAsReported"]):changes.append(row)
    known=journal.timestamp(o["finishedAt"]).date().isoformat()
    body={"schemaVersion":"qualified-boc-overnight-history-v1","classification":"qualified_historical_national_monetary_context_not_municipal_borrowing",
        "sourceId":"boc-overnight-2025","publisher":"Bank of Canada","series":"V39079","measure":"target_for_overnight_rate",
        "geography":"Canada","frequency":"business_daily","unit":"percent","status":"qualified_historical_context",
        "journalHead":HEAD,"sourceCommit":r["sourceCommit"],"attemptId":r["attemptId"],"reservedAt":r["reservedAt"],"finishedAt":o["finishedAt"],
        "availableByDate":known,"sourceURL":source.URL,"terms":source.TERMS,"attribution":policy["attribution"],
        "sourceRequests":1,"rawSha256":RAW,"rawBytes":len(raw),"originalBytesVerified":True,
        "reservationSha256":state.digest(files[source.RES]),"outcomeSha256":state.digest(files[source.OUT]),
        "validStart":"2025-01-01","validEnd":"2025-12-31","observationsAdmitted":len(rows),"observations":rows,
        "firstObservation":rows[0],"lastObservation":rows[-1],"observedRateTransitions":changes,
        "unreportedWeekdays":candidate["unreportedWeekdays"],"currentRate":None,"municipalBorrowingRate":None,
        "currentFinancialPosition":None,"actualLedgerPostings":[],"predictiveModelAdmissionAllowed":False,
        "recurringCollectionAuthorized":False,"realWorldActionAllowed":False,"currentAccessibility":None,
        "checks":{"journalReplayPassed":True,"independentExtractionMatched":True,"sourceRequestsDuringQualification":0},
        "limitations":["Canada's historical policy rate, not HRM borrowing costs, household rates or actual balances.",
          "Observation dates and acquisition date are separate; a historical cutoff before acquisition withholds this context.",
          "Missing weekdays are not filled; transitions are first observed changed values, not inferred announcement dates.",
          "Two extractors check the same source response, not independent economic measurements.",
          "Source: Bank of Canada. Date/value normalization by HalifaxData; no endorsement. No recurring collection or model validation."]}
    return {**body,"projectionId":state.identity(body)}
def extension(wrapper,*,root=state.ROOT):
    base=state.verify_snapshot(wrapper)
    need(wrapper==state.snapshot(root,base["cutoff"]),"Exact accepted snapshot required")
    p=public_projection(root);need(state.date(p["availableByDate"])<=state.date(base["cutoff"]),"BoC evidence unavailable at snapshot cutoff")
    facts=[{"id":"boc:"+p["projectionId"]+":"+r["observationDate"],"entityId":ENTITY,"classification":"qualified_historical_national_policy_rate",
          "measure":"target_for_overnight_rate","valueAsReported":r["ratePercentAsReported"],"unit":"percent","observationDate":r["observationDate"],
          "availableFrom":p["availableByDate"],"capturedAt":p["finishedAt"],"sourceReceiptId":p["projectionId"],"currentStatusVerified":False,
          "actualLedgerEligible":False} for r in p["observations"]]
    need(not {f["id"] for f in facts}&{f["id"] for f in base["facts"]},"BoC fact identities overlap")
    body={"schemaVersion":VERSION,"snapshotId":wrapper["id"],"cutoff":base["cutoff"],"mode":None,"assumptions":{},
        "classification":"frozen_qualified_national_monetary_context_not_current_state","entity":{"id":ENTITY,"type":"national_policy_rate_series","geography":"Canada",
        "districtAssignment":None},"sourceReceiptId":p["projectionId"],"sourceReceipt":p,"facts":facts,"currentRate":None,"municipalBorrowingRate":None,
        "currentFinancialPosition":None,"actualLedgerPostings":[],"actualLedgerBalances":{k:None for k in state.PERIMETERS},
        "decision":{"status":"not_a_decision"},"selectedAlternative":None,"realWorldActionAllowed":False,"collectionAuthorized":False,"publicationAllowed":False,
        "limits":p["limitations"]+["Private context envelope is for canonical replay only, not a policy proposal or private-history publication."]}
    return {"id":state.identity(body),"proposal":body}
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--cutoff");a.add_argument("--db");a.add_argument("--snapshot-id");args=a.parse_args()
    if args.db is None:
        need(args.snapshot_id is None,"Private snapshot ID requires explicit existing database")
        print(json.dumps(extension(state.snapshot(state.ROOT,args.cutoff)) if args.cutoff else public_projection(),indent=2));return
    need(args.cutoff is None and args.snapshot_id and Path(args.db).is_file(),"Existing private database and snapshot ID required")
    db=state.connect(args.db)
    try:
        state.check_history(db)
        row=db.execute("SELECT body FROM records WHERE kind='snapshot' AND record_id=?",(args.snapshot_id,)).fetchone()
        need(row is not None,"Unknown prior snapshot")
        result=extension(json.loads(row[0]));print(json.dumps({"context":result,"record":state.append(db,"proposal",result)},indent=2))
    finally:db.close()
if __name__=="__main__":main()
