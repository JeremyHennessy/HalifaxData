import tempfile
import unittest
from pathlib import Path
from government import city_state as state, audit_prefix as audit

class AuditPrefix(unittest.TestCase):
    def test_read_only_match_extension_truncation_and_divergence(self):
        snap = state.snapshot(state.ROOT, "2026-11-30")
        proposal = state.assessment_proposal(snap, "realistic", 10000, 100, 5)
        other = state.assessment_proposal(snap, "realistic", 10000, 100, 6)
        with tempfile.TemporaryDirectory() as tmp:
            db = state.connect(Path(tmp)/"city.sqlite")
            try:
                first = state.append(db, "snapshot", snap)["head"]
                r = audit.verify(db, expected_count=1, expected_head=first)
                self.assertTrue(r["prefixMatches"])
                self.assertEqual(r["additionalRecords"],0)
                self.assertFalse(r["checkpointProvenanceVerified"])
                self.assertFalse(r["independentTimestampVerified"])
                self.assertFalse(r["realWorldActionAllowed"])
                second = state.append(db,"proposal",proposal)["head"]
                before = state.check_history(db)
                self.assertEqual(audit.verify(db,expected_count=1,expected_head=first)["additionalRecords"],1)
                self.assertEqual(state.check_history(db),before)
                self.assertFalse(db.in_transaction)
                # Simulate privileged rollback and replacement, not normal application behavior.
                db.execute("DROP TRIGGER records_no_delete")
                db.execute("DELETE FROM records WHERE seq=2")
                r = audit.verify(db,expected_count=2,expected_head=second)
                self.assertEqual(r["status"],"history_shorter_than_checkpoint")
                self.assertIsNone(r["additionalRecords"])
                state.append(db,"proposal",other)
                self.assertEqual(state.check_history(db)["recordCount"],2)
                r = audit.verify(db,expected_count=2,expected_head=second)
                self.assertEqual(r["status"],"checkpoint_prefix_mismatch")
                self.assertFalse(r["prefixMatches"])
                self.assertTrue(audit.verify(db,expected_count=1,expected_head=first)["prefixMatches"])
            finally:
                db.close()

    def test_invalid_anchor_and_transaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = state.connect(Path(tmp)/"city.sqlite")
            try:
                for count,head in [(0,"0"*64),(True,"0"*64),(1,None),(1,"A"*64),(1,"0"*63)]:
                    with self.assertRaises(ValueError):
                        audit.verify(db,expected_count=count,expected_head=head)
                db.execute("BEGIN")
                with self.assertRaises(ValueError):
                    audit.verify(db,expected_count=1,expected_head="0"*64)
                self.assertTrue(db.in_transaction)
                db.execute("ROLLBACK")
                self.assertEqual(audit.verify(db,expected_count=1,expected_head="0"*64)["status"],"history_shorter_than_checkpoint")
            finally:
                db.close()
