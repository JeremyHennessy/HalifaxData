import tempfile
from pathlib import Path
import unittest
from government import city_state as state, operating_world_recovery as recovery, operating_world_alternative as alt

class PrivateIntegratedAlternative(unittest.TestCase):
    def test_recovered_archive_and_alternative_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"world.sqlite"
            db=state.connect(path)
            try:
                with self.assertRaisesRegex(ValueError,"Recover complete"):
                    alt.advance(db,1)
                original=recovery.restore(db)
                before=state.check_history(db)
                with self.assertRaisesRegex(ValueError,"contiguous"):
                    alt.advance(db,2)
                self.assertEqual(state.check_history(db),before)
                first=alt.advance(db,1)
                self.assertTrue(first["created"])
                self.assertEqual(first["privateHistoryRecordCount"],6)
                self.assertEqual(first["originalRealisticRecordIds"],original["canonicalRecordIds"])
                self.assertNotEqual(first["realisticCampaignId"],first["integratedCampaignId"])
                self.assertNotEqual(first["realisticPeriodId"],first["integratedPeriodId"])
                self.assertFalse(first["realWorldActionAllowed"])
                self.assertEqual(first["actualLedgerPostings"],[])
            finally:db.close()
            db=state.connect(path)
            try:
                second=alt.advance(db,2)
                self.assertTrue(second["created"])
                self.assertEqual(second["privateHistoryRecordCount"],7)
                self.assertEqual(second["originalRealisticRecordIds"],first["originalRealisticRecordIds"])
                self.assertFalse(second["scheduledCycleExecutionEstablished"])
                self.assertIsNone(second["actualOutcomes"])
                again=alt.advance(db,2)
                self.assertFalse(again["created"])
                self.assertEqual(again["privateHistoryHead"],second["privateHistoryHead"])
                self.assertEqual(again["integratedPeriodId"],second["integratedPeriodId"])
                self.assertEqual([x["id"] for x in state.check_history(db)["records"][:5]],original["canonicalRecordIds"])
            finally:db.close()
