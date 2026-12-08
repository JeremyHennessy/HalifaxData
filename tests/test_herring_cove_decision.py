import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from government import herring_cove_decision as h, school_travel_procurement as a
from hashlib import sha256

class HerringCoveDecisionTests(unittest.TestCase):
    def test_retained_identity_and_unknown_boundaries(self):
        r = h.public_projection()
        self.assertEqual(r["archive"]["row"]["id"], h.OBSERVATION)
        self.assertEqual(r["archive"]["row"]["reportedAmount"], "387740")
        self.assertEqual(r["availableByDate"], "2026-12-07")
        self.assertEqual(r["meetingOn"], "2026-12-08")
        self.assertEqual([x["id"] for x in r["alternatives"]], ["defer", "design", "phased"])
        self.assertTrue(all(r[k] is None for k in ("actualExpenditure","currentAppropriation","constructionCost","reportedDecision","selectedOption","verifiedCashSavings")))
        self.assertTrue(all(r[k] is False for k in ("actualDecisionAuthenticated","simulatedDecisionAdopted","modelAdmissionAllowed","realWorldActionAllowed","collectionAuthorized")))
        self.assertEqual(r.pop("projectionId"), sha256(a.canonical(r)).hexdigest())

    def test_changed_shard_or_index_fails_closed(self):
        for path in (h.SHARD, h.INDEX, h.REVIEW):
            with self.subTest(path=path):
                original = a.read
                def altered(root, name, limit):
                    raw = original(root, name, limit)
                    return raw + b" " if name == path else raw
                with patch.object(a, "read", side_effect=altered):
                    with self.assertRaises(ValueError):
                        h.public_projection()
