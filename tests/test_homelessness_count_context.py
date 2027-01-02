import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, homelessness_count_context as c, evidence_checkpoint_journal as journal

class HomelessnessCountContext(unittest.TestCase):
    def test_scope_values_and_cutoff(self):
        p=c.public_projection()["record"]["proposal"]
        self.assertEqual(p["factCount"],4)
        self.assertEqual([(x["year"],x["countDate"],x["count"]) for x in p["facts"]],c.EXPECTED)
        self.assertTrue(all(x["unit"]=="people_counted" for x in p["facts"]))
        self.assertIsNone(p["currentHomelessnessPopulation"])
        self.assertIsNone(p["currentHousingNeed"])
        self.assertFalse(p["enumerationCompletenessVerified"])
        self.assertFalse(p["methodComparabilityVerified"])
        self.assertFalse(p["officialGeographicBoundaryVerified"])
        self.assertFalse(p["districtAllocationVerified"])
        self.assertFalse(p["source"]["independentMeasurementCorroboration"])
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertFalse(p["decision"]["actualDecisionAdopted"])
        self.assertFalse(p["decision"]["simulatedDecisionAdopted"])
        with self.assertRaises(ValueError):c.extension(state.snapshot(state.ROOT,"2026-12-01"))

    def test_replay_and_stable_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                a=c.execute(db,"2026-12-02")
                self.assertTrue(a["created"])
                self.assertFalse(c.execute(db,"2026-12-02")["created"])
                bad=copy.deepcopy(a["record"])
                bad["proposal"]["facts"][0]["countDate"]="2022-01-01"
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()
        self.assertEqual(c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-01")),{})
        after=c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02"))
        self.assertEqual(len(after),5)
        self.assertEqual(after,c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03")))
        now="2026-12-02T23:59:59+00:00"
        current=journal.checkpoint(state.ROOT,now)
        with patch.object(c,"stable_components",return_value={}):
            prior=journal.checkpoint(state.ROOT,now)
        self.assertEqual(current["evidenceComponentCount"],prior["evidenceComponentCount"]+5)
        self.assertEqual(current["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        self.assertEqual(current["agendaIdentity"],prior["agendaIdentity"])
        self.assertNotEqual(current["evidenceIdentity"],prior["evidenceIdentity"])
