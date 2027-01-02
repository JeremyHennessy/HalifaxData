"""Synthetic fixtures only; not Nova Scotia traffic observations."""
import copy
import hashlib
import json
import unittest
from government import traffic_sections as t


def raw(value):
    return json.dumps(value, separators=(",", ":")).encode()


def fixture():
    counts = [{"section_id": 17, "direction": "N", "aadt": "400.5"},
              {"section_id": 18, "direction": None, "aadt": "0"}]
    lines = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"section_id": "17", "dir": "N"},
         "geometry": {"type": "LineString", "coordinates": [[0, 0], [1, 1]]}},
        {"type": "Feature", "properties": {"section_id": "18", "dir": None},
         "geometry": {"type": "MultiLineString", "coordinates": [[[1, 1], [2, 2]]]}}]}
    return counts, lines


def check(counts, lines):
    a, b = raw(counts), raw(lines)
    return t.compare_candidates(a, b, counts_sha256=hashlib.sha256(a).hexdigest(),
                                lines_sha256=hashlib.sha256(b).hexdigest(),
                                count_fields={"id": "section_id", "direction": "direction", "volume": "aadt"},
                                geometry_fields={"id": "section_id", "direction": "dir"})


class TrafficSectionCandidate(unittest.TestCase):
    def test_complete_join_preserves_unknowns(self):
        p = check(*fixture())
        self.assertEqual(p["matchedKeys"], 2)
        self.assertTrue(p["completeOneToOneStructuralJoin"])
        self.assertEqual(p["matchedNullDirectionKeys"], 1)
        for key in ("sourceIdentityVerified", "observationYearVerified", "directionMeaningVerified",
                    "aadtDefinitionVerified", "networkTopologyValidated", "geographicFitVerified",
                    "empiricalPredictionValidated", "publicationAllowed", "modelAdmissionAllowed",
                    "realWorldActionAllowed"):
            self.assertIs(p[key], False)
        self.assertEqual(p["actualLedgerPostings"], [])
        self.assertNotIn("aadt", p)
        self.assertEqual(p["sourceRequestsMade"], 0)

    def test_direction_and_unmatched_sections_do_not_imply_equivalence(self):
        a, b = fixture()
        b["features"][0]["properties"]["dir"] = "S"
        p = check(a, b)
        self.assertEqual((p["matchedKeys"], p["unmatchedCountKeys"], p["unmatchedGeometryKeys"]), (1, 1, 1))
        self.assertFalse(p["completeOneToOneStructuralJoin"])

    def test_invalid_inputs_fail_closed(self):
        for value in (True, None, "-1", "01", "NaN", "1e9", 1.2):
            a, b = fixture()
            a[0]["aadt"] = value
            with self.subTest(volume=value), self.assertRaises(ValueError):
                check(a, b)
        a, b = fixture()
        a.append(copy.deepcopy(a[0]))
        with self.assertRaisesRegex(ValueError, "Duplicate count"):
            check(a, b)
        a, b = fixture()
        b["features"].append(copy.deepcopy(b["features"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate geometry"):
            check(a, b)
        a, b = fixture()
        b["features"][0]["geometry"]["coordinates"] = [[0, 0], [0, 0]]
        with self.assertRaisesRegex(ValueError, "Degenerate"):
            check(a, b)
        a, b = fixture()
        b["crs"] = {"type": "name"}
        with self.assertRaisesRegex(ValueError, "CRS"):
            check(a, b)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            t.decode(b"[]", "0" * 64)
        bad = b'{"x":1,"x":2}'
        with self.assertRaisesRegex(ValueError, "Duplicate JSON"):
            t.decode(bad, hashlib.sha256(bad).hexdigest())
