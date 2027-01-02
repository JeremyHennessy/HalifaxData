import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, council, housing, mobility

class CouncilPortfolio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = state.snapshot(state.ROOT, "2026-11-30")
        cls.facility = state.assessment_proposal(cls.snap, "realistic", 10000, 100, 5)
        cls.transit = mobility.proposal(cls.snap, mode="realistic", observations=100, on_time=71,
            target_basis_points=8500, budget_cents=10000, cost_per_attempt_cents=100, attempt_capacity=5)
        cls.housing = housing.proposal(cls.snap, mode="realistic", eligible_units=100,
            planning_capacity=80, servicing_capacity=60, construction_capacity=70,
            budget_cents=10000, support_per_unit_cents=100)
    def members(self):
        return [{"record": r, "alternativeId": "full_envelope"} for r in
                (self.facility, self.transit, self.housing)]
    def make(self, cap=30000, members=None):
        return council.proposal(self.snap, mode="realistic", envelope_cents=cap,
                                members=self.members() if members is None else members)
    def test_shared_cap_and_separate_outcomes(self):
        p = self.make(29999)["proposal"]
        b = p["budgetCheck"]
        self.assertEqual(b["requestedDepartmentEnvelopesCents"], 30000)
        self.assertEqual(b["conditionalAllocationCents"], 7000)
        self.assertEqual(b["envelopeShortfallCents"], 1)
        self.assertFalse(b["fitsAssumedEnvelope"])
        self.assertEqual(p["decision"]["status"], "blocked_shared_envelope")
        self.assertIsNone(p["jointServiceOutcome"])
        self.assertIsNone(p["realHalifax"]["currentFinancialPosition"])
        q = self.make()["proposal"]
        self.assertTrue(q["budgetCheck"]["fitsAssumedEnvelope"])
        self.assertEqual(q["decision"]["status"], "blocked_pending_review")
        self.assertFalse(q["realWorldActionAllowed"])
        self.assertEqual(q["actualLedgerPostings"], [])
        self.assertIsNone(q["selectedAlternative"])
        self.assertEqual(self.make(), self.make(members=list(reversed(self.members()))))
    def test_no_additional_program(self):
        m = self.members()
        m[0]["alternativeId"] = "no_additional_work"
        m[1]["alternativeId"] = "no_additional_work"
        m[2]["alternativeId"] = "no_additional_program"
        p = self.make(0, m)["proposal"]
        self.assertTrue(p["budgetCheck"]["fitsAssumedEnvelope"])
        self.assertEqual(p["budgetCheck"]["conditionalAllocationCents"], 0)
        self.assertEqual(p["budgetCheck"]["remainingUnassignedCents"], 0)
    def test_reject_duplicates_and_forgery(self):
        with self.assertRaises(ValueError):
            self.make(members=[self.members()[0]]*2)
        m = copy.deepcopy(self.members())
        m[0]["record"]["proposal"]["alternatives"][2]["allocationCents"] = 0
        m[0]["record"]["id"] = state.identity(m[0]["record"]["proposal"])
        with self.assertRaises(ValueError):
            self.make(members=m)
        m = self.members()
        m[0]["alternativeId"] = "nonexistent"
        with self.assertRaises(ValueError):
            self.make(members=m)
        with self.assertRaises(ValueError):
            council.proposal(self.snap, mode="integrated", envelope_cents=30000, members=self.members())
        with self.assertRaises(ValueError):
            self.make(members=[{"record": self.make(), "alternativeId": "full_envelope"}])
    def test_persistent_prior_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"city.sqlite"
            db = state.connect(path)
            try:
                state.append(db, "snapshot", self.snap)
                obj = self.make()
                with self.assertRaises(ValueError):
                    state.append(db, "proposal", obj)
                for member in self.members():
                    state.append(db, "proposal", member["record"])
                self.assertTrue(state.append(db, "proposal", obj)["created"])
                self.assertFalse(state.append(db, "proposal", obj)["created"])
                altered = copy.deepcopy(obj)
                altered["proposal"]["decision"]["status"] = "adopted"
                altered["id"] = state.identity(altered["proposal"])
                with self.assertRaises(ValueError):
                    state.append(db, "proposal", altered)
                self.assertEqual(state.check_history(db)["recordCount"], 5)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db)["recordCount"], 5)
            finally:
                db.close()
