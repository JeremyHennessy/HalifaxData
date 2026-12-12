# Read-only verification of the exact offline candidate and original parent.
import hashlib,json,sqlite3,sys
from pathlib import Path
p,b,c=map(Path,sys.argv[1:]);h=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
assert h(p)=='04212d48e8d22967fe47b876f560f2898e05aee45749182e8232eb3b04c633c1'
assert h(b)=='31d8c5135c9cc94aa1f8d597cfefe9f97bdf0033fdff9a7a450d91deeefdf9ad'
assert h(c)=='9103f3920ba74ba7adbe55d0c57a030baf5db2c438a0d9947656d558ab966ef5'
s=sqlite3.connect(b.as_uri()+'?mode=ro',uri=True);s.execute('ATTACH DATABASE ? AS parent',(p.as_uri()+'?mode=ro',))
assert s.execute('pragma integrity_check').fetchall()==[('ok',)] and not s.execute('pragma foreign_key_check').fetchall()
for t,n,sql in s.execute('select type,name,sql from parent.sqlite_master').fetchall():
    assert s.execute('select sql from sqlite_master where name=?',(n,)).fetchone()==(sql,)
    if t=='table' and not n.startswith('sqlite_'):
        q='"'+n.replace('"','""')+'"';assert s.execute(f'select count(*) from {q}').fetchone()==s.execute(f'select count(*) from parent.{q}').fetchone()
        for x,y in [(q,'parent.'+q),('parent.'+q,q)]:assert not s.execute(f'select 1 from (select * from {x} except select * from {y}) limit 1').fetchall()
fields={(t,r[1]) for t, in s.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'") for r in s.execute('pragma table_info("'+t+'")')};d=json.loads(c.read_bytes());assert len(fields)==856 and fields=={(r['table'],r['name']) for r in d['columns']}
assert s.execute('select target_percent,actual_percent,gap_pp from transit_historical_target').fetchone()==(85,71,14)
assert s.execute('select sum(projects_tested),sum(carry_forward),sum(capital_budget),sum(workplan) from hrm_capital_audit_sample').fetchone()==(12,41291000,107630000,148921000)
assert s.execute("select count(*),sum(status='Completed') from hrm_audit_followup_recommendation").fetchone()==(32,14)
assert s.execute('select count(*),sum(value_cad is null) from nscc_statement_cell').fetchone()==(54,2)
assert s.execute("select revenue,expenses,annual_balance,closing_surplus,foundation_net from nscc_statement_reconciliation where id='2026'").fetchone()==(293622862,294259585,-636723,31664773,None)
assert sum(s.execute('select count(*) from '+t).fetchone()[0] for t in ('statcan_ns_cells','health_observations','provincial_cells'))==325677
print('PASS exact hashes, preserved parent schema and rows, 856 catalogue fields, selected identities and retained statistical counts')
