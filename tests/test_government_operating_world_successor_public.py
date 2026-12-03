import unittest
from unittest.mock import patch
from government import operating_world_successor_public as public

class LinkedPublic(unittest.TestCase):
    def test_replayed_linked_periods(self):
        p = public.public_projection()
        r = p["result"]
        self.assertTrue(p["periodSemanticReplayPassed"])
        self.assertEqual(p["schemaVersion"],"public-linked-government-v2")
        self.assertEqual([x["period"] for x in p["periodDetails"]],[4,5])
        for detail,summary in zip(p["periodDetails"],r["periods"]):
            for mode in ("realistic","integrated"):
                x=detail[mode];q=summary[mode]
                self.assertEqual(x["periodId"],q["recordId"])
                self.assertEqual(x["priorClosingState"],q["openingState"])
                self.assertEqual(x["closingState"],q["closingState"])
                self.assertEqual(x["simulatedBudget"],q["budget"])
                self.assertEqual(len(x["programs"]),10)
                self.assertEqual(sum(y["allocatedCents"] for y in x["programs"].values()),q["budget"]["allocatedCents"])
                self.assertEqual(sum(y["cents"] for y in x["simulatedLedger"]),q["budget"]["allocatedCents"])
                self.assertFalse(x["decision"]["actualDecisionAdopted"])
                self.assertFalse(x["actualEvidenceGates"]["actualPolicyEligible"])
        self.assertEqual([x["period"] for x in r["periods"]], [4, 5])
        self.assertEqual(r["periods"][-1]["realistic"]["closingState"], r["periods"][-1]["integrated"]["closingState"])
        self.assertEqual([x["realistic"]["budget"]["allocatedCents"] for x in r["periods"]], [172700000, 159500000])
        self.assertEqual([x["integrated"]["budget"]["allocatedCents"] for x in r["periods"]], [170500000, 158500000])
        self.assertFalse(r["scheduledCycleExecutionEstablished"])
        self.assertIsNone(r["actualOutcomes"])

    def test_tampered_receipt_rejected(self):
        original = public.population_evidence.read
        def changed(root, path, limit):
            raw = original(root, path, limit)
            return raw.replace(b'"privateRecordCount":14', b'"privateRecordCount":15') if path == public.PATH else raw
        with patch.object(public.population_evidence, "read", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "byte identity"):
                public.public_projection()
