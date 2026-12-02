import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, housing_spa_context as c

class HousingSpaContext(unittest.TestCase):
    def test_reported_counts_preserve_stages_and_uncertainty(self):
        p=c.public_projection()["record"]["proposal"]
        self.assertEqual([f["value"] for f in p["facts"]],[16,9,10716,60000,2630,1320])
        self.assertEqual([f["qualifier"] for f in p["facts"]][3:5],["strict_lower_bound","conservative_lower_bound"])
        self.assertFalse(p["combinedStageReporting"]["resolved"])
        self.assertIsNone(p["completedUnitsAlone"])
        self.assertIsNone(p["currentHousingStock"])
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertEqual(p["actualLedgerPostings"],[])
        with self.assertRaises(ValueError):
            c.extension(state.snapshot(state.ROOT,"2026-12-01"))

    def test_replay_preserves_snapshot_and_rejects_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                a=c.execute(db,"2026-12-02")
                self.assertTrue(a["created"])
                self.assertEqual(a["history"]["recordCount"],2)
                self.assertFalse(c.execute(db,"2026-12-02")["created"])
                bad=copy.deepcopy(a["record"])
                bad["proposal"]["facts"][4]["qualifier"]="exact_as_reported"
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()

    def test_transcription_pin_rejects_modified_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/c.PATH
            p.parent.mkdir(parents=True)
            d,_=c.transcription()
            p.write_bytes(state.canonical(d)+b"\n")
            self.assertEqual(c.transcription(Path(tmp))[0],d)
            d["facts"][4]["value"]+=1
            p.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaisesRegex(ValueError,"Exact housing transcription"):c.transcription(Path(tmp))
