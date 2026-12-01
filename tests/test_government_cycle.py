import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, cycle, shared_resources

def config():
    pools = dict.fromkeys(shared_resources.POOLS)
    return {"schemaVersion":cycle.VERSION,"cutoff":"2026-11-30","mode":"realistic",
            "assessment":{"budgetCents":1000,"unitCostCents":200,"staffCapacity":10,"alternativeId":"full_envelope"},
            "mobility":{"observations":100,"onTime":71,"targetBasisPoints":8500,"budgetCents":1000,
                        "costPerAttemptCents":100,"attemptCapacity":20,"alternativeId":"full_envelope"},
            "housing":{"eligibleUnits":20,"planningCapacity":15,"servicingCapacity":12,
                       "constructionCapacity":8,"budgetCents":2000,"supportPerUnitCents":250,
                       "alternativeId":"full_envelope"},
            "sharedEnvelopeCents":3000,"opinions":dict.fromkeys(("legal","finance","science","audit"),"not_reviewed"),
            "votes":None,"window":{"startInclusive":"2026-12-01","endExclusive":"2027-12-01"},
            "resourceCapacities":pools.copy(),
            "resourceDemands":{k:pools.copy() for k in ("hrm-facilities","hrm-transit","hrm-planning")}}

class OfflineCycleTests(unittest.TestCase):
    def test_parse_and_preflight(self):
        with self.assertRaises(ValueError):cycle.parse(b'{"x":1,"x":2}')
        with self.assertRaises(ValueError):cycle.parse(b'{"x":NaN}')
        with self.assertRaises(ValueError):cycle.parse(b' '*65537)
        c=config()
        self.assertEqual(cycle.parse(json.dumps(c).encode()),c)
        records,result=cycle.prepare(c)
        self.assertEqual(len(records),8)
        self.assertEqual(len(set(result["recordIds"])),8)
        self.assertEqual(result["budgetCheck"]["envelopeShortfallCents"],1000)
        self.assertEqual(result["resourceCheck"],"unknown")
        self.assertFalse(result["fictionalReview"]["fictionalReviewClear"])
        self.assertIsNone(result["fictionalBallot"])
        self.assertFalse(result["actualDecisionAdopted"])
        self.assertTrue(all(r["realHalifaxObserved"] is None for r in result["prospectiveMetrics"]))
        self.assertEqual(cycle.prepare(c)[1],result)

    def test_preflight_fails_before_append(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=state.connect(Path(tmp)/"private.sqlite")
            try:
                c=config(); c["resourceDemands"]["hrm-planning"].pop("shared_staff_hours")
                with self.assertRaises(ValueError):cycle.execute(db,c)
                self.assertEqual(state.check_history(db)["recordCount"],0)
                c=config(); c["votes"]=["yes","yes","fabricated"]
                with self.assertRaises(ValueError):cycle.execute(db,c)
                self.assertEqual(state.check_history(db)["recordCount"],0)
            finally:db.close()

    def test_complete_cycle_retry_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"private.sqlite"
            db=state.connect(path)
            c=config()
            # Inject a failure before the fourth append. The valid prefix must
            # remain replayable and a retry must reuse its exact record IDs.
            real_append=state.append
            calls=[]
            def interrupted(*args,**kwargs):
                calls.append(1)
                if len(calls)==4:raise RuntimeError("injected interruption")
                return real_append(*args,**kwargs)
            try:
                with patch.object(state,"append",side_effect=interrupted):
                    with self.assertRaises(RuntimeError):cycle.execute(db,c)
                self.assertEqual(state.check_history(db)["recordCount"],3)
                result=cycle.execute(db,c)
                self.assertEqual(result["createdRecords"],5)
                self.assertEqual(result["afterRecordCount"],8)
                self.assertTrue(result["localReplayPassed"])
                self.assertFalse(result["atomicCycle"])
                head=result["historyHead"]
            finally:db.close()
            db=state.connect(path)
            try:
                repeat=cycle.execute(db,c)
                self.assertEqual(repeat["createdRecords"],0)
                self.assertEqual(repeat["historyHead"],head)
                self.assertEqual(repeat["cycleId"],result["cycleId"])
                self.assertEqual(state.check_history(db)["recordCount"],8)
            finally:db.close()

    def test_explicit_fictional_votes_do_not_adopt_actual_decision(self):
        c=config();c["sharedEnvelopeCents"]=4000
        c["opinions"]=dict.fromkeys(c["opinions"],"no_concern_assumed")
        c["votes"]=["yes","yes","no"]
        records,result=cycle.prepare(c)
        self.assertEqual(len(records),9)
        self.assertTrue(result["fictionalBallot"]["recommendedForSimulationOnly"])
        self.assertFalse(result["actualDecisionAdopted"])
        self.assertFalse(result["independentReviewCompleted"])
        self.assertEqual(result["actualLedgerPostings"],[])
