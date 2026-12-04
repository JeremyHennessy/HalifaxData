import tempfile
import unittest
from pathlib import Path
from government import city_state as state, november_labour_release as context, labour_market_context as earlier

class NovemberLabourReleaseTests(unittest.TestCase):
    def test_exact_release_and_previous_vintage(self):
        p=context.public_projection()
        d=p["record"]
        facts={x["id"]:x for x in d["facts"]}
        self.assertEqual(facts["employment"]["november"],305200)
        self.assertEqual(facts["unemployment_rate"]["november"],53)
        self.assertEqual(facts["unemployment_rate"]["averageChangeStandardError"],3)
        self.assertEqual(facts["unemployment_rate"]["monthlyChange"],-1)
        self.assertEqual(facts["employment"]["annualChange"],11700)
        self.assertIsNone(facts["survey_population_15plus"]["averageChangeStandardError"])
        old,_=earlier.transcription()
        for key,measure in (("force","labour_force"),("employed","employment"),("unemployed","unemployment"),("rate","unemployment_rate")):
            self.assertEqual(facts[measure]["october"],next(x["displayedValue"] for x in old["facts"] if x["key"]=="oct-"+key))
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertTrue(all(d[k] is None for k in context.UNKNOWN))
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))

    def test_fabricated_current_value_fails_closed(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/context.PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["currentHrmUnemploymentRate"]=53
            path.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)
