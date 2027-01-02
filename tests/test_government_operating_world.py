import copy
from pathlib import Path
import tempfile
import unittest
from government import city_state as state, operating_world as world, operating_agenda, census_housing_hold

class IncrementalGovernment(unittest.TestCase):
    def test_reopen_advance_and_exact_idempotence(self):
        cfg=world.registered_config();cutoff=cfg["coreProfile"]["cutoff"]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"world.sqlite"
            db=state.connect(path)
            try:
                with self.assertRaisesRegex(ValueError,"contiguous"):world.execute(db,cfg,cutoff,2)
                x=world.execute(db,cfg,cutoff,1)
                self.assertTrue(x["created"])
                self.assertEqual(x["history"]["recordCount"],3)
            finally:db.close()
            db=state.connect(path)
            try:
                y=world.execute(db,cfg,cutoff,2)
                self.assertTrue(y["created"]);self.assertEqual(y["history"]["recordCount"],4)
                a,b=x["record"]["proposal"],y["record"]["proposal"]
                self.assertEqual(b["priorPeriodId"],x["record"]["id"])
                self.assertEqual(b["priorClosingState"],a["closingState"])
                self.assertEqual(b["window"]["startInclusive"],a["window"]["endExclusive"])
                self.assertEqual(b["openingState"]["core"]["housingEligible"],a["closingState"]["core"]["housingEligible"]+cfg["transitionProfile"]["annualHousingEntrants"])
                self.assertEqual(b["agendaId"],a["agendaId"])
                self.assertEqual(b["censusHoldJournalHead"],census_housing_hold.HEAD)
                self.assertIsNone(b["actualOutcomes"]);self.assertFalse(b["empiricalModelValidated"])
                self.assertTrue(b["decision"]["simulatedDecisionAdopted"])
                self.assertEqual(b["actualLedgerPostings"],[])
                self.assertEqual(sum(j["cents"] for j in b["simulatedLedger"]),b["simulatedBudget"]["allocatedCents"])
                self.assertEqual(b["alternatives"]["weighted"]["portfoliosEvaluated"],59049)
                self.assertEqual(b["alternatives"]["no_program"]["selection"]["allocatedCents"],0)
                z=world.execute(db,cfg,cutoff,2)
                self.assertFalse(z["created"]);self.assertEqual(z["record"],y["record"])
                self.assertEqual(z["history"],y["history"])
                forged=copy.deepcopy(y["record"]);forged["proposal"]["closingState"]["core"]["housingEligible"]+=1
                forged["id"]=state.identity(forged["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",forged)
                self.assertEqual(state.check_history(db),y["history"])
            finally:db.close()

    def test_unknown_parent_and_agenda_and_chronology(self):
        cfg=world.registered_config();cutoff=cfg["coreProfile"]["cutoff"]
        base,agenda=operating_agenda.at_cutoff(state.ROOT,cutoff)
        a=agenda["proposal"]["assumptions"]
        x=world.evaluate(base,config=cfg,agenda_assumptions=a,include_census_hold=True,period=1,previous_id=None,previous_closing=None)
        with self.assertRaisesRegex(ValueError,"agenda"):world.require_prior_records(x["proposal"],{})
        world.require_prior_records(x["proposal"],{agenda["id"]:agenda})
        y=world.evaluate(base,config=cfg,agenda_assumptions=a,include_census_hold=True,period=2,previous_id="f"*64,previous_closing=x["proposal"]["closingState"])
        with self.assertRaisesRegex(ValueError,"predecessor"):world.require_prior_records(y["proposal"],{agenda["id"]:agenda,x["id"]:x})
        old=state.snapshot(state.ROOT,"2026-11-30")
        with self.assertRaisesRegex(ValueError,"Evidence must precede"):world.evaluate(old,config=cfg,agenda_assumptions=a,include_census_hold=False,period=1,previous_id=None,previous_closing=None)

    def test_selected_world_uses_prior_and_conserves(self):
        cfg=world.registered_config();base,agenda=operating_agenda.at_cutoff(state.ROOT,cfg["coreProfile"]["cutoff"])
        x=world.evaluate(base,config=cfg,agenda_assumptions=agenda["proposal"]["assumptions"],include_census_hold=True,period=1,previous_id=None,previous_closing=None)
        p=x["proposal"]
        self.assertEqual(p["actualLedgerBalances"],{k:None for k in state.PERIMETERS})
        self.assertFalse(p["realWorldActionAllowed"]);self.assertFalse(p["publicationAllowed"])
        self.assertEqual(p["closingState"]["core"]["housingEligible"],p["openingState"]["core"]["housingEligible"]-p["programs"]["planning"]["completed"])
        self.assertEqual(p["simulatedBudget"]["annualEnvelopeCents"],p["simulatedBudget"]["reservedCents"]+p["simulatedBudget"]["unassignedCents"])
        self.assertEqual(p["simulatedBudget"]["reservedCents"],p["simulatedBudget"]["allocatedCents"]+p["simulatedBudget"]["unallocatedReservedCents"])
