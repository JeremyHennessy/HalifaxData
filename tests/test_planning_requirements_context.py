import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, planning_requirements_context as c, evidence_checkpoint_journal as journal

class PlanningRequirementsContext(unittest.TestCase):
    def test_exact_milestones_and_boundary(self):
        p=c.public_projection()["record"]["proposal"]
        self.assertEqual([(x["key"],x["stage"],x["date"]) for x in p["facts"]],c.EXPECTED)
        self.assertEqual(p["factCount"],7)
        self.assertEqual(len([x for x in p["facts"] if x["stage"]=="reported_requirement_deadline"]),4)
        self.assertIsNone(p["currentCompliance"])
        self.assertIsNone(p["currentHousingStock"])
        self.assertIsNone(p["currentMunicipalExpenditure"])
        self.assertFalse(p["source"]["officialInstrumentBytesVerified"])
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertFalse(p["collectionAuthorized"])
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertFalse(p["decision"]["simulatedDecisionAdopted"])
        with self.assertRaises(ValueError):c.extension(state.snapshot(state.ROOT,"2026-12-02"))

    def test_replay_and_stable_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                a=c.execute(db,"2026-12-03")
                self.assertTrue(a["created"])
                self.assertFalse(c.execute(db,"2026-12-03")["created"])
                bad=copy.deepcopy(a["record"])
                bad["proposal"]["facts"][0]["stage"]="implemented"
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()
        self.assertEqual(c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-02")),{})
        after=c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-03"))
        self.assertEqual(len(after),8)
        self.assertEqual(after,c.stable_components(state.ROOT,state.snapshot(state.ROOT,"2026-12-04")))
        now="2026-12-03T23:59:59+00:00"
        current=journal.checkpoint(state.ROOT,now)
        with patch.object(c,"stable_components",return_value={}):
            prior=journal.checkpoint(state.ROOT,now)
        self.assertEqual(current["evidenceComponentCount"],prior["evidenceComponentCount"]+8)
        self.assertEqual(current["sourceStatusIdentity"],prior["sourceStatusIdentity"])
        self.assertEqual(current["agendaIdentity"],prior["agendaIdentity"])
