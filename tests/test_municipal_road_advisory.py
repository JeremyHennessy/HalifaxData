import tempfile
import unittest
from pathlib import Path
from government import city_state as state, municipal_road_advisory as context

class MunicipalRoadAdvisoryTests(unittest.TestCase):
    def test_source_scope_and_date_precision(self):
        p=context.public_projection()
        d=p["record"]
        self.assertEqual(len(d["notices"]),4)
        self.assertEqual(d["notices"][0]["endOn"],"2026-12-10")
        self.assertTrue(all(n["endOn"] is None for n in d["notices"][1:]))
        self.assertTrue(all(n["actualCompletionOn"] is None and n["measuredDelayMinutes"] is None and not n["currentConditionsVerified"] for n in d["notices"]))
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))
    def test_tampered_end_rejected(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/context.PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["notices"][1]["endOn"]="2028-08-04"
            path.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)
