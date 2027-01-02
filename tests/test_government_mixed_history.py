"""Mixed-model history, schema dispatch and tamper rejection."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from government import city_state as state, mobility

class MixedProposalHistory(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"city.sqlite"
        self.db=state.connect(self.path)
        self.addCleanup(self.db.close)
        self.snap=state.snapshot(state.ROOT,"2026-11-30")
        self.mob=mobility.proposal(self.snap,mode="realistic",observations=1000,on_time=700,
            target_basis_points=8500,budget_cents=100000,cost_per_attempt_cents=1000,attempt_capacity=200)
    def test_mixed_replay_and_idempotence(self):
        with self.assertRaisesRegex(ValueError,"Snapshot must already exist"):
            state.append(self.db,"proposal",self.mob)
        state.append(self.db,"snapshot",self.snap)
        a=state.assessment_proposal(self.snap,"realistic",10000,100,10)
        state.append(self.db,"proposal",a)
        self.assertTrue(state.append(self.db,"proposal",self.mob)["created"])
        self.assertFalse(state.append(self.db,"proposal",self.mob)["created"])
        audit=state.check_history(self.db)
        self.assertEqual([x["id"] for x in audit["records"]],[self.snap["id"],a["id"],self.mob["id"]])
        reopened=state.connect(self.path)
        try:self.assertEqual(state.check_history(reopened),audit)
        finally:reopened.close()
    def test_schema_and_approval_forgery(self):
        state.append(self.db,"snapshot",self.snap)
        for key,val in (("schemaVersion","unknown-v2"),("selectedAlternative","full_envelope"),("realWorldActionAllowed",True)):
            fake=copy.deepcopy(self.mob);fake["proposal"][key]=val
            fake["id"]=state.identity(fake["proposal"])
            with self.assertRaises(ValueError):state.append(self.db,"proposal",fake)
        self.assertEqual(state.check_history(self.db)["recordCount"],1)
    def test_rehashed_mobility_forgery(self):
        state.append(self.db,"snapshot",self.snap)
        prior=state.append(self.db,"proposal",self.mob)["head"]
        obj=copy.deepcopy(self.mob)
        obj["proposal"]["alternatives"][2]["conditionalOnTimeCountUpper"]=1000
        obj["id"]=state.identity(obj["proposal"])
        previous=self.db.execute("SELECT event_hash FROM records WHERE seq=1").fetchone()[0]
        stored="2026-11-30T00:00:00+00:00"
        event=state.identity({"seq":2,"kind":"proposal","id":obj["id"],"body":obj,"prior":previous,"storedAt":stored})
        self.db.execute("DROP TRIGGER records_no_update")
        self.db.execute("UPDATE records SET record_id=?,body=?,event_hash=?,stored_at=? WHERE event_hash=?",
            (obj["id"],state.canonical(obj).decode(),event,stored,prior))
        with self.assertRaisesRegex(ValueError,"Proposal cannot be reproduced"):
            state.check_history(self.db)
    def test_direct_script_cli(self):
        state.append(self.db,"snapshot",self.snap)
        cmd=[sys.executable,str(state.ROOT/"government/city_state.py"),"--db",str(self.path),"mobility",
             "--snapshot-id",self.snap["id"],"--mode","realistic","--observations","1000","--on-time","700",
             "--target-basis-points","8500","--budget-cents","100000","--cost-per-attempt-cents","1000","--attempt-capacity","200"]
        result=subprocess.run(cmd,cwd=self.tmp.name,check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(result.stdout)["proposal"],self.mob)
        self.assertEqual(state.check_history(self.db)["recordCount"],2)

if __name__=="__main__":unittest.main()
