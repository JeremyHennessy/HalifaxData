import tempfile
import unittest
from pathlib import Path
from government import city_state as state, provincial_budget_engagement as context

class ProvincialBudgetEngagementTests(unittest.TestCase):
    def test_scope_and_nonadditive_channels(self):
        p=context.public_projection()
        d=p["record"]
        self.assertEqual([x["value"] for x in d["facts"]],[4000,6,3,2177,393,334,350,703,400000,31800000])
        self.assertEqual(d["facts"][0]["precision"],"approximate")
        self.assertEqual(d["facts"][6]["precision"],"strictly_more_than")
        self.assertEqual(d["facts"][8]["precision"],"approximate_expected_not_actual")
        self.assertEqual(d["facts"][9]["precision"],"reported_participant_choice_not_budget")
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertTrue(all(d[k] is None for k in context.UNKNOWN))
        self.assertFalse(d["accessObservation"]["retryAllowed"])
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))

    def test_tampered_geography_and_participant_count_fail(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/context.PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["uniqueHrmParticipants"]=4000
            path.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)
