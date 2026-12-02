"""Persist exact historical demographic evidence beside immutable city snapshots.

Each context record binds a specific qualified acquisition, not the mutable
latest projection or journal tip. It uses the existing append-only proposal
envelope solely for replay, never for adopting or executing a policy.
"""
import argparse
import json
import re
from pathlib import Path
from government import city_state as state, population_evidence as evidence, statcan_journal as journal, statcan_population as source

VERSION = "qualified-population-context-v1"
ENTITY = "statcan:sgc2021:" + source.GEO

def extension(wrapper, *, attempt_id=None, root=state.ROOT):
    base = state.verify_snapshot(wrapper)
    state.require(wrapper == state.snapshot(root, base["cutoff"]), "Exact accepted city snapshot required")
    cutoff = state.date(base["cutoff"])
    _, files = evidence.load_checkpoint(root)
    policy = source.policy(root)
    journal.inspect(files, policy)
    captures = []
    for path in sorted(p for p in files if p.startswith("attempts/") and p.endswith("/outcome.json")):
        o = journal.load_json(files, path)
        if o["status"] == "captured_candidate" and journal.timestamp(o["finishedAt"]).date() <= cutoff:
            captures.append((path, o))
    if attempt_id is None:
        state.require(bool(captures), "No qualified population acquisition available at snapshot cutoff")
        path, outcome = captures[-1]
    else:
        state.require(type(attempt_id) is str and re.fullmatch(r"[0-9]{6}", attempt_id), "Exact population attempt ID required")
        matching = [(p,o) for p,o in captures if o["attemptId"] == attempt_id]
        state.require(len(matching) == 1, "Selected population acquisition not available at snapshot cutoff")
        path, outcome = matching[0]
    attempt = outcome["attemptId"]
    reservation_path = "attempts/" + attempt + "/reservation.json"
    reservation = journal.load_json(files, reservation_path)
    capture = outcome["capture"]
    rows = evidence.second_extract(files, capture)
    known = journal.timestamp(outcome["finishedAt"]).date().isoformat()
    receipt = {
        "attemptId":attempt,"reservationId":outcome["reservationId"],"sourceCommit":reservation["sourceCommit"],
        "scopeId":reservation["scopeId"],"reservedAt":reservation["reservedAt"],"capturedAt":outcome["finishedAt"],
        "availableByDate":known,"reservationSha256":state.digest(files[reservation_path]),
        "outcomeSha256":state.digest(files[path]),"rawSha256":capture["rawSha256"],
        "table":"17-10-0155-01","vectorId":capture["vectorId"],
        "sourceReleaseTimeAsReported":capture["geography"]["releaseTime"],
        "licence":capture["licence"],"attribution":capture["attribution"],
        "independentExtractionMatched":True,
    }
    receipt_id=state.identity(receipt)
    entity={"id":ENTITY,"type":"census_subdivision","nameAsReported":capture["geography"]["memberNameEn"],
            "sgc2021":source.GEO,"boundaryVintage":2021,"districtAssignment":None,"municipalBoundaryEquivalenceVerified":False}
    facts=[]
    for row in rows:
        facts.append({"id":"population:"+receipt_id+":"+row["referenceDate"],"entityId":ENTITY,
                      "classification":"qualified_historical_population_estimate","measure":"annual_population_estimate",
                      "value":row["persons"],"unit":"persons","observationDate":row["referenceDate"],
                      "availableFrom":known,"capturedAt":outcome["finishedAt"],
                      "sourceReleaseTimeAsReported":row["releaseTimeAsReported"],
                      "sourceReceiptId":receipt_id,"sourceLocator":{"vectorId":capture["vectorId"],
                          "sourceRefPerRaw":row["sourceRefPerRaw"],"statusCode":row["statusCode"],"symbolCode":row["symbolCode"]},
                      "currentStatusVerified":False,"actualLedgerEligible":False})
    state.require(len({f["id"] for f in facts})==5 and not {f["id"] for f in facts}&{f["id"] for f in base["facts"]},
                  "Population fact identities overlap")
    body={"schemaVersion":VERSION,"snapshotId":wrapper["id"],"cutoff":base["cutoff"],"mode":None,
          "classification":"frozen_qualified_demographic_context_not_current_state",
          "assumptions":{"attemptId":attempt},"entity":entity,"sourceReceiptId":receipt_id,"sourceReceipt":receipt,"facts":facts,
          "currentPopulation":None,"districtPopulation":None,"currentFinancialPosition":None,
          "actualLedgerPostings":[],"actualLedgerBalances":{k:None for k in state.PERIMETERS},
          "decision":{"status":"not_a_decision"},"selectedAlternative":None,
          "realWorldActionAllowed":False,"collectionAuthorized":False,"publicationAllowed":False,
          "limits":["This context record uses the existing proposal envelope only for canonical replay; it is not a policy proposal.",
                    "An exact historical estimate series is not a census count, current population or forecast.",
                    "Later captures do not rewrite earlier context records. Different vintages must not be summed.",
                    "The statistical geography is not assigned to municipal districts or used as a financial or service-demand denominator.",
                    "No private data is published, no new source access or independent model validation is inferred."]}
    return {"id":state.identity(body),"proposal":body}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff",help="Read-only historical demographic context at this date")
    parser.add_argument("--db",help="Existing explicit private simulation database outside checkout")
    parser.add_argument("--snapshot-id")
    parser.add_argument("--attempt-id",help="Select an exact available capture; default is latest at snapshot cutoff")
    args=parser.parse_args()
    if args.cutoff is not None:
        state.require(args.db is None and args.snapshot_id is None,"Use cutoff alone for read-only context")
        result=extension(state.snapshot(state.ROOT,args.cutoff),attempt_id=args.attempt_id)
    else:
        state.require(args.db and args.snapshot_id and Path(args.db).is_file(),"Existing private DB and snapshot ID required")
        db=state.connect(args.db)
        try:
            state.check_history(db)
            row=db.execute("SELECT body FROM records WHERE kind='snapshot' AND record_id=?",(args.snapshot_id,)).fetchone()
            state.require(row is not None,"Unknown prior snapshot")
            obj=extension(json.loads(row[0]),attempt_id=args.attempt_id)
            result={"context":obj,"record":state.append(db,"proposal",obj)}
        finally:db.close()
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
