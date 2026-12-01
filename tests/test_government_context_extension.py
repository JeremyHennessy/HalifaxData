import copy
import json
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, context_extension as context

ROOT=Path(__file__).resolve().parents[1]

class SupplementalContext(unittest.TestCase):
    def test_actual_evidence_and_perimeters(self):
        base=state.snapshot(ROOT,"2026-11-30")
        x=context.extension(base,root=ROOT)
        p=x["proposal"];facts=p["facts"]
        self.assertEqual(len(facts),67)
        self.assertEqual(set(p["evidence"]),set(context.PINS))
        self.assertEqual({k:sum(f["perimeter"]==k for f in facts) for k in state.PERIMETERS},
                         {"hrm":34,"halifax-water":24,"nova-scotia":9,"canada":0})
        self.assertEqual(p["actualLedgerBalances"],{k:None for k in state.PERIMETERS})
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertTrue(all(not f["actualLedgerEligible"] and not f["currentStatusVerified"] for f in facts))
        self.assertEqual(len({f["id"] for f in facts}),67)
        self.assertFalse({f["id"] for f in facts}&{f["id"] for f in base["state"]["facts"]})
        water=[f for f in facts if f["collection"]=="water-projects"]
        self.assertEqual(sum(f["value"] is None for f in water),6)
        self.assertEqual(sum(f["measure"]=="under_budget_as_reported" and f["value"]==0 for f in water),1)
        source=json.loads((ROOT/"data/water-projects/records.json").read_bytes())
        byid={f["id"]:f for f in water}
        for row in source["records"]:
            f=byid["water-projects:"+row["id"]+":cumulative_project_expenditure"]
            self.assertEqual(f["value"],row["cumulativeAmountSpent"]["value"])
            self.assertEqual(f["observationDate"],"2024-03-31")
            self.assertIsNone(f["currencyCode"]);self.assertEqual(f["currencyContextAsReported"],"CAD")
        audit=[f for f in facts if f["collection"]=="hrm-audits"]
        self.assertEqual(sum(f["value"]=="Incomplete" for f in audit),18)
        self.assertTrue(all(f["observationDate"] is None for f in audit))
        housing=[f for f in facts if f["collection"]=="housing-audit"]
        self.assertEqual(sum(f["observationDate"]=="2025-10-10" for f in housing),4)
        self.assertEqual([f["value"] for f in facts if f["collection"]=="hrm-audit-context"],[70,80])
        self.assertEqual(x,context.extension(base,root=ROOT))
        self.assertEqual(base,state.snapshot(ROOT,"2026-11-30"))

    def test_temporal_admission(self):
        for day,count,available in [("2026-10-28",0,0),("2026-10-29",33,3),
                                    ("2026-11-11",33,3),("2026-11-12",67,5)]:
            with self.subTest(day=day):
                p=context.extension(state.snapshot(ROOT,day))["proposal"]
                self.assertEqual(len(p["facts"]),count);self.assertEqual(len(p["evidence"]),available)
                self.assertTrue(all(f["availableFrom"]<=day for f in p["facts"]))

    def test_tampering_and_forged_snapshot_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)/"data/water-projects";dst.mkdir(parents=True)
            original=ROOT/"data/water-projects"
            raw=(original/"records.json").read_bytes()+b" "
            review=json.loads((original/"publication-review.json").read_bytes())
            review["bundleSha256"]=state.digest(raw)
            (dst/"records.json").write_bytes(raw)
            (dst/"publication-review.json").write_text(json.dumps(review))
            with self.assertRaisesRegex(ValueError,"Exact accepted projection"):
                context.admit(Path(tmp),"water-projects")
        base=state.snapshot(ROOT,"2026-11-30")
        base["state"]["facts"][0]["rawValue"]="fabricated"
        base["id"]=state.identity(base["state"])
        with self.assertRaisesRegex(ValueError,"Base snapshot cannot be reproduced"):
            context.extension(base)

    def test_persistent_context_replay_and_old_history(self):
        base=state.snapshot(ROOT,"2026-11-30")
        proposal=state.assessment_proposal(base,"realistic",100,10,2)
        x=context.extension(base)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"simulation.sqlite"
            db=state.connect(path)
            try:
                with self.assertRaises(ValueError):state.append(db,"proposal",x)
                state.append(db,"snapshot",base)
                state.append(db,"proposal",proposal)
                prior=state.check_history(db)
                state.append(db,"proposal",x)
                after=state.check_history(db)
                self.assertEqual(after["records"][:2],prior["records"])
                self.assertEqual(after["recordCount"],3)
                self.assertFalse(state.append(db,"proposal",x)["created"])
                forged=copy.deepcopy(x)
                forged["proposal"]["facts"][0]["perimeter"]="hrm"
                forged["id"]=state.identity(forged["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",forged)
                self.assertEqual(state.check_history(db),after)
            finally:db.close()
            db=state.connect(path)
            try:self.assertEqual(state.check_history(db),after)
            finally:db.close()

if __name__=="__main__":unittest.main()
