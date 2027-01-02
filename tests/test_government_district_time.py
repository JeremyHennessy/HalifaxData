import unittest
from government.district_time import select_vintage

def record(start="2024-01-01", end="2028-01-01", known="2024-01-01", key="a"):
    return {"geometrySha256": key*64, "metadataSha256": "b"*64,
            "effectiveFrom": start, "effectiveUntil": end, "knownAt": known}

def select(records, left="2025-01-01", right="2026-01-01", cutoff="2026-01-01"):
    return select_vintage(records, observed_from=left, observed_until=right, as_of=cutoff)

class DistrictTimeTests(unittest.TestCase):
    def test_selection_and_gates(self):
        result = select([record()])
        self.assertEqual(result["status"], "single_covering_candidate")
        self.assertEqual(len(result["selectedCandidateId"]), 64)
        for k in ("modelAdmissionAllowed", "publicationAllowed", "knownAtVerified", "effectiveDatesVerified", "geometryValidated"):
            self.assertIs(result[k], False)

    def test_half_open_and_no_lookahead(self):
        self.assertEqual(select([record(end="2025-01-01")])["status"], "no_covering_candidate")
        self.assertEqual(select([record(start="2026-01-01")])["status"], "no_covering_candidate")
        self.assertEqual(select([record(known="2026-01-02")])["status"], "no_covering_candidate")
        self.assertEqual(select([record(known="2026-01-01")])["status"], "single_covering_candidate")

    def test_unknown_and_overlap(self):
        self.assertEqual(select([record(end=None)])["status"], "unknown_timing")
        self.assertEqual(select([record(known=None)])["status"], "unknown_timing")
        self.assertEqual(select([record(), record(start="2025-06-01", key="c")])["status"], "multiple_intersecting_versions")
        self.assertEqual(select([record(start="2025-06-01")])["status"], "partial_coverage")
        self.assertEqual(select([record(), record(start="2028-01-01", end=None, known=None, key="c")])["status"], "single_covering_candidate")

    def test_invalid_and_duplicate(self):
        for recs in ([record(), record()], [record(start="2028-01-01")], [record(key="z")], [{"geometrySha256":"a"*64}]):
            with self.subTest(recs=recs), self.assertRaises(ValueError):
                select(recs)
        with self.assertRaises(ValueError):
            select([], cutoff="2025-12-31")
        with self.assertRaises(ValueError):
            select([], left="2025-1-01")
        with self.assertRaises(ValueError):
            select([record(key="a")]*65)

    def test_order_independent(self):
        rows = [record(), record(start="2025-03-01", key="c")]
        self.assertEqual(select(rows), select(rows[::-1]))

if __name__ == "__main__":
    unittest.main()
