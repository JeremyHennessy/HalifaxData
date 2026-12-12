import sqlite3, hashlib, shutil, sys, json
from decimal import Decimal
from pathlib import Path
base=Path(sys.argv[1]); out=Path(sys.argv[2]); script=Path(__file__).with_name('health_workforce.sql')
assert not out.exists(), 'refuse overwrite'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
shutil.copyfile(base,out)
c=sqlite3.connect(out);c.execute('pragma foreign_keys=on');c.executescript(script.read_text())
c.execute('attach database ? as old',(str(base.resolve()),))
tables=c.execute("select name,sql from old.sqlite_master where type='table'").fetchall()
for t,ddl in tables:
 q='"'+t.replace('"','""')+'"'
 assert c.execute('select sql from main.sqlite_master where name=?',(t,)).fetchone()[0]==ddl
 assert c.execute(f'select count(*) from main.{q}').fetchone()==c.execute(f'select count(*) from old.{q}').fetchone()
 for a,b in [('main','old'),('old','main')]: assert not c.execute(f'select * from {a}.{q} except select * from {b}.{q} limit 1').fetchone(),t
rows=c.execute('select * from health_workforce_source_cell').fetchall(); assert len(rows)==228
for y,m,a,s,p,v in rows:
 r=c.execute('select s.measure,s.age_group,s.product,s.geography,s.gender,s.industry,c.value_decimal,c.token,c.status,c.symbol,c.decimals from old.provincial_series s join old.provincial_cells c using(series_id) where s.series_id=? and c.period=?',(s,p)).fetchone()
 assert r[:6]==(m,a,'14100023','Nova Scotia','Total - Gender','Health care and social assistance [62]')
 assert Decimal(r[6])*1000==v and r[6]==r[7] and r[8:]==('','','1')
summary=c.execute('select * from health_workforce_annual order by year').fetchall(); assert len(summary)==19
for y,e,f,p,a,b,d,r1,r2 in summary:
 lookup={(m,a):v for yr,m,a,_,_,v in rows if yr==y}
 assert (e,f,p,a,b,d)==tuple(lookup[k] for k in [('Employment','15 years and over'),('Full-time employment','15 years and over'),('Part-time employment','15 years and over'),('Employment','15 to 24 years'),('Employment','25 to 54 years'),('Employment','55 years and over')])
 assert r1==e-f-p and abs(r1)<=150 and r2==e-a-b-d and abs(r2)<=200
assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
# Duplicate invocation must fail without changing the database.
h=sha(out)
try: c.executescript(script.read_text()); raise AssertionError('duplicate accepted')
except sqlite3.OperationalError: c.rollback()
c.close(); assert sha(out)==h
print(json.dumps(dict(parent=sha(base),candidate=sha(out),sql=sha(script),preserved_tables=len(tables),source_cells=len(rows),annual_records=len(summary),max_abs_hours_residual=max(abs(r[-2]) for r in summary),max_abs_age_residual=max(abs(r[-1]) for r in summary),selected_years=[r for r in summary if r[0] in (2007,2014,2019,2020,2024,2025)],integrity='ok',foreign_key_errors=0,duplicate_rejected=True),indent=2))
