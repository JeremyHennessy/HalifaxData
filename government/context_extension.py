"""Replayable supplemental historical facts, preserving every v1 snapshot.

Use only previously accepted projections and exact retained review identities.
Neither actual current state nor source collection/decision authority is granted.
"""
import argparse
import datetime as dt
import json
from pathlib import Path
from government import city_state as state

VERSION = "reviewed-context-extension-v1"
# (file, accepted projection SHA-256, exact review Git blob, review ID, review day).
# Keep separate from state.PINS: old snapshot and proposal identities must not change.
PINS = {
    "water-projects": ("records.json", "57eac399c2d4438ef38089422730852c5e244502680d1a645e21317aa10f17cb", "1f6882df6de2300fd1b6fdca08afe62aeb0075db", "halifax-water-project-closeout-independent-review-20261028", "2026-10-28"),
    "audits": ("records.json", "d0d9b05fe969ceec78cb87ff1a611f1650e878dc1501ded1ecaed01685402dbe", "7635f840bcddecc135fcbc62f07153a8711def05", "audit-status-independent-review-20261028", "2026-10-28"),
    "housing-audit": ("progression.json", "55164a83769afa426568901932d863ccad8b16d87ebc988e3199ee6bf11e6a2e", "866389e05121d2158d048c7e9d7f8273877c26f2", "housing-contract-audit-independent-review-20261028", "2026-10-28"),
    "hrm-audits": ("records.json", "f9171cfa466d09389976cb38172b735ea22488ac161db77463b726f1f7c893a4", "7b53d14f8b88960c907444ff336d72f018c8db92", "hrm-follow-up-independent-review-20261111", "2026-11-11"),
    "hrm-audit-context": ("context.json", "76f5e0bc8beabc514c352b51569871b2f108020cbf7de173184c0166e44359a9", "55e3aabaaa41374ecf33199b35ad3d680e57020f", "hrm-annual-performance-independent-review-20261111", "2026-11-11"),
}
MAX_BYTES = 2 * 1024 * 1024

def read(root, relative):
    p = Path(root)
    for part in relative.split("/"):
        p = p / part
        state.require(not p.is_symlink(), "Symlink evidence requires review")
    state.require(p.is_file() and 0 < p.stat().st_size <= MAX_BYTES, "Missing or oversized evidence")
    raw = p.read_bytes()
    state.require(len(raw) <= MAX_BYTES, "Oversized evidence")
    return raw

def admit(root, key):
    name, expected, review_blob, review_id, review_day = PINS[key]
    path = "data/" + key + "/" + name
    raw = read(root, path)
    receipt = read(root, "data/" + key + "/publication-review.json")
    state.require(state.digest(raw) == expected and state.git_blob_hash(receipt) == review_blob,
                  "Exact accepted projection and receipt required: " + key)
    b, r = json.loads(raw), json.loads(receipt)
    state.require(r["status"] == "accepted" and r["bundleSha256"] == expected and
                  r["evidenceId"] == review_id and r["reviewedOn"] == review_day,
                  "Accepted review identity mismatch")
    p = b["publication"]
    # The older, exact provincial audit artifact uses a reason string rather than
    # the later boolean field. The exact accepted artifact and receipt pins above
    # still apply to both schemas; do not weaken other metadata contracts.
    if key == "audits":
        binding = ("requiresMatchingIndependentReceipt" not in p and
                   p.get("reason") == "Historical source-attributed institutional status facts; requires exact independent acceptance receipt.")
    else:
        binding = p.get("requiresMatchingIndependentReceipt") is True
    state.require(p["allowed"] is True and binding and
                  p["consequentialAllegation"] is False and p["reviewId"] == review_id and
                  p["reviewedOn"] == review_day, "Publication metadata mismatch")
    if "sourceSha256" in r:
        source_sha = b.get("sourceSha256", b.get("source", {}).get("sha256"))
        state.require(source_sha == r["sourceSha256"], "Retained source hash mismatch")
    return b, {"collection":key, "artifactPath":path, "artifactSha256":expected,
               "receiptGitBlob":review_blob, "receiptSha256":state.digest(receipt),
               "reviewId":review_id, "reviewedOn":review_day,
               "availableFrom":(state.date(review_day)+dt.timedelta(days=1)).isoformat(),
               "role":"dependency_only" if key=="audits" else "supplemental_historical_context"}

def extension(wrapper, *, root=state.ROOT):
    base = state.verify_snapshot(wrapper)
    state.require(wrapper == state.snapshot(root, base["cutoff"]), "Base snapshot cannot be reproduced")
    cutoff = state.date(base["cutoff"])
    facts, evidence, excluded = [], {}, []
    def load(key):
        if state.date(PINS[key][4])+dt.timedelta(days=1) > cutoff:
            excluded.append({"collection":key,"reason":"not_yet_admitted_at_cutoff"})
            return None
        b,r = admit(root,key)
        evidence[key] = r
        return b
    def fact(key, rid, measure, value, raw, unit, perimeter, stage, period, locator,
             *, observed=None, entity=None, currency_interpretation=None,
             unit_multiplier=None, scope, limits, absence=None):
        state.require(perimeter in state.PERIMETERS, "Unknown financial perimeter")
        state.require((value is None)==(absence is not None), "Unknown requires explicit absence")
        facts.append({"id":key+":"+rid+":"+measure, "collection":key, "sourceRecordId":rid,
                      "measure":measure, "value":value, "rawValue":raw,
                      "presence":"unknown" if value is None else "reported",
                      "absenceReason":absence,"unit":unit, "unitMultiplier":unit_multiplier,
                      "perimeter":perimeter, "currencyCode":None,
                      "currencyContextAsReported":currency_interpretation,
                      "currencyExplicitlySpecified":False if currency_interpretation else None,
                      "classification":"reviewed_historical_source_observation",
                      "stage":stage,"scope":scope,"periodLabel":period,
                      "observationDate":observed,"sourceEntity":entity,
                      "geographicAssignment":None,"sourceLocator":locator,
                      "artifactSha256":evidence[key]["artifactSha256"],
                      "reviewId":evidence[key]["reviewId"],
                      "availableFrom":evidence[key]["availableFrom"],
                      "limits":list(limits), "actualLedgerEligible":False,
                      "currentStatusVerified":False})
    w=load("water-projects")
    if w is not None:
        state.require(len(w["records"])==6 and
                      w["scope"]["reportingPopulationPeriod"]=={"start":"2023-04-01","end":"2024-03-31"},
                      "Water reporting scope mismatch")
        for r in w["records"]:
            spent, budget, over, under = (r[k] for k in
                   ("cumulativeAmountSpent","projectBudget","overBudgetAsReported","underBudgetAsReported"))
            state.require(spent["asOf"]=="2024-03-31" and spent["startDate"] is None and
                          spent["isAnnualCashPayment"] is False and budget["originalVersusRevisedBasisVerified"] is False and
                          over["value"] is None and over["availability"]=="blank_as_reported" and
                          under["availability"]=="reported" and spent["value"]-budget["value"]==under["value"] and
                          r["currency"]=="CAD" and r["currencyExplicitlySpecified"] is False and
                          r["originalRegulatoryOrdersAcquired"] is False and r["dateToMatterPairingIndependentlyVerified"] is False,
                          "Water scope, amount or uncertainty mismatch")
            for measure, item, stage, observed in (
                    ("cumulative_project_expenditure",spent,spent["stage"],spent["asOf"]),
                    ("project_budget",budget,budget["stage"],None),
                    ("over_budget_as_reported",over,"staff_reported_budget_difference",None),
                    ("under_budget_as_reported",under,"staff_reported_budget_difference",None)):
                fact("water-projects",r["id"],measure,item["value"],item["rawValue"],r["sourceUnit"],
                     "halifax-water",stage,"2023-24 closeout reporting population",r["sourceLocator"],
                     observed=observed,entity={"projectNumberAsReported":r["projectNumberAsReported"],
                     "label":r["projectNameAsReported"],"serviceGroup":r["serviceGroup"],
                     "regulatoryMatterIdsAsReported":r["regulatoryMatterIdsAsReported"]},
                     currency_interpretation=r["currency"],unit_multiplier=r["unitMultiplier"],
                     scope=r["reportedPopulation"],absence="blank_as_reported" if item["value"] is None else None,
                     limits=("Cumulative expenditure is not annual cash payment.",
                             "Budget revision and tax basis unknown; no available funds or savings inferred.",
                             "Utility perimeter is separate from HRM; regulatory order/date pairing and delivery not verified."))
    a=load("audits")
    h=load("housing-audit")
    if h is not None:
        follow=h["followUpSource"]
        state.require(a is not None and follow["acceptedBundleSha256"]==evidence["audits"]["artifactSha256"] and
                      follow["sha256"]==a["sourceSha256"] and follow["statusAsOf"]==a["limitedAssuranceAsOf"],
                      "Exact provincial follow-up parent required")
        rows=[r for r in a["records"] if r["id"]==follow["recordId"]]
        state.require(len(rows)==1,"Exact housing follow-up row required")
        parent=rows[0]
        state.require(parent["reportedCompleted"]==parent["reportedTotal"]==4 and
                      parent["currentStatusVerified"] is False and follow["currentComplianceVerified"] is False and
                      follow["statusAsOf"]=="2025-10-10","Historical housing status mismatch")
        state.require(len(h["moneyFacts"])==5 and len(h["recommendations"])==4 and
                      h["coverage"]["directPaymentRecords"]==h["coverage"]["procurementContractIdLinks"]==0,
                      "Housing projection scope mismatch")
        for r in h["moneyFacts"]:
            state.require(r["paymentEvidence"] is False and r["supplierIdentityResolved"] is False and
                          r["currencyExplicitlySpecified"] is False,"Housing amount scope mismatch")
            fact("housing-audit",r["id"],"source_monetary_observation",r["value"],r["rawValue"],
                 r["sourceUnit"],"nova-scotia",r["stage"],"2020-03-01 to 2022-06-30 audit period",
                 r["sourceLocator"],entity={"institutionAsReported":h["source"]["historicalInstitution"],
                 "supplierAliasAsReported":r["sourceSupplierAlias"]},currency_interpretation=r["currency"],
                 unit_multiplier=r["unitMultiplier"],scope=r["scope"],
                 limits=("Provincial housing procurement context, not HRM housing units or municipal expenditure.",
                         "Overlapping award component must not be added; no supplier identity resolution or payment inference."))
        for r in h["recommendations"]:
            link=r["followUp"]
            state.require(link["targetRecordId"]==parent["id"] and link["targetBundleSha256"]==follow["acceptedBundleSha256"] and
                          link["sourceRange"]==parent["completedRecommendationNumbersAsReported"] and
                          link["status"]=="reported_completed" and link["currentComplianceVerified"] is False and
                          link["statusAsOf"]==follow["statusAsOf"],"Housing recommendation link mismatch")
            fact("housing-audit",r["id"],"historical_followup_status",link["status"],link["status"],
                 "reported_recommendation_status","nova-scotia","source_attributed_followup",
                 "January 2023 audit",{"originalRecommendationLocator":r["sourceLocator"],
                 "followUpRecordId":parent["id"],"followUpPdfPage":parent["pdfPage"],
                 "followUpArtifactSha256":follow["acceptedBundleSha256"]},
                 observed=link["statusAsOf"],entity={"institutionAsReported":link["institutionLabelAsReported"]},
                 scope="Exact recommendation identifiers 1.1–1.4 in one audit and follow-up row",
                 limits=("Limited assurance; not current compliance or verified underlying transaction.",
                         "Not a new municipal housing delivery measure."))
    hrm=load("hrm-audits")
    if hrm is not None:
        groups={g["id"]:g for g in hrm["audits"]}
        state.require(len(groups)==3 and len(hrm["records"])==32 and
                      hrm["statusObservationAsOf"] is None and hrm["assurance"]["level"]=="limited assurance",
                      "HRM historical audit scope mismatch")
        for r in hrm["records"]:
            g=groups[r["auditId"]]
            state.require(r["currentStatusVerified"] is False and r["statusAsReported"] in ("Completed","Incomplete"),
                          "Unexpected recommendation status")
            fact("hrm-audits",r["id"],"historical_recommendation_status",r["statusAsReported"],r["statusAsReported"],
                 "reported_recommendation_status","hrm","source_attributed_followup","October 2026 report",
                 {"printedPage":r["printedPage"],"pdfPage":r["pdfPage"],"recommendationNumber":r["recommendationNumber"]},
                 entity={"auditTitle":g["auditTitle"],"businessUnitAsReported":g["businessUnitAsReported"]},
                 scope=hrm["scope"],limits=("Exact status observation date unknown; limited assurance.",
                     "Not a current recommendation backlog, financial loss or citywide completion statistic."))
    annual=load("hrm-audit-context")
    if annual is not None:
        state.require(hrm is not None and annual["parent"]["sha256"]==evidence["hrm-audits"]["artifactSha256"],
                      "Annual context parent mismatch")
        m=annual["measure"]
        state.require(m["recommendationDenominator"] is None and m["statusObservationAsOf"] is None and
                      m["currentStatusVerified"] is False,"Annual measure uncertainty mismatch")
        for name,key,stage in (("implementation_rate_result","resultPercent","reported_annual_result"),
                               ("implementation_rate_target","targetPercent","reported_annual_target")):
            fact("hrm-audit-context","implementation-after-18-months",name,m[key],str(m[key]),
                 "percent","hrm",stage,m["periodAsReported"],
                 {"printedPage":annual["source"]["printedPage"],"pdfPage":annual["source"]["pdfPage"]},
                 scope=m["description"],limits=("Denominator and exact observation date unknown.",
                     "Separate cohort from October 2026 follow-up; no cross-cohort trend or count derived."))
    state.require(len({f["id"] for f in facts})==len(facts) and
                  not {f["id"] for f in facts}&{f["id"] for f in base["facts"]},
                  "Fact identities overlap")
    body={"schemaVersion":VERSION,"snapshotId":wrapper["id"],"cutoff":base["cutoff"],
          "mode":None,"classification":"supplemental_reviewed_historical_context_not_current_state",
          "assumptions":{},"evidence":evidence,"facts":facts,"excludedCollections":excluded,
          "currentFinancialPosition":None,"currentHousingCapacity":None,"currentDistrictGeometry":None,
          "currentUtilityBalance":None,"currentAuditBacklog":None,
          "actualLedgerPostings":[],"actualLedgerBalances":{k:None for k in state.PERIMETERS},
          "independentReview":{k:"not_completed" for k in ("legal","finance","science","audit")},
          "selectedAlternative":None,"decision":{"status":"not_a_decision"},
          "realWorldActionAllowed":False,"collectionAuthorized":False,"publicationAllowed":False,
          "limits":["This is a versioned context record stored in the existing proposal event envelope; not a proposal for adoption.",
                    "Existing v1 snapshot bytes and model inputs remain unchanged.",
                    "Source-local entities and accounting stages remain separate. No service forecast or current-state assignment.",
                    "Exact existing source acceptance is not new independent model or operational approval."]}
    return {"id":state.identity(body),"proposal":body}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cutoff",help="Read-only historical context for this date")
    parser.add_argument("--db",help="Existing private simulation database outside checkout")
    parser.add_argument("--snapshot-id")
    args=parser.parse_args()
    if args.cutoff is not None:
        state.require(args.db is None and args.snapshot_id is None,"Use cutoff alone for read-only context")
        result=extension(state.snapshot(state.ROOT,args.cutoff))
    else:
        state.require(args.db and args.snapshot_id and Path(args.db).is_file(),"Existing private DB and snapshot ID required")
        db=state.connect(args.db)
        try:
            state.check_history(db)
            row=db.execute("SELECT body FROM records WHERE kind='snapshot' AND record_id=?",(args.snapshot_id,)).fetchone()
            state.require(row is not None,"Unknown prior snapshot")
            obj=extension(json.loads(row[0]))
            result={"context":obj,"record":state.append(db,"proposal",obj)}
        finally:
            db.close()
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
