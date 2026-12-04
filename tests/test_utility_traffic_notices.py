import tempfile
import unittest
from pathlib import Path
from government import city_state as state, utility_traffic_notices as context

class UtilityTrafficNoticeTests(unittest.TestCase):
    def test_primary_notice_scope_and_distinct_dates(self):
        p=context.public_projection()
        d=p["record"]
        a,b=d["notices"]
        self.assertEqual((a["startOn"],a["endOn"],a["dailyStartLocal"],a["dailyEndLocal"]),("2026-12-03","2026-12-03","09:00","16:00"))
        self.assertEqual(b["endBasis"],"minimum_reported_impact_horizon")
        self.assertIsNone(b["startOn"])
        self.assertEqual(b["trails"],["Portland Lakes Trail","Freshwater Trail"])
        self.assertTrue(all(n["actualCompletionOn"] is None and not n["currentConditionsVerified"] for n in d["notices"]))
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))
    def test_unverified_completion_change_fails_closed(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/context.PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["notices"][1]["actualCompletionOn"]="2026-12-04"
            path.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)
