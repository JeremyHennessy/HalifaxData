import tempfile
import unittest
from pathlib import Path
from government import city_state as state, council_capital_docket as context

class CouncilCapitalDocket(unittest.TestCase):
    def test_source_scope_and_decision_stages(self):
        p=context.public_projection()
        d=p["record"]
        self.assertEqual(d["tender"]["portalStatus"],"Closed")
        self.assertEqual(d["tender"]["closedOn"],"2026-09-22")
        self.assertEqual(d["tender"]["tenderId"],d["proposals"][1]["tenderId"])
        self.assertEqual([x["proposedBudgetIncrease"] for x in d["proposals"]],[675000,250000])
        self.assertEqual([x["proposedTenderAmount"] for x in d["proposals"]],[None,6363838])
        self.assertTrue(all(x["adopted"] is None for x in d["proposals"]))
        self.assertIsNone(d["tender"]["actualContractValue"])
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))
        old=context.historical_projection()
        self.assertEqual(p["priorProjectionId"],old["projectionId"])
        prior=context.award_projection()
        self.assertEqual(p["priorAwardProjectionId"],prior["projectionId"])
        self.assertEqual({k:v for k,v in p.items() if k not in ("designArchive","priorAwardProjectionId","projectionId")},{k:v for k,v in prior.items() if k!="projectionId"})
        self.assertEqual({k:v for k,v in prior.items() if k not in ("awardFollowup","priorProjectionId","projectionId")},{k:v for k,v in old.items() if k!="projectionId"})
        design=p["designArchive"]
        self.assertEqual(design["row"]["id"],"tender-observation-9714e74e80c26b9c2f93d5ec")
        self.assertEqual(design["row"]["reportedAmount"],"91510.00")
        self.assertEqual(design["availableByDate"],"2026-12-09")
        self.assertTrue(all(design[k] is None for k in ("phase","actualPayments","currentAppropriation","outstandingCommitments","combinedProjectCost","remainingCost","availableFunding")))
        self.assertTrue(all(design[k] is False for k in ("phaseLinkAuthenticated","aggregationAllowed","paymentEvidence","modelAdmissionAllowed","collectionAuthorized")))
        self.assertEqual(design["actualLedgerPostings"],[])
        a=p["awardFollowup"]["record"]
        self.assertEqual(p["awardFollowup"]["availableByDate"],"2026-12-09")
        self.assertEqual(a["reportedAwardDisplayed"],6127500)
        self.assertEqual(a["reportedAwardOn"],"2026-12-01")
        self.assertTrue(a["vendorSummaryTableConflict"])
        self.assertTrue(all(a[k] is None for k in ("taxBasis","currencyCode","councilResolution","executedContractValue","actualExpenditure","outstandingCommitments","currentAppropriation","actualDeliveryOn")))
        self.assertFalse(a["modelAdmissionAllowed"])
        self.assertEqual(a["actualLedgerPostings"],[])
    def test_changed_outcome_fails_closed(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/context.PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["proposals"][1]["adopted"]=True
            path.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)

    def test_mutated_design_shard_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for rel in ("data/tenders/tender-index.json","data/tenders/publication-review.json",context.DESIGN_SHARD):
                p=root/rel
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes((state.ROOT/rel).read_bytes())
            self.assertEqual(context.design_archive(root)["row"]["tenderId"],"HRM-18-186")
            path=root/context.DESIGN_SHARD
            path.write_bytes(path.read_bytes().replace(b'"91510.00"',b'"91511.00"',1))
            with self.assertRaises(ValueError):
                context.design_archive(root)
