import copy
import unittest
from government import citywide_policy as city, citywide_frontier as frontier, citywide_trajectory as t, city_state as state

class CitywideTrajectoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=city.public_projection()
        cls.frontier=frontier.compute(cls.base)
        cls.r=t.compute(cls.base,t.profile())

    def test_exact_initial_policy_parity_and_five_year_conservation(self):
        r=self.r
        self.assertEqual(r["frontierId"],self.frontier["frontierId"])
        self.assertEqual(r["checks"]["portfoliosEvaluated"],4*5*59049)
        self.assertFalse(r["empiricalModelValidated"])
        self.assertEqual(r["actualLedgerPostings"],[])
        for name,w in r["worlds"].items():
            self.assertEqual(len(w["periods"]),5)
            if name!="no_additional_program":
                selected=self.frontier["worlds"][w["mode"]][w["rule"]+"Optimum"]
                self.assertEqual({x["domain"]:x["completed"] for x in selected["selected"]},
                                 {d:x["completed"] for d,x in w["periods"][0]["programs"].items()})
            prior=r["initialState"];prev_id=None
            for x in w["periods"]:
                self.assertEqual(x["previousPeriodId"],prev_id)
                self.assertEqual(x["periodId"],state.identity({k:v for k,v in x.items() if k!="periodId"}))
                a=x["openingState"];b=x["closingState"];p=x["programs"];z=x["exogenous"]
                self.assertEqual(a["core"]["facilityRemaining"],prior["core"]["facilityRemaining"])
                self.assertEqual(a["core"]["housingEligible"],prior["core"]["housingEligible"]+z["housingEntrants"])
                self.assertEqual(a["core"]["transitOnTime"],prior["core"]["transitOnTime"]-z["transitOnTimeLoss"])
                self.assertEqual(a["core"]["facilityRemaining"]-p["works"]["completed"],b["core"]["facilityRemaining"])
                self.assertEqual(a["core"]["housingEligible"]-p["planning"]["completed"],b["core"]["housingEligible"])
                self.assertEqual(a["core"]["transitOnTime"]+p["mobility"]["completed"],b["core"]["transitOnTime"])
                for d in city.EXTRA:
                    self.assertEqual(a["supplemental"][d],prior["supplemental"][d]+z["supplementalEntrants"][d])
                    self.assertEqual(b["supplemental"][d],a["supplemental"][d]-p[d]["completed"])
                budget=x["budget"]
                self.assertEqual(sum(v["allocatedCents"] for v in p.values()),budget["allocatedCents"])
                self.assertEqual(sum(v["reservedCents"] for v in p.values()),budget["reservedCents"])
                self.assertEqual(budget["allocatedCents"]+budget["unallocatedReservedCents"]+budget["unassignedCents"],budget["annualEnvelopeCents"])
                for k,demand in x["resources"].items():
                    self.assertEqual(demand,sum(v["resourceDemands"][k] for v in p.values()))
                    self.assertLessEqual(demand,self.base["profile"]["resourceCapacities"][k])
                prior=b;prev_id=x["periodId"]
            self.assertEqual(w["head"],prev_id)
            self.assertEqual([s["periods"] for s in w["horizonSummaries"]],[1,5])
        z=r["worlds"]["no_additional_program"]["horizonSummaries"][-1]
        self.assertEqual(z["allocatedCents"],0)
        self.assertEqual(z["closingState"]["core"],{"facilityRemaining":96,"housingEligible":140,"transitOnTime":6520})
        self.assertTrue(all(z["completed"][d]==0 for d in city.DOMAINS))
        self.assertGreater(r["worlds"]["realistic_balanced"]["horizonSummaries"][-1]["completed"]["planning"],0)

    def test_independent_vectorized_exhaustive_default_oracle(self):
        # Separate NumPy full Cartesian-product calculation over the accepted
        # PR76 projection; 1,180,980 portfolios, exact integer ranking and state.
        oracle={
          "realistic_weighted": {
            "annual": [
              [
                49573,
                52083,
                0,
                274000000
              ],
              [
                49573,
                73187,
                1363,
                254350000
              ],
              [
                49573,
                69853,
                2857,
                193150000
              ],
              [
                49573,
                73799,
                3529,
                172400000
              ],
              [
                49573,
                75584,
                4615,
                139500000
              ]
            ],
            "totals": [
              96,
              2160,
              105,
              166,
              111,
              274,
              207,
              111,
              334,
              139
            ],
            "closing": [
              0,
              8680,
              35,
              2,
              1,
              6,
              3,
              1,
              2,
              1
            ],
            "allocatedCents": 1033400000
          },
          "realistic_balanced": {
            "annual": [
              [
                49573,
                51483,
                1600,
                313500000
              ],
              [
                49573,
                72926,
                1875,
                263350000
              ],
              [
                49573,
                69474,
                4000,
                194650000
              ],
              [
                49573,
                73075,
                5454,
                172700000
              ],
              [
                49573,
                78397,
                7428,
                159500000
              ]
            ],
            "totals": [
              96,
              2160,
              131,
              166,
              111,
              274,
              207,
              111,
              334,
              139
            ],
            "closing": [
              0,
              8680,
              9,
              2,
              1,
              6,
              3,
              1,
              2,
              1
            ],
            "allocatedCents": 1103700000
          },
          "integrated_weighted": {
            "annual": [
              [
                45492,
                69274,
                0,
                325000000
              ],
              [
                49573,
                76289,
                1363,
                198600000
              ],
              [
                49573,
                68455,
                2857,
                171800000
              ],
              [
                49573,
                71666,
                3529,
                169000000
              ],
              [
                49573,
                75307,
                4615,
                168500000
              ]
            ],
            "totals": [
              96,
              2160,
              105,
              166,
              111,
              274,
              207,
              111,
              334,
              139
            ],
            "closing": [
              0,
              8680,
              35,
              2,
              1,
              6,
              3,
              1,
              2,
              1
            ],
            "allocatedCents": 1032900000
          },
          "integrated_balanced": {
            "annual": [
              [
                45492,
                59508,
                1600,
                338500000
              ],
              [
                49573,
                76907,
                1875,
                255400000
              ],
              [
                49573,
                69565,
                4000,
                180400000
              ],
              [
                49573,
                74005,
                5454,
                170500000
              ],
              [
                49573,
                78120,
                7428,
                158500000
              ]
            ],
            "totals": [
              96,
              2160,
              131,
              166,
              111,
              274,
              207,
              111,
              334,
              139
            ],
            "closing": [
              0,
              8680,
              9,
              2,
              1,
              6,
              3,
              1,
              2,
              1
            ],
            "allocatedCents": 1103300000
          }
        }
        for name,expected in oracle.items():
            w=self.r["worlds"][name]
            annual=[[x["eligible"],x["weightedAttainment"],x["minimumPositiveNeedAttainmentBp"],x["budget"]["allocatedCents"]] for x in w["periods"]]
            self.assertEqual(annual,expected["annual"])
            s=w["horizonSummaries"][-1]
            self.assertEqual([s["completed"][k] for k in city.DOMAINS],expected["totals"])
            closing=s["closingState"]
            self.assertEqual([closing["core"][k] for k in ("facilityRemaining","transitOnTime","housingEligible")]+[closing["supplemental"][k] for k in city.EXTRA],expected["closing"])
            self.assertEqual(s["allocatedCents"],expected["allocatedCents"])

    def test_one_year_replay_and_unknown_resource_deferral(self):
        p=t.profile();p["periods"]=1
        r=t.compute(self.base,p);self.assertEqual(t.validate_result(r),r)
        b=copy.deepcopy(self.base);profile=b["profile"];profile["resourceCapacities"][city.POOLS[0]]=None
        blocked=city.compute(profile,b["coreProfile"],b["initialCoreState"],b["baselineDecisionId"],b["snapshotId"])
        r=t.compute(blocked,p)
        for name,w in r["worlds"].items():
            self.assertEqual(w["periods"][0]["budget"]["allocatedCents"],0)
            if name!="no_additional_program":self.assertEqual(w["periods"][0]["status"],"simulated_deferred")

    def test_tampered_rehashed_state_and_transition_bounds(self):
        p=t.profile();p["periods"]=1
        r=t.compute(self.base,p);r["worlds"]["realistic_weighted"]["periods"][0]["closingState"]["core"]["facilityRemaining"]=999
        r["trajectoryId"]=state.identity({k:v for k,v in r.items() if k!="trajectoryId"})
        with self.assertRaisesRegex(ValueError,"semantic replay"):t.validate_result(r)
        for key,value in (("periods",26),("annualHousingEntrants",-1),("annualTransitOnTimeLoss",10001)):
            bad=t.profile();bad[key]=value
            with self.assertRaises(ValueError):t.validate_settings(bad,self.base)
