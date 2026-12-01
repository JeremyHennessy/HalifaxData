import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, council, deliberation as d

class SimulatedDeliberation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap = state.snapshot(state.ROOT, "2026-11-30")
        cls.member = state.assessment_proposal(cls.snap, "realistic", 10000, 100, 5)
    def portfolio(self, cap=10000):
        return council.proposal(self.snap, mode="realistic", envelope_cents=cap,
                                members=[{"record": self.member, "alternativeId": "full_envelope"}])
    def review(self, cap=10000, opinions=None):
        return d.review(self.snap, portfolio=self.portfolio(cap),
                        opinions={r: "no_concern_assumed" for r in d.ROLES} if opinions is None else opinions)
    def ballot(self, votes, review=None):
        return d.ballot(self.snap, review_record=self.review() if review is None else review, votes=votes)
    def test_fictional_vote_never_approves_actual_action(self):
        p = self.ballot(["yes", "yes", "yes", "abstain", "absent"])["proposal"]
        self.assertTrue(p["simulation"]["recommendedForSimulationOnly"])
        self.assertEqual(p["simulation"]["required"], 3)
        self.assertEqual(p["simulation"]["present"], 4)
        self.assertEqual(p["independentReview"], {r: "not_completed" for r in d.ROLES})
        self.assertIsNone(p["selectedAlternative"])
        self.assertFalse(p["realWorldActionAllowed"])
        self.assertEqual(p["actualLedgerPostings"], [])
        self.assertEqual(p["decision"]["status"], "blocked_pending_actual_review_and_authority")
    def test_no_quorum_or_majority_and_review_or_budget_blocks(self):
        for votes in (["yes", "yes", "absent", "absent", "absent"],
                      ["yes", "yes", "no", "no", "abstain"],
                      ["yes", "yes", "no", "abstain"]):
            self.assertFalse(self.ballot(votes)["proposal"]["simulation"]["recommendedForSimulationOnly"])
        yes = ["yes"] * 5
        for rv in (self.review(cap=9999),
                   self.review(opinions={r: "not_reviewed" for r in d.ROLES}),
                   self.review(opinions={r: "concern_assumed" for r in d.ROLES})):
            self.assertFalse(self.ballot(yes, rv)["proposal"]["simulation"]["recommendedForSimulationOnly"])
    def test_bad_inputs_and_rehashed_parent(self):
        for votes in (["yes"], ["yes", "yes", "maybe"], "yes"):
            with self.assertRaises(ValueError):
                self.ballot(votes)
        with self.assertRaises(ValueError):
            self.review(opinions={"legal": "no_concern_assumed"})
        p = self.review()
        p["proposal"]["simulation"]["fictionalReviewClear"] = False
        p["id"] = state.identity(p["proposal"])
        with self.assertRaises(ValueError):
            self.ballot(["yes"]*3, p)
    def test_private_order_reopen_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"city.sqlite"
            db = state.connect(path)
            try:
                state.append(db, "snapshot", self.snap)
                state.append(db, "proposal", self.member)
                rv = self.review()
                ballot = self.ballot(["yes"]*3, rv)
                with self.assertRaises(ValueError):
                    state.append(db, "proposal", rv)
                state.append(db, "proposal", self.portfolio())
                with self.assertRaises(ValueError):
                    state.append(db, "proposal", ballot)
                state.append(db, "proposal", rv)
                state.append(db, "proposal", ballot)
                self.assertFalse(state.append(db, "proposal", ballot)["created"])
                altered = copy.deepcopy(ballot)
                altered["proposal"]["realWorldActionAllowed"] = True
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
