import unittest
from copy import deepcopy
from government.coordinated_recovery import schedule, retained_cases

class HoldingTest(unittest.TestCase):
    def fixtures(self):
        pools = {'staff': {'capacity': 100, 'demand': 20}, 'equipment': {'capacity': 20, 'demand': 0}}
        budget = dict(annualEnvelopeCents=3500,reservedCents=1900,unassignedCents=1600,allocatedCents=900,unallocatedReservedCents=1000)
        rows = {d:dict(attempts=2,failedCohort=2,additionalAllocationCents=cost*2,additionalResourceDemands={'staff':staff*2,'equipment':eq*2}) for d,cost,staff,eq in [('planning',100,8,0),('culture',10,3,1)]}
        opening = dict(resources=pools,simulatedBudget=budget,closingState={'core':{'housingEligible':2},'supplemental':{'culture':2}},programRecovery={d:{} for d in rows},additionalAllocationCents=0)
        target = dict(programRecovery=rows,additionalAllocationCents=220,resources={'staff':{'capacity':100,'demand':42},'equipment':{'capacity':20,'demand':2}})
        return opening,target
    def params(self):
        return dict(deadline=5,tick_capacity={'staff':8,'equipment':1},bounds={'planning':1,'culture':1},
                    outcomes={'planning':[(1,True),(1,True)],'culture':[(1,True),(1,True)]},
                    independent_launch_only=False,holding_capacity=[{'staff':8,'equipment':1} for _ in range(6)],
                    holding_demands={'planning':{'staff':8,'equipment':0},'culture':{'staff':3,'equipment':1}},
                    dependencies={'planning':[],'culture':[]})
    def test_capacity_and_original_behavior(self):
        o,t=self.fixtures(); a=self.params(); original=deepcopy((o,t,a))
        fixed=schedule(o,t,policy='fixed',**a); adapt=schedule(o,t,policy='isolate',**a)
        self.assertEqual(fixed['calendar'],adapt['calendar'])
        self.assertTrue(fixed['inFlightCapacityVerified'] and adapt['inFlightCapacityVerified'])
        self.assertEqual(fixed['simulatedBudget']['allocatedCents'],1120)
        self.assertEqual(adapt['simulatedBudget']['allocatedCents'],1010)
        self.assertEqual((o,t,a),original)
        old={k:v for k,v in a.items() if k not in ('holding_capacity','holding_demands','dependencies')};old['independent_launch_only']=True
        self.assertEqual(schedule(o,t,policy='isolate',**old)['simulatedBudget']['allocatedCents'],1010)
        self.assertFalse(schedule(o,t,policy='isolate',**old)['inFlightCapacityVerified'])
    def test_late_work_still_occupies_resource(self):
        o,t=self.fixtures();a=self.params(); a['outcomes']['culture']=[(3,False),(1,True)]
        result=schedule(o,t,policy='fixed',**a)
        self.assertTrue(result['inFlightCapacityVerified'])
        self.assertTrue(any(e['event']=='holding_capacity_blocked' and e['domain']=='planning' for e in result['events']))
        self.assertEqual(result['holdingOccupancy'][2]['held']['equipment'],1)
        self.assertEqual(result['holdingOccupancy'][3]['held']['equipment'],0)
        self.assertEqual(result['programs']['culture']['attempts'],1)
    def test_capacity_shrink_does_not_erase_pending_cost(self):
        o,t=self.fixtures();a=self.params();a['outcomes']['culture']=[(8,False),(1,True)]
        a['holding_capacity'][1]['equipment']=0
        r=schedule(o,t,policy='isolate',**a)
        self.assertFalse(r['inFlightCapacityVerified']);self.assertTrue(r['holdingViolations'])
        self.assertEqual(r['programs']['culture']['pending'],1)
        self.assertEqual(r['simulatedBudget']['allocatedCents'],910)
        self.assertEqual(r['pendingBeyondHorizon'],[{'domain':'culture','attempt':0,'launchTick':0}])
    def test_dependency_scope_and_cycle(self):
        o,t=self.fixtures();a=self.params();a['outcomes']['culture']=[(3,False),(1,True)];a['dependencies']['planning']=['culture']
        r=schedule(o,t,policy='isolate',**a)
        self.assertTrue(any(e['event']=='dependency_blocked' and e['domain']=='planning' for e in r['events']))
        self.assertEqual(r['programs']['planning']['attempts'],0)
        a['dependencies']['culture']=['planning']
        with self.assertRaisesRegex(ValueError,'Cyclic dependency'):schedule(o,t,policy='isolate',**a)
    def test_planner_rejects_holding_infeasible(self):
        o,t=self.fixtures();a=self.params();a['holding_capacity']=[{'staff':2,'equipment':1} for _ in range(6)]
        self.assertFalse(schedule(o,t,policy='fixed',**a)['admitted'])
        self.assertTrue(schedule(o,t,policy='none',**a)['admitted'])

class RetainedHoldingTest(unittest.TestCase):
    def test_retained_adverse_holding(self):
        from government import city_state as state
        from government import operating_world_service_recovery_public as public
        domains=('culture','economy','environment','planning','wellbeing')
        modes=('realistic','integrated')
        launch={'shared_staff_hours':20,'shared_equipment_hours':3,'shared_servicing_review_slots':1}
        unit={'shared_staff_hours':1,'shared_equipment_hours':0,'shared_servicing_review_slots':0}
        bounds={m:dict.fromkeys(domains,1) for m in modes}
        outcomes={m:{d:[(1,True),(1,True)] for d in domains} for m in modes}
        for m in modes:outcomes[m]['culture']=[(3,False),(1,True)]
        holding={m:[dict(unit) for _ in range(13)] for m in modes}
        demands={m:{d:dict(unit) for d in domains} for m in modes}
        dependency={m:{d:(['culture'] if d=='planning' else []) for d in domains} for m in modes}
        receipt=retained_cases(root=state.ROOT,deadline=12,tick_capacity=launch,bounds=bounds,
            outcomes=outcomes,independent_launch_only=False,holding_capacity=holding,
            holding_demands=demands,dependencies=dependency)
        self.assertEqual(receipt['recoveryResultId'],public.RESULT)
        for m in modes:
            a=receipt['worlds'][m];self.assertTrue(all(v['admitted'] for v in a.values()))
            self.assertEqual(a['fixed']['calendar'],a['isolate']['calendar'])
            self.assertEqual(a['none']['simulatedBudget']['allocatedCents'],88500000)
            self.assertTrue(a['isolate']['inFlightCapacityVerified'])
            self.assertEqual({d:a['isolate']['programs'][d]['completed'] for d in domains},
                             {'culture':0,'economy':1,'environment':1,'planning':0,'wellbeing':1})
            self.assertTrue(any(e['event']=='holding_capacity_blocked' and e['domain']=='economy' for e in a['isolate']['events']))
            self.assertTrue(any(e['event']=='dependency_blocked' and e['domain']=='planning' for e in a['isolate']['events']))
            for v in a.values():
                b=v['simulatedBudget'];self.assertEqual(b['annualEnvelopeCents'],350000000)
                self.assertEqual(b['reservedCents'],b['allocatedCents']+b['unallocatedReservedCents'])
                self.assertEqual(v['transferCents'],0);self.assertFalse(v['canonicalAdoption'])
                self.assertEqual(v['actualLedgerPostings'],[])
                self.assertEqual(sum(x['cents'] for x in v['additionalSimulatedLedger']),b['allocatedCents']-88500000)

if __name__=='__main__':unittest.main()
