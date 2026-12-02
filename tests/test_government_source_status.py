import copy
import unittest
from government import source_status as s, statcan_labour as source, city_state as state

class SourceStatusTests(unittest.TestCase):
    def test_exact_held_attempt_is_replayed_not_admitted(self):
        r=s.public_projection()
        self.assertEqual(r,s.public_projection())
        self.assertEqual(r["status"],"held")
        self.assertEqual(r["journalHead"],s.HEAD)
        self.assertEqual(r["requestsMade"],1)
        self.assertEqual(r["lastRequestMethod"],"getCubeMetadata")
        self.assertEqual(r["admittedObservations"],0)
        self.assertTrue(r["sourceJournalReplayPassed"])
        self.assertTrue(r["originalJournalBytesVerified"])
        self.assertFalse(r["retryAllowed"])
        self.assertFalse(r["rawResponseRetained"])
        self.assertFalse(r["preciseCauseEstablished"])
        self.assertIsNone(r["publisherHttpStatus"])
        self.assertIsNone(r["hrmUnemploymentRate"])
        self.assertFalse(r["modelAdmissionAllowed"])
        self.assertFalse(r["isLiveJobMonitor"])
        self.assertEqual(r["statusId"],state.identity({k:v for k,v in r.items() if k!="statusId"}))

    def test_tamper_rejected(self):
        cp,files=s.load()
        path="attempts/000001/outcome.json"
        bad={**files,path:files[path]+b" "}
        with self.assertRaisesRegex(ValueError,"byte identity"):s.qualify(cp,bad,source.policy())
        wrong=copy.deepcopy(cp);wrong["journalHead"]="a"*40
        with self.assertRaisesRegex(ValueError,"Exact hold"):s.qualify(wrong,files,source.policy())

if __name__=="__main__":unittest.main()
