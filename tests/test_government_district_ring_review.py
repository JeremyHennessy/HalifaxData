import hashlib
import json
import unittest
from unittest.mock import patch
from government import district_ring_review as ring

def candidate(first=None):
    features=[]
    for i in range(16):
        x=-64+i/10
        pts=[[x,44],[x+.04,44],[x+.04,44.04],[x,44.04],[x,44]]
        if i==0 and first is not None:pts=first
        features.append({"type":"Feature","properties":{"id":i+1,"name":f"Synthetic {i+1}","private":"PRIVATE_FIXTURE_8429"},"geometry":{"type":"Polygon","coordinates":[pts]}})
    return json.dumps({"type":"FeatureCollection","features":features}).encode()

def run(raw):
    return ring.review(raw,id_field="id",name_field="name",expected_sha256=hashlib.sha256(raw).hexdigest())

class DistrictRingReview(unittest.TestCase):
    def test_simple_rings_no_admission(self):
        r=run(candidate())
        self.assertEqual(r["ringsReviewed"],16)
        self.assertTrue(r["simpleRingChecksPassed"])
        for k in ("topologyValidated","geographicFitVerified","modelAdmissionAllowed","publicationAllowed","captureAuthorizedVerified"):
            self.assertFalse(r[k])
        self.assertNotIn("Synthetic 1",json.dumps(r))
        self.assertNotIn("PRIVATE_FIXTURE_8429",json.dumps(r))
    def test_nonzero_area_crossing_and_backtrack(self):
        for pts in [
            [[0,0],[4,4],[0,4],[3,0],[0,0]],
            [[0,0],[4,0],[2,0],[4,4],[0,4],[0,0]],
            [[0,0],[4,0],[4,4],[2,2],[0,4],[2,2],[0,0]],
        ]:
            with self.subTest(pts=pts),self.assertRaises(ValueError):run(candidate(pts))
    def test_collinear_continuation_and_no_partial_pass(self):
        r=run(candidate([[0,0],[2,0],[4,0],[4,4],[0,4],[0,0]]))
        self.assertTrue(r["simpleRingChecksPassed"])
        with patch.object(ring,"MAX_PAIR_CHECKS",1),self.assertRaisesRegex(ValueError,"exceeds bound"):
            run(candidate())
    def test_exact_intersection_predicate(self):
        self.assertTrue(ring.intersects((0,0),(4,0),(1,0),(3,0)))
        self.assertTrue(ring.intersects((0,0),(4,4),(0,4),(4,0)))
        self.assertTrue(ring.intersects((0,0),(4,0),(4,0),(4,4)))
        self.assertFalse(ring.intersects((0,0),(4,0),(5,0),(6,0)))
        self.assertFalse(ring.intersects((0,0),(4,0),(0,1),(4,1)))
    def test_exact_closure_and_range_after_float_rounding(self):
        raw=candidate([[0,0],[4,0],[4,4],[0,4],[0,0]])
        raw=raw.replace(b"[0, 4], [0, 0]",b"[0, 4], [0.0000000000000000000000000000000000000001, 0]",1)
        # First example uses a nonzero float: it is rejected by either gate.
        with self.assertRaises(ValueError):run(raw)
        raw=candidate([[1,1],[4,1],[4,4],[1,4],[1,1]])
        raw=raw.replace(b"[1, 4], [1, 1]",b"[1, 4], [1.0000000000000000000001, 1]",1)
        with self.assertRaisesRegex(ValueError,"exactly closed"):run(raw)
        raw=candidate([[179,1],[180,1],[180,4],[179,4],[179,1]])
        raw=raw.replace(b"[180, 1]",b"[180.0000000000000000000001, 1]",1)
        with self.assertRaisesRegex(ValueError,"Exact coordinate outside bounds"):run(raw)
