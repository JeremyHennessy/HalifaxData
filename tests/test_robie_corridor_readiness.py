import tempfile
import unittest
from pathlib import Path
from government import robie_corridor_readiness as r, city_state as state, council_decision_briefs as c

class RobieReadinessTests(unittest.TestCase):
    def test_exact_predecessor_and_missing_inputs(self):
        p=r.public_projection()
        d,raw=r.transcription()
        self.assertEqual(p["sourceRecordSha256"],state.digest(raw))
        self.assertEqual(p["canonicalRecordSha256"],state.identity(d))
        self.assertEqual(d["predecessor"]["blob"],c.BLOB)
        self.assertEqual(d["readiness"]["qualifiedInputs"],0)
        self.assertEqual(len(d["inputs"]),14)
        self.assertTrue(all(x["value"] is None for x in d["inputs"]))
        self.assertEqual([x["id"] for x in d["alternatives"]],["A0","A1","A2","A3"])
        self.assertFalse(d["hold"]["retried"])
        self.assertIsNone(d["readiness"]["preferredOption"])
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertEqual(p.pop("projectionId"),state.identity(p))

    def test_mutated_evidence_and_predecessor_rejected(self):
        _,raw=r.transcription()
        _,old=c.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/r.PATH
            p.parent.mkdir(parents=True)
            prior=Path(tmp)/c.PATH
            prior.parent.mkdir(parents=True)
            prior.write_bytes(old)
            for changed in (raw.replace(b'"qualifiedInputs": 0',b'"qualifiedInputs": 1'),raw.replace(b'"retried": false',b'"retried": true'),raw.replace(b'"value": null',b'"value": 0',1),raw.replace(b'"useInModel": false',b'"useInModel": true',1)):
                self.assertNotEqual(changed,raw)
                p.write_bytes(changed)
                with self.assertRaises(ValueError):r.public_projection(Path(tmp))
            p.write_bytes(raw)
            prior.write_bytes(old+b" ")
            with self.assertRaises(ValueError):r.public_projection(Path(tmp))
