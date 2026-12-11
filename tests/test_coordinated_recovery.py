from government.coordinated_recovery import schedule, retained_cases
from copy import deepcopy
import unittest

class ScheduleTest(unittest.TestCase):
    def fixtures(self):
        pools = {'staff': {'capacity': 100, 'demand': 20}, 'equipment': {'capacity': 20, 'demand': 0}}
        budget = dict(annualEnvelopeCents=3500,reservedCents=1900,unassignedCents=1600,allocatedCents=900,unallocatedReservedCents=1000)
        rows = {d:dict(attempts=2,failedCohort=2,additionalAllocationCents=cost*2,additionalResourceDemands={'staff':staff*2,'equipment':eq*2}) for d,cost,staff,eq in [('planning',100,8,0),('culture',10,3,1)]}
        opening = dict(resources=pools,simulatedBudget=budget,closingState={'core':{'housingEligible':2},'supplemental':{'culture':2}},programRecovery={d:{} for d in rows},additionalAllocationCents=0)
        target = dict(programRecovery=rows,additionalAllocationCents=220,resources={'staff':{'capacity':100,'demand':42},'equipment':{'capacity':20,'demand':2}})
        return opening,target
    def test_boundaries(self):
        o,t = self.fixtures(); original=deepcopy((o,t))
        kwargs=dict(independent_launch_only=True,deadline=5,tick_capacity={'staff':8,'equipment':1},bounds={'planning':1,'culture':1},outcomes={'planning':[(1,True),(1,True)],'culture':[(1,True),(1,True)]})
        fixed=schedule(o,t,policy='fixed',**kwargs); adapt=schedule(o,t,policy='isolate',**kwargs); none=schedule(o,t,policy='none',**kwargs)
        self.assertEqual(fixed['simulatedBudget']['allocatedCents'],1120)
        self.assertEqual(adapt['simulatedBudget']['allocatedCents'],1010)
        self.assertEqual(none['simulatedBudget'],o['simulatedBudget'])
        self.assertEqual(adapt['resources']['staff']['demand'],31)
        self.assertEqual(adapt['closingState'],{'core':{'housingEligible':1},'supplemental':{'culture':1}})
        self.assertEqual((o,t),original)
        kwargs['outcomes']['culture']=[(3,False),(1,True)]
        bad=schedule(o,t,policy='isolate',**kwargs)
        self.assertEqual(bad['programs']['culture']['breachTick'],1)
        self.assertEqual(bad['programs']['culture']['attempts'],1)
        self.assertEqual(bad['programs']['planning']['completed'],1)
        self.assertEqual(bad['calendar'],adapt['calendar'])
        kwargs['tick_capacity']['staff']=1
        self.assertFalse(schedule(o,t,policy='isolate',**kwargs)['admitted'])
        self.assertTrue(schedule(o,t,policy='none',**kwargs)['admitted'])
        kwargs['independent_launch_only']=False
        with self.assertRaisesRegex(ValueError, 'independent launch-only'):
            schedule(o,t,policy='isolate',**kwargs)

class RetainedScheduleTest(unittest.TestCase):
    def test_exact_period_seven(self):
        from government import city_state as state
        from government import operating_world_service_recovery_public as public
        domains = ('planning', 'wellbeing', 'environment', 'economy', 'culture')
        modes = ('realistic', 'integrated')
        b = {m: dict.fromkeys(domains, 1) for m in modes}
        o = {m: {d: [(1, True), (1, True)] for d in domains} for m in modes}
        receipt = retained_cases(root=state.ROOT, deadline=12,
                                 tick_capacity={'shared_staff_hours':20, 'shared_equipment_hours':3,
                                                'shared_servicing_review_slots':1},
                                 bounds=b, outcomes=o, independent_launch_only=True)
        self.assertEqual(receipt['recoveryResultId'], public.RESULT)
        for mode in modes:
            a = receipt['worlds'][mode]
            self.assertTrue(all(v['admitted'] for v in a.values()))
            self.assertEqual(a['fixed']['calendar'], a['isolate']['calendar'])
            self.assertEqual(a['none']['simulatedBudget']['allocatedCents'], 88500000)
            self.assertEqual(a['fixed']['simulatedBudget']['allocatedCents'], 94200000)
            self.assertEqual(a['isolate']['simulatedBudget']['allocatedCents'], 91350000)
            for d in domains:
                self.assertEqual(a['isolate']['programs'][d]['completed'], 1)
                self.assertEqual(a['isolate']['programs'][d]['attempts'], 1)
            for v in a.values():
                self.assertEqual(v['simulatedBudget']['annualEnvelopeCents'], 350000000)
                self.assertEqual(v['transferCents'], 0)
                self.assertFalse(v['canonicalAdoption'])
                self.assertFalse(v['inFlightCapacityVerified'])
                self.assertEqual(v['actualLedgerPostings'], [])


if __name__=='__main__': unittest.main()
