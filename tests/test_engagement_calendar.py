import tempfile
import unittest
from pathlib import Path
from government import engagement_calendar as c, city_state as state

class EngagementCalendarTests(unittest.TestCase):
    def test_frozen_notice_identity_and_boundaries(self):
        d, raw = c.transcription()
        r = c.public_projection()
        self.assertEqual(r["record"], d)
        self.assertEqual(r["sourceGitBlob"], c.BLOB)
        self.assertEqual(r["sourceRecordSha256"], state.digest(raw))
        self.assertEqual(r["availableByDate"], "2026-12-03")
        self.assertEqual(len(d["items"]),7)
        self.assertEqual(len(d["sources"]),3)
        self.assertEqual(sum(x["reportedClosed"] for x in d["items"]),1)
        self.assertTrue(all(x["outcome"] is None for x in d["items"]))
        self.assertEqual(d["items"][0]["basis"],"indexed_deadline_not_visible_in_opened_text")
        self.assertEqual(d["items"][-1]["window"],"Early 2027")
        self.assertIsNone(d["items"][-1]["endOn"])
        self.assertTrue(all(d[k] is False for k in c.FLAGS))
        self.assertEqual(r["actualLedgerPostings"],[])
        self.assertEqual(r.pop("projectionId"),state.identity(r))

    def test_altered_deadline_and_participant_flag_fail_closed(self):
        _,raw=c.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/c.PATH
            p.parent.mkdir(parents=True)
            for changed in (raw.replace(b'2026-12-18',b'2026-12-19',1),
                            raw.replace(b'"personalDataRetained":false',b'"personalDataRetained":true',1)):
                self.assertNotEqual(changed,raw)
                p.write_bytes(changed)
                with self.assertRaises(ValueError):
                    c.public_projection(Path(tmp))
