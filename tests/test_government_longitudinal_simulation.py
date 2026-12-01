import copy
import unittest
from government import autonomous_simulation as one, city_state as state, longitudinal_simulation as l

class LongitudinalSimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r=l.public_projection()

    def test_exact_first_year_and_independent_default_oracle(self):
        r=self.r
        self.assertEqual(r,l.public_projection())
        self.assertTrue(r["checks"]["firstPeriodAll27Matched"])
        self.assertEqual(r["checks"]["portfoliosEvaluated"],405)
        first=one.public_projection()
        self.assertEqual(r["baselineDecisionId"],first["recordId"])
        a=r["worlds"]["adaptive"]["periods"]
        self.assertEqual(a[0]["selection"],first["selection"])
        self.assertEqual(a[0]["modeledOutcomes"],first["outcomes"])
        self.assertEqual([p["modeledOutcomes"]["assessmentsCompleted"] for p in a],[50,46,0,0,0])
        self.assertEqual([p["closingState"]["transitOnTime"] for p in a],[7480,7840,8200,8560,8680])
        self.assertEqual([p["closingState"]["housingEligible"] for p in a],[85,80,60,40,20])
        self.assertEqual([p["budget"]["allocatedCents"] for p in a],[150000000,146000000,140000000,140000000,110000000])
        self.assertEqual(r["worlds"]["adaptive"]["summary"],r["worlds"]["fixed"]["summary"])
        self.assertNotEqual(a[1]["weights"],r["worlds"]["fixed"]["periods"][1]["weights"])
        b=r["worlds"]["no_additional_program"]["summary"]
        self.assertEqual((b["facilityRemaining"],b["finalTransitOnTime"],b["housingEligibleRemaining"],b["totalAllocatedCents"]),(96,6520,140,0))
        self.assertIsNone(r["actualOutcomes"]);self.assertFalse(r["empiricalModelValidated"])
        self.assertEqual(r["actualLedgerPostings"],[])

    def test_chains_stock_and_budget_conservation(self):
        r=self.r;initial=r["initialState"]
        for name,world in r["worlds"].items():
            previous=None
            for p in world["periods"]:
                b=p["budget"];o=p["modeledOutcomes"];s=p["openingState"];c=p["closingState"]
                self.assertEqual(b["allocatedCents"]+b["unassignedCents"]+b["unallocatedReservedCents"],b["annualEnvelopeCents"])
                self.assertEqual(s["facilityRemaining"],c["facilityRemaining"]+o["assessmentsCompleted"])
                self.assertEqual(s["housingEligible"],c["housingEligible"]+o["supportedHousingCompletions"])
                self.assertEqual(s["transitOnTime"]+o["transitCorrectedObservations"],c["transitOnTime"])
                self.assertEqual(p["previousPeriodId"],None if previous is None else previous["periodId"])
                if previous:
                    self.assertEqual(p["startInclusive"],previous["endExclusive"])
                    self.assertEqual(s["facilityRemaining"],previous["closingState"]["facilityRemaining"])
                    self.assertEqual(s["housingEligible"],previous["closingState"]["housingEligible"]+p["exogenous"]["newEligibleHousingUnits"])
                    self.assertEqual(s["transitOnTime"],previous["closingState"]["transitOnTime"]-p["exogenous"]["lostOnTimeEquivalent"])
                else:self.assertEqual(s,initial)
                previous=p
            self.assertEqual(world["head"],previous["periodId"])
            self.assertLessEqual(world["summary"]["facilityAssessments"],initial["facilityRemaining"])

    def test_deferred_no_simulated_spend_and_zero_budget(self):
        p=one.profile();p["resourceCapacities"]["shared_staff_hours"]=None
        t=l.settings();t["periods"]=2
        r=l.simulate(p,t)
        for x in r["worlds"]["adaptive"]["periods"]:
            self.assertEqual(x["status"],"simulated_deferred")
            self.assertEqual(x["eligiblePortfolios"],0)
            self.assertIsNone(x["selection"]);self.assertEqual(x["budget"]["allocatedCents"],0)
        p=one.profile();p["sharedEnvelopeCents"]=0
        r=l.simulate(p,t)
        self.assertTrue(all(x["budget"]["allocatedCents"]==0 for x in r["worlds"]["adaptive"]["periods"]))

    def test_malformed_transition_and_tamper_rejected(self):
        for key,value in (("periods",21),("annualHousingEntrants",-1),("annualTransitOnTimeLoss",10001),
                          ("classification","actual"),("facilityCohortRule","reset")):
            t=l.settings();t[key]=value
            with self.assertRaises(ValueError):l.simulate(raw_settings=t)
        altered=copy.deepcopy(self.r)
        altered["worlds"]["adaptive"]["periods"][1]["previousPeriodId"]="f"*64
        altered["trajectoryId"]=state.identity({k:v for k,v in altered.items() if k!="trajectoryId"})
        with self.assertRaisesRegex(ValueError,"Broken trajectory chain"):l.validate_result(altered)

    def test_rehashed_semantic_rewrite_rejected(self):
        altered=copy.deepcopy(self.r)
        altered["worlds"]["adaptive"]["summary"]["supportedHousingCompletions"]+=1
        altered["trajectoryId"]=state.identity({k:v for k,v in altered.items() if k!="trajectoryId"})
        with self.assertRaisesRegex(ValueError,"Trajectory semantic replay mismatch"):
            l.validate_result(altered)
        altered=copy.deepcopy(self.r)
        world=altered["worlds"]["fixed"]
        world["periods"][0]["closingState"]["facilityRemaining"]+=1
        prior=None
        for period in world["periods"]:
            period["previousPeriodId"]=prior
            period["periodId"]=state.identity({k:v for k,v in period.items() if k!="periodId"})
            prior=period["periodId"]
        world["head"]=prior
        altered["trajectoryId"]=state.identity({k:v for k,v in altered.items() if k!="trajectoryId"})
        with self.assertRaisesRegex(ValueError,"Trajectory semantic replay mismatch"):
            l.validate_result(altered)
        altered=copy.deepcopy(self.r)
        altered["checks"]["portfoliosEvaluated"]=406
        altered["trajectoryId"]=state.identity({k:v for k,v in altered.items() if k!="trajectoryId"})
        with self.assertRaisesRegex(ValueError,"Trajectory check claims mismatch"):
            l.validate_result(altered)

if __name__=="__main__":unittest.main()
