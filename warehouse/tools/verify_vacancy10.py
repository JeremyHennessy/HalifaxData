"""Read-only check of every NS source column, flags, distinct series, rate inputs and comparable totals."""
from vacancy10 import *
from fractions import Fraction
db=Path(sys.argv[1]);c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
assert sha('vacancy.zip')==artifact
assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
assert [r[0] for r in c.execute('select product from vacancy_release order by product')]==list(products)
assert c.execute('select count(*) from vacancy_series').fetchone()==(10376,)
assert c.execute('select count(*) from vacancy_note').fetchone()==(43,)
assert c.execute('select count(*) from vacancy_field').fetchone()==(77,)
assert not c.execute("select 1 from vacancy_cell join vacancy_status using(status) where numeric_allowed!=(value_decimal is not null) limit 1").fetchone()
outer=zipfile.ZipFile('vacancy.zip')
out={}
for p,digest,n,ns,missing,adj in c.execute('select product,digest,source_rows,ns_cells,missing,adjustment from vacancy_release order by product'):
 r=json.loads(outer.read(p+'.json'));b=outer.read(p+'.zip')
 assert hashlib.sha256(b).hexdigest()==digest==r['sha256'] and len(b)==int(r['length'])==r['bytes']
 assert r['url']=='https://www150.statcan.gc.ca/n1/tbl/csv/'+p+'-eng.zip' and int(r['status'])==200
 f=zipfile.ZipFile(io.BytesIO(b))
 raw=csv.reader(io.TextIOWrapper(f.open(p+'.csv'),encoding='utf-8-sig',newline=''))
 h=next(raw)
 assert h==[x[0] for x in c.execute('select publisher_field from vacancy_field where product=? order by position',(p,))]
 assert adj==('Unadjusted' if p in ('14100371','14100442','14100444') else 'Seasonally adjusted')
 fields=','.join(v[0] for v in c.execute('select target_field from vacancy_field where product=? order by position',(p,)))
 assert all(k.isidentifier() for k in fields.split(','))
 dbrows=iter(c.execute(f'select csv_record,{fields},value_decimal from vacancy_cell join vacancy_series using(series_id) where product=? order by csv_record',(p,)))
 count=blank=0
 for j,row in enumerate(raw,1):
  if row[1] not in names:continue
  s=next(dbrows)
  assert s[0]==j and [str(e) for e in s[1:-1]]==row,(p,j,s,row)
  if row[-5]:assert D(row[-5])==D(s[-1])
  else:assert s[-1] is None;blank+=1
  count+=1
 assert j==n and count==ns and missing==blank and next(dbrows,None) is None
 out[p]=dict(source=j,rows=count,missing=blank,numbers=count-blank)
 print(p,out[p],flush=True)
def lookup(key,period):
 return c.execute('select product,geography,dguid,category,statistic,unit,value_decimal from vacancy_cell join vacancy_series using(series_id) where series_id=? and period=?',(key,period)).fetchone()
rates=collections.Counter()
for rate,dt,vac,pay,calc,flag in c.execute('select * from vacancy_rate_check'):
 a,b,d=[lookup(k,dt) for k in (rate,vac,pay)]
 assert a[:4]==b[:4]==d[:4]
 assert [x[4:6] for x in (a,b,d)]==[('Job vacancy rate','Percent'),('Job vacancies','Number'),('Payroll employees','Number')]
 if None in (a[-1],b[-1],d[-1]):assert calc is None and flag=='Not testable'
 else:
  v=Fraction(b[-1]);w=Fraction(d[-1])
  tenth=(Fraction(1000)*v/(v+w)+Fraction(1,2))//1
  assert Fraction(calc)==Fraction(tenth,10)
  assert (flag=='Matches displayed precision')==(D(a[-1])==D(calc))
 rates[flag]+=1
assert rates=={'Matches displayed precision':2256,'Not testable':2860,'Difference from displayed counts':516}
totals=0
for ind,dt,occ,flag in c.execute('select * from vacancy_total_check'):
 a,b=lookup(ind,dt),lookup(occ,dt)
 assert a[0]=='14100442' and b[0]=='14100444' and (a[3],b[3])==('Total, all industries','Total, all occupations')
 assert a[1:3]==b[1:3] and a[1]=='Nova Scotia' and a[4:]==b[4:] and flag=='Exact'
 totals+=1
assert totals==88
for v,dt,x,grade in [('v1568391122','2025-04','915','C'),('v1568391122','2026-04','795','C'),('v1568391124','2026-04','2.5','B'),('v1568391118','2026-04',None,'x'),('v1481212154','2026-09','15315','B'),('v1481212156','2026-09','3.2','B'),('v1569796982','2026-04','1830','C')]:
 assert c.execute('select value_decimal,status from vacancy_cell join vacancy_series using(series_id) where vector=? and period=?',(v,dt)).fetchall()==[(x,grade)]
print('Matched totals',totals,'rate checks',rates,'database',sha(db))
