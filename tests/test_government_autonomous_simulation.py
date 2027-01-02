import copy
from fractions import Fraction
from itertools import product
from pathlib import Path
import tempfile
import unittest
from government import autonomous_simulation as a, city_state as state

class AutonomousSimulationTests(unittest.TestCase):
    def test_default_experiment_deterministic_and_independent_exhaustive_oracle(self):
        p=a.profile()
        records=a.prepare(p)
        self.assertEqual(len(records),8)
        obj=records[-1][1];r=obj["proposal"]
        self.assertEqual(a.prepare(p)[-1][1],obj)
        self.assertEqual(r["automaticChecks"]["portfoliosEvaluated"],27)
        self.assertTrue(r["decision"]["simulatedDecisionAdopted"])
        self.assertFalse(r["decision"]["routineHumanReviewRequired"])
        self.assertEqual(r["decision"]["status"],"simulated_implemented")
        # Independent enumeration of known fixture arithmetic, not the engine's rank function.
        oracle=[]
        for f,t,h in product(range(3),repeat=3):
            reserve=(0,50000000,100000000)[f]+(0,30000000,60000000)[t]+(0,40000000,80000000)[h]
            if reserve<=180000000:
                score=(Fraction((0,50,60)[f],96)+Fraction((0,240,480)[t],1500)+Fraction((0,15,30)[h],100))/3
                oracle.append((score,f,t,h))
        self.assertEqual(max(oracle)[1:],(1,2,1))
        self.assertEqual(r["automaticChecks"]["eligiblePortfolios"],len(oracle))
        self.assertEqual(r["simulationSelection"],{"hrm-facilities":"half_envelope","hrm-transit":"full_envelope","hrm-planning":"half_envelope"})
        self.assertEqual(r["simulatedOutcomes"]["assessmentsCompleted"],50)
        self.assertEqual(r["simulatedOutcomes"]["transitCorrectedObservations"],480)
        self.assertEqual(r["simulatedOutcomes"]["supportedHousingCompletions"],15)
        self.assertEqual(r["simulatedBudget"]["reservedCents"],150000000)
        self.assertEqual(r["simulatedBudget"]["unassignedCents"],30000000)
        self.assertEqual(sum(j["cents"] for j in r["simulatedLedger"]),r["simulatedBudget"]["allocatedCents"])
        self.assertIsNone(r["actualOutcomes"]);self.assertEqual(r["actualLedgerPostings"],[])
        self.assertFalse(r["realWorldActionAllowed"]);self.assertFalse(r["empiricalModelValidated"])
        self.assertFalse(r["automaticChecks"]["independentExternalReviewClaimed"])

    def test_unknown_resource_defers_and_zero_budget_selects_baseline(self):
        p=a.profile();p["resourceCapacities"]["shared_staff_hours"]=None
        r=a.prepare(p)[-1][1]["proposal"]
        self.assertEqual(r["decision"]["status"],"simulated_deferred")
        self.assertIsNone(r["simulationSelection"]);self.assertIsNone(r["simulatedOutcomes"])
        self.assertEqual(r["simulatedLedger"],[]);self.assertEqual(r["automaticChecks"]["eligiblePortfolios"],0)
        p=a.profile();p["sharedEnvelopeCents"]=0
        r=a.prepare(p)[-1][1]["proposal"]
        self.assertTrue(r["decision"]["simulatedDecisionAdopted"])
        self.assertEqual(r["simulatedBudget"]["allocatedCents"],0)
        self.assertEqual(r["simulationSelection"],r["noAdditionalProgramComparator"]["alternativeIds"])

    def test_resource_limits_unknown_coefficients_and_profile_rejection(self):
        p=a.profile();p["resourceCapacities"]["shared_staff_hours"]=0
        r=a.prepare(p)[-1][1]["proposal"]
        self.assertEqual(r["automaticChecks"]["eligiblePortfolios"],1)
        self.assertEqual(r["simulatedBudget"]["allocatedCents"],0)
        p=a.profile();p["resourcePerUnit"]["hrm-transit"]["shared_staff_hours"]=None
        r=a.prepare(p)[-1][1]["proposal"]
        self.assertEqual(r["simulationSelection"]["hrm-transit"],"no_additional_work")
        for mutator in (lambda x:x["weights"].update({"hrm-transit":True}),
                        lambda x:x["realizationBasisPoints"].update({"hrm-transit":10001}),
                        lambda x:x.update({"classification":"actual_municipal_finances"}),
                        lambda x:x.update({"votes":["yes","yes","yes"]})):
            p=a.profile();mutator(p)
            with self.assertRaises(ValueError):a.prepare(p)

    def test_persisted_replay_rejects_missing_or_fabricated_prerequisites_and_is_idempotent(self):
        p=a.profile();records=a.prepare(p);obj=records[-1][1]
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"history.sqlite")
            try:
                state.append(db,*records[0])
                with self.assertRaisesRegex(ValueError,"prior autonomous prerequisite"):state.append(db,"proposal",obj)
                result=a.execute(db,p)
                self.assertEqual(result["createdRecords"],7)
                self.assertEqual(result["afterRecordCount"],8)
                self.assertEqual(result["record"],obj)
                repeat=a.execute(db,p)
                self.assertEqual(repeat["createdRecords"],0);self.assertEqual(repeat["historyHead"],result["historyHead"])
                bad=copy.deepcopy(obj);bad["proposal"]["simulatedOutcomes"]["assessmentsCompleted"]+=1
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaisesRegex(ValueError,"integrity mismatch"):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db)["recordCount"],8)
            finally:db.close()
