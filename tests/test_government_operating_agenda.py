import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, operating_agenda as agenda, population_evidence, boc_overnight_evidence

class EvidenceAgenda(unittest.TestCase):
    def test_known_date_and_evidence_dependency_order(self):
        p=population_evidence.public_projection();b=boc_overnight_evidence.public_projection()
        earlier,old=agenda.at_cutoff(state.ROOT,"2026-11-30")
        _,now=agenda.at_cutoff(state.ROOT,max(p["availableByDate"],b["availableByDate"]))
        a=old["proposal"];n=now["proposal"]
        self.assertNotIn("population",a["contextIds"])
        self.assertNotIn("nationalRate",a["contextIds"])
        self.assertEqual(n["evidenceCoverage"]["populationEstimateCount"],len(p["observations"]))
        self.assertEqual(n["evidenceCoverage"]["nationalRateObservationCount"],len(b["observations"]))
        self.assertEqual([e["tier"] for e in n["entries"]],sorted(e["tier"] for e in n["entries"]))
        self.assertEqual({x["id"] for x in n["entries"] if x["tier"]==1},{"finance-baseline","housing-baseline","district-baseline"})
        self.assertTrue(all(x["currentSeverity"] is None and x["policyAdoption"]=="not_evaluated" for x in n["entries"]))
        self.assertFalse(n["decision"]["simulatedDecisionAdopted"]);self.assertEqual(n["actualLedgerPostings"],[])
        self.assertIsNone(n["currentHousingNeed"])
        self.assertEqual(earlier,state.snapshot(state.ROOT,"2026-11-30"))
        with self.assertRaises(ValueError):
            agenda.extension(earlier,population_attempt_id=p["attemptId"],include_boc=False,include_labour=False,include_climate=False)

    def test_frozen_agenda_persistence_replay_and_forgery(self):
        base,a=agenda.at_cutoff(state.ROOT,"2026-12-02")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"state.sqlite"
            db=state.connect(path)
            try:
                state.append(db,"snapshot",base)
                self.assertTrue(state.append(db,"proposal",a)["created"])
                self.assertFalse(state.append(db,"proposal",a)["created"])
                forged=copy.deepcopy(a);forged["proposal"]["entries"][0]["currentSeverity"]=100
                forged["id"]=state.identity(forged["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",forged)
            finally:db.close()
            db=state.connect(path)
            try:self.assertEqual(state.check_history(db)["recordCount"],2)
            finally:db.close()

    def test_public_projection_semantic_checkpoint_identity(self):
        p=agenda.public_projection();body={k:v for k,v in p.items() if k!="projectionId"}
        self.assertEqual(p["projectionId"],state.identity(body))
        self.assertFalse(p["persisted"]);self.assertFalse(p["scheduledCycleExecutionEstablished"])
        self.assertFalse(p["privateHistoryPublished"])
        self.assertTrue(all("facts" not in x and "sourceReceipt" not in x for x in p["checkpoints"]))
        for a in p["checkpoints"]:
            _,record=agenda.at_cutoff(state.ROOT,a["cutoff"])
            self.assertEqual(a["agendaId"],record["id"])
            self.assertEqual(a["entries"],record["proposal"]["entries"])
