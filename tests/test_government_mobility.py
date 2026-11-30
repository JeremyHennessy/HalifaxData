"""Arithmetic and negative-path checks for the isolated mobility model."""
import copy
import unittest
from government import city_state as state
from government import mobility

class MobilityBounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap=state.snapshot(state.ROOT,"2026-11-30")
    def runmodel(self,**changes):
        args=dict(mode="realistic",observations=1000,on_time=700,target_basis_points=8500,
                  budget_cents=100_000,cost_per_attempt_cents=1_000,attempt_capacity=200)
        args.update(changes)
        return mobility.proposal(self.snap,**args)
    def test_historical_context_is_not_scenario_baseline(self):
        p=self.runmodel()["proposal"]
        self.assertEqual(p["historicalContext"]["reportedActualPercent"],"71")
        self.assertEqual(p["historicalContext"]["reportedTargetPercent"],"85")
        self.assertEqual(p["historicalContext"]["reportedGapPercentagePoints"],14)
        self.assertIsNone(p["historicalContext"]["historicalObservationCount"])
        self.assertIsNone(p["historicalContext"]["currentPerformance"])
        self.assertEqual(p["assumptions"]["onTime"],700)
        self.assertEqual(p["requiredOnTimeCount"],850)
        self.assertEqual([a["attemptOpportunities"] for a in p["alternatives"]],[0,50,100])
        self.assertEqual([a["conditionalOnTimeCountUpper"] for a in p["alternatives"]],[700,750,800])
        self.assertEqual([a["remainingTargetShortfallBestCase"] for a in p["alternatives"]],[150,100,50])
        self.assertTrue(all(a["conditionalOnTimeCountLower"]==700 and not a["targetWithinConditionalBounds"] for a in p["alternatives"]))
        self.assertTrue(all(a["hypotheticalAllocationCents"]+a["unallocatedCents"]==a["assumedEnvelopeCents"] for a in p["alternatives"]))
        self.assertIsNone(p["selectedAlternative"]);self.assertFalse(p["realWorldActionAllowed"])
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertEqual(p["decision"]["status"],"blocked_pending_review")
    def test_rounding_and_no_overcorrection(self):
        p=self.runmodel(observations=7,on_time=5,target_basis_points=8500,budget_cents=100_000)["proposal"]
        self.assertEqual(p["requiredOnTimeCount"],6)
        self.assertEqual(p["alternatives"][-1]["attemptOpportunities"],2)
        self.assertEqual(p["alternatives"][-1]["conditionalShareUpper"],{"numerator":7,"denominator":7})
        self.assertTrue(p["alternatives"][-1]["targetWithinConditionalBounds"])
        self.assertFalse(p["alternatives"][-1]["targetMetAtAssumedBaseline"])
    def test_capacity_cost_and_zero_budget(self):
        for args,expected in [({"attempt_capacity":3},3),({"budget_cents":0},0),({"budget_cents":999},0),({"on_time":1000},0)]:
            with self.subTest(args=args):
                a=self.runmodel(**args)["proposal"]["alternatives"][-1]
                self.assertEqual(a["attemptOpportunities"],expected)
                self.assertIsNone(a["predictedEffect"])
    def test_modes_replay_and_invalid_inputs(self):
        x=self.runmodel();self.assertEqual(x,self.runmodel())
        self.assertEqual(x["proposal"]["alternatives"],self.runmodel(mode="integrated")["proposal"]["alternatives"])
        for args in ({"observations":0},{"on_time":1001},{"on_time":True},{"target_basis_points":10001},
                     {"cost_per_attempt_cents":0},{"budget_cents":-1},{"attempt_capacity":-1},{"mode":"actual"}):
            with self.subTest(args=args),self.assertRaises(ValueError):self.runmodel(**args)
    def test_temporal_and_provenance_gate(self):
        args=dict(mode="realistic",observations=10,on_time=7,target_basis_points=8500,budget_cents=1,
                  cost_per_attempt_cents=1,attempt_capacity=1)
        with self.assertRaisesRegex(ValueError,"not admitted at cutoff"):
            mobility.proposal(state.snapshot(state.ROOT,"2026-11-11"),**args)
        fake=copy.deepcopy(self.snap);fake["state"]["facts"][0]["rawValue"]="999"
        fake["id"]=state.identity(fake["state"])
        with self.assertRaisesRegex(ValueError,"does not reproduce"):
            mobility.proposal(fake,**args)

if __name__=="__main__":unittest.main()
