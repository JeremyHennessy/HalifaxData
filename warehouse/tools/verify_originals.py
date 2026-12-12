"""Check retained file evidence, data dictionary coverage and every published NS cell against the publisher extract."""
from care_access import *
if not __debug__:raise RuntimeError('Assertions required')
db=Path('health9.sqlite');c=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
cat=json.load(open('catalogue9.json'))
assert sha(db)==cat['databaseSha256']=='1d728cc9cf51d8781f7fecfba6a238d04c774874e5ef290f6be90f5f82892674'
assert c.execute('pragma integrity_check').fetchall()==[('ok',)]
assert not c.execute('pragma foreign_key_check').fetchall()
tables={t for t, in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")}
assert tables==set(t['name'] for t in cat['tables'])
cols={(t,k) for t in tables for j,k,*_ in c.execute('pragma table_info("'+t+'")')}
assert len(cols)==len(cat['columns'])==711 and cols=={(a['table'],a['name']) for a in cat['columns'] if a['definition'].strip()}
for a in cat['tables']:
 assert c.execute('select count(*) from "'+a['name']+'"').fetchone()[0]==a['rows'],a['name']
keys=[]
for t in tables:
 by=collections.defaultdict(list)
 for idx,seq,par,fr,to,*_ in c.execute('pragma foreign_key_list("'+t+'")'):
  pk=[k for n,k in sorted((r[5],r[1]) for r in c.execute('pragma table_info("'+par+'")') if r[5])]
  by[idx].append((fr,par,to or pk[seq]))
 for rr in by.values():keys.append((t,tuple(r[0] for r in rr),rr[0][1],tuple(r[2] for r in rr)))
registered=[(r['fromTable'],tuple(r['fromColumns']),r['toTable'],tuple(r['toColumns'])) for r in cat['relationships'] if r['kind']=='enforced_foreign_key']
assert sorted(keys)==sorted(registered),(set(keys)-set(registered),set(registered)-set(keys))
print(len(tables),'tables',len(cols),'fields',len(keys),'FKs',flush=True)
proof=json.load(open('originals_index.json'));sources={s['id']:s for s in cat['sources']}
assert len(proof)==37 and set(proof)=={i for i,s in sources.items() if s['status']['acquired']}
assert len(sources)==c.execute('select count(*) from site_inventory_v9').fetchone()[0]==180
for i,s in sources.items():
 rec=c.execute('select title,url,availability,site_scope,file_sha256,file_bytes,normalized_count from site_inventory_v9 where source_id=?',(i,)).fetchone()
 assert rec==tuple(s.get(k) for k in ('title','url','availability','siteScope','sha256','bytes','rowsVerified')),i
 assert s['relatedCollections']==[v for v, in c.execute('select collection_id from site_collection_link_v9 where source_id=? order by collection_id',(i,))]
for path,h,n,b in c.execute('select * from retained_collection_documents'):
 if isinstance(b,str):b=b.encode()
 assert len(b)==n and hashlib.sha256(b).hexdigest()==h
total=missing=0
for i,(archive,member) in proof.items():
 s=sources[i]
 with zipfile.ZipFile(archive) as z:b=z.read(member)
 assert hashlib.sha256(b).hexdigest()==s['sha256'] and len(b)==s['bytes']
 if s['siteScope']=='Metadata only':continue
 t=s['table'];p=t.split('_')[0]
 data=t if p=='statcan' else t+' join '+p+'_series using(series_id)'
 where='digest' if p in ('statcan','health') else 'product'
 period='period' if p=='provincial' else 'year'
 sql=f'select csv_record,{period},geography,dguid,unit,scale,vector,coordinate,token,status,symbol,terminated,decimals,value_decimal from {data} where {where}=?'
 a={r[0]:r[1:] for r in c.execute(sql,(i if where=='product' else s['sha256'],))}
 assert len(a)==s['count']
 f=zipfile.ZipFile(io.BytesIO(b))
 rows=csv.reader(io.TextIOWrapper(f.open(i+'.csv'),encoding='utf-8-sig',newline=''))
 h=next(rows)
 for j,r in enumerate(rows,1):
  if r[1] not in ('Nova Scotia','Nova Scotia, place of residence'):continue
  rec=a.pop(j)
  assert [str(x) if x!=None else '' for x in rec[:-1]]==r[:3]+[r[-11],r[-9]]+r[-7:],(i,j,rec,r)
  assert Decimal(rec[-1])==Decimal(r[-5]) if r[-5] else rec[-1] is None
  total+=1;missing+=not r[-5]
 assert not a
 print(i,j,s['count'],flush=True)
assert total==766017 and missing==183816,(total,missing)
print(len(proof),'files',total,'NS cells',missing,'without a value')
