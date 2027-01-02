import tempfile
import unittest
from pathlib import Path
from government import council_intelligence_leads as leads, city_state as state

class CouncilIntelligenceLeadsTests(unittest.TestCase):
    def test_exact_bounded_projection(self):
        d, raw = leads.read_transcription()
        r = leads.public_projection()
        self.assertEqual(len(raw), 2870)
        self.assertEqual(r["sourceGitBlob"], leads.BLOB)
        self.assertEqual(r["sourceRecordSha256"], state.digest(raw))
        self.assertEqual(r["availableByDate"], "2026-12-03")
        self.assertEqual(tuple(e["id"] for e in r["entries"]), leads.IDS)
        self.assertEqual(r["entries"], d["entries"])
        self.assertTrue(all(e["outcome"] is None for e in r["entries"]))
        self.assertIsNone(r["entries"][3]["eventOn"])
        self.assertTrue(all(r[k] is False for k in leads.FLAGS))
        self.assertIs(r["monitoringEstablished"], False)
        self.assertEqual(r.pop("projectionId"), state.identity(r))

    def test_tamper_fails_closed(self):
        _, raw = leads.read_transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / leads.PATH
            p.parent.mkdir(parents=True)
            p.write_bytes(raw.replace(b'"outcome":null', b'"outcome":true', 1))
            with self.assertRaises(ValueError):
                leads.public_projection(Path(tmp))

if __name__ == "__main__":
    unittest.main()
