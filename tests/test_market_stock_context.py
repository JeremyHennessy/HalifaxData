import json
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, market_stock_context as context

class MarketStockContext(unittest.TestCase):
    def test_exact_selected_facts_and_geography(self):
        p=context.public_projection()
        d=p["record"]
        facts={x["id"]:x for x in d["facts"]}
        self.assertEqual(len(facts),11)
        self.assertEqual(facts["business-cma-year"]["value"],260)
        self.assertEqual(facts["business-cma-year"]["geography"],"Halifax and East Hants CMA as reported")
        self.assertEqual(facts["condo-halifax-year"]["value"],-10)
        self.assertEqual(facts["condo-halifax-2017"]["comparisonPeriod"],"2017-average")
        self.assertEqual(facts["stock-ns-count"]["value"],506844)
        self.assertTrue(all(x["geography"]=="Nova Scotia" for x in d["facts"] if x["sourceId"]=="stock"))
        self.assertTrue(all(d[k] is None for k in context.UNKNOWN))
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))
        self.assertEqual(p["actualLedgerPostings"],[])

    def test_tampered_bytes_are_rejected(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); target=root/context.PATH
            target.parent.mkdir(parents=True)
            target.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["facts"][0]["value"]=261
            target.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)
