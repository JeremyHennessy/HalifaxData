import copy
import tempfile
import unittest
from pathlib import Path
from government import city_state as state, reported_entity_context as c

class ReportedEntityContext(unittest.TestCase):
    def test_airport_report_reconciles_and_retains_revision(self):
        d,_=c.airport_transcription()
        self.assertEqual([x["total"] for x in d["rows"]],[3579293,3979785,4140668])
        self.assertEqual(d["revision"]["revised2025Total"]-d["revision"]["previous2025Total"],184)
        self.assertFalse(d["publisherComparison"]["discrepancyResolved"])
        self.assertEqual(round((526352-441053)*100/441053,1),19.3)
        self.assertEqual(d["publisherComparison"]["internationalGrowthPercentAsReported"],"19.8")
        self.assertFalse(d["originalSourceBytesRetained"])

    def test_context_binds_temporal_entities_without_current_claims(self):
        w,r=c.at_cutoff(state.ROOT,"2026-12-02")
        p=r["proposal"]
        self.assertEqual(p["snapshotId"],w["id"])
        self.assertEqual((p["entityCount"],p["factCount"],p["sourceCount"]),(2,17,2))
        self.assertEqual(sum(x["isReportedTotal"] for x in p["facts"]),3)
        self.assertTrue(all(x["districtId"] is None and x["geometry"] is None for x in p["entities"]))
        self.assertFalse(p["modelAdmissionAllowed"])
        self.assertEqual(p["actualLedgerPostings"],[])
        self.assertIsNone(p["currentCityConditions"])
        self.assertEqual(c.stable_components(state.ROOT,"2026-12-02"),c.stable_components(state.ROOT,"2026-12-03"))
        old,empty=c.at_cutoff(state.ROOT,"2026-12-01")
        self.assertEqual(empty["proposal"]["factCount"],0)
        with self.assertRaisesRegex(ValueError,"not yet known"):c.extension(old,source_ids=[c.AIRPORT])
        with self.assertRaises(ValueError):c.extension(w,source_ids=[c.AIRPORT,c.AIRPORT])
        frozen=c.extension(w,source_ids=[c.LIBRARY])
        self.assertEqual(frozen["proposal"]["factCount"],5)
        self.assertEqual(state.rebuild_proposal(w,frozen["proposal"]),frozen)

    def test_private_context_persists_reopens_and_rejects_forged_fact(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"state.sqlite"
            db=state.connect(path)
            try:
                first=c.execute(db,"2026-12-02")
                self.assertTrue(first["created"])
                self.assertEqual(first["history"]["recordCount"],2)
            finally:db.close()
            db=state.connect(path)
            try:
                self.assertEqual(state.check_history(db),first["history"])
                self.assertFalse(c.execute(db,"2026-12-02")["created"])
                bad=copy.deepcopy(first["record"]);bad["proposal"]["facts"][0]["value"]+=1
                bad["id"]=state.identity(bad["proposal"])
                with self.assertRaisesRegex(ValueError,"integrity mismatch"):state.append(db,"proposal",bad)
                self.assertEqual(state.check_history(db),first["history"])
            finally:db.close()

    def test_altered_airport_transcription_fails_closed(self):
        d,_=c.airport_transcription()
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/c.AIRPORT_PATH
            p.parent.mkdir(parents=True)
            p.write_bytes(state.canonical(d)+b"\n")
            self.assertEqual(c.airport_transcription(Path(tmp))[0],d)
            d["rows"][0]["domestic"]+=1
            p.write_bytes(state.canonical(d)+b"\n")
            with self.assertRaisesRegex(ValueError,"Exact airport transcription bytes"):c.airport_transcription(Path(tmp))
