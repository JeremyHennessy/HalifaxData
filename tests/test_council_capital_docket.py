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
        self.assertEqual({k:v for k,v in p.items() if k not in ("awardFollowup","priorProjectionId","projectionId")},{k:v for k,v in old.items() if k!="projectionId"})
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
