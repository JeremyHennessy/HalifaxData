import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, budget_approval_context as c

class BudgetApprovalContext(unittest.TestCase):
    def test_reported_budget_not_actual_accounts(self):
        p=c.public_projection()["record"]["proposal"]
        self.assertEqual([f["displayedValue"] for f in p["facts"]],["1.45","316.7","9.5","14","3"])
        self.assertEqual(p["stage"],"original_approval_as_reported")
        self.assertIsNone(p["currentAmendedBudget"])
        self.assertIsNone(p["actualExpenditure"])
        self.assertIsNone(p["currentFinancialPosition"])
        self.assertIsNone(p["currencyCode"])
        self.assertFalse(p["exactLegalResolutionVerified"])
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertEqual(p["actualLedgerPostings"],[])
        with self.assertRaises(ValueError):c.extension(state.snapshot(state.ROOT,"2026-12-01"))

    def test_replay_rejects_changed_fact(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                a=c.execute(db,"2026-12-02")
                self.assertTrue(a["created"])
                self.assertFalse(c.execute(db,"2026-12-02")["created"])
                bad=copy.deepcopy(a["record"])
                bad["proposal"]["facts"][0]["displayedValue"]="1.46"
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),a["history"])
            finally:db.close()
