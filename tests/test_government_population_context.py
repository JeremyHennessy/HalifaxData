import copy
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from government import city_state as state, population_context as context, population_evidence as evidence, statcan_journal as journal, statcan_population as source, history_view

ROOT=state.ROOT

class PopulationContext(unittest.TestCase):
    def test_exact_capture_bound_to_snapshot(self):
        p=evidence.public_projection(ROOT)
        base=state.snapshot(ROOT,p["availableByDate"])
        x=context.extension(base);body=x["proposal"]
        self.assertEqual(body["snapshotId"],base["id"])
        self.assertEqual(body["assumptions"]["attemptId"],p["attemptId"])
        self.assertEqual(body["sourceReceipt"]["rawSha256"],p["rawSha256"])
        self.assertEqual(body["sourceReceipt"]["vectorId"],p["vectorId"])
        self.assertEqual([(f["observationDate"],f["value"]) for f in body["facts"]],
                         [(f["referenceDate"],f["persons"]) for f in p["observations"]])
        self.assertTrue(all(not f["currentStatusVerified"] and not f["actualLedgerEligible"] for f in body["facts"]))
        self.assertIsNone(body["currentPopulation"]);self.assertIsNone(body["districtPopulation"])
        self.assertEqual(body["actualLedgerPostings"],[])
        self.assertEqual(body["decision"]["status"],"not_a_decision")
        self.assertEqual(base,state.snapshot(ROOT,p["availableByDate"]))
        self.assertEqual(x,context.extension(base,attempt_id=p["attemptId"]))
        previous=(state.date(p["availableByDate"])-dt.timedelta(days=1)).isoformat()
        with self.assertRaisesRegex(ValueError,"not available at snapshot cutoff"):
            context.extension(state.snapshot(ROOT,previous),attempt_id=p["attemptId"])

    def test_persist_reopen_and_forgery_refusal(self):
        p=evidence.public_projection(ROOT);base=state.snapshot(ROOT,p["availableByDate"])
        x=context.extension(base)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"simulation.sqlite";db=state.connect(path)
            try:
                with self.assertRaises(ValueError):state.append(db,"proposal",x)
                state.append(db,"snapshot",base)
                earlier=state.check_history(db)
                self.assertTrue(state.append(db,"proposal",x)["created"])
                self.assertFalse(state.append(db,"proposal",x)["created"])
                after=state.check_history(db)
                self.assertEqual(after["records"][:1],earlier["records"])
                self.assertEqual(after["recordCount"],2)
                forged=copy.deepcopy(x);forged["proposal"]["facts"][0]["value"]+=1
                forged["id"]=state.identity(forged["proposal"])
                with self.assertRaises(ValueError):state.append(db,"proposal",forged)
                self.assertEqual(state.check_history(db),after)
            finally:db.close()
            result=history_view.inspect(path)
            self.assertEqual(result["recordCount"],2)
            self.assertTrue(result["fullLocalReplayPassed"])
            self.assertEqual(result["records"][1]["schemaVersion"],context.VERSION)
            self.assertEqual(result["records"][1]["decisionStatus"],"not_a_decision")

    def test_later_capture_does_not_rewrite_frozen_context(self):
        # Test-only later recapture using retained source bodies; not an acquired observation.
        checkpoint,files=evidence.load_checkpoint(ROOT);p=source.policy(ROOT)
        last=journal.inspect(files,p)["last"];attempt=last["attemptId"]
        base=state.snapshot(ROOT,journal.timestamp(last["finishedAt"]).date().isoformat())
        prior=context.extension(base,attempt_id=attempt)
        new_id=f"{int(attempt)+1:06d}"
        r=journal.load_json(files,"attempts/"+attempt+"/reservation.json")
        o=journal.load_json(files,"attempts/"+attempt+"/outcome.json")
        later=journal.timestamp(last["finishedAt"])+dt.timedelta(days=p["cadenceDays"]+1)
        r={**r,"attemptId":new_id,"reservedAt":later.isoformat()}
        o={**o,"attemptId":new_id,"reservationId":journal.identity(r),"finishedAt":later.isoformat()}
        extended=dict(files)
        extended["attempts/"+new_id+"/reservation.json"]=journal.encode(r)
        extended["attempts/"+new_id+"/outcome.json"]=journal.encode(o)
        with patch.object(evidence,"load_checkpoint",return_value=(checkpoint,extended)):
            self.assertEqual(context.extension(base,attempt_id=attempt),prior)
            self.assertEqual(context.extension(base),prior)
            new_base=state.snapshot(ROOT,later.date().isoformat())
            newer=context.extension(new_base)
            self.assertEqual(newer["proposal"]["assumptions"]["attemptId"],new_id)
            self.assertNotEqual(newer["proposal"]["sourceReceiptId"],prior["proposal"]["sourceReceiptId"])
            self.assertEqual(newer["proposal"]["facts"][0]["value"],prior["proposal"]["facts"][0]["value"])

if __name__=="__main__":unittest.main()
