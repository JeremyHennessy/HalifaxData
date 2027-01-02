import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, development_value_context as c, evidence_checkpoint_journal as journal, building_permit_context as permits

class ReportedDevelopmentValues(unittest.TestCase):
    def test_scope_and_sector_sums(self):
        p=c.public_projection()["record"]["proposal"]
        self.assertEqual([x["amountTenthsMillions"] for x in p["facts"]],[483,630,2404,1834,570])
        self.assertEqual([x["monthlyChangeTenthsPercent"] for x in p["facts"]],[-533,572,-38,-43,-20])
        self.assertEqual([x["publishedOn"] for x in p["source"]["publications"]],["2026-11-12","2026-11-19"])
        prior=permits.public_projection()["record"]["proposal"]
        total=next(x["displayedTenths"] for x in prior["facts"] if x["key"]=="value-2026-09")
        self.assertEqual(sum(x["amountTenthsMillions"] for x in p["facts"] if x["series"]=="permit_value"),total)
        self.assertTrue(p["displayedSectorSumsReconcile"])
        self.assertEqual(p["seasonalAdjustment"],"seasonally_adjusted")
        self.assertFalse(p["municipalCrosswalkVerified"])
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertFalse(p["collectionAuthorized"])
        self.assertFalse(p["source"]["originalSourceBytesRetained"])
        self.assertEqual(p["actualLedgerPostings"],[])
        for k in c.UNKNOWN:self.assertIsNone(p[k])
        with self.assertRaises(ValueError):c.extension(state.snapshot(state.ROOT,"2026-12-02"))

    def test_replay_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                a=c.execute(db,"2026-12-03")
                self.assertTrue(a["created"])
                self.assertFalse(c.execute(db,"2026-12-03")["created"])
                bad=copy.deepcopy(a["record"])
                bad["proposal"]["actualMunicipalExpenditure"]=100
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()
        self.assertEqual(c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02")),{})
        after=c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03"))
        self.assertEqual(len(after),6)
        self.assertEqual(after,c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-04")))
        now="2026-12-03T23:59:59+00:00"
        current=journal.checkpoint(state.ROOT,now)
        with patch.object(c,"stable_components",return_value={}):prior=journal.checkpoint(state.ROOT,now)
        self.assertEqual(current["evidenceComponentCount"],prior["evidenceComponentCount"]+6)
        self.assertEqual(current["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        self.assertEqual(current["agendaIdentity"],prior["agendaIdentity"])
