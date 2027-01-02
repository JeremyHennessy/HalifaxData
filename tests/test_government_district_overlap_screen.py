import hashlib
import json
import unittest
from unittest.mock import patch
from government import district_overlap_screen as s
from test_government_district_hole_screen import box,candidate

def fixture(first,second,*,same=False):
    doc=json.loads(candidate(first))
    if same:doc["features"][0]["geometry"]={"type":"MultiPolygon","coordinates":[first,second]}
    else:doc["features"][1]["geometry"]={"type":"Polygon","coordinates":second}
    return json.dumps(doc).encode()

def run(raw):
    return s.review(raw,id_field="id",name_field="name",expected_sha256=hashlib.sha256(raw).hexdigest())

class DistrictOverlapScreen(unittest.TestCase):
    def test_boundary_contacts_and_disjoint(self):
        for b in ([box(10,0,5,10)],[box(10,10,5,5)],[box(11,0,5,5)]):
            r=run(fixture([box(0,0,10,10)],b))
            self.assertTrue(r["strictInteriorOverlapScreenPassed"])
            self.assertEqual(r["polygonPairsReviewed"],120)
            self.assertFalse(r["topologyValidated"]);self.assertFalse(r["publicationAllowed"])
            self.assertNotIn("SECRET_FIXTURE",json.dumps(r))

    def test_overlap_crossing_containment_identical_and_same_feature(self):
        for b in ([box(5,5,10,10)],[box(2,2,2,2)],[box(0,0,10,10)],[box(5,0,10,10)],[box(0,5,10,5)]):
            for same in (False,True):
                with self.subTest(b=b,same=same),self.assertRaisesRegex(ValueError,"Positive-area"):
                    run(fixture([box(0,0,10,10)],b,same=same))

    def test_hole_is_not_filled_and_touch_is_allowed(self):
        shell=[box(0,0,10,10),box(2,2,6,6)]
        for b in ([box(3,3,2,2)],[box(2,2,6,6)],[box(2,2,2,2)]):
            self.assertTrue(run(fixture(shell,b))["strictInteriorOverlapScreenPassed"])
        for b in ([box(1,3,2,2)],[box(1,1,8,8)]):
            with self.assertRaisesRegex(ValueError,"Positive-area"):run(fixture(shell,b))

    def test_exact_bound_and_privacy(self):
        raw=fixture([box(0,0,10,10)],[box(5,0,10,10)])
        with patch.object(s,"MAX_OVERLAP_CHECKS",1),self.assertRaisesRegex(ValueError,"exceeds bound"):run(raw)
        with self.assertRaisesRegex(ValueError,"SHA-256"):s.review(raw,id_field="id",name_field="name",expected_sha256="0"*64)

    def test_exhaustive_rectangle_oracle(self):
        for x in (-3,0,3):
            for y in (-3,0,3):
                for w in (1,3,6):
                    for h in (1,3,6):
                        overlap=max(0,x)<min(4,x+w) and max(0,y)<min(4,y+h)
                        raw=fixture([box(0,0,4,4)],[box(x,y,w,h)])
                        if overlap:
                            with self.assertRaisesRegex(ValueError,"Positive-area"):run(raw)
                        else:self.assertTrue(run(raw)["strictInteriorOverlapScreenPassed"])
