import copy
import unittest
from government import population_benchmark as b, city_state as state, population_evidence as evidence

class PopulationBenchmark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q,cls.captures=b.capture_inputs()
        cls.r=b.public_projection()

    def test_exact_capture_and_retrospective_selection(self):
        r=self.r
        self.assertEqual(r["sourceProjectionId"],self.q["projectionId"])
        self.assertEqual(r["journalHead"],self.q["journalHead"])
        self.assertEqual(b.validate_result(r),r)
        self.assertFalse(r["empiricalModelValidated"])
        self.assertIsNone(r["currentPopulation"])
        self.assertEqual([x["horizonYears"] for x in r["horizonScenarios"]],[1,5,10,25])
        self.assertIsNone(r["thirtyDayScenario"])
        first=self.captures[0]["observations"]
        self.assertEqual([x["persons"] for x in first],[456241,471974,488595,508991,516822])
        e=b.evaluate(first)
        self.assertEqual(e["tunedMethod"],"latest_increment")
        self.assertEqual(e["scores"]["latest_increment"]["absoluteErrorSum"],4663)
        self.assertEqual(e["heldOut"]["challengerPrediction"],529387)
        self.assertEqual(e["heldOut"]["challengerAbsoluteError"],12565)
        self.assertEqual(e["heldOut"]["persistenceAbsoluteError"],7831)
        self.assertEqual(e["selectedBenchmark"],"persistence")
        self.assertFalse(e["limitedHistoricalGatePassed"])
        self.assertEqual(b.origin(self.captures[0])["challengerPersons"],524653)

    def test_holdout_cannot_change_tuning(self):
        rows=copy.deepcopy(self.captures[0]["observations"])
        old=b.evaluate(rows);rows[-1]["persons"]+=100000;new=b.evaluate(rows)
        self.assertEqual(old["scores"],new["scores"])
        self.assertEqual(old["tunedMethod"],new["tunedMethod"])
        self.assertNotEqual(old["heldOut"],new["heldOut"])


    def test_repeated_vintage_preserves_latest_forecast_identity(self):
        first=copy.deepcopy(self.captures[0])
        old=b.compute([first],"a"*64,"b"*40)
        duplicate=copy.deepcopy(first)
        duplicate.update(attemptId="000002",capturedAt="2026-12-08T22:00:00+00:00")
        new=b.compute([first,duplicate],"c"*64,"d"*40)
        self.assertEqual(len(new["forecastHistory"]),1)
        self.assertEqual(new["latestForecast"],old["latestForecast"])
        self.assertEqual(new["latestForecast"],new["forecastHistory"][0]["forecast"])
        self.assertEqual(new["availableByDate"],"2026-12-08")
        self.assertEqual(new["sourceProjectionId"],"c"*64)
        b.preserve_prior(old,new)

    def test_new_capture_replays_first_comparison_without_rewriting_forecast(self):
        # Explicit synthetic later-capture fixture, never published as source evidence.
        first=copy.deepcopy(self.captures[0]);old=b.compute([first],"a"*64,"b"*40)
        duplicate=copy.deepcopy(first);duplicate.update(attemptId="000002",capturedAt="2026-12-08T22:00:00+00:00")
        later=copy.deepcopy(first);later.update(attemptId="000003",capturedAt="2027-02-01T12:00:00+00:00",
                    sourceReleaseTimeAsReported="2027-01-15T08:30")
        later["observations"]=later["observations"][1:]+[{"referenceDate":"2026-07-01","persons":520000,"releaseTimeAsReported":"2027-01-15T08:30"}]
        new=b.compute([first,duplicate,later],"c"*64,"d"*40)
        self.assertEqual(len(new["forecastHistory"]),2)
        self.assertEqual(new["forecastHistory"][0]["forecast"],old["forecastHistory"][0]["forecast"])
        comparison=new["forecastHistory"][0]["firstLaterSourceComparison"]
        self.assertEqual(comparison["attemptId"],"000003")
        self.assertEqual(comparison["benchmarkAbsoluteError"],3178)
        self.assertTrue(comparison["sourceReleaseAfterOrigin"])
        self.assertFalse(comparison["independentlyTimestampedBeforeRelease"])
        self.assertEqual(new["independentlyVerifiedProspectiveCount"],0)
        b.preserve_prior(old,new)
        with self.assertRaisesRegex(ValueError,"prefix changed"):b.preserve_prior(new,old)

    def test_semantic_rewrite_and_invalid_chronology_fail_closed(self):
        changed=copy.deepcopy(self.r);changed["retrospective"]["heldOut"]["challengerAbsoluteError"]=0
        changed["benchmarkId"]=state.identity({k:v for k,v in changed.items() if k!="benchmarkId"})
        with self.assertRaisesRegex(ValueError,"semantic replay"):b.validate_result(changed)
        bad=copy.deepcopy(self.captures);bad[0]["observations"][1]["referenceDate"]=bad[0]["observations"][0]["referenceDate"]
        with self.assertRaises(ValueError):b.compute(bad,self.q["projectionId"],self.q["journalHead"])

if __name__=="__main__":unittest.main()
