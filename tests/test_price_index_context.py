import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, price_index_context as c, evidence_checkpoint_journal as journal

class ReportedPriceIndices(unittest.TestCase):
    def test_scope_and_comparisons(self):
        p=c.public_projection()["record"]["proposal"]
        self.assertEqual([x["changeTenthsPercent"] for x in p["facts"]],[58,59,31,5,4,2,-2,14])
        self.assertEqual([x["comparisonKind"] for x in p["facts"]],["year_over_year"]*3+["month_over_month"]*3+["year_over_year","year_to_date"])
        self.assertEqual([x["seasonalAdjustment"] for x in p["facts"]],["not_seasonally_adjusted"]*6+[None,None])
        self.assertEqual([x["publishedOn"] for x in p["source"]["publications"]],["2026-11-16","2026-11-18"])
        self.assertEqual(p["facts"][-1]["referencePeriod"],"2026-01/2026-10")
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
                bad["proposal"]["currentRent"]=100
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
