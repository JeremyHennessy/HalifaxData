from vacancy10 import *
c=sqlite3.connect('file:fields17.sqlite?mode=ro',uri=True)
d=json.load(open('catalogue17.json'))
assert sha('fields17.sqlite')==d['databaseSha256']
assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
tables={t for t, in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")}
assert tables==set(t['name'] for t in d['tables']) and len(tables)==117
columns={(t,k) for t in tables for pos,k,*_ in c.execute('pragma table_info("'+t+'")')}
assert len(columns)==len(d['columns'])==1131 and columns=={(v['table'],v['name']) for v in d['columns'] if v['definition'].strip()}
fks=[]
for t in d['tables']:
 table=t['name'];assert c.execute('select count(*) from "'+table+'"').fetchone()[0]==t['rows']
 grouped=collections.defaultdict(list)
 for idx,seq,par,fr,to,*_ in c.execute('pragma foreign_key_list("'+table+'")'):
  primary=[k for n,k in sorted((r[5],r[1]) for r in c.execute('pragma table_info("'+par+'")') if r[5])]
  grouped[idx].append((fr,par,to or primary[seq]))
 for part in grouped.values():fks.append((table,tuple(r[0] for r in part),part[0][1],tuple(r[2] for r in part)))
registered=[(r['fromTable'],tuple(r['fromColumns']),r['toTable'],tuple(r['toColumns'])) for r in d['relationships'] if r['kind']=='enforced_foreign_key']
assert len(fks)==133 and sorted(fks)==sorted(registered)
source={x['id']:x for x in d['sources'] if x['status']['acquired']}
proof=json.load(open('originals_index17.json'))
assert len(proof)==56 and set(proof)==set(source)
for i,(archive,member) in proof.items():
 with zipfile.ZipFile(archive) as z:b=z.read(member)
 assert len(b)==source[i]['bytes'] and hashlib.sha256(b).hexdigest()==source[i]['sha256']
for path,h,n,b in c.execute('select * from retained_collection_documents'):
 if type(b)==str:b=b.encode()
 assert hashlib.sha256(b).hexdigest()==h and len(b)==n
printed=collections.Counter()
for name in ['statcan_ns_cells','health_observations','provincial_cells','work_cell','investment_cell','survey_cell','vacancy_cell','halifax_cpi','occupation_cell']:
 n,v=c.execute(f'select count(*),count(value_decimal) from {name}').fetchone();printed.update(cells=n,numeric=v,missing=n-v)
assert printed=={'cells':2234836,'numeric':1063035,'missing':1171801}
print('Verified 56 original hashes, 60 retained document hashes, 117 tables, 1131 field definitions, 133 SQL keys.',printed)
if len(sys.argv)>1:
 dist=Path(sys.argv[1])
 assert d==json.load(open(dist/'catalogue.json'))==json.loads((dist/'index.html').read_text().split('id="snapshot" type="application/json">')[1].split('</script>')[0])
 q=0
 for x in d['vacancyChunks']:
  rows=json.load(open(dist/(x['name']+'.json')))
  check=c.execute("select v.* from vacancy_series s join vacancy_cell v using(series_id) where geography=? and product=? order by period desc, series_id",(x['area'],x['product']))
  assert list(check)==[tuple(a) for a in rows] and len(rows)==x['rows']
  q+=len(rows)
 assert q==457072
 print('All 15 published vacancy data files match SQL.')
 for t in ('cube_product','cube_dimension','cube_member','cube_field','cube_vector','cube_link','halifax_cpi','cpi_comparison'):
  pk=[k for n,k in sorted((r[5],r[1]) for r in c.execute('pragma table_info("'+t+'")') if r[5])]
  order={'halifax_cpi':'year desc,vector','cpi_comparison':'year desc,city_vector'}.get(t,','.join(pk))
  rows=json.load(open(dist/(t+'.json')))
  assert list(c.execute('select * from '+t+' order by '+order))==[tuple(r) for r in rows]
 print('All eight price and dictionary files match SQL.')
 for t in ('order_line_review','budget_line_comparison','provincial_followup_ref','hrm_followup_item'):
  rows=json.load(open(dist/(t+'.json')))
  assert sorted(c.execute('select * from '+t))==sorted(tuple(r) for r in rows)
  assert [x['name'] for x in d['columns'] if x['table']==t]==[x[1] for x in c.execute('pragma table_info('+t+')')]
 print('Four accountability extracts match the database.')
assert len(d['relationships'])==140 and len(d['columns'])==1131
assert len([a for a in d['observedPaths'] if a.get('targets')])==258
assert sum(x['rows'] for a in d['observedPaths'] for x in a.get('targets',[]))==448347
assert sum(1 for a in d['observedPaths'] for x in a.get('targets',[]))==260

if len(sys.argv)>1:
 for t in ('occupation_release','occupation_series','occupation_note','occupation_employment_check'):
  pk=[k for n,k in sorted((r[5],r[1]) for r in c.execute('pragma table_info("'+t+'")') if r[5])]
  assert list(c.execute('select * from '+t+' order by '+','.join(pk)))==[tuple(r) for r in json.load(open(dist/(t+'.json')))]
 total=0
 for p, in c.execute('select product from occupation_release'):
  test=collections.defaultdict(list)
  for row in c.execute('select occupation,a.* from occupation_cell a join occupation_series using(series_id) where product=? order by year desc, series_id',(p,)):test[row[0]].append(row[1:])
  for x in d['occupationChunks']:
   if x['product']!=p:continue
   b=json.load(open(dist/(x['name']+'.json')))
   assert [tuple(r) for r in b]==test.pop(x['occupation']) and len(b)==x['rows']
   total+=len(b)
  assert not test
 assert total==1011435
 print('All 296 occupation partitions and four supporting tables match SQL.')

from treasury14 import NAMES
from capacity15 import names15
from fields17 import names16,names17
for t in NAMES+names15+names16+names17:
 pk=[k for n,k in sorted((r[5],r[1]) for r in c.execute('pragma table_info("'+t+'")') if r[5])]
 assert [x['name'] for x in d['columns'] if x['table']==t]==[x[1] for x in c.execute('pragma table_info('+t+')')]
 if len(sys.argv)>1:assert list(c.execute('select * from '+t+' order by '+','.join(pk)))==[tuple(r) for r in json.load(open(dist/(t+'.json')))]
d0=json.load(open('catalogue16.json'))
for k in ['tables','columns','metrics','discovered','relationships','occupationChunks','vacancyChunks','attributions']:
 assert d0[k]==d[k][:len(d0[k])]

for k in ['sources','batches','collections','originals']:
 assert d0.get(k)==d.get(k)
assert len(d0['observedPaths'])==len(d['observedPaths'])==2049
maps={(k,p):(t,f,n) for k,p,t,f,n in c.execute('select * from foundation_field')}
for x,y in zip(d0['observedPaths'],d['observedPaths']):
 key=x['collection'],x['path']
 if key in maps:
  t,f,n=maps.pop(key)
  assert x['definitionStatus']=='observed_schema_only' and y['definitionStatus']=='verified_field_mapping'
  assert {k:v for k,v in y.items() if k not in ('targets','definitionStatus')}=={k:v for k,v in x.items() if k!='definitionStatus'}
  assert y['targets']==[dict(table=t,column=f,rows=n,meaning=next(a['definition'] for a in d['columns'] if a['table']==t and a['name']==f))]
 else:assert x==y
assert not maps
registered={x['id']:x for x in d['sources']}
assert len(registered)==196
for x in c.execute('select * from site_inventory_v16'):
 a=registered[x[0]]
 assert tuple(a.get(k) for k in ['title','url','availability','siteScope','sha256','bytes','capturedAt','checkedOn','reviewDue'])==x[2:],x[0]
 assert a['status']['acquired']==(a['availability']=='Acquired')
assert {a['id'] for a in d['batches']}==set(source)
assert all(b.get('reviewDue') for b in d['batches'])
print('All earlier fields preserved. Current inventory matches the Site registry. Every capture has a review date.')
