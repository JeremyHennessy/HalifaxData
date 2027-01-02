import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from government import labour_evidence as e, labour_refresh as r, statcan_labour as s, statcan_labour_journal as j
from government.simulation_receipts import git
from test_statcan_labour import fixtures,response

class LabourQualificationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        parent=Path(self.tmp.name);self.local=parent/"local";self.remote=parent/"remote.git"
        self.local.mkdir();self.remote.mkdir()
        git(self.local,"init","-b","main");git(self.remote,"init","--bare")
        git(self.local,"remote","add","origin",str(self.remote))
        self.policy=s.policy();(self.local/"government").mkdir()
        (self.local/"government/statcan-labour-policy.json").write_text(json.dumps(self.policy))
        (self.local/"sentinel.txt").write_text("approved")
        git(self.local,"add",".")
        env=dict(os.environ,GIT_AUTHOR_NAME="fixture",GIT_AUTHOR_EMAIL="fixture@example.test",GIT_COMMITTER_NAME="fixture",GIT_COMMITTER_EMAIL="fixture@example.test")
        git(self.local,"commit","-m","fixture main",env=env);self.base=git(self.local,"rev-parse","HEAD").decode().strip()
        git(self.local,"push","origin",self.base+":refs/heads/main")
        with tempfile.TemporaryDirectory() as idx:
            env=dict(env,GIT_INDEX_FILE=str(Path(idx)/"index"))
            git(self.local,"read-tree","--empty",env=env)
            blob=git(self.local,"hash-object","-w","--stdin",data=j.encode(self.policy)).decode().strip()
            git(self.local,"update-index","--add","--cacheinfo","100644,"+blob+",scope.json",env=env)
            tree=git(self.local,"write-tree",env=env).decode().strip()
            commit=git(self.local,"commit-tree",tree,"-m","fixture scope",env=env).decode().strip()
        git(self.local,"push","origin",commit+":"+j.REF)
        self.when=dt.datetime(2026,12,1,23,0,tzinfo=dt.timezone.utc)

    def capture(self,days=0):
        fixture=fixtures()
        return j.run(self.local,self.policy,self.base,fetch=lambda m,p:response(fixture[m]),clock=lambda:self.when+dt.timedelta(days=days))

    def test_first_capture_qualifies_publishes_and_preserves_history(self):
        self.assertIsNone(e.public_projection(self.local))
        result=self.capture();self.assertEqual(result["status"],"captured_candidate")
        stage=r.stage(self.local,result["journalHead"])
        self.assertTrue(stage["changed"]);self.assertEqual(stage["newFileCount"],6)
        projection=e.public_projection(self.local)
        self.assertEqual(projection["latestEstimate"]["rateTenthsPercent"],54)
        self.assertEqual(projection["geography"]["type"],"census metropolitan area")
        self.assertIsNone(projection["hrmUnemploymentRate"]);self.assertFalse(projection["predictiveModelAdmissionAllowed"])
        self.assertEqual(projection["checks"]["sourceRequestsDuringQualification"],0)
        (self.local/"sentinel.txt").write_text("unexpected")
        with self.assertRaisesRegex(ValueError,"Unexpected staging changes"):
            r.publish(self.local,self.base,result["journalHead"],stage["projectionId"])
        self.assertEqual(r.main_tip(self.local),self.base)
        (self.local/"sentinel.txt").write_text("approved")
        saved=r.publish(self.local,self.base,result["journalHead"],stage["projectionId"])
        self.assertTrue(saved["created"]);self.assertEqual(r.main_tip(self.local),saved["commit"])
        self.assertEqual(git(self.local,"show",saved["commit"]+":sentinel.txt"),b"approved")
        git(self.local,"reset","--hard",saved["commit"])
        self.assertFalse(r.stage(self.local,result["journalHead"])["changed"])
        previous,old=e.load_checkpoint(self.local)
        next_result=self.capture(7);self.assertEqual(next_result["status"],"captured_candidate")
        stage=r.stage(self.local,next_result["journalHead"]);self.assertEqual(stage["newFileCount"],2)
        current,new=e.load_checkpoint(self.local)
        self.assertTrue(all(new[k]==v for k,v in old.items()))
        saved2=r.publish(self.local,saved["commit"],next_result["journalHead"],stage["projectionId"])
        self.assertEqual(r.main_tip(self.local),saved2["commit"])
        self.assertEqual(git(self.local,"rev-parse",saved2["commit"]+"^").decode().strip(),saved["commit"])

    def test_partial_archive_and_raw_mismatch_fail_closed(self):
        (self.local/e.FOLDER).mkdir(parents=True)
        with self.assertRaises(ValueError):e.public_projection(self.local)
        (self.local/e.FOLDER).rmdir()
        result=self.capture();r.stage(self.local,result["journalHead"])
        cp,files=e.load_checkpoint(self.local)
        path=next(k for k in files if k.startswith("raw/"))
        bad={**files,path:files[path]+b" "}
        with self.assertRaises(ValueError):e.qualify(cp,bad,self.policy)
        self.assertNotEqual(j.REF,"refs/heads/source-journal/statcan-population")
