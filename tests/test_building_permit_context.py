import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, building_permit_context as c, evidence_checkpoint_journal as journal

class BuildingPermitContext(unittest.TestCase):
    def test_reported_scope_and_revision(self):
        p=c.public_projection()["record"]["proposal"]
        self.assertEqual([(x["displayedTenths"],x["revision"]) for x in p["facts"]],[(1423,"not_flagged"),(1178,"revised"),(1436,"revised"),(1113,"preliminary"),(-225,"reported_change"),(-218,"reported_change")])
        self.assertTrue(p["displayedChangesReconcile"])
        self.assertEqual(p["geography"],"Halifax census metropolitan area")
        self.assertFalse(p["municipalCrosswalkVerified"])
        self.assertIn("This does not constitute an endorsement",p["source"]["attribution"])
        self.assertEqual(p["source"]["rawCopyAttempt"]["curlExitCode"],6)
        self.assertFalse(p["source"]["rawCopyAttempt"]["retryAllowed"])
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
        self.assertEqual(len(after),7)
        self.assertEqual(after,c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-04")))
        now="2026-12-03T23:59:59+00:00"
        current=journal.checkpoint(state.ROOT,now)
        with patch.object(c,"stable_components",return_value={}):prior=journal.checkpoint(state.ROOT,now)
        self.assertEqual(current["evidenceComponentCount"],prior["evidenceComponentCount"]+7)
        self.assertEqual(current["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        self.assertEqual(current["agendaIdentity"],prior["agendaIdentity"])
