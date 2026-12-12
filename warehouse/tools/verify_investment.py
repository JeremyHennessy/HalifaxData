from investment import *
if not __debug__:raise RuntimeError('Assertions required')
db=Path(sys.argv[1]);c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
z=zipfile.ZipFile('invest.zip')
for p,h,n,count in c.execute('select product,digest,source_rows,ns_cells from investment_release'):
 b=z.read(p+'.zip');assert hashlib.sha256(b).hexdigest()==h
 f=zipfile.ZipFile(io.BytesIO(b))
 data={r[0]:r[1:] for r in c.execute('select csv_record,cast(year as text),geography,dguid,measure,industry,ownership,asset,unit,unit_id,scale,scale_id,vector,coordinate,token,status,symbol,terminated,cast(decimals as text),value_decimal from investment_series join investment_cell using(series_id) where product=?',(p,))}
 assert len(data)==count
 rows=csv.reader(io.TextIOWrapper(f.open(p+'.csv'),encoding='utf-8-sig',newline=''))
 assert next(rows)==[x[0] for x in c.execute('select publisher_field from investment_mapping where product=? order by position',(p,))]
 for i,a in enumerate(rows,1):
  if a[1]!='Nova Scotia':continue
  r=data.pop(i)
  assert [x for x in r[:-1] if x!=None]==a and (Decimal(a[-5])==Decimal(r[-1]) if a[-5] else r[-1] is None)
 assert i==n and not data
 print(p,count,flush=True)
from collections import Counter
counts=Counter()
for i,j,k,y,s,m,t,a,b,r,label in c.execute('select * from investment_balance'):
 for id_,group,value in [(i,'All Industries',t),(j,'Public',a),(k,'Private',b)]:
  assert c.execute('select coalesce(ownership,industry),measure,token,stage from investment_series join investment_cell using(series_id) where series_id=? and year=?',(id_,y)).fetchone()==(group,m,value,s)
 n=int(Decimal(t)*10)-int(Decimal(a)*10)-int(Decimal(b)*10)
 assert Decimal(r)*10==n and label==('Exact' if n==0 else 'Within rounding bound' if abs(n)==1 else 'Review required')
 counts[label]+=1
assert counts=={'Exact':88,'Within rounding bound':28,'Review required':4}
assert not c.execute("select * from investment_cell where stage<>case when year=2026 then 'Intentions' when year=2025 then 'Preliminary actual' else 'Actual' end").fetchall()
print(counts,sha(db))
