"""Offline review of new public-source research and exact access observations.

This reads research records, not an operational journal. Never grants source
access, publishes candidates, creates actual balances, or changes any hold.
"""
from decimal import Decimal
from datetime import date
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
from government import source_admission

ROOT = Path(__file__).resolve().parents[1]
FOLDER = "government/research/20261201"
MAX_BYTES = 262144

def need(ok, message):
    if not ok:
        raise ValueError(message)

def read(root, name):
    path = Path(root)
    for part in (FOLDER + "/" + name).split("/"):
        path = path / part
        need(not path.is_symlink(), "Symlink research input")
    need(path.is_file() and 0 < path.stat().st_size <= MAX_BYTES, "Missing or oversized research record")
    raw = path.read_bytes()
    def pairs(items):
        result = {}
        for key, val in items:
            need(key not in result, "Duplicate research key")
            result[key] = val
        return result
    return json.loads(raw, object_pairs_hook=pairs), hashlib.sha256(raw).hexdigest()

def safe_candidate(doc, classification):
    need(doc["classification"] == classification and
         doc["publicationAllowed"] is False and doc["modelAdmissionAllowed"] is False and
         doc["collectionAuthorized"] is False and doc["sourceBytesRetained"] is False and
         doc["sourceArtifactSha256"] is None and doc["independentReceiptSha256"] is None,
         "Research cannot be promoted by editing status")

def amount(row):
    need(row["currencyCode"] is None and row["sourceCurrencySymbol"] == "$" and
         row["underlyingExactValueVerified"] is False and row["fiscalLabel"] == "2024-25",
         "Unestablished financial interpretation")
    raw = row["displayedAmount"]
    need(type(raw) is str and len(raw) <= 24, "Bounded displayed amount required")
    import re
    need(re.fullmatch(r"-?[0-9]+(?:\.[0-9])?", raw) is not None, "Invalid displayed amount")
    unit = row["displayUnit"]
    need(unit in ("dollars","million"), "Unknown display unit")
    value = Decimal(raw) * (1000000 if unit == "million" else 1)
    need(value == value.to_integral_value(), "Unexpected fractional source-dollar value")
    page = row["sourceLocator"]
    need(type(page["printedPage"]) is int and page["pdfPhysicalPage"] == page["printedPage"]+3,
         "Printed/physical locator mismatch")
    return int(value)

def financial(profile):
    safe_candidate(profile, "public_numeric_research_transcription_not_independently_admitted")
    need(profile["schemaVersion"]=="hrm-provincial-profile-research-v1" and
         profile["perimeter"]=="hrm" and profile["fiscalLabel"]=="2024-25" and
         profile["stage"]=="provincial_profile_reported_historical_financial_information_return" and
         profile["currencyCode"] is None and profile["periodStart"] is None and profile["periodEnd"] is None,
         "Unexpected profile context")
    highs={r["id"]:r for r in profile["highlights"]}
    need(len(highs)==len(profile["highlights"])==11,"Highlight count or identity mismatch")
    checks=[]; totals={}; ids=set(highs)
    for r in highs.values():
        amount(r)
    expected={"consolidated-revenue-detail":10,"general-operating-revenue-detail":7,
              "consolidated-expense-detail":10,"general-operating-expense-detail":8,
              "accumulated-surplus-funds":6}
    need({g["id"]:len(g["rows"]) for g in profile["groups"]}==expected and
         len(profile["groups"])==len(expected),"Group scope mismatch")
    for group in profile["groups"]:
        gid=group["id"]; total=highs[group["reportedTotalId"]]; rows=group["rows"]
        need(all(r["scope"]==total["scope"] and r["id"] not in ids for r in rows)
             and len({r["id"] for r in rows})==len(rows),"Overlapping identity or accounting scope")
        ids.update(r["id"] for r in rows)
        summed=sum(amount(r) for r in rows)
        stated=amount(total)
        totals[gid]=summed
        # A declared arithmetic sensitivity check, not a known publisher rounding policy.
        # Each million display with one decimal is assigned a hypothetical +/- 50k.
        # Detailed source-dollar displays are kept as displayed, with no inferred raw precision.
        half_quantum=50000*(1+sum(r["displayUnit"]=="million" for r in rows))
        checks.append({"groupId":gid,"displayedComponentSum":summed,
                       "reportedDisplayedTotal":stated,"displayedResidual":summed-stated,
                       "hypotheticalNearestPointOneMillionDisplayTolerance":half_quantum,
                       "withinDeclaredDisplayTolerance":abs(summed-stated)<=half_quantum,
                       "sourceRoundingPolicyVerified":False,
                       "exactUnderlyingReconciliationEstablished":False})
    need(len(ids)==52,"Monetary observation count mismatch")
    con=totals["consolidated-revenue-detail"]-totals["consolidated-expense-detail"]
    general=totals["general-operating-revenue-detail"]-totals["general-operating-expense-detail"]
    stated_con=amount(highs["consolidated-annual-surplus"])
    stated_general=amount(highs["general-operating-annual-surplus"])
    return {"monetaryObservationCount":len(ids),"displayUnit":"source_dollars_as_displayed",
            "currencyCode":None,"displayChecks":checks,
            "consolidatedComponentRevenueLessExpense":con,
            "consolidatedReportedDisplayedSurplus":stated_con,
            "consolidatedDisplayDifference":con-stated_con,
            "consolidatedWithinAssumedDisplayTolerance":abs(con-stated_con)<=50000,
            "generalOperatingComponentRevenueLessExpense":general,
            "generalOperatingReportedDisplayedAnnualSurplus":stated_general,
            "unresolvedGeneralOperatingComparisonDifference":general-stated_general,
            "generalOperatingAccountingBridgeEstablished":False,
            "actualLedgerBalance":None,"availableFunds":None,"actualLedgerPostings":[],
            "sourceRoundingPolicyVerified":False,"modelAdmissionAllowed":False,
            "interpretation":"Displayed-number checks only; do not identify an accounting error, transfer, cash flow, available funding or actual current financial position."}

def population(doc):
    safe_candidate(doc,"public_numeric_research_transcription_not_independently_admitted")
    need(doc["schemaVersion"]=="hrm-population-research-v1" and doc["table"]=="17-10-0155-01" and
         doc["geography"]=={"label":"Halifax (RGM), Nova Scotia","type":"census subdivision","sgc2021":"1209034","boundaryVintage":"2021"} and
         doc["releaseDate"]=="2026-01-14","Population source identity or geography mismatch")
    rows=doc["estimateRows"]
    need([r["date"] for r in rows]==[f"{y}-07-01" for y in range(2021,2026)] and
         all(r["measure"]=="annual_population_estimate" and type(r["persons"]) is int and r["persons"]>0 for r in rows),
         "Unexpected estimate identity")
    census=doc["separateCensusObservation"]
    need(census["measure"]=="census_population" and census["year"]==2021 and type(census["persons"]) is int,
         "Census and estimate measures must remain distinct")
    return {"estimateRows":len(rows),"crossReportedEstimateRows":sum(r["alsoReportedByProvincialProfile"] is not None for r in rows),
            "lastEstimateDate":rows[-1]["date"],"lastEstimatePersons":rows[-1]["persons"],
            "changeInReportedEstimates2021To2025":rows[-1]["persons"]-rows[0]["persons"],
            "separateCensusPersons2021":census["persons"],"currentPopulation":None,
            "districtPopulation":None,"modelAdmissionAllowed":False,
            "independentMeasurementCorroboration":False}

def restriction_overlay(original, access):
    need(access["schemaVersion"]=="manual-research-access-observations-v1" and
         access["collectionAuthorized"] is False and access["publicationAllowed"] is False and
         access["canonicalHistoryComplete"] is False and access["priorRestrictionsPreserved"] is True,
         "Research access history cannot authorize transport")
    historical={e["url"] for e in original["entries"] if e["retainedPauseNotes"] or e["retainedExactAccessHoldStatements"]}
    new_403=set(); other=set(); renderer=set(); ids=set()
    for event in access["observations"]:
        need(event["id"] not in ids and urlsplit(event["url"]).scheme=="https" and
             event["collectionAuthorized"] is False and event["sourceBytesRetained"] is False and event["rawBodySha256"] is None,
             "Unexpected research event")
        ids.add(event["id"])
        if event["result"]=="tool_reported_http_403":
            need(event["httpStatus"]==403 and event["reviewRequiredBeforeRetry"] is True,"403 must retain review requirement")
            new_403.add(event["url"])
        elif event["result"]=="download_failed_no_status_available":
            need(event["httpStatus"] is None and event["reviewRequiredBeforeRetry"] is True,"Uncertain download must retain review requirement")
            other.add(event["url"])
        elif event["result"]=="research_renderer_unavailable":
            need(event["httpStatus"] is None and event["reviewRequiredBeforeRetry"] is True,"Uncertain renderer outcome must remain distinct")
            renderer.add(event["url"])
        else:
            need(event["result"] in ("rendered_public_metadata_available","rendered_39_page_document_available","indexed_row_visible_opened_page_metadata_only")
                 and event["httpStatus"] is None and event["reviewRequiredBeforeRetry"] is False,"Unexpected observation outcome")
    return {"retainedHistoricalRestrictedURLs":sorted(historical),"additionalObserved403URLs":sorted(new_403),
            "otherUncertainDownloadURLs":sorted(other),"uncertainResearchRendererURLs":sorted(renderer),"reviewRequiredBeforeAnyRetryURLs":sorted(historical|new_403|other|renderer),
            "canonicalHistoryComplete":False,"collectionAuthorized":False,
            "interpretation":"Historical restriction statements and new tool outcomes remain distinct; no successful rendering clears a restriction or proves publisher-wide access."}

def later_restriction_date(value):
    if type(value) is not str:
        return False
    try:
        parsed=date.fromisoformat(value)
    except ValueError:
        return False
    return parsed.isoformat()==value and parsed>=date(2026,12,2)

def later_restrictions(doc):
    need(doc["schemaVersion"]=="later-research-restrictions-v1" and
         doc["classification"]=="retained_research_observations_not_operational_journal" and
         doc["priorRestrictionsPreserved"] is True and doc["canonicalHistoryComplete"] is False and
         doc["collectionAuthorized"] is False,"Later research scope cannot authorize access")
    rows=doc["observations"];seen=set();urls=set()
    need(type(rows) is list and 0<len(rows)<=256,"Bounded later research observations required")
    for x in rows:
        u=urlsplit(x["url"])
        need(set(x)=={"id","url","result","recordedEvidence","observedOn","httpStatus","sourceBytesRetained","retryAllowed","collectionAuthorized"} and
             type(x["id"]) is str and 0<len(x["id"])<=100 and x["id"] not in seen and x["url"] not in urls and
             u.scheme=="https" and u.hostname and not u.username and not u.password and not u.fragment and
             x["result"] in ("research_renderer_unavailable","download_failed_no_status_available","robot_verification_challenge_requires_javascript") and
             type(x["recordedEvidence"]) is str and 0<len(x["recordedEvidence"])<=100 and
             later_restriction_date(x["observedOn"]) and x["httpStatus"] is None and x["sourceBytesRetained"] is False and
             x["retryAllowed"] is False and x["collectionAuthorized"] is False,"Later restriction must remain held")
        seen.add(x["id"]);urls.add(x["url"])
    return rows

def inspect(root=ROOT):
    # The source transport modules import this reader during initialization.
    # Resolve presentation-context verification only for an actual review.
    from government import council_grade_checkpoint
    access, ah=read(root,"access-observations.json")
    profile, ph=read(root,"provincial-profile.json")
    pop, dh=read(root,"population.json")
    original=source_admission.inspect(root)
    later_doc,later_hash=read(root,"retained-later-access-observations.json")
    later=council_grade_checkpoint.verify_restrictions(root,later_restrictions(later_doc))
    legacy=restriction_overlay(original,access)
    all_urls=sorted(set(legacy["reviewRequiredBeforeAnyRetryURLs"])|{x["url"] for x in later})
    return {"schemaVersion":"evidence-recovery-review-v1","classification":"offline_research_review_not_operational_admission",
            "sourceReferenceCount":original["originalReferences"],"supplementaryFiscalDocumentCount":original["supplementaryFiscalDocuments"],
            "researchRecordHashes":{"access":ah,"profile":ph,"population":dh},
            "restrictions":legacy,"laterResearchRestrictions":later,"laterResearchRecordSha256":later_hash,
            "allResearchRestrictionURLs":all_urls,"historicalFinancialResearch":financial(profile),
            "demographicResearch":population(pop),"newRawSourceArtifactsRetained":0,
            "independentReviewCompleted":False,"currentFinancialPosition":None,"currentDistrictGeometry":None,
            "operationalSchedulingAuthorized":False,"collectionAuthorized":False,"publicationAllowed":False,
            "modelAdmissionAllowed":False,"sourceRequestsMade":0}

if __name__=="__main__":
    print(json.dumps(inspect(),indent=2))
