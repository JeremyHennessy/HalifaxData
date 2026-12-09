import copy
import json
import unittest
from pathlib import Path
from government import evidence_recovery as r

ROOT=Path(__file__).resolve().parents[1]

class EvidenceRecoveryTest(unittest.TestCase):
    def test_actual_public_research_transcription(self):
        report=r.inspect(ROOT)
        self.assertEqual(report["sourceReferenceCount"],139)
        a=report["historicalFinancialResearch"]
        self.assertEqual(a["monetaryObservationCount"],52)
        self.assertEqual([x["displayedComponentSum"] for x in a["displayChecks"]],
                         [1229660000,1087978000,1169823000,960708000,2735400000])
        self.assertEqual([x["displayedResidual"] for x in a["displayChecks"]],
                         [-40000,-22000,23000,8000,-100000])
        self.assertTrue(all(x["withinDeclaredDisplayTolerance"] for x in a["displayChecks"]))
        self.assertTrue(all(not x["exactUnderlyingReconciliationEstablished"] for x in a["displayChecks"]))
        self.assertEqual(a["consolidatedComponentRevenueLessExpense"],59837000)
        self.assertEqual(a["consolidatedDisplayDifference"],37000)
        self.assertEqual(a["generalOperatingComponentRevenueLessExpense"],127270000)
        self.assertEqual(a["unresolvedGeneralOperatingComparisonDifference"],123770000)
        self.assertFalse(a["generalOperatingAccountingBridgeEstablished"])
        self.assertIsNone(a["availableFunds"]); self.assertEqual(a["actualLedgerPostings"],[])
        p=report["demographicResearch"]
        self.assertEqual(p["lastEstimatePersons"],516822)
        self.assertEqual(p["estimateRows"],5);self.assertEqual(p["crossReportedEstimateRows"],4)
        self.assertEqual(p["changeInReportedEstimates2021To2025"],60581)
        self.assertEqual(p["separateCensusPersons2021"],440052)
        self.assertIsNone(p["currentPopulation"]);self.assertIsNone(p["districtPopulation"])

    def test_restrictions_retained_without_clearing(self):
        a=r.inspect(ROOT)["restrictions"]
        self.assertEqual(len(a["retainedHistoricalRestrictedURLs"]),7)
        self.assertEqual(len(a["additionalObserved403URLs"]),5)
        self.assertEqual(len(a["otherUncertainDownloadURLs"]),1)
        self.assertEqual(len(a["uncertainResearchRendererURLs"]),6)
        self.assertEqual(len(a["reviewRequiredBeforeAnyRetryURLs"]),19)
        self.assertFalse(a["collectionAuthorized"])
        doc,_=r.read(ROOT,"access-observations.json")
        original=r.source_admission.inspect(ROOT)
        altered=copy.deepcopy(doc);altered["observations"][0]["reviewRequiredBeforeRetry"]=False
        with self.assertRaisesRegex(ValueError,"403 must retain"):r.restriction_overlay(original,altered)

    def test_later_restrictions_retained_without_rewriting_legacy(self):
        report=r.inspect(ROOT)
        self.assertEqual(len(report["restrictions"]["reviewRequiredBeforeAnyRetryURLs"]),19)
        self.assertEqual(len(report["laterResearchRestrictions"]),41)
        self.assertEqual(len(report["allResearchRestrictionURLs"]),60)
        self.assertIn("https://www.halifax.ca/sites/default/files/documents/city-hall/budget-finances/2026-27-budget-and-business-plan_web_final_0.pdf",report["allResearchRestrictionURLs"])
        self.assertIn("https://www.novascotia.ca/documents/building-our-budget-together-what-we-heard-report",report["allResearchRestrictionURLs"])
        self.assertIn("https://www.halifax.ca/bayersroad",report["allResearchRestrictionURLs"])
        self.assertIn("https://pub-halifax.escribemeetings.com/filestream.ashx?DocumentId=3933",report["allResearchRestrictionURLs"])
        self.assertIn("https://www.halifaxwater.ca/notice/traffic-advisory-kempt-road-2",report["allResearchRestrictionURLs"])
        self.assertIn("https://civic-lens.ca/nova-scotia/halifax/halifax/meetings/2026-12-01-halifax-regional-council",report["allResearchRestrictionURLs"])
        self.assertIn("https://pub-halifax.escribemeetings.com/filestream.ashx?DocumentId=3859",report["allResearchRestrictionURLs"])
        self.assertIn("https://pub-halifax.escribemeetings.com/filestream.ashx?DocumentId=4107",report["allResearchRestrictionURLs"])
        self.assertIn("https://novascotia.ca/just/REGULATIONS/regs/2026-264.pdf",report["allResearchRestrictionURLs"])
        self.assertIn("https://novascotia.ca/just/regulations/rg2/2026/RG2-2026-11-27.pdf",report["allResearchRestrictionURLs"])
        self.assertIn("https://data.novascotia.ca/resource/8524-ec3n.json?%24limit=5",report["allResearchRestrictionURLs"])
        self.assertEqual([x["id"] for x in report["laterResearchRestrictions"] if x["observedOn"]=="2026-12-03"],
                         ["hrm-2023-haf-report-page-render","hrm-2025-economic-strategy-page-render","hrm-2023-housing-needs-report-render","hrm-2025-housing-needs-supplement-render","hrm-municipal-service-review-landing","statcan-building-permits-sep2026-raw-copy","hrm-adaptive-signal-project-render","hrm-robie-2025-staff-report-render"])
        self.assertIn("https://cdn.halifax.ca/sites/default/files/documents/business/planning-development/final-hrm-municipal-report-clean-23nov28.pdf",report["allResearchRestrictionURLs"])
        self.assertTrue(all(not x["retryAllowed"] and not x["collectionAuthorized"] for x in report["laterResearchRestrictions"]))
        self.assertTrue(set(report["restrictions"]["reviewRequiredBeforeAnyRetryURLs"])<=set(report["allResearchRestrictionURLs"]))
        self.assertIn("https://www150.statcan.gc.ca/n1/daily-quotidien/260909/cg260909c001-eng.csv",report["allResearchRestrictionURLs"])
        self.assertIn("https://www.halifax.ca/sites/default/files/documents/city-hall/elections/2024_municipalelections_projectreviewandnextelectiondocument_8.5x11-web.pdf",report["allResearchRestrictionURLs"])
        doc,_=r.read(ROOT,"retained-later-access-observations.json")
        self.assertEqual(len(r.later_restrictions(doc)),41)
        self.assertEqual(doc["observations"][29]["recordedEvidence"],"Pinned 0e09ba0f3ac6c408d1d2cd83aa15c96c34e1f355; renderer error, no HTTP status or bytes.")
        self.assertEqual(doc["observations"][30]["recordedEvidence"],"Direct public research open failed; no HTTP status or PDF bytes. No retry.")
        self.assertIn("https://cdn.halifax.ca/sites/default/files/documents/city-hall/standing-committees/250521afsc1314.pdf",report["allResearchRestrictionURLs"])
        self.assertEqual(doc["observations"][34]["recordedEvidence"],"PR212 comment 7428720342; text rendered; page image unavailable; no HTTP status or original bytes.")
        oversized=copy.deepcopy(doc);oversized["observations"][-1]["recordedEvidence"]="x"*101
        with self.assertRaisesRegex(ValueError,"restriction must remain held"):r.later_restrictions(oversized)
        boundary=copy.deepcopy(doc);boundary["observations"][-1]["recordedEvidence"]="x"*100
        self.assertEqual(len(r.later_restrictions(boundary)),41)
        invalid=copy.deepcopy(doc);invalid["observations"][-1]["observedOn"]="2026-12-32"
        with self.assertRaisesRegex(ValueError,"restriction must remain held"):r.later_restrictions(invalid)
        doc["observations"][0]["retryAllowed"]=True
        with self.assertRaisesRegex(ValueError,"restriction must remain held"):r.later_restrictions(doc)

    def test_research_cannot_be_promoted_by_flags_or_scope_mutation(self):
        profile,_=r.read(ROOT,"provincial-profile.json")
        for change in ("publicationAllowed","collectionAuthorized","modelAdmissionAllowed"):
            altered=copy.deepcopy(profile);altered[change]=True
            with self.assertRaisesRegex(ValueError,"cannot be promoted"):r.financial(altered)
        altered=copy.deepcopy(profile);altered["groups"][0]["rows"][0]["scope"]="general_operating_fund"
        with self.assertRaisesRegex(ValueError,"accounting scope"):r.financial(altered)
        p,_=r.read(ROOT,"population.json");p["geography"]["type"]="census metropolitan area"
        with self.assertRaisesRegex(ValueError,"geography mismatch"):r.population(p)

if __name__=="__main__":unittest.main()
