import hashlib
import json
import pathlib
import tempfile
import unittest
from government import city_state, cycle, history_view
from test_government_cycle import config

class LocalHistoryView(unittest.TestCase):
    def test_complete_replay_and_prefix_does_not_modify_private_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"simulation.sqlite"
            db=city_state.connect(p)
            try:r=cycle.execute(db,config())
            finally:db.close()
            before=hashlib.sha256(p.read_bytes()).hexdigest()
            report=history_view.inspect(p)
            self.assertEqual(report["recordCount"],8)
            self.assertEqual(report["historyHead"],r["historyHead"])
            self.assertTrue(report["fullLocalReplayPassed"])
            self.assertTrue(report["readOnly"])
            self.assertFalse(report["rawRecordBodiesExposed"])
            self.assertFalse(report["realWorldActionAllowed"])
            self.assertNotIn(str(p),json.dumps(report))
            self.assertTrue(all(set(row)=={"seq","kind","id","cutoff","schemaVersion","mode","decisionStatus"} for row in report["records"]))
            self.assertTrue(history_view.compare(p,expected_count=8,expected_head=r["historyHead"])["prefixMatches"])
            self.assertEqual(history_view.compare(p,expected_count=9,expected_head=r["historyHead"])["status"],"history_shorter_than_checkpoint")
            self.assertEqual(history_view.compare(p,expected_count=8,expected_head="a"*64)["status"],"checkpoint_prefix_mismatch")
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),before)
    def test_unrelated_db_and_missing_path_rejected(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"unrelated.sqlite"
            with sqlite3.connect(p) as db:db.execute("CREATE TABLE source_attempts (id TEXT)")
            p.chmod(0o600)
            with self.assertRaises(ValueError):history_view.inspect(p)
            with self.assertRaises(ValueError):history_view.inspect(p.with_name("missing.sqlite"))
    def test_empty_verified_history_not_operational(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/"empty.sqlite"
            city_state.connect(p).close()
            r=history_view.inspect(p)
            self.assertEqual(r["recordCount"],0)
            self.assertIsNone(r["historyHead"])
            self.assertEqual(r["records"],[])
            self.assertFalse(r["externallyAnchored"])
