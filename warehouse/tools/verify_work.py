from worktime import *
if not __debug__:raise RuntimeError('Assertions required')
db=Path(sys.argv[1]);c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
z=zipfile.ZipFile('work.zip')
for p,h,n,count in c.execute('select product,digest,source_rows,ns_cells from work_release'):
 b=z.read(p+'.zip');assert hashlib.sha256(b).hexdigest()==h
 f=zipfile.ZipFile(io.BytesIO(b))
 data={r[0]:r[1:] for r in c.execute('select csv_record,cast(year as text),geography,dguid,measure,worker_class,work_type,industry,gender,age_group,unit,unit_id,scale,scale_id,vector,coordinate,token,status,symbol,terminated,cast(decimals as text),value_decimal from work_series join work_cell using(series_id) where product=?',(p,))}
 assert len(data)==count
 rows=csv.reader(io.TextIOWrapper(f.open(p+'.csv'),encoding='utf-8-sig',newline=''))
 assert next(rows)==[x[0] for x in c.execute('select publisher_field from work_mapping where product=? order by position',(p,))]
 for i,a in enumerate(rows,1):
  if a[1]!='Nova Scotia':continue
  r=data.pop(i)
  assert [x for x in r[:-1] if x!=None]==a and (Decimal(a[-5])==Decimal(r[-1]) if a[-5] else r[-1] is None)
 assert i==n and not data
 print(p,count,flush=True)
assert c.execute("""select count(*) from work_employment_link l join work_cell u on u.series_id=l.usual_id and u.year=l.year join work_cell a on a.series_id=l.actual_id and a.year=l.year join provincial_cells p on p.series_id=l.employment_id and p.period=l.period where u.token=a.token and a.token=p.token and p.token=l.matched_token and u.status=a.status and a.status=p.status""").fetchone()==(1755,)
print('OK',sha(db))
