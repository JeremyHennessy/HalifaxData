import unittest
from government import operating_reassessment_public as public, city_state as state
from government import operating_world_progression_public as progression

class RetainedOperatingReassessment(unittest.TestCase):
    def test_exact_receipt(self):
        projection=public.public_projection()
        r=projection["receipt"];p=r["review"]["body"]
        self.assertEqual(r["review"]["reviewId"],public.REVIEW)
        self.assertEqual(r["workflowEvent"],"pull_request")
        self.assertEqual(r["workflowRunId"],public.RUN)
        self.assertEqual(p["parent"]["pairId"],progression.PAIR)
        self.assertEqual(p["retainedCheckpoint"]["sequence"],28)
        self.assertEqual(p["currentCheckpoint"]["evidenceComponentCount"]-p["retainedCheckpoint"]["evidenceComponentCount"],22)
        self.assertEqual(p["currentModelFacingComponentCount"],684)
        self.assertEqual(p["currentModelFacingIdentity"],p["frozenModelFacingIdentity"])
        self.assertEqual(p["newSimulatedPeriods"],0)
        self.assertFalse(p["newModelParameterAdmissionEstablished"])
        self.assertFalse(p["simulatedDecisionAdopted"])
        self.assertFalse(projection["recurringGovernmentCycleEstablished"])
        self.assertEqual(projection["projectionId"],state.identity({k:v for k,v in projection.items() if k!="projectionId"}))
