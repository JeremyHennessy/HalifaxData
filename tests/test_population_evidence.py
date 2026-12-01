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

    def test_publisher_integral_decimal_token_is_not_fractional_person_count(self):
        import json
        from decimal import Decimal
        outcome=json.loads(self.files["attempts/"+self.result["attemptId"]+"/outcome.json"])
        capture=outcome["capture"]
        path="raw/"+capture["rawSha256"][source.METHODS[2]]+".json"
        doc=json.loads(self.files[path],parse_float=Decimal)
        self.assertTrue(all(type(x["value"]) is Decimal and x["value"]==x["value"].to_integral_value()
                            for x in doc[0]["object"]["vectorDataPoint"]))
        # Change the source token to a fractional value and rebind only the
        # raw digest; the independent extractor must refuse the numeric value.
        original=self.files[path]
        target=str(doc[0]["object"]["vectorDataPoint"][0]["value"]).encode()
        changed=original.replace(b'"value":'+target,b'"value":'+str(doc[0]["object"]["vectorDataPoint"][0]["value"]+Decimal("0.5")).encode(),1)
        self.assertNotEqual(original,changed)
        digest=state.digest(changed);bad=copy.deepcopy(capture);bad["rawSha256"][source.METHODS[2]]=digest
        with self.assertRaisesRegex(ValueError,"Invalid raw person count"):
            p.second_extract({**self.files,"raw/"+digest+".json":changed},bad)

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
