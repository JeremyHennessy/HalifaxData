import json
import unittest
from cityos import local_server as s
from test_government_cycle import config

class WorkbenchBridge(unittest.TestCase):
    def test_actual_engine_read_only_result(self):
        c=config()
        r=s.evaluate(json.dumps(c).encode())
        self.assertFalse(r["persisted"])
        self.assertFalse(r["summary"]["realWorldActionAllowed"])
        self.assertFalse(r["summary"]["actualDecisionAdopted"])
        self.assertEqual(r["summary"]["actualLedgerPostings"],[])
        self.assertEqual(len(r["departments"]),3)
        assessment=r["departments"][0]
        self.assertEqual(assessment["historicalCohortEvidenceId"],"hrm-facilities:never-assessed:reported_group_count")
        self.assertIsNone(assessment["limitations"])
        self.assertEqual(assessment["decision"]["status"],"blocked_pending_review")
        self.assertTrue(all(v=="not_completed" for v in assessment["independentReview"].values()))
        self.assertIsInstance(r["departments"][1]["limitations"],list)
        self.assertIsInstance(r["departments"][2]["limitations"],list)
        self.assertEqual(len(r["resources"]),3)
        self.assertEqual(r,s.evaluate(json.dumps(c).encode()))
    def test_autonomous_public_projection_matches_versioned_engine(self):
        from government import autonomous_simulation as a
        r=s.autonomous_simulation.public_projection(s.ROOT)
        self.assertEqual(r["recordId"],a.prepare(a.profile())[-1][1]["id"])
        self.assertFalse(r["persisted"]);self.assertFalse(r["privateHistoryPublished"])
        self.assertFalse(r["decision"]["actualDecisionAdopted"])
        self.assertEqual(r["actualLedgerPostings"],[])

    def test_no_private_or_collector_paths(self):
        self.assertTrue(all(p.startswith(("data/","cityos/","app/","government/")) for p in s.ALLOWLIST))
        self.assertFalse(any(p.endswith((".py",".sqlite")) or p.startswith("pipeline/") for p in s.ALLOWLIST))
        self.assertNotIn("cityos/serve-paths.json",s.ALLOWLIST)
    def test_reject_invalid_configuration(self):
        with self.assertRaises(ValueError):s.evaluate(b'{"x":1,"x":2}')
        c=config();c["assessment"]["unitCostCents"]=0
        with self.assertRaises(ValueError):s.evaluate(json.dumps(c).encode())
