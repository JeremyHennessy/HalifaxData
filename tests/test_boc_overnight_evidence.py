import copy
import tempfile
import unittest
from pathlib import Path
from government import boc_overnight_evidence as b, city_state as state, history_view
class BankEvidence(unittest.TestCase):
    def test_actual_archive(self):
        p=b.public_projection()
        self.assertEqual(p["journalHead"],b.HEAD);self.assertEqual(p["observationsAdmitted"],258)
        self.assertEqual(p["firstObservation"],{"observationDate":"2025-01-01","ratePercentAsReported":"3.25"})
        self.assertEqual(p["lastObservation"],{"observationDate":"2025-12-31","ratePercentAsReported":"2.25"})
        self.assertEqual([x["observationDate"] for x in p["observedRateTransitions"]],["2025-01-01","2025-01-30","2025-03-13","2025-09-18","2025-10-30"])
        self.assertEqual(p["unreportedWeekdays"],["2025-10-13","2025-12-25","2025-12-26"])
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))
        self.assertTrue(p["originalBytesVerified"]);self.assertIsNone(p["municipalBorrowingRate"])
        self.assertFalse(p["predictiveModelAdmissionAllowed"])
    def test_cutoff_persistence_and_reopen(self):
        p=b.public_projection();snapshot=state.snapshot(state.ROOT,p["availableByDate"]);x=b.extension(snapshot)
        with self.assertRaisesRegex(ValueError,"unavailable at snapshot cutoff"):b.extension(state.snapshot(state.ROOT,"2026-12-01"))
        self.assertEqual(len(x["proposal"]["facts"]),258)
        self.assertEqual(x["proposal"]["decision"]["status"],"not_a_decision")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"city.sqlite";db=state.connect(path)
            try:
                state.append(db,"snapshot",snapshot);self.assertTrue(state.append(db,"proposal",x)["created"])
                self.assertFalse(state.append(db,"proposal",x)["created"]);before=state.check_history(db)
                forged=copy.deepcopy(x);forged["proposal"]["facts"][0]["valueAsReported"]="2.25";forged["id"]=state.identity(forged["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",forged)
                self.assertEqual(state.check_history(db),before)
            finally:db.close()
            h=history_view.inspect(path);self.assertTrue(h["fullLocalReplayPassed"]);self.assertEqual(h["recordCount"],2)
    def test_archived_bytes_cannot_change(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);target=root/b.FOLDER
            shutil.copytree(state.ROOT/b.FOLDER,target)
            shutil.copyfile(state.ROOT/"government/boc-overnight-policy.json",root/"government/boc-overnight-policy.json")
            self.assertEqual(b.public_projection(root),b.public_projection())
            p=target/"journal/raw"/(b.RAW+".json");p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"byte identity mismatch"):b.public_projection(root)
