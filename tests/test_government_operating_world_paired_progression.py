import copy
import unittest
import tempfile
from pathlib import Path
from government import city_state as state, operating_world_paired_public as public
from government import operating_world_paired_progression as progression
from government import operating_world_linked_recovery as recovery

class ReusableMatchedProgression(unittest.TestCase):
    def test_exact_replay_atomic_continuation_and_conflict_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private.sqlite"
            db = state.connect(path)
            try:
                restored = recovery.restore(db, include_paired=True)
                self.assertEqual(restored["restoredRecordCount"], 15)
                old = recovery.rows(db)
                with self.assertRaisesRegex(ValueError, "Stale expected parent or skipped"):
                    progression.execute(db, expected_parent=public.PAIR, period=8, cutoff="2026-12-03")
                first = progression.execute(db, expected_parent=public.PAIR, period=7, cutoff="2026-12-03")
                self.assertTrue(first["created"])
                self.assertEqual(first["history"]["recordCount"], 16)
                self.assertEqual(recovery.rows(db)[:15], old)
                self.assertEqual(first["record"]["proposal"]["parentPairId"], public.PAIR)
                for mode, row in first["record"]["proposal"]["worlds"].items():
                    p = row["proposal"]
                    self.assertEqual(p["period"], 7)
                    self.assertEqual(p["window"]["startInclusive"], "2032-12-03")
                    self.assertEqual(p["priorPeriodId"], restored["terminalPeriodIds"][mode])
                    self.assertFalse(p["decision"]["actualDecisionAdopted"])
                    self.assertEqual(p["actualLedgerPostings"], [])
                self.assertFalse(first["record"]["proposal"]["scheduledCycleExecutionEstablished"])
                second = progression.execute(db, expected_parent=first["record"]["id"],
                                             period=8, cutoff="2026-12-03")
                self.assertTrue(second["created"])
                self.assertEqual(second["history"]["recordCount"], 17)
                self.assertEqual(second["history"]["records"][:16], first["history"]["records"])
                for mode, row in second["record"]["proposal"]["worlds"].items():
                    p = row["proposal"]
                    previous = first["record"]["proposal"]["worlds"][mode]
                    self.assertEqual(p["priorPeriodId"], previous["id"])
                    self.assertEqual(p["priorClosingState"], previous["proposal"]["closingState"])
                    self.assertEqual(p["window"]["startInclusive"], "2033-12-03")
                final = state.check_history(db)
            finally:
                db.close()
            db = state.connect(path)
            try:
                again = progression.execute(db, expected_parent=public.PAIR, period=7, cutoff="2026-12-03")
                self.assertFalse(again["created"])
                self.assertEqual(again["record"], first["record"])
                self.assertEqual(again["history"], final)
                with self.assertRaisesRegex(ValueError, "Existing period cannot be rewritten"):
                    progression.execute(db, expected_parent=public.PAIR, period=7, cutoff="2026-12-04")
                bad = copy.deepcopy(second["record"])
                bad["proposal"]["parentPairId"] = public.PAIR
                bad["id"] = state.identity(bad["proposal"])
                with self.assertRaises(ValueError):
                    state.append(db, "proposal", bad)
                self.assertEqual(state.check_history(db), final)
            finally:
                db.close()

    def test_interrupted_new_cutoff_resumes_without_duplicate_decisions(self):
        # A later date is a synthetic test fixture, not a collected observation.
        from unittest.mock import patch
        cutoff = "2026-12-04"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "private.sqlite"
            db = state.connect(path)
            try:
                recovery.restore(db, include_paired=True)
                before = state.check_history(db)
                original_rows = recovery.rows(db)
                with self.assertRaisesRegex(ValueError, "Evidence cutoff cannot regress"):
                    progression.execute(db, expected_parent=public.PAIR, period=7,
                                        cutoff="2026-12-02")
                self.assertEqual(state.check_history(db), before)
                original_append = state.append

                def interrupt_before_pair(database, kind, obj, **kwargs):
                    if kind == "proposal" and obj["proposal"]["schemaVersion"] == progression.VERSION:
                        raise RuntimeError("injected interruption before atomic pair append")
                    return original_append(database, kind, obj, **kwargs)

                with patch.object(state, "append", side_effect=interrupt_before_pair):
                    with self.assertRaisesRegex(RuntimeError, "injected interruption"):
                        progression.execute(db, expected_parent=public.PAIR, period=7,
                                            cutoff=cutoff)
                interrupted = state.check_history(db)
                interrupted_rows = recovery.rows(db)
                self.assertEqual(interrupted["recordCount"], 17)
                self.assertEqual(interrupted_rows[:15], original_rows)
                self.assertEqual([row[0] for row in interrupted_rows[15:]], ["snapshot", "proposal"])
                self.assertEqual(interrupted["records"][:15], before["records"])
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db), interrupted)
                result = progression.execute(db, expected_parent=public.PAIR, period=7,
                                             cutoff=cutoff)
                self.assertTrue(result["created"])
                self.assertEqual(result["history"]["recordCount"], 18)
                self.assertEqual(recovery.rows(db)[:17], interrupted_rows)
                proposal = result["record"]["proposal"]
                self.assertEqual(proposal["parentPairId"], public.PAIR)
                self.assertEqual(proposal["snapshotId"], interrupted["records"][15]["id"])
                self.assertEqual(proposal["agendaId"], interrupted["records"][16]["id"])
                self.assertEqual(set(proposal["worlds"]), {"realistic", "integrated"})
                self.assertFalse(proposal["scheduledCycleExecutionEstablished"])
                self.assertFalse(proposal["realWorldActionAllowed"])
                again = progression.execute(db, expected_parent=public.PAIR, period=7,
                                            cutoff=cutoff)
                self.assertFalse(again["created"])
                self.assertEqual(again["history"], result["history"])
            finally:
                db.close()
