"""Exact retained citywide comparison plus independent bounded search oracle."""
import copy
from itertools import product
import unittest
from government import citywide_frontier as f, citywide_policy as c, longitudinal_simulation as long, city_state as state

class CitywideFrontierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline=c.public_projection()
        cls.r=f.compute(cls.baseline)

    def test_replay_and_original_decision_parity(self):
        r=self.r;self.assertEqual(f.validate_result(r),r)
        self.assertEqual(r["citywideId"],self.baseline["citywideId"])
        self.assertFalse(r["geographicFairnessMeasured"])
        self.assertFalse(r["empiricalModelValidated"])
        self.assertEqual(r["actualLedgerPostings"],[])
        for mode,w in r["worlds"].items():
            self.assertEqual(w["portfoliosEvaluated"],59049)
            self.assertEqual(w["weightedOptimum"]["selected"],self.baseline["worlds"][mode]["selected"])
            self.assertEqual(w["weightedOptimum"]["housingCompletions"],0)
            self.assertGreater(w["balancedOptimum"]["minimumPositiveNeedAttainmentBp"],0)
            self.assertGreater(w["balancedOptimum"]["housingCompletions"],0)
            self.assertEqual(w["balancedOptimum"]["unservedPositiveNeedDomains"],0)
            self.assertEqual([x["minimumHousingCompletions"] for x in w["housingFloors"]],[0,15,30])
            self.assertTrue(all(x["best"]["housingCompletions"]>=x["minimumHousingCompletions"] for x in w["housingFloors"]))
            self.assertEqual(w["housingFloors"][0]["weightedAttainmentLoss"],0)
            self.assertEqual(w["weightedAttainmentLossForBalance"],w["weightedOptimum"]["weightedAttainment"]-w["balancedOptimum"]["weightedAttainment"])
            self.assertGreaterEqual(w["weightedAttainmentLossForBalance"],0)

    def test_exact_default_maxmin_and_housing_floor_oracle(self):
        b=self.baseline;p=b["profile"];q=b["coreProfile"];initial=b["initialCoreState"]
        # Independent arithmetic from explicit profile, not frontier rank or
        # citywide.aggregate. Enumerate one option per domain and check all caps.
        domains=c.DOMAINS;keys=c.POOLS
        targets=[initial["facilityRemaining"],max(0,(q["mobility"]["observations"]*q["mobility"]["targetBasisPoints"]+9999)//10000-initial["transitOnTime"]),initial["housingEligible"]]
        budgets=[q[k]["budgetCents"] for k in ("assessment","mobility","housing")]
        costs=[q["assessment"]["unitCostCents"],q["mobility"]["costPerAttemptCents"],q["housing"]["supportPerUnitCents"]]
        capacity=[min(targets[0],q["assessment"]["staffCapacity"]),min(q["mobility"]["observations"]-initial["transitOnTime"],q["mobility"]["attemptCapacity"]),min(targets[2],q["housing"]["planningCapacity"],q["housing"]["servicingCapacity"],q["housing"]["constructionCapacity"])]
        rates=[10000,q["realizationBasisPoints"]["hrm-transit"],q["realizationBasisPoints"]["hrm-planning"]]
        for mode in c.MODES:
            opts=[]
            for i,d in enumerate(domains):
                if i<3:
                    need=targets[i];budget=budgets[i];cost=costs[i];cap=capacity[i];rate=rates[i];coeff=q["resourcePerUnit"][("hrm-facilities","hrm-transit","hrm-planning")[i]]
                else:
                    a=p["programs"][d];need=a["need"];budget=a["budgetCents"];cost=a["costCents"];cap=min(need,a["capacities"][mode]);rate=a["realizationBp"];coeff=a["resourcePerAttempt"]
                rows=[]
                for v in (0,budget//2,budget):
                    attempts=min(cap,v//cost);completed=attempts*rate//10000
                    bp=min(completed,need)*10000//need if need else None
                    rows.append((v,attempts*cost,tuple(attempts*coeff[k] for k in keys),completed,bp))
                opts.append(rows)
            floors={0:(0,-1),15:(0,-1),30:(0,-1)};best=(-1,-1)
            for rows in product(*opts):
                if sum(x[0] for x in rows[:3])>q["sharedEnvelopeCents"] or sum(x[0] for x in rows)>p["budgetCents"]:continue
                if any(sum(x[2][i] for x in rows[:3])>q["resourceCapacities"][k] or sum(x[2][i] for x in rows)>p["resourceCapacities"][k] for i,k in enumerate(keys)):continue
                total=sum((x[4] or 0)*p["weights"][d] for x,d in zip(rows,domains))
                worst=min(x[4] for x in rows if x[4] is not None)
                best=max(best,(worst,total))
                for h,(count,score) in floors.items():
                    if rows[2][3]>=h:floors[h]=(count+1,max(score,total))
            actual=self.r["worlds"][mode];choice=actual["balancedOptimum"]
            self.assertEqual((choice["minimumPositiveNeedAttainmentBp"],choice["weightedAttainment"]),best)
            for row in actual["housingFloors"]:
                self.assertEqual((row["eligiblePortfolios"],row["best"]["weightedAttainment"]),floors[row["minimumHousingCompletions"]])

    def test_unknown_pool_defers_all(self):
        b=self.baseline;p=copy.deepcopy(b["profile"]);p["resourceCapacities"][c.POOLS[0]]=None
        candidate=c.compute(p,b["coreProfile"],b["initialCoreState"],b["baselineDecisionId"],b["snapshotId"])
        for w in f.compute(candidate)["worlds"].values():
            self.assertEqual(w["eligiblePortfolios"],0)
            self.assertIsNone(w["weightedOptimum"]);self.assertIsNone(w["balancedOptimum"])
            self.assertTrue(all(row["best"] is None and row["eligiblePortfolios"]==0 for row in w["housingFloors"]))

    def test_rehashed_false_selection_is_rejected(self):
        r=copy.deepcopy(self.r);r["worlds"]["realistic"]["balancedOptimum"]["housingCompletions"]=100
        r["frontierId"]=state.identity({k:v for k,v in r.items() if k!="frontierId"})
        with self.assertRaisesRegex(ValueError,"semantic replay"):f.validate_result(r)

if __name__=="__main__":unittest.main()
