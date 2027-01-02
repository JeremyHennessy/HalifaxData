import unittest
from unittest.mock import patch
from government import operating_world_public as public

class ExecutedHistory(unittest.TestCase):
    def test_exact_executed_chain_and_scope(self):
        v=public.public_projection()
        self.assertEqual(len(v["periods"]),3)
        self.assertEqual(v["execution"]["localHistoryRecordCount"],5)
        self.assertEqual(v["execution"]["workflowRunId"],"46889277925")
        self.assertTrue(v["periodSemanticReplayPassed"])
        self.assertTrue(v["execution"]["databaseReopenedBetweenPeriods"])
        self.assertFalse(v["scheduledCycleExecutionEstablished"])
        self.assertFalse(v["privateHistoryPublished"])
        self.assertIsNone(v["actualOutcomes"])
        self.assertEqual(v["actualLedgerPostings"],[])
        self.assertEqual([p["programs"]["planning"]["completed"] for p in v["periods"]],[30,15,30])
        self.assertEqual([p["closingState"]["core"]["housingEligible"] for p in v["periods"]],[70,65,45])
        self.assertEqual(sum(p["simulatedBudget"]["allocatedCents"] for p in v["periods"]),771500000)
        for a,b in zip(v["periods"],v["periods"][1:]):
            self.assertEqual(b["priorPeriodId"],a["periodId"])
            self.assertEqual(b["priorClosingState"],a["closingState"])
    def test_changed_archive_rejected(self):
        original=public.population_evidence.read
        def modified(root,path,limit):
            raw=original(root,path,limit)
            return raw.replace(b'"housingEligible":100',b'"housingEligible":101',1) if path.endswith("000001.json") else raw
        with patch.object(public.population_evidence,"read",side_effect=modified):
            with self.assertRaisesRegex(ValueError,"archive byte identity"):public.archive(public.state.ROOT)
