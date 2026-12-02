import datetime as dt
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import urllib.error
from government import statcan_journal as j, statcan_population as s
from test_statcan_population import fixtures,response

class StatcanJournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name);self.remote=root/"remote.git";self.local=root/"local";self.remote.mkdir();self.local.mkdir()
        j.git(self.remote,"init","--bare");j.git(self.local,"init")
        j.git(self.local,"remote","add","origin",str(self.remote))
        self.p=s.policy();(self.local/"scope.json").write_bytes(j.encode(self.p))
        j.git(self.local,"add","scope.json")
        env=dict(os.environ,GIT_AUTHOR_NAME="fixture",GIT_AUTHOR_EMAIL="fixture@example.test",GIT_COMMITTER_NAME="fixture",GIT_COMMITTER_EMAIL="fixture@example.test")
        j.git(self.local,"commit","-m","Initialize synthetic fixture scope",env=env)
        j.git(self.local,"push","origin","HEAD:"+j.REF)
        self.when=dt.datetime(2026,12,1,15,0,tzinfo=dt.timezone.utc)
        self.calls=[];self.f=fixtures()

    def fetch(self,m,b):
        self.calls.append(m)
        # Assert the remote reservation exists before every external fixture call.
        tip=j.tip(self.local);files=j.read_tree(self.local,tip)
        self.assertEqual(j.inspect(files,self.p)["last"]["status"],"pending")
        return response(self.f[m])

    def run_at(self,days=0,fetch=None):
        return j.run(self.local,self.p,"a"*40,fetch=fetch or self.fetch,clock=lambda:self.when+dt.timedelta(days=days))

    def test_durable_reservation_capture_replay_and_cadence(self):
        r=self.run_at()
        self.assertEqual(r["status"],"captured_candidate");self.assertEqual(r["sourceRequests"],3)
        self.assertEqual(self.calls,list(s.METHODS))
        files=j.read_tree(self.local,r["journalHead"]);last=j.inspect(files,self.p)["last"]
        self.assertEqual(last["capture"]["observations"][-1]["persons"],516822)
        self.assertEqual(sum(x.startswith("raw/") for x in files),3)
        self.assertEqual(self.run_at(6)["status"],"cadence_not_due")
        self.assertEqual(len(self.calls),3)
        r2=self.run_at(7);self.assertEqual(r2["status"],"captured_candidate")
        newer=j.read_tree(self.local,r2["journalHead"]);self.assertEqual(j.inspect(newer,self.p)["attemptCount"],2)
        self.assertTrue(all(newer[k]==v for k,v in files.items()))
        self.assertEqual(sum(x.startswith("raw/") for x in newer),3)

    def test_persistent_denial_blocks_subsequent_requests(self):
        def fail(m,b):
            self.calls.append(m);raise urllib.error.HTTPError(s.BASE+m,403,"fixture",None,None)
        r=self.run_at(fetch=fail);self.assertEqual(r["status"],"held");self.assertEqual(r["httpStatus"],403)
        self.assertEqual(self.run_at(14)["status"],"blocked_pending_or_held_attempt")
        self.assertEqual(self.calls,[s.METHODS[0]])

    def test_interruption_keeps_pending_and_no_retry(self):
        def interrupt(m,b):self.calls.append(m);raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):self.run_at(fetch=interrupt)
        self.assertEqual(self.run_at(14)["status"],"blocked_pending_or_held_attempt")
        self.assertEqual(self.calls,[s.METHODS[0]])

    def test_scope_drift_stops_before_request(self):
        bad=dict(self.p,legacyHistoryComplete=True)
        with self.assertRaisesRegex(ValueError,"scope missing or changed"):
            j.run(self.local,bad,"a"*40,fetch=self.fetch,clock=lambda:self.when)
        self.assertEqual(self.calls,[])

class SharedEndpointHoldTests(unittest.TestCase):
    def test_exact_retained_labour_hold_blocks_operational_population_transport(self):
        from government import city_state as state
        with mock.patch.object(j,"tip",return_value="a"*40) as tip, mock.patch.object(j,"run") as run:
            result=j.apply_with_retained_hold(state.ROOT,s.policy(),"b"*40)
        self.assertEqual(result["status"],"blocked_shared_endpoint_hold")
        self.assertEqual(result["sourceRequests"],0)
        self.assertEqual(result["sharedURLs"],[s.BASE+"getCubeMetadata"])
        self.assertEqual(result["journalHead"],"a"*40)
        self.assertFalse(result["actualPublisherDenialEstablished"])
        self.assertFalse(result["publicationAllowed"])
        tip.assert_called_once_with(state.ROOT)
        run.assert_not_called()

    def test_unavailable_hold_archive_fails_closed_before_transport(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(j,"run") as run, mock.patch.object(j,"tip") as tip:
                with self.assertRaises((ValueError,OSError)):
                    j.apply_with_retained_hold(Path(tmp),s.policy(),"b"*40)
                run.assert_not_called()
                tip.assert_not_called()
