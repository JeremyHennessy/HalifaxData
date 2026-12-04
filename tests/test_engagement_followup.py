import tempfile
import unittest
from pathlib import Path
from government import city_state as state, engagement_followup as context

class EngagementFollowup(unittest.TestCase):
    def test_dates_privacy_and_scope(self):
        p=context.public_projection()
        d=p["record"]
        items={x["id"]:x for x in d["items"]}
        self.assertEqual(len(items),4)
        self.assertEqual(items["climate-survey"]["deadlineOn"],"2027-01-06")
        self.assertEqual(items["climate-validation"]["expectedWindow"],"Spring/summer 2027")
        self.assertIsNone(items["climate-validation"]["deadlineOn"])
        self.assertEqual(items["school-travel-webinar"]["eventOn"],"2026-09-28")
        self.assertIsNone(items["outdoor-recreation"]["deadlineOn"])
        self.assertTrue(all(x["outcome"] is None for x in items.values()))
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))
    def test_changed_notice_is_rejected(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/context.PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["items"][0]["deadlineOn"]="2027-01-07"
            path.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)
