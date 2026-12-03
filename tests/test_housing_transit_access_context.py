import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, housing_transit_access_context as c, evidence_checkpoint_journal as journal

class HousingTransitAccessContext(unittest.TestCase):
    def test_scope_and_comparison(self):
        p=c.public_projection()["record"]["proposal"]
        self.assertEqual([(x["dimension"],x["displayedTenthsPercent"]) for x in p["facts"]],[("location",835),("location",201),("market_type",812),("market_type",169)])
        self.assertEqual([x["displayedTenthsPercentagePoints"] for x in p["descriptiveGaps"]],[634,643])
        self.assertTrue(all(x["denominatorCount"] is None for x in p["facts"]))
        self.assertEqual(p["distanceMetres"],500)
        self.assertFalse(p["distanceCapacityDefinitionVerified"])
        self.assertFalse(p["municipalCrosswalkVerified"])
        self.assertFalse(p["source"]["originalSourceBytesRetained"])
        self.assertFalse(p["source"]["bulkRedistributionAuthorized"])
        for key in c.UNKNOWN:self.assertIsNone(p[key])
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertFalse(p["collectionAuthorized"])
        self.assertEqual(p["actualLedgerPostings"],[])
        with self.assertRaises(ValueError):c.extension(state.snapshot(state.ROOT,"2026-12-02"))

    def test_replay_and_components(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                a=c.execute(db,"2026-12-03")
                self.assertTrue(a["created"])
                self.assertFalse(c.execute(db,"2026-12-03")["created"])
                for key,value in [("municipalCrosswalkVerified",True),("descriptiveGaps",[]),("causalPolicyEffect",1)]:
                    bad=copy.deepcopy(a["record"])
                    bad["proposal"][key]=value
                    bad["id"]=state.identity(bad["proposal"])
                    with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()
        self.assertEqual(c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02")),{})
        after=c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03"))
        self.assertEqual(len(after),5)
        self.assertEqual(after,c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-04")))
        now="2026-12-03T23:59:59+00:00"
        current=journal.checkpoint(state.ROOT,now)
        with patch.object(c,"stable_components",return_value={}):prior=journal.checkpoint(state.ROOT,now)
        self.assertEqual(current["evidenceComponentCount"],prior["evidenceComponentCount"]+5)
        self.assertEqual(current["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        self.assertEqual(current["agendaIdentity"],prior["agendaIdentity"])
