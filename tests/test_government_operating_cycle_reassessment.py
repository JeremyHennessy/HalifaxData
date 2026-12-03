"""Read-only reassessment tests; no scheduled run or policy execution claimed."""
import unittest
from government import city_state as state, operating_cycle_reassessment as review
from government import operating_world_progression_public as progression

class OperatingCycleReassessment(unittest.TestCase):
    def test_delta_and_disposition(self):
        empty=review.delta({"a":"1"},{"a":"1"})
        self.assertEqual(empty,{"added":[],"removed":[],"changed":[]})
        changes={"retainedEvidence":False,"agenda":False,"sourceStatus":False}
        self.assertEqual(review.classification(changes,empty),"no_material_retained_change")
        self.assertEqual(review.classification({**changes,"retainedEvidence":True},empty),"retained_context_changed_without_model_parameter_admission")
        self.assertEqual(review.classification({**changes,"agenda":True},empty),"evidence_dependency_review_changed_without_model_parameter_admission")
        delta=review.delta({"a":"1","b":"2"},{"a":"3","c":"4"})
        self.assertEqual(delta,{"added":["c"],"removed":["b"],"changed":["a"]})
        self.assertEqual(review.classification(changes,delta),"model_facing_context_changed_requires_parameter_qualification")

    def test_exact_retained_parent_and_context_only_review(self):
        # Fixed cutoff is a fixture, not evidence of an executed scheduled run.
        result=review.review(state.ROOT,"2026-12-03T23:59:59+00:00")
        p=result["body"]
        self.assertEqual(result["reviewId"],state.identity(p))
        self.assertEqual(p["parent"]["pairId"],progression.PAIR)
        self.assertEqual(p["parent"]["resultId"],progression.RESULT)
        self.assertEqual(p["parent"]["canonicalRecordCount"],16)
        self.assertEqual(p["nextExplicitPeriod"],8)
        self.assertEqual(p["retainedCheckpoint"]["sequence"],28)
        self.assertEqual(p["retainedCheckpoint"]["evidenceComponentCount"],772)
        self.assertTrue(p["retainedChanges"]["retainedEvidence"])
        self.assertEqual(p["modelFacingContextDelta"],{"added":[],"removed":[],"changed":[]})
        self.assertEqual(p["reviewDisposition"],"retained_context_changed_without_model_parameter_admission")
        self.assertEqual(p["newSimulatedPeriods"],0)
        self.assertEqual(p["sourceRequestsDuringReview"],0)
        self.assertEqual(p["observationsAdmittedDuringReview"],0)
        self.assertEqual(p["actualLedgerPostings"],[])
        for key in ("newModelParameterAdmissionEstablished","modelRecalibrated","simulatedDecisionAdopted",
                    "actualDecisionAdopted","privateHistoryPublished","realWorldActionAllowed","recurringGovernmentCycleEstablished"):
            self.assertIs(p[key],False)
