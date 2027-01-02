import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, housing

class HousingCapacity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = state.snapshot(state.ROOT, "2026-11-30")

    def make(self, **changes):
        args = dict(mode="realistic", eligible_units=100, planning_capacity=80,
                    servicing_capacity=60, construction_capacity=70,
                    budget_cents=10001, support_per_unit_cents=100)
        args.update(changes)
        return housing.proposal(self.snap, **args)

    def test_capacity_and_conservation(self):
        a = self.make()["proposal"]["alternatives"]
        self.assertEqual([x["conditionalSupportedCompletionUpper"] for x in a], [0, 50, 60])
        self.assertEqual(a[2]["bindingConstraints"], ["servicing"])
        self.assertEqual(a[2]["unallocatedCents"], 4001)
        for x in a:
            self.assertEqual(x["conditionalSupportedCompletionLower"], 0)
            self.assertEqual(x["hypotheticalReservationCents"] + x["unallocatedCents"], x["assumedEnvelopeCents"])
            balances = {}
            for j in x["ledger"]["entries"]:
                balances[j["debit"]] = balances.get(j["debit"], 0) + j["cents"]
                balances[j["credit"]] = balances.get(j["credit"], 0) - j["cents"]
            self.assertEqual(sum(balances.values()), 0)
            self.assertEqual(balances.get("available_capacity", 0), x["unallocatedCents"])

    def test_each_stage_and_ties(self):
        for stage in ("eligible_units", "planning_capacity", "servicing_capacity", "construction_capacity"):
            with self.subTest(stage=stage):
                self.assertEqual(self.make(**{stage: 0})["proposal"]["alternatives"][2]["conditionalSupportedCompletionUpper"], 0)
        a = self.make(planning_capacity=40, servicing_capacity=40)["proposal"]["alternatives"][2]
        self.assertEqual(a["bindingConstraints"], ["planning", "servicing"])

    def test_invalid_and_unknown(self):
        for args in ({"budget_cents": -1}, {"support_per_unit_cents": 0}, {"eligible_units": True},
                     {"construction_capacity": 1.5}, {"mode": "actual"}, {"servicing_capacity": 1000001}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.make(**args)
        p = self.make(mode="integrated")["proposal"]
        self.assertFalse(p["realWorldActionAllowed"])
        self.assertEqual(p["actualLedgerPostings"], [])
        self.assertIsNone(p["historicalContext"]["currentHousingNeed"])
        self.assertIsNone(p["selectedAlternative"])
        self.assertEqual(p["alternatives"], self.make()["proposal"]["alternatives"])

    def test_replay_and_tamper_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = state.connect(Path(tmp) / "city.sqlite")
            try:
                obj = self.make()
                state.append(db, "snapshot", self.snap)
                self.assertTrue(state.append(db, "proposal", obj)["created"])
                self.assertFalse(state.append(db, "proposal", obj)["created"])
                altered = copy.deepcopy(obj)
                altered["proposal"]["alternatives"][2]["actualAffordableUnits"] = 60
                altered["id"] = state.identity(altered["proposal"])
                with self.assertRaises(ValueError):
                    state.append(db, "proposal", altered)
                self.assertEqual(state.check_history(db)["recordCount"], 2)
            finally:
                db.close()

if __name__ == "__main__":
    unittest.main()
