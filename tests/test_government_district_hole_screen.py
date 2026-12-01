import hashlib
import json
import unittest
from unittest.mock import patch
from government import district_hole_screen as screen
from government.district_ring_review import review as simple_review

def box(x, y, w, h):
    return [[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]]

def candidate(first):
    features = []
    for i in range(16):
        polygon = first if i == 0 else [box(-64+i/10, 44, .04, .04)]
        features.append({"type":"Feature","properties":{"id":i+1,"name":f"Synthetic {i+1}","private":"SECRET_FIXTURE"},
                         "geometry":{"type":"Polygon","coordinates":polygon}})
    return json.dumps({"type":"FeatureCollection","features":features}).encode()

def run(raw, reviewer=screen.review):
    return reviewer(raw, id_field="id", name_field="name", expected_sha256=hashlib.sha256(raw).hexdigest())

class DistrictHoleScreen(unittest.TestCase):
    def test_strict_interior_and_disjoint_holes(self):
        raw = candidate([box(0,0,10,10),box(1,1,2,2),box(6,6,2,2)])
        r = run(raw)
        self.assertEqual((r["polygonsReviewed"],r["holesReviewed"]),(16,2))
        self.assertTrue(r["strictHoleScreenPassed"])
        for k in ("topologyValidated","modelAdmissionAllowed","publicationAllowed","captureAuthorizedVerified"):
            self.assertFalse(r[k])
        self.assertNotIn("SECRET_FIXTURE",json.dumps(r))
        self.assertNotIn("Synthetic 1",json.dumps(r))

    def test_outside_touch_cross_nested_overlap(self):
        shell = box(0,0,10,10)
        for holes in ([box(11,1,2,2)], [box(0,1,2,2)], [box(9,1,2,2)],
                      [box(1,1,5,5),box(2,2,1,1)],
                      [box(1,1,4,4),box(3,3,4,4)],
                      [box(1,1,2,2),box(3,1,2,2)]):
            with self.subTest(holes=holes):
                raw = candidate([shell,*holes])
                self.assertTrue(run(raw,simple_review)["simpleRingChecksPassed"])
                with self.assertRaises(ValueError):
                    run(raw)

    def test_concave_shell(self):
        shell = [[0,0],[10,0],[10,10],[6,10],[6,4],[4,4],[4,10],[0,10],[0,0]]
        self.assertTrue(run(candidate([shell,box(1,1,2,2)]))["strictHoleScreenPassed"])
        with self.assertRaises(ValueError):
            run(candidate([shell,box(3,5,4,2)]))

    def test_bounded_and_exact_hash(self):
        raw = candidate([box(0,0,10,10),box(1,1,2,2)])
        with patch.object(screen,"MAX_CROSS_CHECKS",1),self.assertRaisesRegex(ValueError,"exceeds bound"):
            run(raw)
        with self.assertRaisesRegex(ValueError,"SHA-256"):
            screen.review(raw,id_field="id",name_field="name",expected_sha256="0"*64)

    def test_multipolygon_only_intra_polygon(self):
        raw = candidate([box(0,0,10,10)])
        doc = json.loads(raw)
        # Overlapping parts are deliberately NOT certified by this component.
        doc["features"][0]["geometry"] = {"type":"MultiPolygon","coordinates":[[box(0,0,10,10)],[box(5,5,10,10)]]}
        r = run(json.dumps(doc).encode())
        self.assertEqual(r["polygonsReviewed"],17)
        self.assertFalse(r["topologyValidated"])
