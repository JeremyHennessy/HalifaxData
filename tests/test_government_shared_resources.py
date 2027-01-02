import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, council, housing, mobility, prospective, shared_resources as res

class SharedResources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = state.snapshot(state.ROOT, "2026-11-30")
        cls.members = [
            state.assessment_proposal(cls.snap, "realistic", 10000, 100, 5),
            mobility.proposal(cls.snap, mode="realistic", observations=100, on_time=71,
                target_basis_points=8500, budget_cents=10000, cost_per_attempt_cents=100, attempt_capacity=10),
            housing.proposal(cls.snap, mode="realistic", eligible_units=20, planning_capacity=15,
                servicing_capacity=8, construction_capacity=10, budget_cents=10000, support_per_unit_cents=1000)]
        cls.portfolio = council.proposal(cls.snap, mode="realistic", envelope_cents=30000,
            members=[{"record": m, "alternativeId": "full_envelope"} for m in cls.members])
        cls.protocol = prospective.protocol(cls.snap, portfolio=cls.portfolio, start="2027-01-01", end="2028-01-01")
        cls.departments = [m["proposal"]["authorityId"] for m in cls.members]

    def inputs(self):
        return ({k: 100 for k in res.POOLS}, {d: {k: 20 for k in res.POOLS} for d in self.departments})

    def make(self, caps, demands, protocol=None):
        return res.diagnostic(self.snap, protocol=self.protocol if protocol is None else protocol,
            capacities=caps, demands=demands)

    def test_capacity_shortfall_and_unknown_not_zero(self):
        caps, ds = self.inputs()
        ds[self.departments[0]]["shared_staff_hours"] = 110
        ds[self.departments[1]]["shared_staff_hours"] = None
        caps["shared_equipment_hours"] = None
        p = self.make(caps, ds)["proposal"]
        rows = {r["poolId"]: r for r in p["poolChecks"]}
        staff = rows["shared_staff_hours"]
        self.assertEqual(staff["knownAssumedDemandLowerBound"], 130)
        self.assertEqual(staff["minimumAssumedShortfall"], 30)
        self.assertIsNone(staff["exactAssumedDemand"])
        self.assertIsNone(staff["exactAssumedSpareCapacity"])
        self.assertEqual(staff["status"], "assumed_shortfall")
        self.assertEqual(rows["shared_equipment_hours"]["status"], "unknown")
        self.assertEqual(rows["shared_servicing_review_slots"]["exactAssumedSpareCapacity"], 40)
        self.assertEqual(p["assumedPoolStatus"], "assumed_shortfall")
        self.assertIsNone(p["jointServiceFeasibility"])
        self.assertFalse(p["commonModelHorizonVerified"])
        self.assertFalse(p["realWorldActionAllowed"])

    def test_unknown_and_complete_cases(self):
        caps, ds = self.inputs()
        p = self.make(caps, ds)["proposal"]
        self.assertEqual(p["assumedPoolStatus"], "fits_assumed_pools")
        self.assertIsNone(p["actualResourceCapacity"])
        self.assertIsNone(p["selectedAlternative"])
        ds[self.departments[0]]["shared_staff_hours"] = None
        self.assertEqual(self.make(caps, ds)["proposal"]["assumedPoolStatus"], "unknown")
        caps["shared_staff_hours"] = 0
        self.assertEqual(self.make(caps, ds)["proposal"]["assumedPoolStatus"], "assumed_shortfall")

    def test_malformed_and_forged_inputs(self):
        caps, ds = self.inputs()
        for val in (-1, True, 1.5, res.MAX_QUANTITY+1):
            bad = dict(caps, shared_staff_hours=val)
            with self.assertRaises(ValueError):
                self.make(bad, ds)
        bad = copy.deepcopy(ds)
        del bad[self.departments[0]]["shared_staff_hours"]
        with self.assertRaises(ValueError):
            self.make(caps, bad)
        bad = dict(ds, external={"shared_staff_hours": 0})
        with self.assertRaises(ValueError):
            self.make(caps, bad)
        fake = copy.deepcopy(self.protocol)
        fake["proposal"]["commonModelHorizonVerified"] = True
        fake["id"] = state.identity(fake["proposal"])
        with self.assertRaises(ValueError):
            self.make(caps, ds, fake)

    def test_replay_and_prior_requirement(self):
        caps, ds = self.inputs()
        record = self.make(caps, ds)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"city.sqlite"
            db = state.connect(path)
            try:
                state.append(db,"snapshot",self.snap)
                for m in self.members:
                    state.append(db,"proposal",m)
                state.append(db,"proposal",self.portfolio)
                with self.assertRaises(ValueError):
                    state.append(db,"proposal",record)
                state.append(db,"proposal",self.protocol)
                self.assertTrue(state.append(db,"proposal",record)["created"])
                self.assertFalse(state.append(db,"proposal",record)["created"])
                fake = copy.deepcopy(record)
                fake["proposal"]["jointServiceFeasibility"] = True
                fake["id"] = state.identity(fake["proposal"])
                with self.assertRaises(ValueError):
                    state.append(db,"proposal",fake)
                self.assertEqual(state.check_history(db)["recordCount"],7)
            finally:
                db.close()
            db = state.connect(path)
            try:
                self.assertEqual(state.check_history(db)["recordCount"],7)
            finally:
                db.close()
