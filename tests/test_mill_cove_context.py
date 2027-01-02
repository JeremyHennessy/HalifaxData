import tempfile
import unittest
from pathlib import Path
from government import mill_cove_context as m, city_state as state

class MillCoveContextTests(unittest.TestCase):
    def test_exact_announced_funding_and_separate_engagement(self):
        p=m.public_projection()
        d,raw=m.transcription()
        self.assertEqual(p["record"],d)
        self.assertEqual(p["sourceRecordSha256"],state.digest(raw))
        self.assertEqual(p["announcedContributionTotal"],259661000)
        self.assertEqual(d["engagement"]["reportedCompleteOn"],"2026-11-16")
        self.assertFalse(d["engagement"]["constructionMilestoneAuthenticated"])
        self.assertIsNone(d["currentProjectCost"])
        self.assertIsNone(d["currentFundingAvailable"])
        self.assertIsNone(d["currentCompletionDate"])
        self.assertTrue(all(d[k] is False for k in m.FLAGS))
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertEqual(p.pop("projectionId"),state.identity(p))

    def test_edited_funding_or_inferred_completion_rejected(self):
        _,raw=m.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/m.PATH
            p.parent.mkdir(parents=True)
            for changed in (raw.replace(b'155686984',b'155686985',1),
                            raw.replace(b'"constructionMilestoneAuthenticated":false',b'"constructionMilestoneAuthenticated":true',1)):
                self.assertNotEqual(changed,raw)
                p.write_bytes(changed)
                with self.assertRaises(ValueError):
                    m.public_projection(Path(tmp))
