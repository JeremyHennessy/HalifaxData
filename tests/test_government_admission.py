import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    s=importlib.util.spec_from_file_location(name,ROOT/"government"/(name+".py"))
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
admission=load("source_admission")
geo=load("geography")

class SourceAdmission(unittest.TestCase):
    def test_full_inventory_and_retained_restrictions(self):
        r=admission.inspect(ROOT)
        self.assertEqual(len(r["entries"]),143)
        self.assertEqual(r["pausedOriginalReferenceNotes"],8)
        self.assertEqual(r["distinctOriginalURLsWithPauseNotes"],6)
        self.assertEqual(r["exactHoldStatementReferences"],4)
        self.assertEqual(r["distinctExactHeldURLs"],2)
        self.assertEqual(r["distinctURLsWithEitherHistoricalRestriction"],7)
        e={v["id"]:v for v in r["entries"]}
        for rid in ("SI001","SI002","SI003"):
            self.assertEqual(len(e[rid]["retainedExactAccessHoldStatements"]),3)
        self.assertTrue(e["fiscal-document-01"]["retainedExactAccessHoldStatements"])
        self.assertTrue(e["SI014"]["retainedPauseNotes"])
        self.assertFalse(e["SI014"]["retainedExactAccessHoldStatements"])
        self.assertEqual(e["SI051"]["reviewStatus"],"unknown_history_requires_operational_review")
        self.assertTrue(all(not v["collectionAuthorized"] and not v["publicationAllowed"] and v["currentAccessibility"] is None for v in r["entries"]))
        self.assertEqual(r["sourceRequestsMade"],0)
    def test_map_cannot_remove_a_pause_or_change_stages(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for rel in [*admission.PINS,"government/source-map.json"]:
                (p/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,p/rel)
            path=p/"government/source-map.json";doc=json.loads(path.read_bytes())
            doc["mapping"][0]["availabilityNote"]=None;path.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError,"Pause note changed"):admission.inspect(p)
            shutil.copyfile(ROOT/"government/source-map.json",path);doc=json.loads(path.read_bytes())
            doc["mapping"][0]["coverageAtFrozenCheckpoint"]["reviewedSubset"]=True;path.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError,"Frozen stage changed"):admission.inspect(p)
    def test_reference_pin_cannot_be_rewritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);r="data/source-references/records.json";(p/r).parent.mkdir(parents=True)
            (p/r).write_bytes((ROOT/r).read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"Pinned evidence changed"):admission.inspect(p)

class DistrictStructure(unittest.TestCase):
    def fixture(self):
        # Synthetic, deliberately not Halifax geography.
        return {"type":"FeatureCollection","features":[{"type":"Feature","properties":{"district":i,"name":f"Synthetic {i}","private":"must not emit"},"geometry":{"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,0]]]}} for i in range(1,17)]}
    def runcheck(self,x):
        b=json.dumps(x).encode()
        return geo.district_structure(b,id_field="district",name_field="name",expected_sha256=hashlib.sha256(b).hexdigest())
    def test_valid_structure_does_not_admit(self):
        v=self.runcheck(self.fixture());self.assertEqual(v["districtFeatureCount"],16);self.assertEqual(v["totalVertices"],64)
        self.assertFalse(v["publicationAllowed"]);self.assertFalse(v["modelAdmissionAllowed"]);self.assertFalse(v["topologyValidated"])
        # Check actual input values rather than the generic synthetic-data disclaimer.
        report=json.dumps(v)
        self.assertNotIn('"private"',report)
        self.assertNotIn("must not emit",report)
        for feature in self.fixture()["features"]:
            self.assertNotIn(json.dumps(feature["properties"]["name"]),report)
        self.assertEqual(v["districtStatistics"],[
            {"districtNumberCandidate":i,"polygonCount":1,"vertexCount":4}
            for i in range(1,17)
        ])
        self.assertNotIn('"coordinates"',report)
    def test_invalid_identity_and_geometry(self):
        for mode in ("duplicate","missing","open","zero","nonfinite","invalid_type","crs"):
            d=self.fixture()
            if mode=="duplicate":d["features"][1]["properties"]["district"]=1
            if mode=="missing":d["features"].pop()
            if mode=="open":d["features"][0]["geometry"]["coordinates"][0][-1]=[2,2]
            if mode=="zero":d["features"][0]["geometry"]["coordinates"][0]=[[0,0],[1,1],[2,2],[0,0]]
            if mode=="nonfinite":d["features"][0]["geometry"]["coordinates"][0][1]=[float("inf"),0]
            if mode=="invalid_type":d["features"][0]["geometry"]["type"]="Point"
            if mode=="crs":d["crs"]={}
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.runcheck(d)
    def test_hash_mismatch(self):
        b=json.dumps(self.fixture()).encode()
        with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):geo.district_structure(b,id_field="district",name_field="name",expected_sha256="0"*64)
if __name__=="__main__":unittest.main()
