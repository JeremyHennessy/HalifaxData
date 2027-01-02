"""Bounded schedule adapter for the retained period-seven recovery alternative.

No source transport, persistence or publication. Tick capacities and response
sequences are explicit synthetic assumptions, never inferred from annual totals.
"""
from copy import deepcopy


def require(ok, message):
    if not ok:
        raise ValueError(message)


def nonnegative(x):
    return type(x) is int and x >= 0


def schedule(opening, targeted, *, deadline, tick_capacity, bounds, outcomes, policy, independent_launch_only,
             holding_capacity=None, holding_demands=None, dependencies=None):
    """Reserve a common fixed calendar; adaptive mode cancels only own future work.

    outcomes[domain][attempt] is (positive lag, binary completion). The planner
    uses only declared bounds; realized outcomes enter at their observed tick.
    A rejected greedy packing is not proof that every possible schedule fails.
    Explicit holding mode adds a time-varying, separately assumed occupancy
    envelope; annual resource totals and launch demands do not imply occupancy.
    Dependencies propagate observed response-bound failures to future launches,
    not prerequisite completion, actual causal links or retroactive cancellation.
    Admission is declared-calendar feasibility, not successful realized delivery.
    """
    require(type(deadline) is int and 1 <= deadline <= 100 and policy in
            ('none', 'fixed', 'isolate'), 'Invalid scheduling contract')
    require(type(independent_launch_only) is bool, 'Explicit independent launch-only scenario required')
    if independent_launch_only:
        require(holding_capacity is holding_demands is dependencies is None,
                'Launch-only scenario cannot ignore holding or dependency assumptions')
    else:
        require(holding_capacity is not None and holding_demands is not None and dependencies is not None,
                'Explicit independent launch-only scenario or complete holding/dependency assumptions required')
    pools = opening['resources']
    require(set(tick_capacity) == set(pools) and all(nonnegative(v) for v in tick_capacity.values()), 'Explicit tick capacity required')
    budget = deepcopy(opening['simulatedBudget'])
    resources = deepcopy(pools)
    closing = deepcopy(opening['closingState'])
    rows = targeted['programRecovery']
    require(set(rows) == set(opening['programRecovery']) and opening['additionalAllocationCents'] == 0,
            'Matched no-action opening required')
    active = {d: r for d, r in rows.items() if r['attempts'] > 0}
    require(set(bounds) == set(outcomes) == set(active), 'Exact active program assumptions required')
    if not independent_launch_only:
        require(type(holding_capacity) is list and len(holding_capacity) == deadline+1
                and all(type(c) is dict and set(c) == set(pools) and all(nonnegative(v) for v in c.values())
                        for c in holding_capacity), 'Exact per-tick holding capacity required')
        require(type(holding_demands) is dict and set(holding_demands) == set(active)
                and all(type(c) is dict and set(c) == set(pools) and all(nonnegative(v) for v in c.values())
                        for c in holding_demands.values()), 'Exact per-attempt holding demand required')
        require(type(dependencies) is dict and set(dependencies) == set(active)
                and all(type(v) is list and len(v) == len(set(v)) and set(v) <= set(active)-{d}
                        for d, v in dependencies.items()), 'Exact scoped dependency map required')
        # Dependencies are explicit assumptions about response-bound failures,
        # not inferred causal relationships between real departments.
        def ancestors(d, path):
            require(d not in path, 'Cyclic dependency map')
            return set(dependencies[d]).union(*(ancestors(a, path | {d}) for a in dependencies[d]))
        dependency_closure = {d: ancestors(d, set()) for d in active}
    coeff, costs = {}, {}
    for d, r in active.items():
        n = r['attempts']
        require(nonnegative(n) and n <= r['failedCohort'] and type(bounds[d]) is int and 1 <= bounds[d] <= deadline,
                'Invalid cohort or declared response bound')
        require(len(outcomes[d]) == n and all(type(lag) is int and lag > 0 and type(success) is bool
                for lag, success in outcomes[d]), 'Invalid response sequence')
        cost, rem = divmod(r['additionalAllocationCents'], n)
        require(nonnegative(cost) and not rem, 'Nonintegral attempt cost')
        costs[d] = cost
        require(set(r['additionalResourceDemands']) == set(pools), 'Resource identity mismatch')
        coeff[d] = {}
        for k, v in r['additionalResourceDemands'].items():
            c, rem = divmod(v, n)
            require(nonnegative(c) and not rem, 'Nonintegral attempt demand')
            coeff[d][k] = c
    require(sum(r['additionalAllocationCents'] for r in rows.values()) == targeted['additionalAllocationCents']
            <= budget['unallocatedReservedCents'], 'Target allocation mismatch')
    for k, pool in pools.items():
        demand = sum(r['additionalResourceDemands'][k] for r in rows.values())
        require(pool['demand'] + demand == targeted['resources'][k]['demand'] <= pool['capacity']
                == targeted['resources'][k]['capacity'], 'Target resource mismatch')
    # Plan before reading any realization. A slot is charged for every launch,
    # not for a successful outcome. All policies use the identical reservation.
    used = [dict.fromkeys(pools, 0) for _ in range(deadline)]
    held = [dict.fromkeys(pools, 0) for _ in range(deadline+1)]
    calendar = []
    for d in sorted(active if policy != 'none' else {}, key=lambda d: (deadline-bounds[d], d)):
        earliest = 0
        for n in range(active[d]['attempts']):
            tick = next((t for t in range(earliest, deadline-bounds[d]+1)
                         if all(used[t][k]+coeff[d][k] <= tick_capacity[k] for k in pools)
                         and (independent_launch_only or all(held[u][k]+holding_demands[d][k] <= holding_capacity[u][k]
                             for u in range(t,t+bounds[d]) for k in pools))), None)
            if tick is None:
                return {'admitted': False, 'reason': 'conservative_calendar_not_packed', 'policy': policy}
            for k in pools:
                used[tick][k] += coeff[d][k]
            if not independent_launch_only:
                for u in range(tick,tick+bounds[d]):
                    for k in pools:
                        held[u][k] += holding_demands[d][k]
            calendar.append((tick, d, n))
            earliest = tick+1
    calendar.sort()
    result = {d: {'attempts': 0, 'completed': 0, 'breachTick': None, 'pending': 0} for d in rows}
    pending, events, ledger = [], [], []
    occupancy, violations = [], []
    def actual_holding():
        return {k: sum(holding_demands[d][k] for _, _, d, _, _ in pending) for k in pools}
    for t in range(deadline+1):
        for due, start, d, n, success in list(pending):
            if due == t:
                pending.remove((due, start, d, n, success))
                result[d]['completed'] += int(success)
                events.append({'tick': t, 'domain': d, 'attempt': n, 'event': 'result', 'success': success})
        for due, start, d, n, success in pending:
            if t >= start+bounds[d] and result[d]['breachTick'] is None:
                result[d]['breachTick'] = t
                events.append({'tick': t, 'domain': d, 'event': 'bound_breach'})
        if not independent_launch_only:
            failed = {d for d in active if result[d]['breachTick'] is not None}
            current = actual_holding()
            over = {k: current[k]-holding_capacity[t][k] for k in pools if current[k] > holding_capacity[t][k]}
            if over:
                # Already-launched work remains charged and occupied; a capacity
                # breach cannot be hidden by releasing it before observation.
                violations.append({'tick': t, 'excess': over})
        for tick, d, n in calendar:
            if tick != t or policy == 'none':
                continue
            r = result[d]
            if policy == 'isolate' and (r['completed'] or r['breachTick'] is not None):
                events.append({'tick': t, 'domain': d, 'attempt': n, 'event': 'cancel_unlaunched'})
                continue
            if not independent_launch_only:
                if dependency_closure[d] & failed:
                    events.append({'tick': t, 'domain': d, 'attempt': n, 'event': 'dependency_blocked'})
                    continue
                current = actual_holding()
                if any(current[k]+holding_demands[d][k] > holding_capacity[t][k] for k in pools):
                    events.append({'tick': t, 'domain': d, 'attempt': n, 'event': 'holding_capacity_blocked'})
                    continue
            lag, success = outcomes[d][n]
            pending.append((t+lag, t, d, n, success))
            r['attempts'] += 1
            events.append({'tick': t, 'domain': d, 'attempt': n, 'event': 'launch'})
        if not independent_launch_only:
            occupancy.append({'tick': t, 'held': actual_holding(), 'capacity': deepcopy(holding_capacity[t])})
    for _, _, d, _, _ in pending:
        result[d]['pending'] += 1
    for d, r in result.items():
        if not r['attempts']:
            continue
        cents = r['attempts']*costs[d]
        budget['allocatedCents'] += cents
        budget['unallocatedReservedCents'] -= cents
        for k in pools:
            resources[k]['demand'] += r['attempts']*coeff[d][k]
        stock, key = (closing['core'], 'housingEligible') if d == 'planning' else (closing['supplemental'], d)
        require(r['completed'] <= rows[d]['failedCohort'] <= stock[key], 'Recovery stock mismatch')
        stock[key] -= r['completed']
        ledger.append({'world': 'simulation', 'perimeter': 'hrm_experimental_envelope', 'currency': 'CAD',
                       'stage': 'modeled_coordinated_recovery_allocation', 'domain': d,
                       'debit': 'simulated_program_allocation', 'credit': 'simulated_available_capacity', 'cents': cents})
    require(budget['annualEnvelopeCents'] == budget['reservedCents']+budget['unassignedCents']
            and budget['reservedCents'] == budget['allocatedCents']+budget['unallocatedReservedCents']
            and budget['unallocatedReservedCents'] >= 0 and all(v['demand'] <= v['capacity'] for v in resources.values()),
            'Closing resource conservation failed')
    require(sum(x['cents'] for x in ledger) == budget['allocatedCents']-opening['simulatedBudget']['allocatedCents'], 'Ledger mismatch')
    receipt = {'admitted': True, 'policy': policy, 'calendar': calendar, 'events': events, 'programs': result,
            'simulatedBudget': budget, 'resources': resources, 'closingState': closing, 'additionalSimulatedLedger': ledger,
            'transferCents': 0, 'actualOutcomes': None, 'actualLedgerPostings': [], 'realWorldActionAllowed': False,
            'canonicalAdoption': False, 'empiricalModelValidated': False, 'reassessmentTick': deadline,
            'independentLaunchOnlyAssumed': independent_launch_only, 'inFlightCapacityVerified': False}
    if not independent_launch_only:
        receipt.update(holdingAssumptions={'capacity': deepcopy(holding_capacity), 'demands': deepcopy(holding_demands),
                                          'dependencies': deepcopy(dependencies)},
                       holdingOccupancy=occupancy, holdingViolations=violations,
                       pendingBeyondHorizon=[{'domain': d, 'attempt': n, 'launchTick': start}
                                             for _, start, d, n, _ in pending],
                       inFlightCapacityVerified=not violations and not pending,
                       capacityCheckedThroughTick=deadline)
    return receipt


def retained_cases(*, root, deadline, tick_capacity, bounds, outcomes, independent_launch_only,
                   holding_capacity=None, holding_demands=None, dependencies=None):
    """Bind to authenticated existing recovery identity, never replace its history."""
    from government import operating_world_progression_public as progression
    from government import operating_world_service_recovery as recovery
    from government import operating_world_service_recovery_public as public
    expected, _, _ = progression.canonical_records(root)
    baseline = expected[-1][1]
    wrapper = next(obj for kind, obj in expected if kind == 'snapshot' and obj['id'] == baseline['proposal']['snapshotId'])
    obj = recovery.evaluate(wrapper, baseline, root=root)
    require(obj['id'] == public.RECORD, 'Retained recovery identity mismatch')
    # Recompute the complete authenticated result, not merely its record label.
    projection = public.public_projection(root, expected=expected)
    require(projection['resultId'] == public.RESULT, 'Retained recovery result mismatch')
    worlds = obj['proposal']['worlds']
    require(set(bounds) == set(outcomes) == set(worlds), 'Separate world assumptions required')
    if independent_launch_only:
        require(holding_capacity is holding_demands is dependencies is None,
                'Launch-only scenario cannot ignore holding or dependency assumptions')
    else:
        require(all(type(x) is dict and set(x) == set(worlds)
                    for x in (holding_capacity, holding_demands, dependencies)),
                'Separate world holding/dependency assumptions required')
    result = {}
    for mode, w in worlds.items():
        primary = next(f for f in w['fixtures'] if f['timeCap'] == 20 and f['realizationBp'] == 5000)
        a = primary['alternatives']
        result[mode] = {p: schedule(a['no_retry'], a['targeted'], deadline=deadline, tick_capacity=tick_capacity,
                                    bounds=bounds[mode], outcomes=outcomes[mode], policy=p,
                                    independent_launch_only=independent_launch_only,
                                    holding_capacity=None if independent_launch_only else holding_capacity[mode],
                                    holding_demands=None if independent_launch_only else holding_demands[mode],
                                    dependencies=None if independent_launch_only else dependencies[mode])
                        for p in ('none', 'fixed', 'isolate')}
    return {'baselinePairId': progression.PAIR, 'recoveryResultId': public.RESULT, 'worlds': result,
            'classification': 'synthetic_schedule_candidate_not_persistent_execution'}
