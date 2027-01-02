"""Offline, evidence-pinned city state and hypothetical government records.

No network access, source transport, public publishing, actual financial postings,
or real-world execution. The owner must explicitly supply a private state path.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "40cd5eae94048386ba7726c880a5af17c4457ab2"
VERSION = "city-state-v1"
# Accepted source bytes AND exact retained review Git blob identities from BASELINE.
# The computed SHA256 of each exact receipt is also retained in every snapshot.
# These are not new independent reviews or approval to refresh.
PINS = {
    "municipal": ("records.json", "11e06c5f27b27eeb0f64075d94fa082ca2b9a7fb366b2385397ec81ceba6e628", "d2c3a2cb1885eeab46248d72549a29ab0b586bba", "fresh-municipal-fiscal-review-20261028", "2026-10-28"),
    "municipal-capital": ("records.json", "4136b3b3cd3f48c8d6ebf044f5657f5a8825169b6af9983461ff044e8189109f", "547c22dd6847579d424c8c67f29a32b965b3083b", "municipal-capital-assets-independent-review-20261028", "2026-10-28"),
    "hrm-facilities": ("records.json", "8ccd3f5b682889544c934ec39c67a8dad71add122f5a79c161e4192bf3f08282", "e8db68f1836b3000e07e33f41fb91663f8ab2536", "hrm-facility-assessments-independent-review-20261111", "2026-11-11"),
    "transit": ("records.json", "bf72517583e3f9bec89fe5a776046df268b877d35a0bae6791f0bc0fcad72fb9", "8b21efef3c6c0a9a42ef1f3db8d588413f865d3f", "halifax-transit-annual-independent-review-20261111", "2026-11-11"),
    "hrm-capital": ("records.json", "a33e4b93da00253b70125f4a34163cffa996a2cad8dacfb514ed6a150b6def7e", "933ba89347e8c0ca0b1db875d7211780b8e2169a", "hrm-capital-independent-review-20261111", "2026-11-11"),
    "hrm-winter": ("records.json", "9819d900353771f6acae841a960d5e3ce4bfaf62eef60f06ea51ad5b7269b091", "9f0a96202530743b311a3a9bb1d721c8f123c088", "hrm-winter-operations-independent-review-20261111", "2026-11-11"),
    "transit-finance": ("context.json", "b1a7dfb335afe1c0880d993af9273470681a376f4a94c49ad5eb7f45567103b2", "29fdea62551bc57acc43013d9b3310691f4dc8d6", "halifax-transit-finance-independent-review-20261111", "2026-11-11"),
}
PERIMETERS = ("hrm", "halifax-water", "nova-scotia", "canada")
OBJECTIVES = ("quality_of_life", "cost_of_living", "housing", "fiscal_sustainability", "service_quality", "infrastructure", "mobility", "economic_opportunity", "environment", "safety", "inclusion", "resilience", "geographic_fairness", "efficiency", "accountability")
MAX_CENTS = 99_999_999_999

def canonical(x):
    return json.dumps(x, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

def digest(body):
    return hashlib.sha256(body).hexdigest()

def identity(x):
    return digest(canonical(x))

def date(x):
    if not isinstance(x, str) or dt.date.fromisoformat(x).isoformat() != x:
        raise ValueError("Require ISO calendar date YYYY-MM-DD")
    return dt.date.fromisoformat(x)

def integer(x, lo, hi):
    if type(x) is not int or not lo <= x <= hi:
        raise ValueError("Bounded integer required")
    return x

def require(ok, message):
    if not ok:
        raise ValueError(message)

def git_blob_hash(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def admitted(root, key):
    name, expected, review_blob, review_id, reviewed = PINS[key]
    folder = Path(root) / "data" / key
    body = (folder / name).read_bytes()
    receipt = (folder / "publication-review.json").read_bytes()
    require(digest(body) == expected and git_blob_hash(receipt) == review_blob, "Accepted evidence identity mismatch: " + key)
    r = json.loads(receipt)
    require(r["status"] == "accepted" and r["bundleSha256"] == expected and r["evidenceId"] == review_id and r["reviewedOn"] == reviewed, "Receipt admission mismatch: " + key)
    b = json.loads(body)
    if "sourceSha256" in r:
        require(b.get("sourceSha256") == r["sourceSha256"], "Source provenance mismatch")
    # Review timestamps are date-only. Conservatively admit at the following day,
    # not earlier on the review day. This is a local evidence availability rule.
    return b, {"collection": key, "artifactPath": "data/" + key + "/" + name,
               "artifactSha256": expected, "receiptGitBlob": review_blob,
               "receiptSha256": digest(receipt), "reviewId": review_id, "reviewedOn": reviewed,
               "availableFrom": (date(reviewed) + dt.timedelta(days=1)).isoformat()}

def snapshot(root, cutoff):
    as_of = date(cutoff)
    evidence, facts, issues, gaps = {}, [], [], []
    def load(key):
        available = date(PINS[key][4]) + dt.timedelta(days=1)
        if available > as_of:
            gaps.append({"collection": key, "reason": "not_yet_admitted_at_cutoff"})
            return None
        b, receipt = admitted(root, key)
        evidence[key] = receipt
        return b
    def fact(key, record_id, measure, raw, unit, stage, period, locator, *, currency=None, scale=None, observation=None, limits=(), source_entity=None):
        f = {"id": key + ":" + record_id + ":" + measure, "collection": key,
             "sourceRecordId": record_id, "measure": measure, "rawValue": raw,
             "presence": "unknown" if raw is None else "reported", "unit": unit, "currency": currency,
             "scale": scale, "classification": "reviewed_historical_source_observation",
             "stage": stage, "periodLabel": period, "observationDate": observation,
             "sourceEntity": source_entity, "geographicAssignment": None,
             "sourceLocator": locator, "artifactSha256": evidence[key]["artifactSha256"],
             "reviewId": evidence[key]["reviewId"], "availableFrom": evidence[key]["availableFrom"],
             "limitations": list(limits), "actualLedgerEligible": False, "currentStatusVerified": False}
        facts.append(f)
        return f["id"]
    b = load("municipal")
    if b is not None:
        rows = sorted((r for r in b["records"] if r["municipalityLabel"] == "HRM" and r["municipalityType"] == "Regional Municipality"), key=lambda r:r["fiscalYearLabel"])
        require(len(rows) == 11 and len({r["fiscalYearLabel"] for r in rows}) == 11, "Expected exact HRM historical fiscal rows")
        for r in rows:
            require(r["currency"] is None and r["multiplier"] is None and r["exactAccountingPolicyVerified"] is False, "Unqualified accounting interpretation")
            for k, v in sorted(r["measures"].items()):
                fact("municipal", r["id"], k, v["rawValue"], r["unit"], r["stage"], r["fiscalYearLabel"],
                     {"sourceRowId": r["sourceRowId"], "provenance": r["provenance"]}, source_entity={"label":r["municipalityLabel"],"type":r["municipalityType"]},
                     limits=("Unknown monetary scale and exact accounting policy; no actual ledger posting.", "Revenue definitions changed from 2016/17; no automatic cross-year comparability."))
    b = load("municipal-capital")
    if b is not None:
        rows = [r for r in b["records"] if r["sourceMunicipalityLabel"] == "Halifax Regional Municipality" and r["rowRole"] == "municipality"]
        require(len(rows) == 1, "Expected exact printed HRM capital row")
        r = rows[0]
        for v in r["values"]:
            require(v["currency"] is None and v["unitMultiplier"] is None, "Unsupported asset currency")
            fact("municipal-capital", r["id"], v["measure"], v["value"], v["unit"], b["source"]["stage"], r["fiscalYear"],
                 {**r["sourceLocator"],"sourceColumn":v["sourceColumn"],"sourceLabel":v["sourceLabel"],"rawToken":v["rawValue"],"measureType":v["measureType"],"periodStart":v["periodStart"],"periodEnd":v["periodEnd"]},
                 observation=v["asOf"], source_entity={"label":r["sourceMunicipalityLabel"],"type":r["municipalityType"]},
                 limits=("Historical reported capital assets; not condition, cash flow or current asset valuation.", "Currency and scale unknown; no identity join to operating dataset."))
    b = load("hrm-facilities")
    if b is not None:
        ids = {}
        for g in b["groups"]:
            ids[g["id"]] = fact("hrm-facilities",g["id"],"reported_group_count",str(g["count"]),"buildings_in_reported_group","historical_assessment_status",None,{"printedPage":g["printedPage"],"pdfPage":g["pdfPage"]},limits=("Observation date unknown; groups not summed; current status and safety unknown.",))
        for r in b["records"]:
            fact("hrm-facilities",r["id"],"facility_count",str(r["facilityCount"]),"buildings_in_reported_category","historical_assessment_status",None,{"groupId":r["groupId"],"constructionYearAsReported":r["constructionYearAsReported"],"printedPage":r["printedPage"],"pdfPage":r["pdfPage"]},limits=("Category rows not individual buildings or additive to group totals.",))
        issues.append({"id":"facility-assessment-evidence-gap","classification":"historical_review_question","evidenceIds":[ids["never-assessed"]],"description":"Historical never-assessed group merits an updated status and asset-register check.","authorityId":"hrm-facilities","currentAffectedPopulation":None,"causalFinding":None,"financialConsequence":None,"nextAction":"Qualify dated condition/assessment register and compare hypothetical capacity options."})
    b = load("transit")
    if b is not None:
        for r in b["records"]:
            fact("transit",r["id"],r["measureAsReported"],str(r["value"]),r["unit"],"staff_reported_historical_service",r["yearAsReported"],{"printedPage":r["printedPage"],"pdfPage":r["pdfPage"],"groupId":r["groupId"]},limits=("On-time performance is timepoint-based; accessible trip categories are not unique people or combined demand.",))
        t = b["reliabilityContext"]["currentYearTarget"]
        target_id = fact("transit","2024-25-target","on_time_target",str(t["percent"]),"percent","staff_reported_target",t["yearAsReported"],{"printedPage":b["reliabilityContext"]["printedPage"],"pdfPage":b["reliabilityContext"]["pdfPage"]})
        actuals=[f for f in facts if f["collection"]=="transit" and f["periodLabel"]==t["yearAsReported"] and f["sourceLocator"].get("groupId")=="reliability"]
        require(len(actuals)==1 and int(actuals[0]["rawValue"])==t["actualPercent"],"Transit target pairing mismatch")
        issues.append({"id":"transit-historical-reliability-gap","classification":"derived_historical_comparison","evidenceIds":[actuals[0]["id"],target_id],"description":"Historical conventional-bus timepoint result below reported annual target.","gapPercentagePoints":t["percent"]-t["actualPercent"],"authorityId":"hrm-transit","currentAffectedPopulation":None,"causalFinding":None,"financialConsequence":None,"nextAction":"Qualify recent route-level performance, exposure counts and operating inputs; test service scenarios only when supportable."})
    b = load("hrm-capital")
    if b is not None:
        for r in b["records"]:
            for k in ("carryForwardBudget","capitalBudget","totalWorkplan","projectsTested"):
                fact("hrm-capital",r["id"],k,str(r[k]),"projects" if k=="projectsTested" else "source_dollars", "historical_audit_sample_budget_or_count","2025-26",{"printedPage":r["printedPage"],"pdfPage":r["pdfPage"]},limits=("Sampled business-unit aggregate; not approved current capital ledger or payment; total workplan overlaps other columns.",),source_entity={"label":r["businessUnitAsReported"]})
        for r in b["documentationTests"]:
            f = fact("hrm-capital",r["id"],"insufficientInformation",str(r["insufficientInformation"]),"sampled_workplans","source_attributed_historical_audit_test",None,{"printedPage":r["printedPage"],"pdfPage":r["pdfPage"],"denominator":r["totalProjects"],"sourceColumn":r["sourceColumn"]},limits=("Audit test populations overlap; no extrapolation to all HRM projects.",))
            issues.append({"id":"capital-documentation-"+r["id"],"classification":"historical_review_question","evidenceIds":[f],"description":"Check whether the historical workplan documentation finding has been addressed.","authorityId":"hrm-budget","currentAffectedPopulation":None,"causalFinding":None,"financialConsequence":None,"nextAction":"Qualify current project workplans and independent follow-up evidence."})
    b = load("hrm-winter")
    if b is not None:
        for r in b["records"]:
            locator = {"printedPage":r["printedPage"],"pdfPage":r["pdfPage"]}
            if r["groupId"]=="costs":
                for k, raw, unit in (("contractor_cost",r["contractorCostRaw"],"source_dollar_millions"),("in_house_cost",r["inHouseCostRaw"],"source_dollar_millions"),("declared_weather_events",str(r["declaredWeatherEvents"]),"events")):
                    fact("hrm-winter",r["id"],k,raw,unit,"historical_audit_context",r["yearAsReported"],locator,limits=("In-house cost unknown; no full program cost or cost per event.",))
            else:
                for k in ("reportsObtained","reportsExpected"):
                    fact("hrm-winter",r["id"],k,str(r[k]),"reports_in_test_category","historical_document_sample",None,locator,limits=("Contract reporting sample; not service delivery, unique contracts or citywide compliance.",))
    b = load("transit-finance")
    if b is not None:
        require("transit" in evidence and b["parentSha256"]==evidence["transit"]["artifactSha256"],"Transit finance parent not admitted")
        for r in b["revenueRecords"]:
            for k in ("actual","planned"):
                fact("transit-finance",r["id"],k,str(r[k]),"source_dollars","staff_reported_"+k+"_revenue",r["yearAsReported"],{"printedPage":r["printedPage"],"pdfPage":r["pdfPage"],"isOverall":r["isOverall"]},source_entity={"label":r["serviceAsReported"]},limits=("Overall overlaps component services; currency and accounting basis unknown; not cash collected or all funding.",))
    require(len({f["id"] for f in facts})==len(facts),"Duplicate fact identities")
    state={"schemaVersion":VERSION,"evidenceBaselineCommit":BASELINE,"cutoff":cutoff,
           "classification":"historical_observations_not_current_city_state","evidence":evidence,"facts":facts,"issues":issues,
           "excludedCollections":gaps,"currentFinancialPosition":None,"currentPopulation":None,"currentServiceCapacity":None,
           "districts":[{"designSlot":i,"officialDistrictId":None,"boundaryVersion":None,"geometry":None,"status":"awaiting_official_boundary_qualification"} for i in range(1,17)],
           "actualLedgerBalances":{k:None for k in PERIMETERS},"actualLedgerPostings":[],
           "limits":["No new source requests or model validation.","Source-local entities are not an asserted joined entity graph.","No current-condition or district-level fact is established."]}
    return {"id":identity(state),"state":state}

def verify_snapshot(wrapper):
    require(set(wrapper)=={"id","state"} and wrapper["id"]==identity(wrapper["state"]),"City snapshot identity mismatch")
    s=wrapper["state"]
    require(s["schemaVersion"]==VERSION and s["classification"]=="historical_observations_not_current_city_state","Unknown snapshot class")
    require(s["actualLedgerPostings"]==[] and s["actualLedgerBalances"]=={k:None for k in PERIMETERS},"Observed evidence cannot become actual ledger postings or lose accounting perimeters")
    require(all(date(f["availableFrom"])<=date(s["cutoff"]) and f["actualLedgerEligible"] is False for f in s["facts"]),"Ineligible or future fact")
    return s

def assessment_proposal(wrapper, mode, budget, cost, capacity, weights=None):
    s=verify_snapshot(wrapper)
    require(mode in ("realistic","integrated"),"Unrecognized authority mode")
    integer(budget,0,MAX_CENTS);integer(cost,1,MAX_CENTS);integer(capacity,0,1_000_000)
    if weights is None:
        weights={k:None for k in OBJECTIVES}
    require(set(weights)==set(OBJECTIVES),"Declare each objective or leave its weight null")
    require(all(v is None or type(v) is int and 0<=v<=100 for v in weights.values()),"Invalid objective weight")
    candidates=[f for f in s["facts"] if f["id"]=="hrm-facilities:never-assessed:reported_group_count"]
    require(len(candidates)==1,"Historical cohort unavailable")
    n=integer(int(candidates[0]["rawValue"]),0,1_000_000)
    alternatives=[]
    for key, envelope, staff in (("no_additional_work",0,0),("half_envelope",budget//2,capacity),("full_envelope",budget,capacity)):
        done=min(n,staff,envelope//cost)
        amount=done*cost
        # Budgetary memo ledger only: these are not actual assets, liabilities,
        # expenditures, revenues, authorization, commitments or cash.
        journal=[]
        if envelope:
            journal.append({"stage":"assumed_budget_capacity","debit":"available_capacity","credit":"assumed_capacity_offset","cents":envelope})
        if amount:
            journal.append({"stage":"hypothetical_allocation","debit":"planned_assessment_allocation","credit":"available_capacity","cents":amount})
        a={"id":key,"ledger":{"world":"alternative","perimeter":"hrm","currency":"CAD","kind":"hypothetical_budgetary_memo","entries":journal},
           "assumedEnvelopeCents":envelope,"assumedStaffCapacity":staff,"completed":done,"remainingHistoricalCohort":n-done,
           "allocationCents":amount,"unallocatedCents":envelope-amount,"currentServiceOutcome":None}
        verify_alternative(a,n,cost)
        alternatives.append(a)
    proposal={"schemaVersion":"assessment-proposal-v1","snapshotId":wrapper["id"],"cutoff":s["cutoff"],"mode":mode,"authorityId":"hrm-facilities",
              "proposerRole":"public-works","classification":"exploratory_not_predictive","historicalCohortEvidenceId":candidates[0]["id"],
              "assumptions":{"budgetCents":budget,"unitCostCents":cost,"staffCapacity":capacity,"noNewDemand":True,"horizon":"one hypothetical year"},
              "objectives":weights,"alternatives":alternatives,"selectedAlternative":None,
              "independentReview":{"legal":"not_completed","finance":"not_completed","science":"not_completed","audit":"not_completed"},
              "decision":{"status":"blocked_pending_review","reason":"Actual funding, action-specific authority, operating feasibility and independent review are not established."},
              "realWorldActionAllowed":False,"actualLedgerPostings":[]}
    return {"id":identity(proposal),"proposal":proposal}

def verify_alternative(a,n,cost):
    ledger=a["ledger"]
    require(ledger["world"]=="alternative" and ledger["perimeter"]=="hrm" and ledger["currency"]=="CAD" and ledger["kind"]=="hypothetical_budgetary_memo","Ledger perimeter or classification mismatch")
    budget=integer(a["assumedEnvelopeCents"],0,MAX_CENTS);cap=integer(a["assumedStaffCapacity"],0,1_000_000)
    done=integer(a["completed"],0,n)
    require(done==min(n,cap,budget//cost) and done+a["remainingHistoricalCohort"]==n,"Cohort/capacity mismatch")
    amount=integer(a["allocationCents"],0,budget)
    require(amount==done*cost and amount+a["unallocatedCents"]==budget,"Scenario financial arithmetic mismatch")
    expected=[]
    if budget: expected.append({"stage":"assumed_budget_capacity","debit":"available_capacity","credit":"assumed_capacity_offset","cents":budget})
    if amount: expected.append({"stage":"hypothetical_allocation","debit":"planned_assessment_allocation","credit":"available_capacity","cents":amount})
    require(ledger["entries"]==expected,"Unexpected budgetary posting")
    balances={}
    for j in ledger["entries"]:
        cents=integer(j["cents"],1,MAX_CENTS)
        balances[j["debit"]]=balances.get(j["debit"],0)+cents
        balances[j["credit"]]=balances.get(j["credit"],0)-cents
    require(sum(balances.values())==0 and balances.get("available_capacity",0)==a["unallocatedCents"],"Unbalanced alternative ledger")

SCHEMA = """
CREATE TABLE IF NOT EXISTS records(
 seq INTEGER PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('snapshot','proposal')),
 record_id TEXT NOT NULL UNIQUE, body TEXT NOT NULL, prior_hash TEXT,
 event_hash TEXT NOT NULL UNIQUE, stored_at TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS records_no_update BEFORE UPDATE ON records BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER IF NOT EXISTS records_no_delete BEFORE DELETE ON records BEGIN SELECT RAISE(ABORT,'append-only'); END;
"""

def connect(path, root=ROOT):
    p=Path(path).expanduser().absolute()
    # Explicit private directory only. Not a shared source journal, not a public bundle.
    require(p.parent.is_dir() and not any(x.is_symlink() for x in (p,*p.parents)),"Private directory required; no symlinks")
    require(not p.resolve().is_relative_to(Path(root).resolve()),"Government state must remain outside checkout")
    if os.name=="posix":
        require(p.parent.stat().st_mode & 0o077 == 0,"Private directory must have mode 0700 or stricter")
    if not p.exists():
        flags=os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0)
        fd=os.open(p,flags,0o600);os.close(fd)
    require(p.is_file() and (os.name!="posix" or p.stat().st_mode & 0o077 == 0),"Private regular database required")
    db=sqlite3.connect(p,timeout=15,isolation_level=None)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=DELETE")
    db.execute("PRAGMA synchronous=FULL")
    db.executescript(SCHEMA)
    return db

def rebuild_proposal(wrapper, p, *, root=ROOT):
    """Replay only explicitly registered, versioned proposal constructors."""
    a=p["assumptions"]
    version=p["schemaVersion"]
    if version=="assessment-proposal-v1":
        return assessment_proposal(wrapper,p["mode"],a["budgetCents"],a["unitCostCents"],a["staffCapacity"],p["objectives"])
    if version=="mobility-feasibility-v1":
        from government import mobility
        return mobility.proposal(wrapper,mode=p["mode"],observations=a["observations"],
            on_time=a["onTime"],target_basis_points=a["targetBasisPoints"],
            budget_cents=a["budgetCents"],cost_per_attempt_cents=a["costPerAttemptCents"],
            attempt_capacity=a["attemptCapacity"],root=root)
    if version=="housing-capacity-v1":
        from government import housing
        return housing.proposal(wrapper,mode=p["mode"],eligible_units=a["eligibleUnits"],
            planning_capacity=a["planningCapacity"],servicing_capacity=a["servicingCapacity"],
            construction_capacity=a["constructionCapacity"],budget_cents=a["budgetCents"],
            support_per_unit_cents=a["supportPerUnitCents"],root=root)
    if version=="council-portfolio-v1":
        from government import council
        return council.proposal(wrapper,mode=p["mode"],envelope_cents=a["envelopeCents"],members=a["members"],root=root)
    if version in ("simulated-council-review-v1", "simulated-council-ballot-v1"):
        from government import deliberation
        return deliberation.rebuild(wrapper,p,root=root)
    if version=="prospective-protocol-v1":
        from government import prospective
        return prospective.rebuild(wrapper,p,root=root)
    if version=="reviewed-context-extension-v1":
        from government import context_extension
        return context_extension.extension(wrapper,root=root)
    if version=="qualified-population-context-v1":
        from government import population_context
        return population_context.extension(wrapper,attempt_id=a["attemptId"],root=root)
    if version=="qualified-boc-overnight-context-v1":
        from government import boc_overnight_evidence
        return boc_overnight_evidence.extension(wrapper,root=root)
    if version=="planning-decision-readiness-v1":
        from government import planning_decision_review
        return planning_decision_review.extension(wrapper,root=root)
    if version=="reported-price-index-context-v1":
        from government import price_index_context
        return price_index_context.extension(wrapper,root=root)
    if version=="reported-development-value-context-v1":
        from government import development_value_context
        return development_value_context.extension(wrapper,root=root)
    if version=="reported-utility-rate-context-v1":
        from government import utility_rate_context
        return utility_rate_context.extension(wrapper,root=root)
    if version=="reported-labour-market-context-v1":
        from government import labour_market_context
        return labour_market_context.extension(wrapper,root=root)
    if version=="reported-housing-transit-access-context-v1":
        from government import housing_transit_access_context
        return housing_transit_access_context.extension(wrapper,root=root)
    if version=="reported-housing-construction-context-v1":
        from government import housing_construction_context
        return housing_construction_context.extension(wrapper,root=root)
    if version=="reported-building-permit-context-v1":
        from government import building_permit_context
        return building_permit_context.extension(wrapper,root=root)
    if version=="reported-development-pipeline-context-v1":
        from government import development_pipeline_context
        return development_pipeline_context.extension(wrapper,root=root)
    if version=="reported-planning-requirements-context-v1":
        from government import planning_requirements_context
        return planning_requirements_context.extension(wrapper,root=root)
    if version=="reported-supportive-housing-context-v1":
        from government import supportive_housing_context
        return supportive_housing_context.extension(wrapper,root=root)
    if version=="reported-homelessness-count-context-v1":
        from government import homelessness_count_context
        return homelessness_count_context.extension(wrapper,root=root)
    if version=="reported-community-wellbeing-context-v1":
        from government import community_wellbeing_context
        return community_wellbeing_context.extension(wrapper,root=root)
    if version=="reported-hrm-budget-approval-context-v1":
        from government import budget_approval_context
        return budget_approval_context.extension(wrapper,root=root)
    if version=="reported-housing-spa-context-v1":
        from government import housing_spa_context
        return housing_spa_context.extension(wrapper,root=root)
    if version=="reported-entity-context-v1":
        from government import reported_entity_context
        return reported_entity_context.extension(wrapper,source_ids=a["sourceIds"],root=root)
    if version=="evidence-cycle-v1":
        from government import evidence_cycle
        return evidence_cycle.rebuild(wrapper,p,root=root)
    if version=="evidence-operating-agenda-v1":
        from government import operating_agenda
        return operating_agenda.extension(wrapper,population_attempt_id=a["populationAttemptId"],include_boc=a["includeBoc"],
            include_labour=a["includeLabour"],include_climate=a["includeClimate"],root=root)
    if version=="incremental-government-period-v1":
        from government import operating_world
        return operating_world.rebuild(wrapper,p,root=root)
    if version=="matched-eighth-housing-disposition-v1":
        from government import operating_world_eighth_housing_recovery
        return operating_world_eighth_housing_recovery.rebuild_disposition(wrapper,p,root=root)
    if version=="matched-eighth-housing-recovery-v1":
        from government import operating_world_eighth_housing_recovery
        return operating_world_eighth_housing_recovery.rebuild(wrapper,p,root=root)
    if version=="matched-corrective-recovery-v1":
        from government import operating_world_corrective_recovery
        return operating_world_corrective_recovery.rebuild(wrapper,p,root=root)
    if version=="matched-coordinated-recovery-v1":
        from government import operating_world_coordinated_recovery
        return operating_world_coordinated_recovery.rebuild(wrapper,p,root=root)
    if version=="matched-service-recovery-v1":
        from government import operating_world_service_recovery
        return operating_world_service_recovery.rebuild(wrapper,p,root=root)
    if version=="matched-transit-funded-feedback-v1":
        from government import operating_world_transit_funding
        return operating_world_transit_funding.rebuild(wrapper,p,root=root)
    if version=="matched-transit-feedback-margin-v2":
        from government import operating_world_transit_margin
        return operating_world_transit_margin.rebuild(wrapper,p,root=root)
    if version=="matched-transit-feedback-v1":
        from government import operating_world_transit_feedback
        return operating_world_transit_feedback.rebuild(wrapper,p,root=root)
    if version=="matched-transit-target-counterfactual-v1":
        from government import operating_world_transit_reassessment
        return operating_world_transit_reassessment.rebuild(wrapper,p,root=root)
    if version=="matched-government-progression-v1":
        from government import operating_world_paired_progression
        return operating_world_paired_progression.rebuild(wrapper,p,root=root)
    if version=="matched-government-period-v2":
        from government import operating_world_paired_successor
        return operating_world_paired_successor.rebuild(wrapper,p,root=root)
    if version=="linked-government-period-v1":
        from government import operating_world_successor
        return operating_world_successor.rebuild(wrapper,p,root=root)
    if version=="shared-resource-diagnostic-v1":
        from government import shared_resources
        return shared_resources.rebuild(wrapper,p,root=root)
    if version=="autonomous-simulation-decision-v1":
        from government import autonomous_simulation
        return autonomous_simulation.rebuild(wrapper,p,root=root)
    raise ValueError("Unregistered proposal schema: "+str(version))

def check_history(db, *, root=ROOT):
    prior=None
    snapshots={}
    proposals={}
    known=[]
    for seq,kind,rid,body,previous,event,stored in db.execute("SELECT seq,kind,record_id,body,prior_hash,event_hash,stored_at FROM records ORDER BY seq"):
        obj=json.loads(body)
        require(obj["id"]==rid and previous==prior and seq==len(known)+1 and body==canonical(obj).decode(),"History identity/order mismatch")
        require(event==identity({"seq":seq,"kind":kind,"id":rid,"body":obj,"prior":prior,"storedAt":stored}),"History event hash mismatch")
        if kind=="snapshot":
            verify_snapshot(obj)
            # A recomputed hash chain alone is not proof of historical evidence.
            # Replay against the exact admitted repository bytes on every audit.
            require(obj==snapshot(root,obj["state"]["cutoff"]),"Stored snapshot cannot reproduce from accepted repository evidence")
            snapshots[rid]=obj
        else:
            p=obj["proposal"]
            require(p["snapshotId"] in snapshots,"Unknown prior snapshot")
            rebuilt=rebuild_proposal(snapshots[p["snapshotId"]],p,root=root)
            require(obj==rebuilt,"Proposal cannot be reproduced from frozen baseline")
            from government import council
            council.require_prior_members(p,proposals)
            from government import deliberation
            deliberation.require_prior_records(p,proposals)
            from government import prospective
            prospective.require_prior_records(p,proposals)
            from government import shared_resources
            shared_resources.require_prior_records(p,proposals)
            if p["schemaVersion"]=="autonomous-simulation-decision-v1":
                from government import autonomous_simulation
                autonomous_simulation.require_prior_records(p,proposals)
            if p["schemaVersion"]=="incremental-government-period-v1":
                from government import operating_world
                operating_world.require_prior_records(p,proposals)
            if p["schemaVersion"]=="linked-government-period-v1":
                from government import operating_world_successor
                operating_world_successor.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-government-period-v2":
                from government import operating_world_paired_successor
                operating_world_paired_successor.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-government-progression-v1":
                from government import operating_world_paired_progression
                operating_world_paired_progression.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-eighth-housing-disposition-v1":
                from government import operating_world_eighth_housing_recovery
                operating_world_eighth_housing_recovery.require_disposition_prior(p,proposals)
            if p["schemaVersion"]=="matched-eighth-housing-recovery-v1":
                from government import operating_world_eighth_housing_recovery
                operating_world_eighth_housing_recovery.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-corrective-recovery-v1":
                from government import operating_world_corrective_recovery
                operating_world_corrective_recovery.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-coordinated-recovery-v1":
                from government import operating_world_coordinated_recovery
                operating_world_coordinated_recovery.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-service-recovery-v1":
                from government import operating_world_service_recovery
                operating_world_service_recovery.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-transit-funded-feedback-v1":
                from government import operating_world_transit_funding
                operating_world_transit_funding.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-transit-feedback-margin-v2":
                from government import operating_world_transit_margin
                operating_world_transit_margin.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-transit-feedback-v1":
                from government import operating_world_transit_feedback
                operating_world_transit_feedback.require_prior_records(p,proposals)
            if p["schemaVersion"]=="matched-transit-target-counterfactual-v1":
                from government import operating_world_transit_reassessment
                operating_world_transit_reassessment.require_prior_records(p,proposals)
            if p["schemaVersion"]=="evidence-cycle-v1":
                from government import evidence_cycle
                evidence_cycle.require_prior_records(p,proposals)
            proposals[rid]=obj
        prior=event;known.append({"seq":seq,"kind":kind,"id":rid})
    return {"recordCount":len(known),"head":prior,"records":known,"classification":"local_tamper_evident_not_externally_anchored"}

def append(db,kind,obj,*,root=ROOT):
    require(kind in ("snapshot","proposal"),"Unknown record type")
    db.execute("BEGIN IMMEDIATE")
    try:
        history=check_history(db,root=root)
        # Reconstruct snapshots directly from pinned bytes; never accept a
        # fabricated observed state even if it has a self-consistent digest.
        if kind=="snapshot":
            verify_snapshot(obj)
            require(obj==snapshot(root,obj["state"]["cutoff"]),"Snapshot must reproduce from accepted repository evidence")
        else:
            p=obj["proposal"]
            row=db.execute("SELECT body FROM records WHERE kind='snapshot' AND record_id=?",(p["snapshotId"],)).fetchone()
            require(row is not None,"Snapshot must already exist")
            rebuilt=rebuild_proposal(json.loads(row[0]),p,root=root)
            require(rebuilt==obj,"Proposal integrity mismatch")
            if p["schemaVersion"] in ("council-portfolio-v1", "simulated-council-review-v1", "simulated-council-ballot-v1", "prospective-protocol-v1", "shared-resource-diagnostic-v1", "autonomous-simulation-decision-v1", "incremental-government-period-v1"):
                from government import council, deliberation, prospective, shared_resources
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind='proposal'")}
                council.require_prior_members(p,prior_proposals)
                deliberation.require_prior_records(p,prior_proposals)
                prospective.require_prior_records(p,prior_proposals)
                shared_resources.require_prior_records(p,prior_proposals)
                if p["schemaVersion"]=="autonomous-simulation-decision-v1":
                    from government import autonomous_simulation
                    autonomous_simulation.require_prior_records(p,prior_proposals)
                if p["schemaVersion"]=="incremental-government-period-v1":
                    from government import operating_world
                    operating_world.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="linked-government-period-v1":
                from government import operating_world_successor
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                operating_world_successor.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-government-period-v2":
                from government import operating_world_paired_successor
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind='proposal'")}
                operating_world_paired_successor.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-government-progression-v1":
                from government import operating_world_paired_progression
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                operating_world_paired_progression.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-eighth-housing-disposition-v1":
                from government import operating_world_eighth_housing_recovery
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                operating_world_eighth_housing_recovery.require_disposition_prior(p,prior_proposals)
            if p["schemaVersion"]=="matched-eighth-housing-recovery-v1":
                from government import operating_world_eighth_housing_recovery
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                operating_world_eighth_housing_recovery.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-corrective-recovery-v1":
                from government import operating_world_corrective_recovery
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                operating_world_corrective_recovery.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-coordinated-recovery-v1":
                from government import operating_world_coordinated_recovery
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                operating_world_coordinated_recovery.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-service-recovery-v1":
                from government import operating_world_service_recovery
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                operating_world_service_recovery.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-transit-funded-feedback-v1":
                from government import operating_world_transit_funding
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind='proposal'")}
                operating_world_transit_funding.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-transit-feedback-margin-v2":
                from government import operating_world_transit_margin
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                operating_world_transit_margin.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-transit-feedback-v1":
                from government import operating_world_transit_feedback
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                operating_world_transit_feedback.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="matched-transit-target-counterfactual-v1":
                from government import operating_world_transit_reassessment
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind='proposal'")}
                operating_world_transit_reassessment.require_prior_records(p,prior_proposals)
            if p["schemaVersion"]=="evidence-cycle-v1":
                from government import evidence_cycle
                prior_proposals={rid:json.loads(body) for rid,body in db.execute("SELECT record_id,body FROM records WHERE kind=\'proposal\'")}
                evidence_cycle.require_prior_records(p,prior_proposals)
        existing=db.execute("SELECT kind,body FROM records WHERE record_id=?",(obj["id"],)).fetchone()
        body=canonical(obj).decode()
        if existing:
            require(existing==(kind,body),"Record ID collision")
            db.execute("COMMIT")
            return {"id":obj["id"],"created":False,"head":history["head"]}
        seq=history["recordCount"]+1;prior=history["head"]
        stored=dt.datetime.now(dt.timezone.utc).isoformat()
        event=identity({"seq":seq,"kind":kind,"id":obj["id"],"body":obj,"prior":prior,"storedAt":stored})
        db.execute("INSERT INTO records VALUES(?,?,?,?,?,?,?)",(seq,kind,obj["id"],body,prior,event,stored))
        db.execute("COMMIT")
        return {"id":obj["id"],"created":True,"head":event}
    except BaseException:
        db.execute("ROLLBACK")
        raise

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True,help="Explicit private database path outside checkout")
    sub=parser.add_subparsers(dest="command",required=True)
    s=sub.add_parser("snapshot");s.add_argument("--cutoff",required=True)
    p=sub.add_parser("assessment");p.add_argument("--snapshot-id",required=True);p.add_argument("--mode",choices=("realistic","integrated"),required=True);p.add_argument("--budget-cents",type=int,required=True);p.add_argument("--cost-cents",type=int,required=True);p.add_argument("--capacity",type=int,required=True)
    m=sub.add_parser("mobility")
    m.add_argument("--snapshot-id",required=True)
    m.add_argument("--mode",choices=("realistic","integrated"),required=True)
    for name in ("observations","on-time","target-basis-points","budget-cents","cost-per-attempt-cents","attempt-capacity"):
        m.add_argument("--"+name,type=int,required=True)
    sub.add_parser("audit")
    args=parser.parse_args()
    db=connect(args.db)
    try:
        if args.command=="snapshot":
            obj=snapshot(ROOT,args.cutoff);result={"record":append(db,"snapshot",obj),"factCount":len(obj["state"]["facts"]),"issueCount":len(obj["state"]["issues"]),"currentFinancialPosition":None}
        elif args.command=="assessment":
            check_history(db)
            row=db.execute("SELECT body FROM records WHERE kind='snapshot' AND record_id=?",(args.snapshot_id,)).fetchone()
            require(row is not None,"Unknown snapshot")
            obj=assessment_proposal(json.loads(row[0]),args.mode,args.budget_cents,args.cost_cents,args.capacity)
            result={"record":append(db,"proposal",obj),"proposal":obj}
        elif args.command=="mobility":
            from government import mobility
            check_history(db)
            row=db.execute("SELECT body FROM records WHERE kind='snapshot' AND record_id=?",(args.snapshot_id,)).fetchone()
            require(row is not None,"Unknown snapshot")
            obj=mobility.proposal(json.loads(row[0]),mode=args.mode,observations=args.observations,
                on_time=args.on_time,target_basis_points=args.target_basis_points,
                budget_cents=args.budget_cents,cost_per_attempt_cents=args.cost_per_attempt_cents,
                attempt_capacity=args.attempt_capacity)
            result={"record":append(db,"proposal",obj),"proposal":obj}
        else: result=check_history(db)
        print(json.dumps(result,indent=2))
    finally: db.close()

if __name__=="__main__":
    if not __package__:
        import sys
        sys.path.insert(0,str(ROOT))
    main()
