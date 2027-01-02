import copy
import datetime as dt
import json
import os
from pathlib import Path
import tempfile
import unittest
from government import population_refresh as refresh, population_evidence as evidence, statcan_population as source, statcan_journal as journal, city_state as state
from government.simulation_receipts import git

def next_capture(old):
    files=dict(old)
    outcome_paths=sorted(p for p in old if p.endswith("/outcome.json"))
    o=json.loads(old[outcome_paths[-1]])
    r=json.loads(old[outcome_paths[-1].replace("outcome.json","reservation.json")])
    i=f'{int(r["attemptId"])+1:06d}'
    r["attemptId"]=i;r["reservedAt"]=(journal.timestamp(r["reservedAt"])+dt.timedelta(days=7)).isoformat()
    o["attemptId"]=i;o["reservationId"]=state.identity(r)
    o["finishedAt"]=(journal.timestamp(o["finishedAt"])+dt.timedelta(days=7)).isoformat()
    prefix="attempts/"+i+"/"
    files[prefix+"reservation.json"]=journal.encode(r);files[prefix+"outcome.json"]=journal.encode(o)
    return files

class PopulationRefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old,cls.files=evidence.load_checkpoint();cls.policy=source.policy()

    def test_append_only_and_idempotent_refresh_plan(self):
        same=refresh.plan(self.old,self.files,self.old["journalHead"],self.files,self.policy)
        self.assertFalse(same["changed"])
        new=next_capture(self.files)
        result=refresh.plan(self.old,self.files,"a"*40,new,self.policy)
        self.assertTrue(result["changed"])
        self.assertEqual(len(result["newPaths"]),2)
        self.assertEqual(result["projection"]["observations"],same["projection"]["observations"])
        self.assertNotEqual(result["projection"]["projectionId"],same["projection"]["projectionId"])
        bad=dict(new);bad.pop(next(k for k in self.files if k.startswith("raw/")))
        with self.assertRaisesRegex(ValueError,"prefix changed"):refresh.plan(self.old,self.files,"a"*40,bad,self.policy)
        bad=dict(new);bad.pop(next(k for k in result["newPaths"] if k.endswith("outcome.json")))
        with self.assertRaises(ValueError):refresh.plan(self.old,self.files,"a"*40,bad,self.policy)

    def test_isolated_bare_git_staging_and_data_only_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"local";remote=Path(tmp)/"remote.git";root.mkdir();remote.mkdir()
            git(root,"init","-b","main");git(remote,"init","--bare");git(root,"remote","add","origin",str(remote))
            folder=root/evidence.FOLDER/"journal";folder.mkdir(parents=True)
            (root/evidence.FOLDER/"checkpoint.json").write_text(json.dumps(self.old))
            policy=root/"government/statcan-population-policy.json";policy.write_text(json.dumps(self.policy))
            (root/"sentinel.txt").write_text("approved")
            for path,raw in self.files.items():
                target=folder/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            git(root,"add",".")
            env=dict(os.environ,GIT_AUTHOR_NAME="fixture",GIT_AUTHOR_EMAIL="fixture@example.test",GIT_COMMITTER_NAME="fixture",GIT_COMMITTER_EMAIL="fixture@example.test")
            git(root,"commit","-m","fixture",env=env);base=git(root,"rev-parse","HEAD").decode().strip()
            git(root,"push","origin",base+":refs/heads/main")
            # The source branch contains only the exact synthetic second-capture fixture.
            new=next_capture(self.files)
            with tempfile.TemporaryDirectory() as index_dir:
                env=dict(env,GIT_INDEX_FILE=str(Path(index_dir)/"index"))
                git(root,"read-tree","--empty",env=env)
                for path,raw in new.items():
                    blob=git(root,"hash-object","-w","--stdin",data=raw).decode().strip()
                    git(root,"update-index","--add","--cacheinfo","100644,"+blob+","+path,env=env)
                tree=git(root,"write-tree",env=env).decode().strip()
                head=git(root,"commit-tree",tree,"-m","fixture source",env=env).decode().strip()
            git(root,"push","origin",head+":"+journal.REF)
            staged=refresh.stage(root,head)
            self.assertTrue(staged["changed"]);self.assertEqual(staged["newFileCount"],2)
            (root/"sentinel.txt").write_text("unrelated change")
            with self.assertRaisesRegex(ValueError,"Unexpected staging changes"):
                refresh.publish(root,base,head,staged["projectionId"])
            self.assertEqual(refresh.main_tip(root),base)
            (root/"sentinel.txt").write_text("approved")
            result=refresh.publish(root,base,head,staged["projectionId"])
            self.assertTrue(result["created"]);self.assertEqual(refresh.main_tip(root),result["commit"])
            self.assertEqual(git(root,"show",result["commit"]+":sentinel.txt"),b"approved")
            self.assertEqual(git(root,"rev-parse",result["commit"]+"^").decode().strip(),base)
            checkpoint,raw=refresh.prior_from_git(root,result["commit"])
            self.assertEqual(raw,new);self.assertEqual(checkpoint["journalHead"],head)
