import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, council, housing, mobility, prospective

class ProspectiveProtocol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = state.snapshot(state.ROOT, "2026-11-30")
        cls.members = [
            state.assessment_proposal(cls.snap, "realistic", 10000, 100, 5),
            mobility.proposal(cls.snap, mode="realistic", observations=100, on_time=71,
                target_basis_points=8500, budget_cents=10000, cost_per_attempt_cents=100, attempt_capacity=10),
            housing.proposal(cls.snap, mode="realistic", eligible_units=20, planning_capacity=15,
                servicing_capacity=8, construction_capacity=10, budget_cents=10000, support_per_unit_cents=1000),
        ]
        cls.portfolio = council.proposal(cls.snap, mode="realistic", envelope_cents=30000,
            members=[{"record": m, "alternativeId": "full_envelope"} for m in cls.members])

    def plan(self, start="2027-01-01", end="2028-01-01", portfolio=None):
        return prospective.protocol(self.snap, portfolio=self.portfolio if portfolio is None else portfolio, start=start, end=end)

    def test_separate_outcomes_and_no_actual_values(self):
        p = self.plan()["proposal"]
        rows = {r["metricId"]: r for r in p["metrics"]}
        expected = {"historical_cohort_assessments_completed": (5,5,0,0),
                    "on_time_timepoint_observations": (71,81,71,71),
                    "supported_cohort_completions": (0,8,0,0)}
        self.assertEqual(set(rows), set(expected))
        for name, (lo,hi,blo,bhi) in expected.items():
            row = rows[name]
            self.assertEqual(row["aiHalifaxConditional"], {"lower":lo,"upper":hi})
            self.assertEqual(row["noAdditionalProgramConditional"], {"lower":blo,"upper":bhi})
            self.assertIsNone(row["realHalifaxObserved"])
            self.assertIsNone(row["comparisonResult"])
            self.assertFalse(row["periodCompatibilityVerified"])
        self.assertEqual(rows["on_time_timepoint_observations"]["denominatorAssumption"],100)
        for key in ("actualObservationAdmissionEnabled","independentTimestampVerified","commonModelHorizonVerified","realWorldActionAllowed"):
            self.assertFalse(p[key])
        self.assertIsNone(p["actualPolicyEffect"])
        self.assertIsNone(p["selectedAlternative"])

    def test_dates_and_parent_forgery(self):
        for start,end in [("2026-11-30","2027-11-30"),("20270101","2028-01-01"),
                          ("2027-01-01","2027-01-02"),("2027-02-30","2028-02-28"),
                          ("2027-01-01","2029-01-01"),(None,"2028-01-01")]:
            with self.assertRaises(ValueError):
                self.plan(start,end)
        fake = copy.deepcopy(self.portfolio)
        fake["proposal"]["budgetCheck"]["actualFundingVerified"] = True
        fake["id"] = state.identity(fake["proposal"])
        with self.assertRaises(ValueError):
            self.plan(portfolio=fake)

    def test_persist_order_idempotence_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"city.sqlite"
            db = state.connect(path)
            try:
                state.append(db,"snapshot",self.snap)
                for m in self.members:
                    state.append(db,"proposal",m)
                plan = self.plan()
                with self.assertRaises(ValueError):
                    state.append(db,"proposal",plan)
                state.append(db,"proposal",self.portfolio)
                self.assertTrue(state.append(db,"proposal",plan)["created"])
                self.assertFalse(state.append(db,"proposal",plan)["created"])
                fake = copy.deepcopy(plan)
                fake["proposal"]["metrics"][0]["realHalifaxObserved"] = 0
                fake["id"] = state.identity(fake["proposal"])
                with self.assertRaises(ValueError):
                    state.append(db,"proposal",fake)
                self.assertEqual(state.check_history(db)["recordCount"],6)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db)["recordCount"],6)
            finally:
                db.close()
