import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from government import city_state as state, operating_world_public as public, operating_world_recovery as recovery

class PrivateWorldRecovery(unittest.TestCase):
    def test_restore_interrupted_prefix_reopen_and_idempotence(self):
        expected,projection=recovery.canonical_records()
        self.assertEqual(len(expected),5)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"restored.sqlite"
            db=state.connect(path)
            try:
                for kind,obj in expected[:2]:
                    self.assertTrue(state.append(db,kind,obj)["created"])
                self.assertEqual(state.check_history(db)["recordCount"],2)
            finally:db.close()
            db=state.connect(path)
            try:
                first=recovery.restore(db)
                self.assertEqual(first["previousRecordCount"],2)
                self.assertEqual(first["addedRecordCount"],3)
                self.assertEqual(first["restoredRecordCount"],5)
                self.assertEqual(first["restoredHistoricalPeriods"],3)
                self.assertEqual(first["canonicalRecordIds"],[obj["id"] for _,obj in expected])
                self.assertEqual(first["canonicalRecordIds"][-3:],[p["periodId"] for p in projection["periods"]])
                self.assertEqual(first["originalExecutionHeadAsRecorded"],projection["execution"]["recordedLocalHistoryHead"])
                self.assertFalse(first["originalPrivateEventChainReproduced"])
                self.assertEqual(first["newSimulatedPeriods"],0)
                self.assertEqual(first["newPolicyDecisions"],0)
                self.assertEqual(first["actualLedgerPostings"],[])
                self.assertFalse(first["privateHistoryPublished"])
                self.assertFalse(first["scheduledCycleExecutionEstablished"])
                self.assertEqual(db.execute("SELECT kind,body FROM records ORDER BY seq").fetchall(),
                                 [(kind,state.canonical(obj).decode()) for kind,obj in expected])
            finally:db.close()
            db=state.connect(path)
            try:
                second=recovery.restore(db)
                self.assertEqual(second["addedRecordCount"],0)
                self.assertEqual(second["restoredLocalHead"],first["restoredLocalHead"])
                self.assertEqual(second["canonicalRecordIds"],first["canonicalRecordIds"])
                self.assertEqual(state.check_history(db)["recordCount"],5)
            finally:db.close()

    def test_unrelated_history_rejected_without_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"unrelated.sqlite")
            try:
                state.append(db,"snapshot",state.snapshot(state.ROOT,"2026-11-30"))
                before=state.check_history(db)
                with self.assertRaisesRegex(ValueError,"exact canonical archive prefix"):
                    recovery.restore(db)
                self.assertEqual(state.check_history(db),before)
            finally:db.close()

    def test_archive_tamper_rejected_before_writes(self):
        original=public.population_evidence.read
        def modified(root,path,limit):
            raw=original(root,path,limit)
            return raw+b" " if path.endswith("000001.json") else raw
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"empty.sqlite")
            try:
                with patch.object(public.population_evidence,"read",side_effect=modified):
                    with self.assertRaisesRegex(ValueError,"archive byte identity"):
                        recovery.restore(db)
                self.assertEqual(state.check_history(db)["recordCount"],0)
            finally:db.close()
