import copy
import unittest
from government import city_state as state, operating_world_paired_public as public
from government import operating_world_paired_progression as progression
from government import operating_world_progression_execution as execution
from government import operating_world as world
from government import operating_world_progression_public as retained

class ProgressionReceiptContract(unittest.TestCase):
    def test_registered_request_and_semantic_receipt(self):
        request = execution.registered_request()
        self.assertEqual(request["expectedParent"], public.PAIR)
        self.assertEqual(request["period"], 7)
        for key, value in (("expectedParent", "invalid"), ("period", 6),
                           ("cutoff", "invalid"), ("classification", "actual")):
            bad = {**request, key: value}
            with self.assertRaises(ValueError):
                execution.validate_request(bad)
        prior, _, _ = public.canonical_records()
        parent = prior[-1][1]
        wrapper = state.snapshot(state.ROOT, request["cutoff"])
        agenda = world.frozen_agenda(wrapper, parent["proposal"]["assumptions"]["agenda"], state.ROOT)
        obj = progression.evaluate(wrapper, parent=progression.parent_info(parent),
                                   agenda=agenda["proposal"]["assumptions"], period=7)
        additions = [("proposal", obj)]
        # Fixture tests semantic replay only, not actual workflow execution.
        result = execution.result_body(request, prior, additions, obj)
        self.assertEqual(execution.reconstruct(prior, result), additions)
        self.assertEqual(result, retained.receipt()["result"])
        self.assertEqual(obj["id"], retained.PAIR)
        self.assertEqual(result["privateRecordCount"], 16)
        self.assertEqual(result["actualLedgerPostings"], [])
        self.assertFalse(result["scheduledCycleExecutionEstablished"])
        for key, value in (("addedRecordIds", []), ("pairId", public.PAIR),
                           ("actualOutcomes", {}), ("scheduledCycleExecutionEstablished", True)):
            bad = copy.deepcopy(result)
            bad[key] = value
            with self.assertRaises(ValueError):
                execution.reconstruct(prior, bad)
