import unittest
from copy import deepcopy
from government.coordinated_reassessment import _settle, reassess, bind_checkpoint


class ReassessmentTest(unittest.TestCase):
    def fixture(self):
        # Exact-shaped synthetic pending receipt: an already charged culture
        # intervention, started at tick 0, remains outstanding at tick 5.
        prior = {'reassessmentTick': 5, 'resources': {'staff': {'capacity': 100, 'demand': 23}},
                 'simulatedBudget': {'allocatedCents': 910},
                 'closingState': {'core': {'housingEligible': 2}, 'supplemental': {'culture': 2}},
                 'programs': {'culture': {'attempts': 1, 'completed': 0, 'pending': 1, 'breachTick': 1}},
                 'holdingAssumptions': {'demands': {'culture': {'staff': 3}}},
                 'pendingBeyondHorizon': [{'domain': 'culture', 'attempt': 0, 'launchTick': 0}],
                 'holdingViolations': []}
        return prior, {'outcomes': {'culture': [(8, True)]}}

    def test_late_success_no_second_allocation(self):
        p, s = self.fixture(); original = deepcopy((p, s))
        r = _settle(p, s, [{'staff': 3}] * 3)
        self.assertEqual(r['events'], [{'tick': 8, 'domain': 'culture', 'attempt': 0,
                                       'event': 'result', 'success': True}])
        self.assertEqual(r['closingState']['supplemental']['culture'], 1)
        self.assertEqual(r['programs']['culture']['pending'], 0)
        self.assertEqual(r['simulatedBudget'], p['simulatedBudget'])
        self.assertEqual(r['resources'], p['resources'])
        self.assertEqual(r['newSimulatedLedger'], [])
        self.assertTrue(r['inFlightCapacityVerified'])
        self.assertEqual((p, s), original)
        self.assertEqual(r, _settle(p, s, [{'staff': 3}] * 3))

    def test_pending_and_adverse_capacity(self):
        p, s = self.fixture()
        r = _settle(p, s, [{'staff': 2}, {'staff': 3}])
        self.assertEqual(r['events'], [])
        self.assertEqual(r['pendingBeyondHorizon'], p['pendingBeyondHorizon'])
        self.assertEqual(r['holdingViolations'], [{'tick': 6, 'excess': {'staff': 1}}])
        self.assertFalse(r['inFlightCapacityVerified'])
        p['holdingViolations'] = [{'tick': 1, 'excess': {'staff': 1}}]
        s['outcomes']['culture'][0] = (8, False)
        r = _settle(p, s, [{'staff': 3}] * 3)
        self.assertEqual(r['closingState'], p['closingState'])
        self.assertEqual(r['priorHoldingViolations'], p['holdingViolations'])
        self.assertFalse(r['inFlightCapacityVerified'])

    def test_invalid_continuation_rejected(self):
        p, s = self.fixture()
        for capacity in ([], [{'staff': -1}], [{'other': 3}], [{'staff': True}]):
            with self.assertRaises(ValueError):
                _settle(p, s, capacity)

    def test_actual_schedule_receipt_replay(self):
        from test_holding import HoldingTest
        from government.coordinated_recovery import schedule
        fixture = HoldingTest()
        o, t = fixture.fixtures(); a = fixture.params()
        a['outcomes']['culture'] = [(8, True), (1, True)]
        scenario = dict(a, policy='isolate')
        c = bind_checkpoint(o, t, scenario=scenario)
        p = schedule(o, t, **scenario)
        kwargs = dict(checkpoint=c, expected_checkpoint_id=c['id'], scenario=scenario,
                      later_capacity=[{'staff': 8, 'equipment': 1}] * 3)
        r = reassess(o, t, **kwargs)
        self.assertEqual(r['simulatedBudget'], p['simulatedBudget'])
        self.assertEqual(r['programs']['culture']['completed'], 1)
        self.assertEqual(r['pendingBeyondHorizon'], [])
        bad = deepcopy(c); bad['body']['prior']['simulatedBudget']['allocatedCents'] += 1
        with self.assertRaisesRegex(ValueError, 'Exact prior checkpoint'):
            reassess(o, t, **dict(kwargs, checkpoint=bad))
        changed = deepcopy(scenario); changed['outcomes']['culture'][0] = (8, False)
        # The original schedule cannot observe this late change. The separate
        # private input commitment must nevertheless reject it.
        self.assertEqual(schedule(o, t, **changed), p)
        with self.assertRaisesRegex(ValueError, 'Exact prior checkpoint'):
            reassess(o, t, **dict(kwargs, scenario=changed))
