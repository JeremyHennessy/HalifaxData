from vacancy10 import *
c=sqlite3.connect('file:demand10.sqlite?mode=ro',uri=True)
d=json.load(open('catalogue10.json'))
assert sha('demand10.sqlite')==d['databaseSha256']
assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
tables={t for t, in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")}
assert tables==set(t['name'] for t in d['tables']) and len(tables)==78
columns={(t,k) for t in tables for pos,k,*_ in c.execute('pragma table_info("'+t+'")')}
assert len(columns)==len(d['columns'])==770 and columns=={(v['table'],v['name']) for v in d['columns'] if v['definition'].strip()}
fks=[]
for t in d['tables']:
 table=t['name'];assert c.execute('select count(*) from "'+table+'"').fetchone()[0]==t['rows']
 grouped=collections.defaultdict(list)
 for idx,seq,par,fr,to,*_ in c.execute('pragma foreign_key_list("'+table+'")'):
  primary=[k for n,k in sorted((r[5],r[1]) for r in c.execute('pragma table_info("'+par+'")') if r[5])]
  grouped[idx].append((fr,par,to or primary[seq]))
 for part in grouped.values():fks.append((table,tuple(r[0] for r in part),part[0][1],tuple(r[2] for r in part)))
registered=[(r['fromTable'],tuple(r['fromColumns']),r['toTable'],tuple(r['toColumns'])) for r in d['relationships'] if r['kind']=='enforced_foreign_key']
assert len(fks)==68 and sorted(fks)==sorted(registered)
source={x['id']:x for x in d['sources'] if x['status']['acquired']}
proof=json.load(open('originals_index10.json'))
assert len(proof)==42 and set(proof)==set(source)
for i,(archive,member) in proof.items():
 with zipfile.ZipFile(archive) as z:b=z.read(member)
 assert len(b)==source[i]['bytes'] and hashlib.sha256(b).hexdigest()==source[i]['sha256']
for path,h,n,b in c.execute('select * from retained_collection_documents'):
 if type(b)==str:b=b.encode()
 assert hashlib.sha256(b).hexdigest()==h and len(b)==n
printed=collections.Counter()
for name in ['statcan_ns_cells','health_observations','provincial_cells','work_cell','investment_cell','survey_cell','vacancy_cell']:
 n,v=c.execute(f'select count(*),count(value_decimal) from {name}').fetchone();printed.update(cells=n,numeric=v,missing=n-v)
assert printed=={'cells':1223089,'numeric':658514,'missing':564575}
print('Verified 42 original hashes, 60 retained document hashes, 78 tables, 770 field definitions, 68 SQL keys.',printed)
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
