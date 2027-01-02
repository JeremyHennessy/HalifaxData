import json
import pathlib
import sys
import unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from cityos_publication import workbench_assets,default_entry,is_retired_workbench_path,registry,safe_context,CODE_FILES,GENERATED,EVIDENCE_PARTITION,MAX_EVIDENCE_PARTITION
from code_bundles import digest,version_html

class WorkbenchPublication(unittest.TestCase):
    def paths(self):
        # Tests supply the known data paths. The actual builder additionally
        # passes only paths returned by all existing independent validators.
        return json.loads((ROOT/"cityos/serve-paths.json").read_text())
    def test_public_code_dependencies_available_in_loopback(self):
        # The loopback preview must serve every reviewed static code dependency.
        self.assertEqual(set(CODE_FILES) - set(self.paths()), set())

    def test_public_code_and_neutral_context_exact(self):
        release,assets=workbench_assets(ROOT,self.paths())
        self.assertEqual(len(release["files"]),len(CODE_FILES)+2)
        self.assertTrue(all(digest(assets["workbench/"+release["id"]+"/"+p])==h for p,h in release["files"].items()))
        self.assertIn(b'content="static"',assets["cityos/index.html"])
        # The recovered allocation hold was registered December 5 UTC;
        # earlier government receipts and the December 4 archive remain immutable.
        # Include the December 8 contract linkage at its own known-at date, not an assumed meeting outcome.
        self.assertIn(b'id="cutoff" value="2026-12-14"',assets["cityos/index.html"])
        self.assertNotIn(b'id="cutoff" value="2026-12-06"',assets["cityos/index.html"])
        self.assertNotIn(b'id="cutoff" value="2026-12-07"',assets["cityos/index.html"])
        self.assertNotIn(b'id="cutoff" value="2026-12-04"',assets["cityos/index.html"])
        self.assertNotIn(b'id="cutoff" value="2026-12-03"',assets["cityos/index.html"])
        self.assertIn(b'../watchdog.html#/',assets["cityos/index.html"])
        self.assertTrue(all(p.startswith("workbench/") or p=="cityos/index.html" for p in assets))
        self.assertFalse(any(p.endswith(".py") or "research/" in p for p in assets))
        c=safe_context(ROOT)
        prefix="workbench/"+release["id"]+"/"
        core_bytes=assets[prefix+GENERATED]; history_bytes=assets[prefix+EVIDENCE_PARTITION]
        decode=lambda body:json.loads(body.decode().removeprefix("export default ").removesuffix(";\n"))
        core,history=decode(core_bytes),decode(history_bytes)
        self.assertEqual(core["evidenceCheckins"],{"schemaVersion":"public-evidence-checkins-partition-v1","projectionId":history["projectionId"]})
        core["evidenceCheckins"]=history
        self.assertEqual(core,c)
        self.assertLess(len(core_bytes),len(("export default "+json.dumps(c,ensure_ascii=True,separators=(",",":"))+";\n").encode()))
        self.assertLessEqual(len(history_bytes),MAX_EVIDENCE_PARTITION)
        self.assertEqual(len(c["map"]["mapping"]),139)
        self.assertEqual(len(c["map"]["departments"]),14)
        self.assertTrue(all(r["authorizer"]=="Not established" for r in c["authority"]["register"]))
        self.assertEqual(len(c["transferReport"]["matchedWindows"]),12)
        self.assertFalse(c["realWorldActionAllowed"])
        r=c["autonomousExperiment"]
        self.assertEqual(r["checks"]["portfoliosEvaluated"],27)
        self.assertTrue(r["decision"]["simulatedDecisionAdopted"])
        self.assertFalse(r["decision"]["routineHumanReviewRequired"])
        self.assertEqual(r["outcomes"]["assessmentsCompleted"],50)
        self.assertEqual(r["actualLedgerPostings"],[])
        self.assertFalse(r["privateHistoryPublished"])
        self.assertFalse(r["empiricalModelValidated"])
        self.assertEqual(len(r["evidence"]),7)
        self.assertEqual(r["profile"]["classification"],"explicit_synthetic_experiment_parameters")
        t=c["longitudinalExperiment"]
        self.assertEqual(t["baselineDecisionId"],r["recordId"])
        self.assertEqual(t["snapshotId"],r["snapshotId"])
        self.assertEqual(t["checks"]["portfoliosEvaluated"],405)
        self.assertEqual(t["worlds"]["adaptive"]["summary"]["facilityRemaining"],0)
        self.assertFalse(t["realWorldActionAllowed"])
        p=c["populationHistory"]
        self.assertTrue(p["checks"]["originalBytesVerified"])
        self.assertEqual(len(p["observations"]),5)
        self.assertIsNone(p["currentPopulation"])
        self.assertFalse(p["predictiveModelAdmissionAllowed"])
        city=c["citywideExperiment"]
        self.assertEqual(city["baselineDecisionId"],r["recordId"])
        self.assertEqual(city["snapshotId"],r["snapshotId"])
        self.assertEqual(len(city["programDomains"])+len(city["oversightDomains"]),14)
        self.assertTrue(all(w["portfoliosEvaluated"]==59049 for w in city["worlds"].values()))
        self.assertFalse(city["empiricalModelValidated"])
        b=c["populationBenchmark"]
        self.assertEqual(b["sourceProjectionId"],p["projectionId"])
        self.assertFalse(b["empiricalModelValidated"])
        self.assertIsNone(b["currentPopulation"])
        f=c["citywideFrontier"]
        self.assertEqual(f["citywideId"],city["citywideId"])
        self.assertEqual(f["worlds"]["realistic"]["balancedOptimum"]["housingCompletions"],30)
        self.assertEqual(f["worlds"]["realistic"]["balancedOptimum"]["minimumPositiveNeedAttainmentBp"],1600)
        self.assertFalse(f["geographicFairnessMeasured"])
        agenda=c["operatingAgenda"]
        self.assertFalse(agenda["privateHistoryPublished"]);self.assertFalse(agenda["persisted"])
        self.assertEqual(agenda["checkpoints"][-1]["evidenceCoverage"]["populationEstimateCount"],len(p["observations"]))
        self.assertEqual(agenda["checkpoints"][-1]["evidenceCoverage"]["nationalRateObservationCount"],258)
        self.assertTrue(any(x["id"]=="housing-baseline" for x in agenda["checkpoints"][-1]["entries"]))
        executed=c["operatingWorld"]
        self.assertEqual(len(executed["periods"]),3)
        self.assertEqual(executed["periods"][-1]["closingState"]["core"]["housingEligible"],45)
        self.assertTrue(executed["periodSemanticReplayPassed"])
        self.assertFalse(executed["scheduledCycleExecutionEstablished"])
        self.assertFalse(executed["privateHistoryPublished"])
        paired=c["pairedGovernment"]
        self.assertEqual(paired["schemaVersion"],"public-paired-government-v1")
        self.assertEqual(paired["resultId"],"14ee1ce969163ac6936e4d895f79e50e0402e4957637a8fd42fc4b0f73eb8022")
        self.assertEqual(paired["receiptSha256"],"f9681ae312ea6225a4e46080f033fe60e55602242d7e21b7aa9fe36357b43a4e")
        self.assertEqual(paired["result"]["pairId"],"5b0e4dd69d22ce8821d7a6460bb3ce84267935139a234f121503a3645ded87df")
        self.assertEqual(paired["result"]["privateRecordCount"],15)
        self.assertEqual(c["linkedGovernment"]["result"]["periods"][-1]["period"],5)
        self.assertFalse(paired["privateHistoryPublished"])
        for mode in ("realistic","integrated"):
            detail=paired["periodDetails"][mode]
            self.assertEqual(detail["period"],6)
            self.assertEqual(detail["simulatedBudget"]["allocatedCents"],66500000)
            self.assertEqual(detail["closingState"]["core"]["housingEligible"],5)
            self.assertEqual(detail["closingState"]["core"]["transitOnTime"],8560)
            self.assertEqual(detail["pairedRecordId"],paired["result"]["pairId"])
        alternative=c["transitAlternative"]
        self.assertEqual(alternative["projectionId"],"298b69879e55a87d2160325fee0433d690e1f47ff64d782a48fd78134f4c300c")
        self.assertEqual(alternative["availableByDate"],"2026-12-10")
        self.assertFalse(alternative["rawReceiptPublished"])
        self.assertNotIn("originalRecordIds",alternative)
        self.assertEqual(alternative["worlds"]["realistic"]["alternatives"]["targeted"]["allocatedCents"],15000000)
        feedback=c["transitFeedback"]
        self.assertEqual(feedback["projectionId"],"b7571bf1f35b77a6ec61c89c8700b943e27af36b1d176a7b44374e1a06f0b29d")
        self.assertEqual(feedback["executedAlternativeId"],alternative["alternativeRecordId"])
        self.assertFalse(feedback["rawReceiptPublished"])
        self.assertNotIn("originalRecordIds",feedback)
        for mode in ("realistic","integrated"):
            w=feedback["worlds"][mode]
            self.assertEqual(w["primary"]["result"]["closingOnTime"],8500)
            self.assertEqual(w["primary"]["result"]["extraTransitAllocationCents"],15000000)
            self.assertEqual(w["challengeCounts"]["avoidableFailures"],5)
            self.assertEqual(w["adverseExample"][6:8],[8492,8500])
            self.assertNotIn("eventHead",w["primary"])
        recovery=c["serviceRecovery"]
        self.assertEqual(recovery["resultId"],"31feb96109e0cd31ed03dc530f3f15fdaac4345f5c24abd238a21b5025193807")
        self.assertTrue(recovery["simulatedAlternativeDecisionAdopted"])
        self.assertFalse(recovery["canonicalAdoption"])
        self.assertFalse(recovery["rawReceiptPublished"])
        self.assertNotIn("originalRecordIds",recovery)
        for mode in ("realistic","integrated"):
            w=recovery["worlds"][mode]
            self.assertEqual(w["alternatives"]["targeted"]["additionalAllocationCents"],5700000)
            self.assertEqual(w["alternatives"]["full_retry"]["additionalAllocationCents"],12000000)
            self.assertEqual(w["alternatives"]["targeted"]["transferCents"],0)
            self.assertTrue(w["zeroEffectNoCompletion"])
            self.assertEqual(len(w["rows"]),8)
        coordinated=c["coordinatedRecovery"]
        self.assertEqual(coordinated["projectionId"], "bc71df245031402ec274624fe28bbde68a088480f668c7059144b026165c3601")
        self.assertFalse(coordinated["canonicalAdoption"])
        self.assertFalse(coordinated["rawReceiptPublished"])
        self.assertIsNone(coordinated["actualOutcomes"])
        for mode in ("realistic", "integrated"):
            world=coordinated["summary"]["worlds"][mode]
            self.assertEqual(world["selectedPolicy"], "isolate")
            self.assertEqual(world["alternatives"][2]["adverseAllocationCents"], 850000)
            self.assertFalse(world["alternatives"][2]["adverseCapacityVerified"])
            self.assertEqual(world["settlement"]["newAllocationCents"], 0)
            self.assertEqual(next(r for r in world["programs"] if r["program"]=="planning")["reassessed"], 0)
        corrective=c["correctiveRecovery"]
        self.assertEqual(corrective["projectionId"], "0cdd8ab68559e8e108cc1bc0512240d748e1aa226abf8f9b9549052921bd2fe6")
        self.assertFalse(corrective["canonicalAdoption"])
        self.assertFalse(corrective["rawReceiptPublished"])
        self.assertIsNone(corrective["actualOutcomes"])
        for mode in ("realistic","integrated"):
            w=corrective["worlds"][mode]
            self.assertEqual(w["selectedAttempts"],2)
            self.assertEqual([r["allocationCents"] for r in w["cases"]],[0,2000000,4000000,4000000,2000000])
            self.assertEqual([r["completed"] for r in w["cases"]],[0,1,1,0,0])
            self.assertEqual(w["cases"][-1]["additionalReassessmentAllocationCents"],0)
        eight=c["eighthExecution"]
        self.assertEqual(eight["projectionId"],"3a4af48bc16c6b101f78c06b4377af670a15dae997efd715b83da74b3ccf59f8")
        self.assertEqual(eight["period"],8)
        self.assertFalse(eight["canonicalAdoption"])
        self.assertFalse(eight["rawReceiptPublished"])
        self.assertIsNone(eight["actualOutcomes"])
        for mode in ("realistic","integrated"):
            self.assertEqual(eight["worlds"][mode]["budget"]["allocatedCents"],53650000)
            self.assertEqual(eight["worlds"][mode]["housing"],{"priorClosing":3,"opening":13,"closing":4})
            self.assertEqual(len(eight["worlds"][mode]["programs"]),10)
        margin=c["transitMargin"]
        self.assertEqual(margin["resultId"],"14676de2a8b80a50caab4b3fe3522462f0b018de4cd6bfe51f4c910f6e3ce78b")
        self.assertEqual(margin["priorFeedbackRecordId"],feedback["feedbackRecordId"])
        self.assertIsNone(margin["selectedMargin"])
        self.assertFalse(margin["simulatedDecisionAdopted"])
        self.assertFalse(margin["rawReceiptPublished"])
        self.assertNotIn("originalRecordIds",margin)
        for mode in ("realistic","integrated"):
            rows=margin["worlds"][mode]["rows"]
            self.assertEqual([r["exampleAttempts"] for r in rows],[150,125,100,75,0])
            self.assertEqual([r["exampleExtraAllocationCents"] for r in rows],[15000000,12500000,10000000,7500000,0])
            self.assertEqual([r["exampleClosingOnTime"] for r in rows],[8650,8625,8600,8575,8500])
            self.assertTrue(all(r["targetMetCount"]==r["maximumTargetMetCount"]==3 and r["fixtureCount"]==6 for r in rows))
        progression=c["progressionGovernment"]
        self.assertEqual(progression["projectionId"],"d351ddc390aac3672326bacc12a12b62c8b1fc136be23b0b22c56e80f58bf196")
        self.assertEqual(progression["previousResultId"],paired["resultId"])
        self.assertEqual(progression["result"]["originalRecordIds"],paired["result"]["originalRecordIds"]+[paired["result"]["pairId"]])
        self.assertEqual(progression["result"]["privateRecordCount"],16)
        self.assertFalse(progression["result"]["scheduledCycleExecutionEstablished"])
        self.assertFalse(progression["privateHistoryPublished"])
        for mode in ("realistic","integrated"):
            detail=progression["periodDetails"][mode]
            self.assertEqual(detail["period"],7)
            self.assertEqual(detail["priorPeriodId"],paired["periodDetails"][mode]["periodId"])
            self.assertEqual(detail["simulatedBudget"]["allocatedCents"],88500000)
            self.assertEqual(detail["closingState"]["core"]["housingEligible"],4)
            self.assertEqual(detail["closingState"]["core"]["transitOnTime"],8680)
        reassessment=c["operatingReassessment"]
        self.assertEqual(reassessment["receipt"]["workflowEvent"],"pull_request")
        self.assertEqual(reassessment["receipt"]["review"]["body"]["currentCheckpoint"]["evidenceComponentCount"],794)
        self.assertEqual(reassessment["receipt"]["review"]["body"]["newSimulatedPeriods"],0)
        self.assertFalse(reassessment["recurringGovernmentCycleEstablished"])
        checkins=c["evidenceCheckins"]
        self.assertTrue(checkins["originalBytesVerified"]);self.assertTrue(checkins["chainReplayPassed"])
        self.assertEqual(checkins["recordCount"],52)
        self.assertEqual(checkins["archivedJournalHead"],"d981e56a7282d92a476921d16c169979dd3bccb8")
        self.assertEqual(checkins["pages"][-1]["records"][-1]["receiptId"],"f0cfdab4b136e8e0d647776604f7a035b8abd74f0dfa67e31341c292336f1c4e")
        self.assertEqual(checkins["schemaVersion"],"public-evidence-checkpoint-history-v2")
        self.assertEqual(checkins["pages"][-1]["records"][-1]["body"]["checkpoint"]["evidenceComponentCount"],799)
        self.assertEqual(checkins["scheduledEvidenceCheckinCount"],3)
        self.assertEqual(checkins["pages"][1]["records"][6]["body"]["workflowEvent"],"schedule")
        self.assertEqual(checkins["pages"][-1]["records"][-1]["body"]["workflowEvent"],"push")
        self.assertEqual(checkins["pages"][0]["records"][0]["body"]["workflowRunId"],"46909061350")
        self.assertFalse(checkins["recurringSourceAcquisitionEstablished"])
        self.assertFalse(checkins["recurringGovernmentCycleEstablished"])
        review=c["planningDecisionReview"]["record"]["proposal"]
        self.assertEqual(review["taskCount"],5)
        self.assertFalse(review["newCapitalCommitmentAllowed"])
        self.assertFalse(review["decision"]["simulatedDecisionAdopted"])
        calendar=c["budgetCalendarContext"]
        self.assertEqual(calendar["availableByDate"],"2026-12-04")
        self.assertEqual(calendar["sourceGitBlob"],"942d68885e1b89c5df7e41c2f2157b5aba0de11b")
        self.assertEqual(len(calendar["record"]["events"]),8)
        self.assertEqual([e["id"] for e in calendar["record"]["events"] if len(e["sourceIds"])==2],["capital-update","public-input","approval"])
        self.assertTrue(all(e["outcome"] is None for e in calendar["record"]["events"]))
        self.assertFalse(calendar["record"]["primaryScheduleVerified"])
        self.assertFalse(calendar["modelAdmissionAllowed"])
        affordability=c["provincialAffordability"]
        self.assertEqual(affordability["sourceGitBlob"],"8c54f1d06548526e032f2e13030d8362491b4469")
        self.assertEqual(affordability["record"]["geography"],"Nova Scotia")
        self.assertEqual([x["changeBp"] for x in affordability["record"]["facts"]],[670,230,670])
        self.assertIsNone(affordability["record"]["currentHouseholdAffordability"])
        self.assertFalse(affordability["modelAdmissionAllowed"])
        road=c["municipalRoadAdvisory"]
        self.assertEqual(road["sourceGitBlob"],"75cc6f582957ce55335685176898998a246461b2")
        self.assertEqual(len(road["record"]["notices"]),4)
        self.assertFalse(road["record"]["primaryNoticeVerified"])
        self.assertTrue(all(n["actualCompletionOn"] is None for n in road["record"]["notices"]))
        self.assertFalse(road["modelAdmissionAllowed"])
        notices=c["utilityTrafficNotices"]
        self.assertEqual(notices["availableByDate"],"2026-12-04")
        self.assertEqual(notices["sourceGitBlob"],"748895b9da9977d54c502f1b4d4349f247efc1ce")
        self.assertEqual([x["endBasis"] for x in notices["record"]["notices"]],["announced_window","minimum_reported_impact_horizon"])
        self.assertTrue(all(x["actualCompletionOn"] is None and not x["currentConditionsVerified"] for x in notices["record"]["notices"]))
        self.assertFalse(notices["modelAdmissionAllowed"])
        docket=c["capitalDocket"]
        self.assertEqual(docket["availableByDate"],"2026-12-04")
        self.assertEqual(docket["sourceGitBlob"],"52a3f2c07fc33f2f2632c3922877efa70ce7ce84")
        self.assertEqual([x["proposedBudgetIncrease"] for x in docket["record"]["proposals"]],[675000,250000])
        self.assertEqual([x["proposedTenderAmount"] for x in docket["record"]["proposals"]],[None,6363838])
        self.assertTrue(all(x["adopted"] is None for x in docket["record"]["proposals"]))
        self.assertIsNone(docket["record"]["tender"]["actualContractValue"])
        self.assertFalse(docket["modelAdmissionAllowed"])
        self.assertEqual(docket["awardFollowup"]["availableByDate"],"2026-12-09")
        self.assertEqual(docket["awardFollowup"]["record"]["reportedAwardDisplayed"],6127500)
        self.assertIsNone(docket["awardFollowup"]["record"]["executedContractValue"])
        self.assertFalse(docket["awardFollowup"]["record"]["modelAdmissionAllowed"])
        costs=c["constructionPriceContext"]
        self.assertEqual(costs["availableByDate"],"2026-12-04")
        self.assertEqual(costs["sourceGitBlob"],"3913d044b438aa3e5c9bcf3f1c11a558366480eb")
        self.assertEqual([x["changeBp"] for x in costs["record"]["facts"]],[590,270,630,600,580,560,490,430,610,560,540])
        self.assertFalse(costs["modelAdmissionAllowed"])
        self.assertIsNone(costs["record"]["currentProjectCost"])
        self.assertFalse(costs["record"]["projectComparabilityVerified"])
        school=c["schoolTravelResearch"]
        self.assertEqual(school["sourceGitBlob"],"d868747809d8d769584bc599c6afe061623a2cf4")
        self.assertEqual(school["canonicalRecordSha256"],"3f7a21a15fad28d12f304fc131f9bdf080dc179dd8ef689bae627c2950adaf69")
        self.assertEqual(school["record"]["engagement"]["trafficSafety"]["validResponses"],817)
        self.assertIsNone(school["record"]["proposedResponse"]["currentApprovedBudgetCents"])
        self.assertFalse(school["modelAdmissionAllowed"])
        procurement=school["procurementReferences"]
        self.assertEqual(procurement["sourceGitBlob"],"6db81e6e63c4105957984012006108e498e62eed")
        self.assertEqual([x["awardDateAgreement"] for x in procurement["record"]["references"]],[False,True,True,True])
        self.assertTrue(all(x["schoolInterventionCostCents"] is None and x["paidAmountCents"] is None for x in procurement["record"]["references"]))
        follow=c["engagementFollowup"]
        self.assertEqual(follow["availableByDate"],"2026-12-04")
        self.assertEqual(follow["sourceGitBlob"],"f809b27fe826e9ef8a432c4990d344c544f9f6f2")
        self.assertEqual([x["deadlineOn"] for x in follow["record"]["items"]],["2027-01-06",None,None,None])
        self.assertTrue(all(x["outcome"] is None for x in follow["record"]["items"]))
        self.assertFalse(follow["modelAdmissionAllowed"])
        self.assertFalse(follow["record"]["participantResponsesRetained"])
        market=c["marketStockContext"]
        self.assertEqual(market["availableByDate"],"2026-12-04")
        self.assertEqual(market["sourceGitBlob"],"06a9ede4ba4ad5f272858249a8c35628c600987c")
        self.assertEqual([x["value"] for x in market["record"]["facts"]],[260,190,33,21522,37,-10,2070,506844,32,140,4593])
        self.assertFalse(market["modelAdmissionAllowed"])
        self.assertIsNone(market["record"]["currentHrmHousingStock"])
        prices=c["priceIndexContext"]["record"]["proposal"]
        self.assertEqual([x["changeTenthsPercent"] for x in prices["facts"]],[58,59,31,5,4,2,-2,14])
        self.assertIsNone(prices["currentRent"])
        self.assertFalse(prices["modelAdmissionAllowed"])
        values=c["developmentValueContext"]["record"]["proposal"]
        self.assertEqual([x["amountTenthsMillions"] for x in values["facts"]],[483,630,2404,1834,570])
        self.assertEqual([x["monthlyChangeTenthsPercent"] for x in values["facts"]],[-533,572,-38,-43,-20])
        self.assertEqual(values["seasonalAdjustment"],"seasonally_adjusted")
        self.assertIsNone(values["actualMunicipalExpenditure"])
        self.assertFalse(values["modelAdmissionAllowed"])
        rates=c["utilityRateContext"]["record"]["proposal"]
        self.assertEqual([x["displayedValue"] for x in rates["facts"]],[1596,2425,1722,2591,4274,4603])
        self.assertEqual(rates["accountingPerimeter"],"halifax_water")
        self.assertIsNone(rates["actualHouseholdBill"])
        self.assertFalse(rates["modelAdmissionAllowed"])
        robie=c["robieCorridorReadiness"]
        self.assertEqual(robie["sourceGitBlob"],"3c5b6958b6432a66a7066e47cb1a78a0962b130b")
        self.assertEqual(robie["record"]["predecessor"]["blob"],"b2a98046255ac466320802f9ceb9ade1431ff7d9")
        self.assertEqual(robie["record"]["readiness"]["qualifiedInputs"],0)
        self.assertEqual(len(robie["record"]["inputs"]),14)
        self.assertIsNone(robie["record"]["readiness"]["preferredOption"])
        self.assertFalse(robie["modelAdmissionAllowed"])
        windsor=c["windsorExchangeContext"]
        self.assertEqual(windsor["sourceGitBlob"],"e6a13fdc1ebeb921cc1cb2a47f464addafe82f6f")
        self.assertEqual(windsor["displayedAnnouncementAmountSum"],64650000)
        self.assertFalse(windsor["disclosureAddedToSum"])
        self.assertEqual(windsor["record"]["disclosure"]["recipientPerimeter"],"halifax-water")
        self.assertIsNone(windsor["record"]["currentProjectCost"])
        self.assertFalse(windsor["modelAdmissionAllowed"])
        engagement=c["provincialBudgetEngagement"]
        self.assertEqual(engagement["sourceGitBlob"],"0e09ba0f3ac6c408d1d2cd83aa15c96c34e1f355")
        self.assertEqual(engagement["record"]["geography"],"Nova Scotia")
        self.assertEqual([x["value"] for x in engagement["record"]["facts"]],[4000,6,3,2177,393,334,350,703,400000,31800000])
        self.assertFalse(engagement["record"]["representativeHrmEngagementEstablished"])
        self.assertIsNone(engagement["record"]["uniqueHrmParticipants"])
        nov=c["novemberLabourRelease"]
        self.assertEqual(nov["sourceGitBlob"],"619690351a644666ad86b8e991402f244b40cb35")
        self.assertEqual(nov["record"]["source"]["underlyingTable"],"14-10-0459-02")
        self.assertEqual([x["november"] for x in nov["record"]["facts"]],[467300,322400,305200,17200,690,53,653])
        self.assertFalse(nov["record"]["heldWdsEndpointRetried"])
        self.assertFalse(nov["record"]["statisticalSignificanceEstablished"])
        self.assertIsNone(nov["record"]["currentHrmUnemploymentRate"])
        labour=c["labourMarketContext"]["record"]["proposal"]
        self.assertEqual([x["displayedValue"] for x in labour["facts"]],[317600,299300,18300,58,320600,303200,17400,54])
        self.assertEqual([x["displayedDifference"] for x in labour["descriptiveChanges"]],[3000,3900,-900,-4])
        self.assertEqual(labour["averagingMonths"],3)
        self.assertFalse(labour["modelAdmissionAllowed"])
        self.assertIsNone(labour["currentEmployment"])
        proximity=c["housingTransitAccessContext"]["record"]["proposal"]
        self.assertEqual([x["displayedTenthsPercent"] for x in proximity["facts"]],[835,201,812,169])
        self.assertTrue(all(x["denominatorCount"] is None for x in proximity["facts"]))
        self.assertEqual([x["displayedTenthsPercentagePoints"] for x in proximity["descriptiveGaps"]],[634,643])
        self.assertFalse(proximity["modelAdmissionAllowed"])
        construction=c["housingConstructionContext"]["record"]["proposal"]
        self.assertEqual([x["units"] for x in construction["facts"]],[388,205,14573,12930])
        self.assertIsNone(construction["currentHousingStock"])
        self.assertFalse(construction["municipalCrosswalkVerified"])
        self.assertFalse(construction["modelAdmissionAllowed"])
        permits=c["buildingPermitContext"]["record"]["proposal"]
        self.assertEqual(permits["factCount"],6)
        self.assertIsNone(permits["housingCompletions"])
        self.assertFalse(permits["municipalCrosswalkVerified"])
        development=c["developmentPipelineContext"]
        self.assertEqual(development["record"]["proposal"]["factCount"],10)
        self.assertIsNone(development["record"]["proposal"]["completedUnits"])
        self.assertFalse(development["modelAdmissionAllowed"])
        planning=c["planningRequirementsContext"]
        self.assertEqual(planning["record"]["proposal"]["factCount"],7)
        self.assertIsNone(planning["record"]["proposal"]["currentCompliance"])
        self.assertFalse(planning["modelAdmissionAllowed"])
        supportive=c["supportiveHousingContext"]
        self.assertEqual([(x["stage"],x["units"]) for x in supportive["record"]["proposal"]["facts"]],[("reported_opened",11),("planned_opening",5)])
        self.assertFalse(supportive["modelAdmissionAllowed"])
        homelessness=c["homelessnessCountContext"]
        self.assertEqual(homelessness["record"]["proposal"]["factCount"],4)
        self.assertIsNone(homelessness["record"]["proposal"]["currentHomelessnessPopulation"])
        self.assertFalse(homelessness["record"]["proposal"]["methodComparabilityVerified"])
        self.assertFalse(homelessness["modelAdmissionAllowed"])
        community=c["communityWellbeingContext"]
        self.assertEqual(community["record"]["proposal"]["factCount"],11)
        self.assertFalse(community["record"]["proposal"]["officialGeographicBoundaryVerified"])
        self.assertFalse(community["modelAdmissionAllowed"])
        budget=c["budgetApprovalContext"]
        self.assertEqual(budget["record"]["proposal"]["factCount"],5)
        self.assertIsNone(budget["record"]["proposal"]["actualExpenditure"])
        self.assertFalse(budget["modelAdmissionAllowed"])
        spa=c["housingSpaContext"]
        self.assertEqual(spa["record"]["proposal"]["factCount"],6)
        self.assertIsNone(spa["record"]["proposal"]["completedUnitsAlone"])
        self.assertFalse(spa["modelAdmissionAllowed"])
        entities=c["reportedEntityContext"]
        self.assertEqual(entities["record"]["proposal"]["factCount"],17)
        self.assertEqual(entities["record"]["proposal"]["entityCount"],2)
        self.assertFalse(entities["persisted"])
        self.assertFalse(entities["modelAdmissionAllowed"])
        operations=c["sourceOperations"]
        self.assertEqual(operations["inventory"]["originalReferences"],139)
        self.assertEqual(operations["qualifiedSources"][0]["projectionId"],p["projectionId"])
        self.assertEqual(len(operations["qualifiedSources"]),2)
        macro=operations["qualifiedSources"][1]
        self.assertEqual((macro["series"],macro["geography"],macro["observationsAdmitted"]),("V39079","Canada",258))
        self.assertEqual(len(macro["observations"]),258)
        self.assertEqual(macro["firstObservation"]["ratePercentAsReported"],"3.25")
        self.assertEqual(macro["lastObservation"]["ratePercentAsReported"],"2.25")
        self.assertIsNone(macro["municipalBorrowingRate"])
        self.assertFalse(macro["recurringCollectionAuthorized"])
        self.assertFalse(macro["predictiveModelAdmissionAllowed"])
        self.assertEqual(len(operations["heldSources"]),5)
        self.assertEqual(operations["latestCheckpointAvailableByDate"],"2026-12-05")
        self.assertEqual(max(row["availableByDate"] for row in operations["heldSources"]+operations["qualifiedSources"]),"2026-12-05")
        allocation=operations["heldSources"][4]
        self.assertEqual(allocation["availableByDate"],"2026-12-05")
        self.assertEqual(allocation["registrationNotBefore"],"2026-12-05T20:49:25+00:00")
        self.assertEqual((allocation["sourceId"],allocation["observationsAdmitted"],allocation["httpStatus"]),("ns-bcsf-community-allocation-2026-27",0,200))
        self.assertIsNone(allocation["currentFunding"])
        self.assertFalse(allocation["retryAllowed"])
        self.assertEqual(operations["heldSources"][3]["failureCode"],"transport_error")
        self.assertEqual(operations["heldSources"][2]["httpStatus"],403)
        self.assertFalse(operations["heldSources"][2]["downloadAttempted"])
        climate=operations["heldSources"][1]
        self.assertEqual(climate["status"],"held");self.assertEqual(climate["observationsAdmitted"],0)
        self.assertEqual(climate["httpStatus"],200);self.assertFalse(climate["rawResponseRetained"])
        held=operations["heldSources"][0]
        self.assertEqual(held["status"],"held")
        self.assertEqual(held["observationsAdmitted"],0)
        self.assertFalse(held["retryAllowed"])
        self.assertIsNone(held["httpStatus"])
        multi=c["citywideTrajectory"]
        self.assertEqual(multi["frontierId"],f["frontierId"])
        self.assertEqual(multi["checks"]["portfoliosEvaluated"],1180980)
        self.assertEqual(multi["worlds"]["realistic_balanced"]["horizonSummaries"][-1]["completed"]["planning"],131)
        self.assertEqual(multi["worlds"]["realistic_balanced"]["horizonSummaries"][-1]["closingState"]["core"]["housingEligible"],9)
        self.assertFalse(multi["empiricalModelValidated"])
    def test_missing_public_evidence_blocks_build(self):
        with self.assertRaisesRegex(ValueError,"original verified public allowlist"):
            registry(ROOT,set(self.paths())-{"data/transit/publication-review.json"})
    def test_default_entry_preserves_legacy_hash_routing(self):
        old=version_html((ROOT/"index.html").read_bytes(),"a"*64)
        new=default_entry(old)
        self.assertIn(b'if(!location.hash||location.hash==="#")',new)
        self.assertIn(b'location.replace(new URL("cityos/"',new)
        self.assertEqual(new.replace(b'<script>if(!location.hash||location.hash==="#"){location.replace(new URL("cityos/"+location.search,location.href));}</script>',b''),old)
        self.assertTrue(is_retired_workbench_path("workbench/"+"a"*64+"/cityos/main.js"))
        self.assertFalse(is_retired_workbench_path("workbench/"+"a"*64+"/private.json"))

    def test_generated_public_context_has_explicit_retention_compatible_bound(self):
        with patch("cityos_publication.MAX_GENERATED_CONTEXT", 1), \
             patch("cityos_publication.safe_context", return_value={"evidenceCheckins":{"projectionId":"a"*64}}):
            with self.assertRaisesRegex(ValueError, "Generated public context exceeds retention limit"):
                workbench_assets(ROOT, self.paths())

    def test_partition_has_independent_retention_bound(self):
        with patch("cityos_publication.MAX_EVIDENCE_PARTITION", 1), \
             patch("cityos_publication.safe_context", return_value={"evidenceCheckins":{"projectionId":"a"*64}}):
            with self.assertRaisesRegex(ValueError, "Generated evidence partition exceeds retention limit"):
                workbench_assets(ROOT, self.paths())
