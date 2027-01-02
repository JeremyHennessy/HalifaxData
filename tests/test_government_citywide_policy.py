"""Exact citywide replay and independent enumeration of selected objective."""
import copy
from itertools import product
import unittest
from government import citywide_policy as c, autonomous_simulation as core, longitudinal_simulation as long, city_state as state

class CitywidePolicy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=c.public_projection()
        cls.base=core.public_projection()

    def test_exact_core_and_all_fourteen_domains(self):
        r=self.result
        self.assertEqual(r["baselineDecisionId"],self.base["recordId"])
        self.assertEqual(r["snapshotId"],self.base["snapshotId"])
        self.assertEqual(len(set(r["programDomains"]+r["oversightDomains"])),14)
        self.assertEqual(c.validate_result(r),r)
        for w in r["worlds"].values():
            self.assertEqual(w["portfoliosEvaluated"],59049)
            self.assertGreater(w["eligiblePortfolios"],0)
            self.assertEqual(w["status"],"simulated_implemented")
            self.assertFalse(w["actualDecisionAdopted"])
            self.assertFalse(w["routineHumanReviewRequired"])
            self.assertEqual(len(w["selected"]),10)
            self.assertEqual(sum(x["allocatedCents"] for x in w["selected"]),w["budget"]["allocatedCents"])
            self.assertEqual(sum(x["reservedCents"] for x in w["selected"]),w["budget"]["reservedCents"])
            self.assertEqual(sum(x["allocatedCents"] for x in w["simulatedLedger"]),w["budget"]["allocatedCents"])
            self.assertLessEqual(w["budget"]["reservedCents"],w["budget"]["assumedEnvelopeCents"])
            for k,pool in w["resources"].items():
                self.assertEqual(pool["demand"],sum(x["resourceDemands"][k] for x in w["selected"]))
                self.assertLessEqual(pool["demand"],pool["capacity"])
        self.assertEqual(r["actualLedgerPostings"],[])
        self.assertIsNone(r["actualOutcomes"])
        self.assertFalse(r["empiricalModelValidated"])
        self.assertGreaterEqual(r["worlds"]["integrated"]["objective"]["weightedAttainment"],r["worlds"]["realistic"]["objective"]["weightedAttainment"])

    def test_independent_exhaustive_oracle(self):
        r=self.result;p=r["profile"];q=r["coreProfile"];initial=r["initialCoreState"]
        # Independent from the optimized solver's aggregate decomposition:
        # build each department's option terms directly, then enumerate 3^10.
        def ratio(n,d):return min(n,d)*10000//d if d else 0
        core_budgets=[q["assessment"]["budgetCents"],q["mobility"]["budgetCents"],q["housing"]["budgetCents"]]
        core_costs=[q["assessment"]["unitCostCents"],q["mobility"]["costPerAttemptCents"],q["housing"]["supportPerUnitCents"]]
        targets=[initial["facilityRemaining"],max(0,(q["mobility"]["observations"]*q["mobility"]["targetBasisPoints"]+9999)//10000-initial["transitOnTime"]),initial["housingEligible"]]
        cap=[min(targets[0],q["assessment"]["staffCapacity"]),
             min(q["mobility"]["observations"]-initial["transitOnTime"],q["mobility"]["attemptCapacity"]),
             min(targets[2],q["housing"]["planningCapacity"],q["housing"]["servicingCapacity"],q["housing"]["constructionCapacity"])]
        rates=[10000,q["realizationBasisPoints"]["hrm-transit"],q["realizationBasisPoints"]["hrm-planning"]]
        for mode in c.MODES:
            opts=[]
            for i,d in enumerate(c.CORE_DOMAINS):
                b=core_budgets[i];cost=core_costs[i];coeff=q["resourcePerUnit"][core.DEPTS[i]]
                opts.append([(v,(a:=min(cap[i],v//cost))*cost,tuple(a*coeff[k] for k in c.POOLS),ratio(a*rates[i]//10000,targets[i])*p["weights"][d]) for v in (0,b//2,b)])
            for d in c.EXTRA:
                s=p["programs"][d];b=s["budgetCents"];cost=s["costCents"]
                opts.append([(v,(a:=min(s["need"],s["capacities"][mode],v//cost))*cost,tuple(a*s["resourcePerAttempt"][k] for k in c.POOLS),ratio(a*s["realizationBp"]//10000,s["need"])*p["weights"][d]) for v in (0,b//2,b)])
            count=0;best=-1
            for rows in product(*opts):
                if sum(x[0] for x in rows[:3])>q["sharedEnvelopeCents"]:continue
                if any(sum(x[2][i] for x in rows[:3])>q["resourceCapacities"][k] for i,k in enumerate(c.POOLS)):continue
                if sum(x[0] for x in rows)>p["budgetCents"]:continue
                if any(sum(x[2][i] for x in rows)>p["resourceCapacities"][k] for i,k in enumerate(c.POOLS)):continue
                count+=1;best=max(best,sum(x[3] for x in rows))
            w=r["worlds"][mode]
            self.assertEqual(w["eligiblePortfolios"],count)
            self.assertEqual(w["objective"]["weightedAttainment"],best)

    def test_unknown_capacity_defers_and_zero_budget_preserves_zero_program(self):
        p=copy.deepcopy(self.result["profile"])
        p["resourceCapacities"][c.POOLS[0]]=None
        args=(self.result["coreProfile"],self.result["initialCoreState"],self.result["baselineDecisionId"],self.result["snapshotId"])
        for w in c.compute(p,*args)["worlds"].values():
            self.assertEqual(w["status"],"simulated_deferred")
            self.assertIsNone(w["selected"])
            self.assertEqual(w["simulatedLedger"],[])
        p=copy.deepcopy(self.result["profile"]);p["budgetCents"]=0
        for w in c.compute(p,*args)["worlds"].values():
            self.assertEqual(w["eligiblePortfolios"],1)
            self.assertEqual(w["budget"]["allocatedCents"],0)
            self.assertTrue(all(x["completed"]==0 for x in w["selected"]))

    def test_self_consistent_rewrite_rejected(self):
        r=copy.deepcopy(self.result)
        r["worlds"]["realistic"]["selected"][0]["completed"]+=1
        r["citywideId"]=state.identity({k:v for k,v in r.items() if k!="citywideId"})
        with self.assertRaisesRegex(ValueError,"semantic replay"):c.validate_result(r)

if __name__=="__main__":unittest.main()
