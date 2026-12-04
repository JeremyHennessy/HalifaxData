import tempfile
import unittest
from pathlib import Path
from government import city_state as state, provincial_affordability_context as context

class ProvincialAffordabilityTests(unittest.TestCase):
    def test_scope_and_selected_facts(self):
        p=context.public_projection()
        d=p["record"]
        self.assertEqual([x["changeBp"] for x in d["facts"]],[670,230,670])
        self.assertEqual(d["geography"],"Nova Scotia")
        self.assertEqual(d["reportedProductCoverage"],110)
        self.assertEqual(len(d["selectedProductComparisons"]),5)
        self.assertIsNone(d["selectedProductComparisons"][-1]["yearChange"])
        self.assertTrue(all(d[k] is None for k in context.UNKNOWN))
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))

    def test_tampered_scope_fails_closed(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/context.PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["geography"]="HRM"
            path.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)
