import tempfile
import unittest
from pathlib import Path
from government import city_state as state, road_inspection_pilot as pilot

class RoadInspectionPilotTests(unittest.TestCase):
    def test_prospective_scope(self):
        p=pilot.public_projection()
        d=p["record"]
        self.assertEqual(d["parentBriefId"],"municipal-service-review-2026-12-01")
        self.assertEqual([x["id"] for x in d["alternatives"]],["manual","assisted","defer"])
        self.assertEqual(len(d["metrics"]),5)
        self.assertTrue(all(d[k] is False for k in pilot.FLAGS))
        self.assertTrue(all(d[k] is None for k in pilot.UNKNOWN))
        self.assertFalse(d["accessObservation"]["retryAllowed"])
        self.assertEqual(p["projectionId"],state.identity({k:v for k,v in p.items() if k!="projectionId"}))
