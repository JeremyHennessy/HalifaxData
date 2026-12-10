"""Offline period-seven retry feasibility; not a registered transition or public result.
Input: exact public-context.js from accepted release 094a578 (no source transport).
One retry per previously unsuccessful modeled unit; new time/eligibility assumption.
"""
import hashlib
import json
import sys
from pathlib import Path

PROJECTION = 'd351ddc390aac3672326bacc12a12b62c8b1fc136be23b0b22c56e80f58bf196'
PAIR = '2b8de7bd3439ca682638e251701e887b43ac7728b552f571522c13b1279eb424'
MODES = ('realistic', 'integrated')
RATES = (0, 2500, 5000, 7500, 10000)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def evaluate(projection):
    body = {k: v for k, v in projection.items() if k != 'projectionId'}
    require(identity(body) == projection['projectionId'] == PROJECTION, 'Projection mismatch')
    report = {}
    for mode in MODES:
        p = projection['periodDetails'][mode]
        require(p['pairedRecordId'] == PAIR and p['period'] == 7 and p['mode'] == mode,
                'Period identity mismatch')
        profile = p['registeredAssumptions']
        core, city = profile['coreProfile'], profile['citywideProfile']
        budget = p['simulatedBudget']
        pools = {k: v['capacity'] - v['demand'] for k, v in p['resources'].items()}
        total_cost, total_resources = 0, dict.fromkeys(pools, 0)
        rows = {}
        for domain, row in p['programs'].items():
            if domain == 'mobility':
                continue
            require(row['attempts'] == row['modeledNeed'] and 0 <= row['completed'] <= row['attempts'],
                    'First-attempt cohort not exhausted')
            failed = row['attempts'] - row['completed']
            if not failed:
                continue
            if domain == 'planning':
                a = core['housing']
                cost = a['supportPerUnitCents']
                cap = min(a[k] for k in ('constructionCapacity', 'planningCapacity', 'servicingCapacity'))
                resources = core['resourcePerUnit']['hrm-planning']
            else:
                a = city['programs'][domain]
                cost, cap, resources = a['costCents'], a['capacities'][mode], a['resourcePerAttempt']
            reserve = row['reservedCents'] - row['allocatedCents']
            require(row['allocatedCents'] == row['attempts'] * cost and
                    row['resourceDemands'] == {k: v * row['attempts'] for k, v in resources.items()},
                    'Per-attempt reconciliation failed')
            require(failed * cost <= reserve and row['attempts'] + failed <= cap,
                    'Full retry not within existing program reserve or modeled capacity')
            total_cost += failed * cost
            for k in pools:
                total_resources[k] += failed * resources[k]
            rows[domain] = {'unit': row['unit'], 'failedCohort': failed,
                            'fullRetryCents': failed * cost,
                            'reservedUnallocatedCents': reserve,
                            'scenarios': [{'retryCap': t, 'attempts': min(t, failed),
                                           'additionalCompleted': min(t, failed) * rate // 10000,
                                           'realizationBp': rate,
                                           'additionalAllocationCents': min(t, failed) * cost}
                                          for t in (0, 1, 3, failed) for rate in RATES]}
        require(total_cost <= budget['unallocatedReservedCents'] and
                all(total_resources[k] <= pools[k] for k in pools), 'Shared envelope exceeded')
        require(budget['annualEnvelopeCents'] == budget['reservedCents'] + budget['unassignedCents']
                and budget['reservedCents'] == budget['allocatedCents'] + budget['unallocatedReservedCents'],
                'Opening budget fails conservation')
        report[mode] = {'programs': rows, 'fullRetryCents': total_cost,
                        'fullRetryResourceDemands': total_resources,
                        'remainingPoolsAfterFullRetry': {k: pools[k] - total_resources[k] for k in pools},
                        'closingAllocatedCents': budget['allocatedCents'] + total_cost,
                        'closingUnallocatedReservedCents': budget['unallocatedReservedCents'] - total_cost,
                        'unassignedCentsUnchanged': budget['unassignedCents'], 'transferCents': 0}
    return {'classification': 'conditional_offline_retry_feasibility_not_execution',
            'projectionId': PROJECTION, 'pairId': PAIR, 'worlds': report,
            'assumptions': ['All previously unsuccessful units in a tested cohort are retry-eligible.',
                            'Same unit costs and resource demands as first attempt.',
                            'Retry cap is hypothetical remaining implementation time; not measured.',
                            'Realization is conditional and not a probability or calibrated effect.'],
            'actualOutcomes': None, 'simulatedDecisionAdopted': False,
            'canonicalStateChanged': False, 'realWorldActionAllowed': False,
            'collectionAuthorized': False}


if __name__ == '__main__':
    raw = Path(sys.argv[1]).read_text(encoding='utf-8').strip()
    context = json.loads(raw.removeprefix('export default ').removesuffix(';'))
    print(json.dumps(evaluate(context['progressionGovernment']), sort_keys=True, indent=2))
