"""Private synthetic reassessment of already charged coordinated recovery work.

Replays the original schedule; never launches new work, allocates new money,
or observes a real service. A later horizon is a replay, not a second posting.
This is a persistence prerequisite, not a registered city-state proposal.
"""
from copy import deepcopy
import hashlib
import json


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _identity(value):
    return hashlib.sha256(_canonical(value)).hexdigest()


def bind_checkpoint(opening, targeted, *, scenario):
    """Build the private commitment that must be retained before continuation."""
    from government.coordinated_recovery import schedule
    _require(scenario.get('independent_launch_only') is False,
             'Explicit holding scenario required')
    replay = schedule(opening, targeted, **scenario)
    _require(replay.get('admitted') is True, 'Admitted schedule required')
    body = {'schemaVersion': 'coordinated-checkpoint-v1', 'prior': replay,
            'inputDigest': _identity([opening, targeted, scenario])}
    return {'body': body, 'id': _identity(body)}


def reassess(opening, targeted, *, checkpoint, expected_checkpoint_id, scenario, later_capacity):
    """Settle pending work from a privately retained checkpoint identity.

    Expected identity must come from the previously retained private record,
    not be generated from the continuation request. Later capacities cover
    consecutive ticks; outcomes are disclosed only at their simulated due tick.
    No private tape, new launch, or actual posting is returned.
    """
    replay = bind_checkpoint(opening, targeted, scenario=scenario)
    _require(replay['id'] == expected_checkpoint_id and
             _canonical(checkpoint) == _canonical(replay),
             'Exact prior checkpoint and input commitment required')
    result = _settle(replay['body']['prior'], scenario, later_capacity)
    result['priorCheckpointId'] = expected_checkpoint_id
    return result


def _settle(prior, scenario, later_capacity):
    start = prior['reassessmentTick']
    _require(type(later_capacity) is list and 1 <= len(later_capacity) <= 100,
             'Bounded consecutive continuation required')
    pools = prior['resources']
    _require(all(type(row) is dict and set(row) == set(pools) and
                 all(type(v) is int and v >= 0 for v in row.values())
                 for row in later_capacity), 'Exact later capacity required')
    assumptions = prior['holdingAssumptions']
    demands = assumptions['demands']
    pending = deepcopy(prior['pendingBeyondHorizon'])
    programs = deepcopy(prior['programs'])
    stock = deepcopy(prior['closingState'])
    events, occupancy, violations = [], [], []
    for tick, capacity in enumerate(later_capacity, start + 1):
        for item in list(pending):
            d, n, launch = item['domain'], item['attempt'], item['launchTick']
            lag, success = scenario['outcomes'][d][n]
            due = launch + lag
            _require(due > start, 'Pending work already due at opening')
            if due == tick:
                pending.remove(item)
                programs[d]['pending'] -= 1
                if success:
                    programs[d]['completed'] += 1
                    group, key = ('core', 'housingEligible') if d == 'planning' else ('supplemental', d)
                    _require(stock[group][key] > 0, 'Completion exceeds remaining stock')
                    stock[group][key] -= 1
                events.append({'tick': tick, 'domain': d, 'attempt': n,
                               'event': 'result', 'success': success})
        held = {k: sum(demands[item['domain']][k] for item in pending) for k in pools}
        excess = {k: held[k] - capacity[k] for k in pools if held[k] > capacity[k]}
        if excess:
            violations.append({'tick': tick, 'excess': excess})
        occupancy.append({'tick': tick, 'held': held, 'capacity': deepcopy(capacity)})
    _require(all(row['pending'] == sum(item['domain'] == d for item in pending)
                 and 0 <= row['completed'] <= row['attempts'] - row['pending']
                 for d, row in programs.items()), 'Pending conservation failed')
    return {'schemaVersion': 'coordinated-reassessment-v1',
            'priorDigest': hashlib.sha256(_canonical(prior)).hexdigest(),
            'fromTick': start, 'reassessmentTick': start + len(later_capacity),
            'programs': programs, 'closingState': stock,
            'simulatedBudget': deepcopy(prior['simulatedBudget']), 'resources': deepcopy(pools),
            'newSimulatedLedger': [], 'newLaunches': 0, 'newAllocationCents': 0,
            'events': events, 'holdingOccupancy': occupancy, 'holdingViolations': violations,
            'priorHoldingViolations': deepcopy(prior['holdingViolations']),
            'pendingBeyondHorizon': pending,
            'inFlightCapacityVerified': not (prior['holdingViolations'] or violations or pending),
            'actualOutcomes': None, 'actualLedgerPostings': [], 'realWorldActionAllowed': False,
            'canonicalAdoption': False, 'empiricalModelValidated': False}
