import copy
import unittest
from government import population_evidence as p, statcan_population as source, city_state as state

class QualifiedPopulationEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checkpoint,cls.files=p.load_checkpoint()
        cls.result=p.public_projection()

    def test_exact_actual_capture_and_source_grain(self):
        r=self.result
        self.assertEqual(r,p.public_projection())
        self.assertEqual(r["schemaVersion"],p.VERSION)
        self.assertEqual(r["geography"]["sgc2021"],"1209034")
        self.assertEqual(r["geography"]["boundaryVintage"],2021)
        self.assertTrue(r["checks"]["independentExtractionMatched"])
        self.assertTrue(r["checks"]["originalBytesVerified"])
        self.assertEqual(r["checks"]["sourceRequestsDuringQualification"],0)
        self.assertEqual(len(r["observations"]),5)
        self.assertEqual(r["latestEstimate"],r["observations"][-1])
        if r["sourceReleaseTimeAsReported"][:10]=="2026-01-14":
            self.assertEqual([x["persons"] for x in r["observations"]],[456241,471974,488595,508991,516822])
            self.assertEqual(r["changePersons"],60581)
        self.assertIsNone(r["currentPopulation"]);self.assertIsNone(r["districtPopulation"])
        self.assertFalse(r["predictiveModelAdmissionAllowed"]);self.assertFalse(r["realWorldActionAllowed"])
        self.assertEqual(r["projectionId"],state.identity({k:v for k,v in r.items() if k!="projectionId"}))

    def test_raw_byte_and_outcome_tamper_rejected(self):
        raw=next(k for k in self.files if k.startswith("raw/"))
        bad={**self.files,raw:self.files[raw]+b" "}
        with self.assertRaises(ValueError):p.qualify(self.checkpoint,bad,source.policy())
        path="attempts/"+self.result["attemptId"]+"/outcome.json"
        import json
        doc=json.loads(self.files[path]);doc["capture"]["observations"][-1]["persons"]+=1
        bad={**self.files,path:state.canonical(doc)+b"\n"}
        with self.assertRaises(ValueError):p.qualify(self.checkpoint,bad,source.policy())

    def test_missing_or_unknown_observation_does_not_admit(self):
        path="attempts/"+self.result["attemptId"]+"/outcome.json"
        bad={k:v for k,v in self.files.items() if k!=path and not k.startswith("raw/")}
        with self.assertRaises(ValueError):p.qualify(self.checkpoint,bad,source.policy())
