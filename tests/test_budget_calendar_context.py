import tempfile
import unittest
from pathlib import Path
from government import city_state as state, budget_calendar_context as context

class BudgetCalendarContextTests(unittest.TestCase):
    def test_calendar_is_attributed_not_adopted(self):
        p=context.public_projection()
        d=p["record"]
        events=d["events"]
        self.assertEqual(len(events),8)
        self.assertEqual([e["id"] for e in events if len(e["sourceIds"])==2],["capital-update","public-input","approval"])
        self.assertEqual((events[1]["timeLocal"],events[1]["timeSourceId"]),("18:00","coast"))
        self.assertTrue(all(e["outcome"] is None for e in events))
        self.assertTrue(all(d[k] is False for k in context.FLAGS))
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))

    def test_altered_calendar_fails_closed(self):
        d,raw=context.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/context.PATH
            path.parent.mkdir(parents=True)
            path.write_bytes(raw)
            self.assertEqual(context.transcription(root)[1],raw)
            d["events"][-1]["outcome"]="approved"
            path.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaises(ValueError):
                context.public_projection(root)
