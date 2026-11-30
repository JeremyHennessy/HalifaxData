"""Independent invariants for offline city-state and scenario memo ledger."""
import copy
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("city_state",ROOT/"government"/"city_state.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class GovernmentStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current=m.snapshot(ROOT,"2026-11-30")
    def test_reproducibility_and_real_evidence(self):
        self.assertEqual(self.current,m.snapshot(ROOT,"2026-11-30"))
        s=self.current["state"]
        self.assertEqual(set(s["evidence"]),set(m.PINS))
        fiscal=[f for f in s["facts"] if f["collection"]=="municipal"]
        self.assertEqual(len(fiscal),11*23)
        self.assertEqual({f["periodLabel"] for f in fiscal},{f"{y}-{str(y+1)[-2:]}" for y in range(2013,2024)})
        self.assertTrue(all(f["currency"] is None and f["scale"] is None and not f["actualLedgerEligible"] for f in fiscal))
        source=json.loads((ROOT/"data/municipal/records.json").read_bytes())
        expected={(r["id"],k):v["rawValue"] for r in source["records"] if r["municipalityLabel"]=="HRM" and r["municipalityType"]=="Regional Municipality" for k,v in r["measures"].items()}
        self.assertEqual({(f["sourceRecordId"],f["measure"]):f["rawValue"] for f in fiscal},expected)
        self.assertEqual(len([f for f in s["facts"] if f["collection"]=="municipal-capital"]),9)
        self.assertEqual(len(s["districts"]),16)
        self.assertTrue(all(x["geometry"] is None and x["officialDistrictId"] is None for x in s["districts"]))
        self.assertIsNone(s["currentFinancialPosition"]);self.assertEqual(s["actualLedgerPostings"],[])
        self.assertEqual(s["actualLedgerBalances"],{k:None for k in m.PERIMETERS})
        self.assertTrue(all(f["currentStatusVerified"] is False for f in s["facts"]))
        self.assertEqual(len({f["id"] for f in s["facts"]}),len(s["facts"]))
    def test_conservative_temporal_cutoff(self):
        early=m.snapshot(ROOT,"2026-10-28")["state"]
        self.assertEqual(early["facts"],[])
        before=m.snapshot(ROOT,"2026-11-11")["state"]
        self.assertEqual(set(before["evidence"]),{"municipal","municipal-capital"})
        self.assertEqual(len(before["facts"]),262)
        self.assertEqual(len(before["excludedCollections"]),5)
        with self.assertRaises(ValueError):m.assessment_proposal(m.snapshot(ROOT,"2026-11-11"),"realistic",100,1,5)
    def test_evidence_pin_cannot_be_overridden_by_rehashed_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/"data"/"hrm-facilities";folder.mkdir(parents=True)
            data=(ROOT/"data/hrm-facilities/records.json").read_bytes()+b" "
            review=json.loads((ROOT/"data/hrm-facilities/publication-review.json").read_bytes());review["bundleSha256"]=m.digest(data)
            (folder/"records.json").write_bytes(data);(folder/"publication-review.json").write_text(json.dumps(review))
            with self.assertRaisesRegex(ValueError,"identity mismatch"):m.admitted(Path(tmp),"hrm-facilities")
    def test_alternatives_are_balanced_independent_and_blocked(self):
        p=m.assessment_proposal(self.current,"realistic",25_000_000,500_000,60)["proposal"]
        self.assertEqual([a["completed"] for a in p["alternatives"]],[0,25,50])
        self.assertEqual([a["remainingHistoricalCohort"] for a in p["alternatives"]],[96,71,46])
        self.assertEqual(p["decision"]["status"],"blocked_pending_review")
        self.assertIsNone(p["selectedAlternative"]);self.assertFalse(p["realWorldActionAllowed"])
        self.assertEqual(p["actualLedgerPostings"],[])
        for a in p["alternatives"]:
            self.assertEqual(a["allocationCents"]+a["unallocatedCents"],a["assumedEnvelopeCents"])
            self.assertEqual(a["ledger"]["perimeter"],"hrm")
        q=m.assessment_proposal(self.current,"integrated",25_000_000,500_000,60)["proposal"]
        self.assertEqual(q["alternatives"],p["alternatives"])
        self.assertEqual(q["decision"]["status"],"blocked_pending_review")
    def test_inputs_and_ledger_tampering(self):
        for b,c,k in [(-1,1,1),(10,0,1),(10,1,True),(10,1,-1),(m.MAX_CENTS+1,1,1)]:
            with self.assertRaises(ValueError):m.assessment_proposal(self.current,"realistic",b,c,k)
        a=m.assessment_proposal(self.current,"realistic",100,10,3)["proposal"]["alternatives"][-1]
        for field,value in [("perimeter","nova-scotia"),("world","real"),("currency","USD")]:
            mutated=copy.deepcopy(a);mutated["ledger"][field]=value
            with self.assertRaises(ValueError):m.verify_alternative(mutated,96,10)
        a["ledger"]["entries"][0]["cents"]+=1
        with self.assertRaises(ValueError):m.verify_alternative(a,96,10)
    def test_persistent_atomic_idempotent_chain_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"government.sqlite";db=m.connect(p)
            proposal=m.assessment_proposal(self.current,"realistic",25_000_000,500_000,60)
            with self.assertRaises(ValueError):m.append(db,"proposal",proposal)
            self.assertEqual(m.check_history(db)["recordCount"],0)
            self.assertTrue(m.append(db,"snapshot",self.current)["created"])
            self.assertFalse(m.append(db,"snapshot",self.current)["created"])
            self.assertTrue(m.append(db,"proposal",proposal)["created"])
            self.assertFalse(m.append(db,"proposal",proposal)["created"])
            report=m.check_history(db);self.assertEqual(report["recordCount"],2)
            with self.assertRaises(sqlite3.IntegrityError):db.execute("DELETE FROM records")
            with self.assertRaises(sqlite3.IntegrityError):db.execute("UPDATE records SET body='{}'")
            fake=copy.deepcopy(proposal);fake["proposal"]["decision"]["status"]="approved";fake["id"]=m.identity(fake["proposal"])
            with self.assertRaises(ValueError):m.append(db,"proposal",fake)
            forged=copy.deepcopy(self.current);forged["state"]["facts"][0]["rawValue"]="123";forged["id"]=m.identity(forged["state"])
            with self.assertRaises(ValueError):m.append(db,"snapshot",forged)
            self.assertEqual(m.check_history(db),report);db.close()
            db=m.connect(p);self.assertEqual(m.check_history(db),report);db.close()
    def test_rehashed_fabricated_snapshot_fails_evidence_replay(self):
        # Simulate a privileged writer rebuilding a self-consistent event hash.
        # Ordinary integrity-only checks would accept this altered observation.
        with tempfile.TemporaryDirectory() as tmp:
            db=m.connect(Path(tmp)/"state.sqlite")
            try:
                fake=copy.deepcopy(self.current)
                fake["state"]["facts"][0]["rawValue"]="fabricated"
                fake["id"]=m.identity(fake["state"])
                stored="2026-11-30T00:00:00+00:00"
                event=m.identity({"seq":1,"kind":"snapshot","id":fake["id"],"body":fake,"prior":None,"storedAt":stored})
                db.execute("INSERT INTO records VALUES(?,?,?,?,?,?,?)",(1,"snapshot",fake["id"],m.canonical(fake).decode(),None,event,stored))
                with self.assertRaisesRegex(ValueError,"Stored snapshot cannot reproduce"):
                    m.check_history(db)
                with self.assertRaisesRegex(ValueError,"Stored snapshot cannot reproduce"):
                    m.append(db,"snapshot",self.current)
                self.assertEqual(db.execute("SELECT COUNT(*) FROM records").fetchone()[0],1)
            finally:db.close()
    def test_snapshot_perimeters_are_exact(self):
        for balances in ({},{"hrm":None},{"hrm":None,"halifax-water":None,"nova-scotia":None,"canada":None,"merged":None}):
            fake=copy.deepcopy(self.current)
            fake["state"]["actualLedgerBalances"]=balances
            fake["id"]=m.identity(fake["state"])
            with self.assertRaisesRegex(ValueError,"accounting perimeters"):
                m.verify_snapshot(fake)
    def test_tamper_chain_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=m.connect(Path(tmp)/"state.sqlite")
            m.append(db,"snapshot",self.current)
            db.execute("DROP TRIGGER records_no_update")
            db.execute("UPDATE records SET event_hash='bad'")
            with self.assertRaisesRegex(ValueError,"event hash"):m.check_history(db)
            db.close()

if __name__=="__main__":unittest.main()
