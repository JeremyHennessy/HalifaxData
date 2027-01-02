"""Early-gate contract tests; production qualification still runs every suite."""
import copy
import unittest
from unittest.mock import patch
from government import release_preflight as preflight

class ReleasePreflightTests(unittest.TestCase):
    def fixture(self):
        sources = {"sourceRequestsMade": 0, "collectionAuthorized": False,
                   "modelAdmissionAllowed": False, "operationalSchedulingAuthorized": False,
                   "restrictions": {"reviewRequiredBeforeAnyRetryURLs": ["held"]},
                   "laterResearchRestrictions": ["later"]}
        checkpoint = {"example": "exact retained checkpoint"}
        row = {"receiptId": "fixture", "body": {"observedAt": "2026-12-04T00:00:00+00:00",
                                                 "checkpoint": checkpoint}}
        projection = {"recordCount": 1, "pages": [{"records": [row]}],
                      "chainReplayPassed": True, "originalBytesVerified": True,
                      "collectionAuthorized": False, "realWorldActionAllowed": False,
                      "actualLedgerPostings": []}
        return sources, projection, checkpoint

    def run_check(self, sources, projection, checkpoint):
        with patch.object(preflight.recovery, "inspect", return_value=sources), \
             patch.object(preflight.archive, "public_projection", return_value=projection), \
             patch.object(preflight.journal, "checkpoint", return_value=checkpoint):
            return preflight.check()

    def test_preflight_does_not_establish_full_qualification(self):
        sources, projection, checkpoint = self.fixture()
        result = self.run_check(sources, projection, checkpoint)
        self.assertEqual(result["archivedReceiptCount"], 1)
        self.assertTrue(result["latestCheckpointReplayed"])
        self.assertFalse(result["fullQualificationEstablished"])
        self.assertFalse(result["realWorldActionAllowed"])

    def test_scope_and_replay_fail_closed(self):
        sources, projection, checkpoint = self.fixture()
        for key, value in (("sourceRequestsMade", 1), ("collectionAuthorized", True),
                           ("modelAdmissionAllowed", True), ("operationalSchedulingAuthorized", True)):
            altered = {**sources, key: value}
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_check(altered, projection, checkpoint)
        for key, value in (("recordCount", 2), ("chainReplayPassed", False),
                           ("originalBytesVerified", False), ("collectionAuthorized", True),
                           ("realWorldActionAllowed", True), ("actualLedgerPostings", [1])):
            altered = {**projection, key: value}
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_check(sources, altered, checkpoint)
        with self.assertRaisesRegex(ValueError, "cannot be replayed"):
            self.run_check(sources, projection, {"example": "changed"})
