"""Validate every mapped CSV field in each selected geographic row and verify every series coordinate against the dictionary."""
from vacancy10 import *
db=Path(sys.argv[1]);c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
index=json.load(open('originals_index13.json'))
schema={'cube_product':42,'cube_field':698,'cube_dimension':152,'cube_member':4108,'cube_vector':73050,'cube_link':351590,'halifax_cpi':312,'cpi_comparison':275}
for t,n in schema.items():assert c.execute('select count(*) from '+t).fetchone()==(n,)
checks=observations=0
for pid,digest,t,st,count in c.execute('select product,digest,cell_table,series_table,ns_cells from cube_product order by product'):
 assert t.isidentifier() and st.isidentifier()
 file,member=index[pid]
 with zipfile.ZipFile(file) as outer:b=outer.read(member)
 assert hashlib.sha256(b).hexdigest()==digest
 z=zipfile.ZipFile(io.BytesIO(b));raw=csv.reader(io.TextIOWrapper(z.open(pid+'.csv'),encoding='utf-8-sig',newline=''))
 fields=list(c.execute('select publisher_field,target_table,target_field,sql_type from cube_field where product=? order by position',(pid,)))
 assert next(raw)==[r[0] for r in fields]
 expressions=[]
 for label,target,key,typ in fields:
  assert target in (t,st) and key.isidentifier()
  assert (key,typ) in [(q[1],q[2]) for q in c.execute('pragma table_info("'+target+'")')]
  expressions.append(('a.' if target==t else 's.')+key)
 on='a.digest=s.digest and a.vector=s.vector' if t=='statcan_ns_cells' else 'a.series_id=s.series_id'
 k,code=('digest',digest) if t in ['statcan_ns_cells','health_observations'] else ('product',pid)
 sql=f"select a.csv_record,{','.join(expressions)},a.value_decimal from {t} a join {st} s on {on} where s.{k}=? order by a.csv_record"
 it=iter(c.execute(sql,(code,)))
 num=0;vectors={}
 for idx,row in enumerate(raw,1):
  if row[1] not in names+['Nova Scotia, place of residence']:continue
  if pid=='18100005' and row[1]=='Halifax, Nova Scotia':
   s=c.execute('select year,geography,dguid,measure,unit,unit_code,scale,scale_code,vector,coordinate,token,status,symbol,terminated,decimals,value_decimal from halifax_cpi where csv_record=?',(idx,)).fetchone()
   assert list(map(str,s[:-1]))==row and D(s[-1])==D(row[-5])
   obj=(row[-6],row[1],row[3]);assert vectors.setdefault(row[-7],obj)==obj
   checks+=len(row);observations+=1
   continue
  rec=next(it)
  assert rec[0]==idx and ['' if x==None else str(x) for x in rec[1:-1]]==row,(pid,idx,rec,row)
  assert (D(rec[-1])==D(row[-5])) if row[-5] else rec[-1] is None
  num+=1
  key=row[-7];obj=(row[-6],row[1],*row[3:-11])
  assert vectors.setdefault(key,obj)==obj
 assert next(it,None) is None and num==count
 if t=='occupation_cell':
  assert c.execute('select source_rows from occupation_release where product=?',(pid,)).fetchone()==(idx,)
 coords={}
 for vec,coord in c.execute('select vector,coordinate from cube_vector where product=?',(pid,)):
  assert coord==vectors[vec][0]
  coords[vec]=coord.split('.')
 assert len(vectors)==len(coords)
 matched=0
 for vec,dim,member,label,cls in c.execute('select l.vector,l.dimension_id,l.member_id,m.member_name,m.classification_code from cube_link l join cube_member m using(product,dimension_id,member_id) where product=?',(pid,)):
  assert int(coords[vec][dim-1])==member and vectors[vec][dim] in (label,label+' '+(cls or ''))
  matched+=1
 assert matched==sum(len(v) for v in coords.values())
 checks+=num*len(fields);observations+=num
 print(pid,num,matched,flush=True)
print('Mapped values checked',checks,'Source rows checked',observations,sha(db))

assert observations==2234836
seen=0
for dt,city,prov,x,y in c.execute('select year,city_vector,province_vector,city_index,province_index from cpi_comparison'):
 a=c.execute('select measure,unit,scale,coordinate,token from halifax_cpi where year=? and vector=?',(dt,city)).fetchone()
 b=c.execute('select measure,unit,scale,coordinate,token from statcan_ns_cells where year=? and vector=?',(dt,prov)).fetchone()
 assert a[:3]==b[:3] and a[3].split('.')[1]==b[3].split('.')[1] and a[-1]==x and b[-1]==y
 seen+=1
assert seen==275
assert c.execute("select year,city_index,province_index from cpi_comparison where city_vector='v41695157' and year>=2024 order by year").fetchall()==[(2024,'184.7','188.6'),(2025,'193.2','197.0')]
print('City series and all comparison keys passed')
