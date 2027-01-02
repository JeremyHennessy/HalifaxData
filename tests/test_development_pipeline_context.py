import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, development_pipeline_context as c, evidence_checkpoint_journal as journal

class DevelopmentPipelineContext(unittest.TestCase):
    def test_scope_and_reconciliation(self):
        p=c.public_projection()["record"]["proposal"]
        rows={x["key"]:x for x in p["facts"]}
        self.assertEqual(len(rows),10)
        self.assertEqual(rows["annapolis-total"]["value"],9972)
        self.assertEqual(rows["annapolis-multi"]["value"]+rows["annapolis-low"]["value"],9972)
        self.assertEqual(rows["stevens-total"]["qualifier"],"approximate")
        self.assertEqual(rows["two-area-request"]["qualifier"],"upper_bound")
        self.assertNotEqual(rows["two-area-request"]["geography"],rows["annapolis-total"]["geography"])
        self.assertEqual(rows["servicing-plan-target"]["value"],"Early 2027")
        self.assertEqual(rows["servicing-plan-target"]["qualifier"],"anticipated")
        for key in c.UNKNOWN:self.assertIsNone(p[key])
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertFalse(p["collectionAuthorized"])
        self.assertFalse(p["officialGeographicBoundaryVerified"])
        self.assertEqual(p["actualLedgerPostings"],[])
        with self.assertRaises(ValueError):c.extension(state.snapshot(state.ROOT,"2026-12-02"))

    def test_replay_and_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                a=c.execute(db,"2026-12-03")
                self.assertTrue(a["created"])
                self.assertFalse(c.execute(db,"2026-12-03")["created"])
                bad=copy.deepcopy(a["record"])
                bad["proposal"]["facts"][2]["stage"]="approved"
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()
        self.assertEqual(c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02")),{})
        after=c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03"))
        self.assertEqual(len(after),11)
        self.assertEqual(after,c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-04")))
        now="2026-12-03T23:59:59+00:00"
        current=journal.checkpoint(state.ROOT,now)
        with patch.object(c,"stable_components",return_value={}):prior=journal.checkpoint(state.ROOT,now)
        self.assertEqual(current["evidenceComponentCount"],prior["evidenceComponentCount"]+11)
        self.assertEqual(current["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        self.assertEqual(current["agendaIdentity"],prior["agendaIdentity"])
