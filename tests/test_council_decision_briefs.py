import tempfile
import unittest
from pathlib import Path
from government import council_decision_briefs as briefs, city_state as state

class CouncilDecisionBriefTests(unittest.TestCase):
    def test_frozen_scope_and_count_reconciliation(self):
        d, raw = briefs.transcription()
        r = briefs.public_projection()
        self.assertEqual(len(raw), briefs.SIZE)
        self.assertEqual(r["sourceRecordSha256"], state.digest(raw))
        self.assertEqual(r["record"], d)
        self.assertEqual(tuple(x["id"] for x in d["briefs"]), briefs.IDS)
        a,b = d["briefs"]
        facts = {x["id"]:x["value"] for x in a["facts"]}
        self.assertEqual(facts["adopted-priorities"],29+16)
        self.assertEqual(facts["opportunities"],45+1+19)
        self.assertEqual(facts["proposal-priorities"],46)
        self.assertEqual(facts["impact-high"],56000000)
        self.assertEqual(facts["proposal-impact-upper"],57000000)
        self.assertEqual(b["facts"],[])
        self.assertIsNone(b["eventOn"])
        self.assertIsNone(r["verifiedCashSavings"])
        self.assertTrue(all(d[k] is False for k in briefs.FLAGS))
        self.assertTrue(all(x["actualDecisionAuthenticated"] is False and x["simulatedPolicyAdopted"] is False for x in d["briefs"]))
        self.assertTrue(all(x["retryAllowed"] is False for x in d["holds"]))
        self.assertEqual(r["actualLedgerPostings"],[])
        self.assertEqual(r.pop("projectionId"), state.identity(r))

    def test_tamper_fails_closed(self):
        _, raw = briefs.transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / briefs.PATH
            p.parent.mkdir(parents=True)
            for changed in (raw.replace(b'"value":45',b'"value":44',1),
                            raw.replace(b'"retryAllowed":false',b'"retryAllowed":true',1)):
                self.assertNotEqual(changed,raw)
                p.write_bytes(changed)
                with self.assertRaises(ValueError):
                    briefs.public_projection(Path(tmp))
