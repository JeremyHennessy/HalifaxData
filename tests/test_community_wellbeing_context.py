import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, community_wellbeing_context as c, evidence_checkpoint_journal as journal

class CommunityWellbeingContext(unittest.TestCase):
    def test_scope_values_and_cutoff(self):
        r=c.public_projection()
        p=r["record"]["proposal"]
        self.assertEqual(p["factCount"],11)
        self.assertEqual([(x["measure"],x["year"],x["tenths"]) for x in p["facts"]],c.EXPECTED)
        self.assertFalse(p["officialGeographicBoundaryVerified"])
        self.assertFalse(p["sampleSizeVerified"])
        self.assertFalse(p["confidenceIntervalsVerified"])
        self.assertIsNone(p["currentPopulationWellbeing"])
        self.assertIsNone(p["currentHousingNeed"])
        self.assertIsNone(p["currentHousingAffordability"])
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertFalse(p["source"]["independentMeasurementCorroboration"])
        self.assertEqual(p["actualLedgerPostings"],[])
        with self.assertRaises(ValueError):c.extension(state.snapshot(state.ROOT,"2026-12-01"))

    def test_replay_and_stable_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                a=c.execute(db,"2026-12-02")
                self.assertTrue(a["created"])
                self.assertFalse(c.execute(db,"2026-12-02")["created"])
                bad=copy.deepcopy(a["record"])
                bad["proposal"]["facts"][0]["tenths"]=145
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()
        before=c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-01"))
        after=c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02"))
        self.assertEqual(before,{})
        self.assertEqual(len(after),12)
        self.assertEqual(after,c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03")))
        now="2026-12-02T23:59:59+00:00"
        current=journal.checkpoint(state.ROOT,now)
        with patch.object(c,"stable_components",return_value={}):
            prior=journal.checkpoint(state.ROOT,now)
        self.assertEqual(current["evidenceComponentCount"],prior["evidenceComponentCount"]+12)
        self.assertEqual(current["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        self.assertEqual(current["agendaIdentity"],prior["agendaIdentity"])
        self.assertNotEqual(current["evidenceIdentity"],prior["evidenceIdentity"])
