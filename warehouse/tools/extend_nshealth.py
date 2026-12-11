"""Offline, append-only NS Health expense reconciliation and conditional stress model.
Usage: python extend_nshealth.py verified-parent.sqlite new.sqlite
No source requests, forecasts, cash/payment or service outcome claims.
"""
import hashlib, json, shutil, sqlite3, sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

BASE = '5bd5ca6c63243848f0db845981f315cd21259f85f4a84e7af122cc4d1884b349'
SOURCE = '9ec619b70614e8696fa920b7c040e269c749f4c0e2029d9b1e8993ae0b7da8ac'

def sha(path):
    return hashlib.file_digest(open(path, 'rb'), 'sha256').hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def build(parent, dest):
    require(sha(parent) == BASE, 'unexpected parent hash; reconcile concurrent successors first')
    require(not Path(dest).exists(), 'refusing to replace existing destination')
    shutil.copyfile(parent, dest)
    db = sqlite3.connect(dest)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    raw = db.execute("SELECT payload,sha256 FROM retained_collection_documents WHERE path='data/nshealth/records.json'").fetchone()
    payload = raw['payload'].encode() if isinstance(raw['payload'], str) else raw['payload']
    require(hashlib.sha256(payload).hexdigest() == raw['sha256'] == SOURCE, 'retained source projection hash mismatch')
    source = json.loads(payload)
    rows = {r['id']: dict(r) for r in db.execute('SELECT * FROM health_expense_cells')}
    require(len(rows) == len(source['facts']) == 78, 'source row count')
    for f in source['facts']:
        r = rows[f['id']]
        for a,b in [('table','table'),('source_label','sourceLabel'),('raw_token','rawToken'),('raw_value','value'),('currency','currency'),('multiplier','multiplier'),('unit','unit'),('stage','stage'),('period_end','periodEnd'),('role','role'),('source_column','sourceColumn'),('source_snapshot_sha256','sourceSnapshotSha256')]:
            require(r[a] == f[b], 'source mapping mismatch: '+f['id']+' '+a)
        require(json.loads(r['source_locator']) == f['sourceLocator'], 'locator mismatch')
        require(r['currency']=='CAD' and r['multiplier']==1000 and r['measure_type']=='flow', 'unit or measure mismatch')
    def val(k):
        return int(rows[k]['raw_value'])*1000
    for e in source['equations']:
        require(sum(map(val,e['inputFactIds'])) == val(e['reportedTotalFactId']), e['id'])
    for e in source['sameTotalLinks']:
        require(e['mustNotAddTogether'] and val(e['leftFactId']) == val(e['rightFactId']), 'same total mismatch')
    for e in source['budgetActualComparisons']:
        require(val(e['actualFactId'])-val(e['budgetFactId']) == int(e['difference'])*1000, 'budget variance mismatch')
    db.executescript('''
CREATE TABLE nshealth_expense_change (
 classification TEXT NOT NULL, category TEXT NOT NULL, comparison TEXT NOT NULL,
 base_fact_id TEXT NOT NULL REFERENCES health_expense_cells(id), actual_fact_id TEXT NOT NULL REFERENCES health_expense_cells(id),
 base_cad INTEGER NOT NULL, actual_cad INTEGER NOT NULL, change_cad INTEGER NOT NULL,
 PRIMARY KEY(classification,category,comparison), CHECK(actual_cad-base_cad=change_cad));
CREATE TABLE nshealth_expense_stress (
 scenario_id TEXT NOT NULL, fiscal_year_end TEXT NOT NULL,
 compensation_fact_id TEXT NOT NULL REFERENCES health_expense_cells(id), total_fact_id TEXT NOT NULL REFERENCES health_expense_cells(id),
 compensation_growth_bp INTEGER NOT NULL, other_growth_bp INTEGER NOT NULL, elapsed_years INTEGER NOT NULL,
 compensation_cad INTEGER NOT NULL, other_cad INTEGER NOT NULL, total_cad INTEGER NOT NULL,
 reference_envelope_cad INTEGER NOT NULL, difference_cad INTEGER NOT NULL,
 PRIMARY KEY(scenario_id,fiscal_year_end), CHECK(compensation_cad+other_cad=total_cad), CHECK(total_cad-reference_envelope_cad=difference_cad));
CREATE TABLE nshealth_model_contract (name TEXT PRIMARY KEY, definition TEXT NOT NULL);
''')
    changes=[]
    for classification, base_column in [('service-expenses','Budget'),('service-expenses','2025'),('object-expenses','2025')]:
        group=[r for r in rows.values() if r['table']==classification and r['source_column']=='2026' and r['role']=='component']
        for r in sorted(group,key=lambda r:r['id']):
            match=[b for b in rows.values() if b['table']==classification and b['source_label']==r['source_label'] and b['source_column']==base_column and b['role']=='component']
            require(len(match)==1,'ambiguous baseline')
            b=match[0]; a_id=r['id']; b_id=b['id']; base=val(b_id); actual=val(a_id)
            changes.append((classification,r['source_label'],base_column+'-to-2026',b_id,a_id,base,actual,actual-base))
        totals=[r for r in rows.values() if r['table']==classification and r['role']=='total']
        t={r['source_column']:val(r['id']) for r in totals}
        require(sum(x[-1] for x in changes if x[0]==classification and x[2]==base_column+'-to-2026')==t['2026']-t[base_column], 'variance decomposition mismatch')
    db.executemany('INSERT INTO nshealth_expense_change VALUES (?,?,?,?,?,?,?,?)',changes)
    comp_id=next(r['id'] for r in rows.values() if r['table']=='object-expenses' and r['source_column']=='2026' and r['source_label']=='Compensation')
    total_id=next(r['id'] for r in rows.values() if r['table']=='object-expenses' and r['source_column']=='2026' and r['role']=='total')
    comp=val(comp_id); total=val(total_id); other=total-comp
    require(other==sum(val(r['id']) for r in rows.values() if r['table']=='object-expenses' and r['source_column']=='2026' and r['role']=='component' and r['id']!=comp_id), 'other expense bridge')
    def grow(amount,bp,n):
        return int((Decimal(amount)*(Decimal(10000+bp)/10000)**n).quantize(Decimal(1),rounding=ROUND_HALF_UP))
    stress=[]
    for cb in (0,300,600):
        for ob in (0,300,600):
            for n in (1,2,3):
                a,b=grow(comp,cb,n),grow(other,ob,n)
                ref=grow(comp,300,n)+grow(other,300,n)
                # independent integer-rational half-up readback for positive amounts
                den=10000**n
                require(a==(2*comp*(10000+cb)**n+den)//(2*den),'comp arithmetic')
                require(b==(2*other*(10000+ob)**n+den)//(2*den),'other arithmetic')
                stress.append((f'C{cb}-O{ob}',f'{2026+n}-03-31',comp_id,total_id,cb,ob,n,a,b,a+b,ref,a+b-ref))
    db.executemany('INSERT INTO nshealth_expense_stress VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',stress)
    contract={
      'model_id':'nshealth-expense-pressure-v1',
      'status':'conditional sensitivity only; not forecast, appropriation, savings estimate or proposed service cut',
      'entity':'Nova Scotia Health Authority including PDDP; excludes separate IWK account; not provincial health total',
      'basis':'Canadian public sector accounting standards; recognized consolidated expenses, not cash or payments',
      'source':source['source']['url'], 'source_projection_sha256':SOURCE,
      'source_pdf_sha256_as_retained':source['source']['sha256'],
      'source_access':'Retained reviewed projection; PDF not newly acquired or reopened in this run',
      'comparison':'2025 comparative values as reclassified in 2026 statement; 2026 budget aligned by Note 24',
      'classification':'Service and object classifications overlap; compare separately, never sum across them',
      'assumptions':'0%, 3%, 6% annual growth sensitivities for compensation and all other expenses; analyst-selected illustrative grid, not probability estimates',
      'reference_envelope':'3% annual growth in both components from FY2025-26 actual; illustrative, not approved funding',
      'rounding':'Compound directly from base, round each component to nearest CAD, half up; sum rounded components',
      'service_constraint':'No validated staffing, patient volume, acuity, capacity or quality linkage; all service effects unknown; no policy adoption or efficiency conclusion',
      'next_evidence':'FY2026-27 actual/forecast and authorized budget; staffing FTE/hours, occupancy, case mix, wait times, service activity and exact matched costs; no cross-classification allocation assumed',
      'change_table_grain':'One component per classification and comparison; base and actual IDs identify retained source facts; all amount fields nominal CAD',
      'stress_table_grain':'One scenario and fiscal year end; bp=annual basis points; elapsed_years from March 31 2026; difference=total minus illustrative envelope; amounts nominal CAD'
    }
    db.executemany('INSERT INTO nshealth_model_contract VALUES (?,?)',sorted(contract.items()))
    db.commit()
    require(db.execute('PRAGMA integrity_check').fetchone()[0]=='ok','integrity')
    require(not db.execute('PRAGMA foreign_key_check').fetchall(),'foreign keys')
    db.execute('ATTACH DATABASE ? AS parent',(str(Path(parent).resolve()),))
    prior=[r[0] for r in db.execute("SELECT name FROM parent.sqlite_master WHERE type='table' ORDER BY name")]
    for t in prior:
        q='"'+t.replace('"','""')+'"'
        require(db.execute(f'SELECT count(*) FROM main.{q}').fetchone()[0]==db.execute(f'SELECT count(*) FROM parent.{q}').fetchone()[0], 'prior count '+t)
        for a,b in [('main','parent'),('parent','main')]:
            require(db.execute(f'SELECT * FROM {a}.{q} EXCEPT SELECT * FROM {b}.{q} LIMIT 1').fetchone() is None,'prior content '+t)
    db.close()
    return {'parent_sha256':BASE,'database_sha256':sha(dest),'prior_tables_preserved':len(prior),'source_facts_checked':len(rows),'source_equations_checked':6,'same_total_checks':3,'budget_variances_checked':9,'change_rows':len(changes),'stress_rows':len(stress),'contract_fields':len(contract),'source_requests':0,'native_import':False}

if __name__=='__main__':
    print(json.dumps(build(*sys.argv[1:]),indent=2))
