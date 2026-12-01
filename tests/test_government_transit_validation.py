import pathlib
import unittest
from government import transit_validation as v

ROOT = pathlib.Path(__file__).resolve().parents[1]

class TransitValidation(unittest.TestCase):
    def test_exact_retained_projection(self):
        result = v.run(ROOT)
        self.assertEqual([t["signedDifferencePercentagePoints"] for t in result["transitions"]],
                         [0, 10, -4, -5, -6, -2])
        self.assertEqual(result["summary"], {
            "transitionCount": 6, "equal": 1, "higher": 1, "lower": 4,
            "meanAbsoluteDifferencePercentagePoints": {"numerator": 27, "denominator": 6},
            "maximumAbsoluteDifferencePercentagePoints": 10})
        for key in ("historicalAsOfAvailabilityVerified", "historicalMethodComparabilityVerified",
                    "observationDenominatorsKnown", "mobilityModelPredictiveValidation",
                    "commonModelHorizonVerified", "collectionAuthorized", "publicationAllowed",
                    "realWorldActionAllowed"):
            self.assertIs(result[key], False)
        for key in ("currentPerformance", "causalEffect", "calibratedPredictionInterval"):
            self.assertIsNone(result[key])

    def test_exact_bytes_only(self):
        bundle = (ROOT / "data/transit/records.json").read_bytes()
        receipt = (ROOT / "data/transit/publication-review.json").read_bytes()
        for a,b in ((bundle+b" ", receipt), (bundle, receipt+b" "),
                    (b"", receipt), (bundle, b""),
                    (bundle.decode(), receipt)):
            with self.assertRaises(ValueError):
                v.diagnostic(a,b)

if __name__ == "__main__":
    unittest.main()
