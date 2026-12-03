import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, operating_world_successor_public as public
from government import operating_world_linked_recovery as recovery

class LinkedPrivateRecovery(unittest.TestCase):
    def test_full_exact_history_recovery_resume_and_idempotence(self):
        expected, projection = public.canonical_records()
        self.assertEqual(len(expected), 14)
        self.assertEqual([o["id"] for _, o in expected[:8]], projection["result"]["originalRecordIds"])
        self.assertEqual([k for k, _ in expected[8:]], ["snapshot","proposal","proposal","proposal","proposal","proposal"])
        self.assertEqual([o["id"] for _, o in expected[10:]],
                         [x[mode]["recordId"] for x in projection["result"]["periods"] for mode in ("realistic","integrated")])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"private.sqlite"
            # Simulate interruption on the second canonical append, preserving
            # actual committed prefix. Reopen and use the same recovery code.
            db = state.connect(path)
            try:
                original = state.append
                calls = []
                def interrupt(db, kind, obj, *, root=state.ROOT):
                    if len(calls) == 1:
                        raise RuntimeError("test interruption")
                    calls.append(obj["id"])
                    return original(db, kind, obj, root=root)
                with patch.object(state, "append", side_effect=interrupt):
                    with self.assertRaisesRegex(RuntimeError, "test interruption"):
                        recovery.restore(db)
                self.assertEqual(state.check_history(db)["recordCount"], 1)
            finally:
                db.close()
            db = state.connect(path)
            try:
                result = recovery.restore(db)
                self.assertEqual(result["previousRecordCount"], 1)
                self.assertEqual(result["addedRecordCount"], 13)
                self.assertEqual(result["restoredRecordCount"], 14)
                self.assertEqual(result["canonicalRecordIds"], [o["id"] for _,o in expected])
                self.assertEqual(result["terminalPeriodIds"],
                                 {m:projection["result"]["periods"][-1][m]["recordId"] for m in ("realistic","integrated")})
                self.assertEqual(result["newSimulatedPeriods"],0)
                self.assertEqual(result["newPolicyDecisions"],0)
                self.assertFalse(result["originalPrivateEventChainReproduced"])
                self.assertFalse(result["scheduledCycleExecutionEstablished"])
                self.assertFalse(result["privateHistoryPublished"])
                self.assertEqual(result["actualLedgerPostings"],[])
                final = state.check_history(db)
            finally:
                db.close()
            db = state.connect(path)
            try:
                again = recovery.restore(db)
                self.assertEqual(again["addedRecordCount"],0)
                self.assertEqual(again["restoredLocalHead"],result["restoredLocalHead"])
                self.assertEqual(state.check_history(db), final)
            finally:
                db.close()

    def test_unrelated_and_tampered_history_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = state.connect(Path(tmp)/"private.sqlite")
            try:
                state.append(db,"snapshot",state.snapshot(state.ROOT,"2026-11-30"))
                before = state.check_history(db)
                with self.assertRaisesRegex(ValueError,"exact canonical archive prefix"):
                    recovery.restore(db)
                self.assertEqual(state.check_history(db),before)
                original = public.population_evidence.read
                def altered(root,path,limit):
                    raw = original(root,path,limit)
                    return raw+b" " if path==public.PATH else raw
                with patch.object(public.population_evidence,"read",side_effect=altered):
                    with self.assertRaisesRegex(ValueError,"byte identity"):
                        recovery.restore(db)
                self.assertEqual(state.check_history(db),before)
            finally:
                db.close()
