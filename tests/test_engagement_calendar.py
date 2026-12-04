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


    def test_climate_notice_is_separate_and_bounded(self):
        base = c.public_projection()
        r = c.climate_projection()
        d = r["record"]
        self.assertEqual(r["availableByDate"], "2026-12-04")
        self.assertEqual(d["items"][0]["endOn"], "2027-01-06")
        self.assertEqual(d["items"][1]["window"], "Spring/summer 2027")
        self.assertIsNone(d["items"][1]["endOn"])
        self.assertTrue(all(x["outcome"] is None and x["reportedClosed"] is False for x in d["items"]))
        self.assertTrue(all(d[k] is False for k in c.FLAGS))
        self.assertEqual(r["actualLedgerPostings"], [])
        self.assertEqual(r.pop("projectionId"), state.identity(r))
        self.assertEqual(c.public_projection(), base)
        self.assertEqual(len(base["record"]["items"]), 7)

    def test_climate_notice_altered_bytes_fail_closed(self):
        raw = (state.ROOT / c.CLIMATE_PATH).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / c.CLIMATE_PATH
            p.parent.mkdir(parents=True)
            for changed in (raw.replace(b"2027-01-06", b"2027-01-07", 1),
                            raw.replace(b'"participantResponsesRetained":false', b'"participantResponsesRetained":true', 1)):
                self.assertNotEqual(changed, raw)
                p.write_bytes(changed)
                with self.assertRaises(ValueError):
                    c.climate_projection(Path(tmp))
