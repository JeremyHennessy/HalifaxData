import unittest
from unittest.mock import patch
from government import operating_world_matched_public as public


class MatchedPublic(unittest.TestCase):
    def test_exact_replay_and_scope(self):
        p = public.public_projection()
        r = p["result"]
        self.assertTrue(p["periodSemanticReplayPassed"])
        self.assertEqual(p["availableByDate"], "2026-12-03")
        self.assertEqual(r["privateRecordCount"], 8)
        self.assertEqual([x["integratedSimulatedBudget"]["allocatedCents"] for x in r["periods"]],
                         [338500000, 255400000, 180400000])
        self.assertEqual([x["integratedClosingState"]["supplemental"]["wellbeing"] for x in r["periods"]],
                         [120, 28, 10])
        self.assertEqual(r["periods"][-1]["realisticClosingState"]["supplemental"]["wellbeing"], 16)
        self.assertFalse(r["scheduledCycleExecutionEstablished"])
        self.assertFalse(r["empiricalModelValidated"])
        self.assertIsNone(r["actualOutcomes"])

    def test_tampered_bytes_rejected(self):
        original = public.population_evidence.read
        def changed(root, path, limit):
            data = original(root, path, limit)
            return data.replace(b'"privateRecordCount":8', b'"privateRecordCount":9') if path == public.PATH else data
        with patch.object(public.population_evidence, "read", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "byte identity"):
                public.public_projection()
