from care_access import *
if not __debug__:raise RuntimeError('Assertions required')
db=Path(sys.argv[1]);c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
for k,h in files.items():assert sha(k)==h
for p,h,n,count in c.execute('select product,digest,source_rows,ns_cells from survey_release'):
 z=zipfile.ZipFile('primary.zip' if p=='13100986' else 'access.zip')
 b=z.read(p+'.zip');assert hashlib.sha256(b).hexdigest()==h
 f=zipfile.ZipFile(io.BytesIO(b));assert f.testzip() is None
 order={'13100905':'age_group,sex,indicator','13100836':'gender','13100961':'gender,age_group,indicator','13100962':'gender,age_group,indicator','13100986':'population_group,indicator'}[p]
 data={r[0]:r[1:] for r in c.execute(f'select csv_record,cast(year as text),geography,dguid,{order},statistic,unit,unit_id,scale,scale_id,vector,coordinate,token,status,symbol,terminated,cast(decimals as text),value_decimal from survey_series join survey_cell using(series_id) where product=?',(p,))}
 assert len(data)==count
 rows=csv.reader(io.TextIOWrapper(f.open(p+'.csv'),encoding='utf-8-sig',newline=''))
 assert next(rows)==[x[0] for x in c.execute('select publisher_field from survey_mapping where product=? order by position',(p,))]
 for i,a in enumerate(rows,1):
  if a[1]!='Nova Scotia':continue
  rec=data.pop(i)
  assert list(rec[:-1])==a and (Decimal(a[-5])==Decimal(rec[-1]) if a[-5] else rec[-1] is None)
 assert i==n and not data
 print(p,count,flush=True)
a={r[:2]:r[2:] for r in c.execute('select series_id,year,product,geography,dguid,age_group,sex,gender,population_group,indicator,unit,scale,statistic,value_decimal,status from survey_cell join survey_series using(series_id)')}
for eid,lid,hid,y,flag in c.execute('select * from survey_interval'):
 e,l,h=[a[k,y] for k in (eid,lid,hid)]
 assert e[:-3]==l[:-3]==h[:-3] and l[-3].startswith('Low 95%') and h[-3].startswith('High 95%')
 assert e[-3] in ('Number of persons','Percentage','Percent')
 if e[-2]!=None:
  assert flag=='Complete' and Decimal(l[-2])<=Decimal(e[-2])<=Decimal(h[-2])
 else:assert flag=='No estimate'
for v,expect in [('v1793297103',('23.3','20.3','26.5')),('v1950957792',('83.8','80.2','86.9')),('v1950957806',('20.7','17.1','24.8'))]:
 i,j,k,y=c.execute('select estimate_id,lower_id,upper_id,year from survey_interval join survey_series on estimate_id=series_id where vector=?',(v,)).fetchone()
 assert tuple(a[m,y][-2] for m in [i,j,k])==expect and all(a[m,y][-1]=='' for m in [i,j,k])
assert dict(c.execute('select availability,count(*) from site_inventory_v9 group by availability'))=={'Acquired':37,'Catalogue only':134,'Reviewed text':4,'Related collection':5}
sqls={'statcan_ns_cells':'select count(*) from statcan_ns_cells where digest=?','health_observations':'select count(*) from health_series join health_observations using(series_id) where digest=?','research_boc_overnight_rate':'select count(*) from research_boc_overnight_rate'}
for s in json.load(open('catalogue8.json'))['sources'][143:]:
 t=s['table'];i=s['id']
 if t in sqls:
  n=c.execute(sqls[t],() if t.startswith('research') else (s['sha256'],)).fetchone()[0]
 elif t.startswith('research_'):n=c.execute(f'select count(*) from {t} where source_id=?',(i,)).fetchone()[0]
 else:n=c.execute(f'select count(*) from {t} join {t.split("_")[0]}_series using(series_id) where product=?',(i,)).fetchone()[0]
 assert n==s['count'],(i,n,s['count'])
assert c.execute('select count(*) from site_collection_link_v9').fetchone()[0]==17
assert c.execute('select count(*) from survey_cell').fetchone()[0]==38842
assert c.execute('select count(*) from survey_interval').fetchone()[0]==9840
print('Verified registry, stored amounts, survey links and all health cells',sha(db))
