import tempfile
import unittest
from pathlib import Path
from government import city_state as state, construction_price_context as context

class ConstructionPriceContext(unittest.TestCase):
    def test_historical_scope_and_exact_facts(self):
        p=context.public_projection()
        d=p["record"]
        f={x["id"]:x for x in d["facts"]}
        self.assertEqual(len(f),11)
        self.assertEqual(f["bus-depot"]["changeBp"],610)
        self.assertEqual(f["res-halifax"]["changeBp"],590)
        self.assertEqual(f["nonres-halifax"]["changeBp"],490)
        self.assertFalse(f["nonres-15"]["illustrativeBridgeEligible"])
        self.assertFalse(f["res-canada"]["illustrativeBridgeEligible"])
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertTrue(all(d[k] is None for k in context.UNKNOWN))
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))

    def test_tampering_rejected(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/context.PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["facts"][0]["changeBp"]=591
            path.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)
