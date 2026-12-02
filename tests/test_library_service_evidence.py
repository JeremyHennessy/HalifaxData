import json
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, library_service_evidence as lib

class LibraryServiceEvidence(unittest.TestCase):
    def test_actual_cross_reported_historical_scope(self):
        r=lib.public_projection()
        self.assertEqual(r["snapshotId"],state.snapshot(state.ROOT,"2026-12-02")["id"])
        self.assertEqual({x["measure"]:x["value"] for x in r["facts"]},lib.EXPECTED)
        self.assertEqual(r["factCount"],5)
        self.assertEqual(r["period"]["start"],"2024-04-01")
        self.assertEqual(r["period"]["endInclusive"],"2025-03-31")
        self.assertTrue(r["sourceReportsAgree"])
        self.assertFalse(r["independentMeasurementCorroboration"])
        self.assertFalse(r["originalSourceBytesRetained"])
        self.assertFalse(r["modelAdmissionAllowed"])
        self.assertFalse(r["collectionAuthorized"])
        self.assertIsNone(r["currentServiceDemand"])
        self.assertFalse(r["accessObservation"]["retryAllowed"])
        self.assertEqual(r["projectionId"],state.identity({k:v for k,v in r.items() if k!="projectionId"}))
    def test_altered_transcription_fails_closed(self):
        d,_=lib.transcription()
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/lib.PATH
            p.parent.mkdir(parents=True)
            p.write_bytes(state.canonical(d)+b"\n")
            self.assertEqual(lib.transcription(Path(temp))[0],d)
            d["documents"][1]["values"]["visits"]+=1
            p.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaisesRegex(ValueError,"Exact transcription bytes"):lib.transcription(Path(temp))
