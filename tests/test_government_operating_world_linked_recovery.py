import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, operating_world_successor_public as public
from government import operating_world_linked_recovery as recovery
from government import operating_world_paired_public as paired
from government import operating_world_progression_public as progressed

class LinkedPrivateRecovery(unittest.TestCase):
    def test_full_exact_history_recovery_resume_and_idempotence(self):
        # The linked verifier must reuse the exact matched replay, not
        # reconstruct the original/integrated records a second time.
        from government import operating_world_recovery as original
        with patch.object(original, "canonical_records", wraps=original.canonical_records) as replay:
            expected, projection = public.canonical_records()
            self.assertEqual(replay.call_count, 1)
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
                # Upgrade a completely verified five-period private prefix;
                # the sixth period is restored, not re-executed or reset.
                old_rows = recovery.rows(db)
                extended = recovery.restore(db, include_paired=True)
                self.assertEqual(extended["schemaVersion"], recovery.PAIRED_VERSION)
                self.assertEqual(extended["previousRecordCount"], 14)
                self.assertEqual(extended["addedRecordCount"], 1)
                self.assertEqual(extended["restoredRecordCount"], 15)
                self.assertEqual(extended["historicalPeriodsPerMode"], 6)
                self.assertEqual(extended["pairedResultId"], paired.RESULT)
                self.assertEqual(extended["pairedRecordId"], paired.PAIR)
                self.assertEqual(extended["sourceReceiptSha256"], paired.SHA256)
                self.assertEqual(recovery.rows(db)[:14], old_rows)
                self.assertEqual(extended["canonicalRecordIds"][:14], result["canonicalRecordIds"])
                self.assertEqual(extended["canonicalRecordIds"][-1], paired.PAIR)
                self.assertEqual(extended["newSimulatedPeriods"], 0)
                self.assertEqual(extended["newPolicyDecisions"], 0)
                self.assertFalse(extended["simulatedDecisionAdoptedDuringRestore"])
                self.assertFalse(extended["originalPrivateEventChainReproduced"])
                self.assertFalse(extended["scheduledCycleExecutionEstablished"])
                self.assertFalse(extended["collectionAuthorized"])
                self.assertFalse(extended["privateHistoryPublished"])
                self.assertEqual(extended["actualLedgerPostings"], [])
                final_extended = state.check_history(db)
            finally:
                db.close()
            db = state.connect(path)
            try:
                again = recovery.restore(db, include_paired=True)
                self.assertEqual(again["addedRecordCount"], 0)
                self.assertEqual(again["restoredLocalHead"], extended["restoredLocalHead"])
                self.assertEqual(again["terminalPeriodIds"], extended["terminalPeriodIds"])
                self.assertEqual(state.check_history(db), final_extended)
                # The older recovery scope must not truncate a longer history.
                with self.assertRaisesRegex(ValueError, "longer history"):
                    recovery.restore(db)
                self.assertEqual(state.check_history(db), final_extended)
                old_rows = recovery.rows(db)
                seventh = recovery.restore(db, include_progression=True)
                self.assertEqual(seventh["schemaVersion"], recovery.PROGRESSION_VERSION)
                self.assertEqual(seventh["previousRecordCount"], 15)
                self.assertEqual(seventh["addedRecordCount"], 1)
                self.assertEqual(seventh["restoredRecordCount"], 16)
                self.assertEqual(seventh["historicalPeriodsPerMode"], 7)
                self.assertEqual(seventh["canonicalRecordIds"][:15], extended["canonicalRecordIds"])
                self.assertEqual(seventh["canonicalRecordIds"][-1], progressed.PAIR)
                self.assertEqual(seventh["progressionResultId"], progressed.RESULT)
                self.assertEqual(seventh["sourceReceiptSha256"], progressed.SHA256)
                self.assertEqual(seventh["newPolicyDecisions"], 0)
                self.assertEqual(seventh["newSimulatedPeriods"], 0)
                self.assertFalse(seventh["scheduledCycleExecutionEstablished"])
                self.assertFalse(seventh["privateHistoryPublished"])
                self.assertEqual(recovery.rows(db)[:15], old_rows)
                final_seventh = state.check_history(db)
            finally:
                db.close()
            db = state.connect(path)
            try:
                again = recovery.restore(db, include_progression=True)
                self.assertEqual(again["addedRecordCount"], 0)
                self.assertEqual(again["restoredLocalHead"], seventh["restoredLocalHead"])
                self.assertEqual(again["terminalPeriodIds"], seventh["terminalPeriodIds"])
                self.assertEqual(state.check_history(db), final_seventh)
                with self.assertRaisesRegex(ValueError, "longer history"):
                    recovery.restore(db, include_paired=True)
                self.assertEqual(state.check_history(db), final_seventh)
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
                def altered_pair(root,path,limit):
                    raw = original(root,path,limit)
                    return raw+b" " if path==paired.PATH else raw
                with patch.object(paired.population_evidence,"read",side_effect=altered_pair):
                    with self.assertRaisesRegex(ValueError,"Paired receipt byte identity mismatch"):
                        recovery.restore(db, include_paired=True)
                self.assertEqual(state.check_history(db),before)
                def altered_progression(root,path,limit):
                    raw = original(root,path,limit)
                    return raw+b" " if path==progressed.PATH else raw
                with patch.object(progressed.population_evidence,"read",side_effect=altered_progression):
                    with self.assertRaisesRegex(ValueError,"Progression receipt byte identity mismatch"):
                        recovery.restore(db, include_progression=True)
                self.assertEqual(state.check_history(db),before)
            finally:
                db.close()
