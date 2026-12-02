import copy
from pathlib import Path
import tempfile
import unittest
from government import simulation_receipts as r, autonomous_simulation as model

class SimulationReceiptsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.projection=model.public_projection()
        cls.receipt=r.make("a"*40,cls.projection)

    def test_exact_identity_and_boundary(self):
        self.assertEqual(r.decode(r.encode(self.receipt)),self.receipt)
        self.assertEqual(r.make("b"*40,self.projection)["receiptId"],self.receipt["receiptId"])
        bad=copy.deepcopy(self.projection);bad["decision"]["actualDecisionAdopted"]=True
        with self.assertRaisesRegex(ValueError,"Actual or private"):r.make("a"*40,bad)
        bad=copy.deepcopy(self.receipt);bad["receiptId"]="f"*64
        with self.assertRaisesRegex(ValueError,"identity"):r.decode(r.encode(bad))
        with self.assertRaisesRegex(ValueError,"canonical"):r.decode(r.encode(self.receipt)+b" ")

    def test_durable_bare_git_roundtrip_and_idempotent_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);remote=root/"remote.git";local=root/"local";remote.mkdir();local.mkdir()
            r.git(remote,"init","--bare");r.git(local,"init")
            r.git(local,"remote","add","origin",str(remote))
            self.assertIsNone(r.tip(local))
            first=r.append(local,self.receipt)
            self.assertTrue(first["created"]);self.assertEqual(first["receiptCount"],1)
            self.assertEqual(r.tip(local),first["branchHead"])
            self.assertEqual(r.existing_receipts(local,first["branchHead"]),{self.receipt["receiptId"]:self.receipt})
            again=r.append(local,r.make("b"*40,self.projection))
            self.assertFalse(again["created"]);self.assertEqual(again["branchHead"],first["branchHead"])
            self.assertEqual(again["receiptCount"],1)
            # A legitimate alternate public projection has a distinct identity;
            # prior exact bytes and the existing parent are preserved.
            p=copy.deepcopy(self.projection);p["limitations"]=p["limitations"]+["Synthetic receipt fixture."]
            second=r.make("c"*40,p);created=r.append(local,second)
            self.assertTrue(created["created"]);self.assertEqual(created["receiptCount"],2)
            self.assertEqual(r.git(local,"rev-parse",created["branchHead"]+"^").decode().strip(),first["branchHead"])
            self.assertEqual(r.existing_receipts(local,created["branchHead"]),{self.receipt["receiptId"]:self.receipt,second["receiptId"]:second})

    def test_trajectory_receipt_preserves_exact_v1_and_resumes_idempotently(self):
        bundle=r.receipt_bundle("a"*40)
        self.assertEqual(len(bundle),6)
        pair=bundle[:2]
        self.assertEqual(pair[0],self.receipt)
        self.assertEqual(pair[1]["schemaVersion"],r.TRAJECTORY_SCHEMA)
        self.assertEqual(pair[1]["projection"]["baselineDecisionId"],self.receipt["decisionId"])
        self.assertEqual(r.bundle_identity(bundle),r.bundle_identity(r.receipt_bundle("b"*40)))
        self.assertEqual(r.decode(r.encode(pair[1])),pair[1])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);remote=root/"remote.git";local=root/"local";remote.mkdir();local.mkdir()
            r.git(remote,"init","--bare");r.git(local,"init");r.git(local,"remote","add","origin",str(remote))
            first=r.append(local,self.receipt)
            self.assertFalse(r.append(local,pair[0])["created"])
            next_result=r.append(local,pair[1])
            self.assertTrue(next_result["created"]);self.assertEqual(next_result["receiptCount"],2)
            self.assertEqual(r.git(local,"rev-parse",next_result["branchHead"]+"^").decode().strip(),first["branchHead"])
            self.assertFalse(r.append(local,pair[1])["created"])
            self.assertEqual(r.existing_receipts(local,next_result["branchHead"]),{x["receiptId"]:x for x in pair})
            city=bundle[2]
            self.assertEqual(city["schemaVersion"],r.CITYWIDE_SCHEMA)
            self.assertEqual(city["projection"]["baselineDecisionId"],self.receipt["decisionId"])
            self.assertEqual(r.decode(r.encode(city)),city)
            third=r.append(local,city)
            self.assertEqual(third["receiptCount"],3)
            self.assertFalse(r.append(local,city)["created"])
            self.assertEqual(r.existing_receipts(local,third["branchHead"]),{x["receiptId"]:x for x in bundle[:3]})
            bench=bundle[3]
            self.assertEqual(bench["schemaVersion"],r.BENCHMARK_SCHEMA)
            self.assertEqual(r.decode(r.encode(bench)),bench)
            fourth=r.append(local,bench)
            self.assertEqual(fourth["receiptCount"],4)
            self.assertFalse(r.append(local,bench)["created"])
            self.assertEqual(r.existing_receipts(local,fourth["branchHead"]),{x["receiptId"]:x for x in bundle[:4]})
            f=bundle[4]
            self.assertEqual(f["schemaVersion"],r.FRONTIER_SCHEMA)
            self.assertEqual(r.decode(r.encode(f)),f)
            fifth=r.append(local,f)
            self.assertEqual(fifth["receiptCount"],5)
            self.assertFalse(r.append(local,f)["created"])
            self.assertEqual(r.existing_receipts(local,fifth["branchHead"]),{x["receiptId"]:x for x in bundle[:5]})
            trajectory=bundle[5]
            self.assertEqual(trajectory["schemaVersion"],r.CITY_TRAJECTORY_SCHEMA)
            self.assertEqual(trajectory["projection"]["frontierId"],f["decisionId"])
            self.assertEqual(r.decode(r.encode(trajectory)),trajectory)
            sixth=r.append(local,trajectory)
            self.assertEqual(sixth["receiptCount"],6)
            self.assertFalse(r.append(local,trajectory)["created"])
            self.assertEqual(r.existing_receipts(local,sixth["branchHead"]),{x["receiptId"]:x for x in bundle})

    def test_unexpected_branch_path_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);r.git(root,"init")
            (root/"unexpected.txt").write_text("not a receipt")
            r.git(root,"add","unexpected.txt")
            tree=r.git(root,"write-tree").decode().strip()
            with self.assertRaisesRegex(ValueError,"Unexpected receipt branch entry"):
                r.existing_receipts(root,tree)

if __name__=="__main__":unittest.main()
