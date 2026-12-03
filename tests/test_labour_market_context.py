import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, labour_market_context as c, evidence_checkpoint_journal as journal

class ReportedLabourMarketContext(unittest.TestCase):
    def test_scope_and_arithmetic(self):
        p=c.public_projection()["record"]["proposal"]
        self.assertEqual([x["displayedValue"] for x in p["facts"]],[317600,299300,18300,58,320600,303200,17400,54])
        self.assertEqual([x["displayedDifference"] for x in p["descriptiveChanges"]],[3000,3900,-900,-4])
        self.assertEqual(p["averagingMonths"],3)
        self.assertEqual(p["seasonalAdjustment"],"seasonally_adjusted")
        self.assertFalse(p["municipalCrosswalkVerified"])
        self.assertFalse(p["source"]["heldWdsEndpointRetried"])
        self.assertFalse(p["source"]["automatedCollectionAuthorized"])
        self.assertFalse(p["source"]["originalSourceBytesRetained"])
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
                bad=copy.deepcopy(a["record"])
                bad["proposal"]["municipalCrosswalkVerified"]=True
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()
        self.assertEqual(c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02")),{})
        after=c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03"))
        self.assertEqual(len(after),9)
        self.assertEqual(after,c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-04")))
        now="2026-12-03T23:59:59+00:00"
        current=journal.checkpoint(state.ROOT,now)
        with patch.object(c,"stable_components",return_value={}):prior=journal.checkpoint(state.ROOT,now)
        self.assertEqual(current["evidenceComponentCount"],prior["evidenceComponentCount"]+9)
        self.assertEqual(current["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        self.assertEqual(current["agendaIdentity"],prior["agendaIdentity"])
