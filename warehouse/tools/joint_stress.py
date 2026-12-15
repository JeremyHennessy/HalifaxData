"""Historical March 2026 amended-estimate stress; not an actual or forecast.
Run: python joint_stress.py VERIFIED_PUBLIC_SITE.zip > receipt.json
No publisher requests, raw publication, or cross-perimeter aggregation.
"""
import hashlib, json, sys, zipfile
from itertools import product
from fractions import Fraction

SOURCE = '549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07'
REVIEW = '96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9'
GROUPS = {
    'majorProvincialTaxes': ('Provincial Revenue Sources', ['Personal Income Tax', 'Corporate Income Tax', 'Harmonized Sales Tax']),
    'majorFederalTransfers': ('Federal Revenue Sources', ['Equalization Payments', 'Canada Health Transfer', 'Canada Social Transfer']),
    'healthAndLTCDepartments': ('Expenses', ['Health and Wellness', 'Seniors and Long-term Care']),
    'debtServiceExpense': ('Expenses', ['Debt Servicing Costs']),
}
LEVELS = ((0, -100, -300), (0, -100, -300), (0, 200, 500), (0, 500, 1000))

def require(ok):
    if not ok: raise ValueError('source or scenario contract failed')

def sha(b): return hashlib.sha256(b).hexdigest()

def build(raw, review):
    require(sha(raw) == SOURCE and sha(review) == REVIEW)
    x, rv = json.loads(raw), json.loads(review)
    require(rv['status'] == 'accepted' and rv['bundleSha256'] == SOURCE and rv['sourcePdfSha256'] == x['sourcePdfSha256'])
    records = x['records']
    require(len(records) == 219 and len({r['id'] for r in records}) == 219)
    def pick(table, section, label):
        rows = [r for r in records if r['table'] == table and r['section'] == section and r['label'] == label and r['provenance']['columnIndex'] == 2]
        require(len(rows) == 1)
        r = rows[0]
        require(r['stage'] == 'amended_estimate' and r['fiscalYearLabel'] == '2026-27' and r['currency'] == 'CAD' and r['multiplier'] == 1000 and r['unit'] == 'CAD_thousands' and r['presence'] == 'present' and r['paymentEvidence'] is False)
        require(r['provenance']['sourcePdfSha256'] == x['sourcePdfSha256'])
        return {'id': r['id'], 'valueThousands': int(r['rawValue']), 'locator': r['sourceLocator']}
    source = {k: [pick('2.2', section, label) for label in labels] for k,(section,labels) in GROUPS.items()}
    require(len({r['id'] for rows in source.values() for r in rows}) == 9)
    base = {k: sum(r['valueThousands'] for r in rows) for k,rows in source.items()}
    labels = ['Total Revenues','Total Expenses','Consolidation and Accounting Adjustments','Provincial Surplus (Deficit) - Before Contingency','Contingency','Provincial Surplus (Deficit) - After Contingency']
    summary = {l: pick('2.1', 'Revenues' if l == 'Total Revenues' else 'Expenses', l) for l in labels}
    revenue, expense, adj, before, contingency, after = [summary[l]['valueThousands'] for l in labels]
    require(revenue-expense+adj == before and before+contingency == after)
    require(base['majorProvincialTaxes']+base['majorFederalTransfers'] <= revenue and base['healthAndLTCDepartments']+base['debtServiceExpense'] <= expense)
    def scenario(rates):
        require(len(rates)==4 and all(type(v) is int and v in allowed for v,allowed in zip(rates,LEVELS)))
        # Each thousand dollars times 100 cents divided by 10000 bps = 10 cents.
        changes = [v*b*10 for v,b in zip(base.values(),rates)]
        rev = revenue*100000 + sum(changes[:2]); exp = expense*100000 + sum(changes[2:])
        result = rev-exp+adj*100000+contingency*100000
        # Independent signed-component oracle using fractions in dollars.
        oracle = Fraction(after*1000) + sum(Fraction(v*1000*b,10000)*sign for v,b,sign in zip(base.values(),rates,[1,1,-1,-1]))
        require(result == oracle*100)
        return {'rateBps':list(rates),'changeCents':dict(zip(base,changes)),'revenueCents':rev,'expenseCents':exp,'balanceAfterContingencyCents':result}
    rows = [scenario(r) for r in product(*LEVELS)]
    for rates in ((1,0,0,0),(0,100,0,0),(0,0,-1,0),(0,0,0,1001),(False,0,0,0),(0,0,0)):
        try: scenario(rates)
        except ValueError: pass
        else: raise AssertionError('invalid scenario accepted')
    return {'classification':'conditional_historical_amended_estimate_research_only','sourceBundleSha256':SOURCE,'reviewSha256':REVIEW,'sourcePdfSha256':x['sourcePdfSha256'],'fiscalYear':'2026-27','sourceRows':source,'summaryRows':summary,'baseThousands':base,'scenarioCount':len(rows),'scenarios':rows,'invalidScenariosRejected':6,'limitations':['Not current forecast, audited actual or funding authority.','Separate source categories; no overlapping total-revenue or total-expense shocks.','No modeled behavioral interaction, consolidation changes, debt-stock path or causal service effect.','Health and LTC department budgets are not consolidated health-authority expenditures.','Contingency and accounting adjustments held constant; other revenue and expense lines unchanged.']}

if __name__ == '__main__':
    with zipfile.ZipFile(sys.argv[1]) as z:
        raw, review = [z.read(n) for n in ('data/budget-tables/records.json','data/budget-tables/publication-review.json')]
    result = build(raw,review)
    for a,b in ((raw+b' ',review),(raw,review+b' ')):
        try: build(a,b)
        except ValueError: pass
        else: raise AssertionError('altered source accepted')
    print(json.dumps(result,sort_keys=True,indent=2))
