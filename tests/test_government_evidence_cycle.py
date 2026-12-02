import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, operating_agenda as agenda, evidence_cycle as cycle

class EvidenceCycle(unittest.TestCase):
    def test_retained_evidence_change_and_no_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"cycle.sqlite")
            try:
                first=cycle.execute(db,"2026-11-30")
                second=cycle.execute(db,"2026-12-02")
                third=cycle.execute(db,"2026-12-03")
                self.assertEqual(first["cycle"]["proposal"]["decision"]["status"],"initial_evidence_baseline")
                self.assertEqual(second["cycle"]["proposal"]["decision"]["status"],"evidence_changed")
                p=third["cycle"]["proposal"]
                self.assertEqual(p["decision"]["status"],"no_change_in_retained_evidence")
                self.assertEqual(p["delta"],{"added":[],"removed":[],"changed":[]})
                self.assertEqual(p["evidenceIdentity"],p["previousEvidenceIdentity"])
                self.assertFalse(cycle.execute(db,"2026-12-03")["created"])
                self.assertEqual(state.check_history(db)["recordCount"],9)
                self.assertFalse(p["decision"]["simulatedDecisionAdopted"])
                self.assertEqual(p["actualLedgerPostings"],[])
                with self.assertRaises(ValueError):cycle.execute(db,"2026-12-01")
            finally:db.close()
            db=state.connect(Path(tmp)/"cycle.sqlite")
            try:self.assertEqual(state.check_history(db)["recordCount"],9)
            finally:db.close()

    def test_missing_parent_and_forged_delta_rejected(self):
        base,a=agenda.at_cutoff(state.ROOT,"2026-12-02")
        record=cycle.proposal(base,selection=a["proposal"]["assumptions"])
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"cycle.sqlite")
            try:
                state.append(db,"snapshot",base)
                with self.assertRaises(ValueError):state.append(db,"proposal",record)
                state.append(db,"proposal",a)
                forged=copy.deepcopy(record)
                forged["proposal"]["delta"]["added"]=[]
                forged["id"]=state.identity(forged["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",forged)
                state.append(db,"proposal",record)
                newer,na=agenda.at_cutoff(state.ROOT,"2026-12-03")
                state.append(db,"snapshot",newer);state.append(db,"proposal",na)
                fork=cycle.proposal(newer,selection=na["proposal"]["assumptions"])
                with self.assertRaises(ValueError):state.append(db,"proposal",fork)
            finally:db.close()
