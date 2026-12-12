"""Append health survey data and a dated Site inventory without mutating historical registries."""
import sys,sqlite3,zipfile,io,hashlib,csv,json,shutil,collections,re
from pathlib import Path
from decimal import Decimal
from email.utils import parsedate_to_datetime
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
site='bbd5d2667c7666100e432d56eb416788c62e6372efdeca844556424cfb185f65'
master='c8ab6af9d9f81e96802cebd202076f01f2829dabe5664caba8ea6046e9eb93fc'
files={'access.zip':'d367e8d5402e313b660dde9cf0c27a7104242b80a16bf06c79eeaf0f799e6673','primary.zip':'ca9e788ddd93edfed97443388b14a70911b739554ab034f49bea55d629f108a6','retained.json':'18bf020125282f77d39f65d2e16a46c62d24ba05953da29b33922d2968063530','catalogue8.json':'91dc8ae9b98e11707ce4b067815489e27fef33e042ab590a0f46d187d534c150'}
products=['13100836','13100905','13100961','13100962','13100986']
def build(src,out,approved=None):
 assert not out.exists() and src.is_file()
 identity=sha(src)
 if identity!=site:
  assert identity==approved and identity!=master,'Use a verified 116-table successor after combined v7/v8 migration'
 for k,h in files.items():assert sha(k)==h,k
 shutil.copyfile(src,out)
 c=sqlite3.connect(out,uri=True);c.execute('pragma foreign_keys=on')
 c.execute('attach database ? as old',(src.resolve().as_uri()+'?mode=ro',))
 old=[t for t, in c.execute("select name from old.sqlite_master where type='table' and name not like 'sqlite_%'")]
 assert len(old)==(62 if identity==site else 116)
 assert c.execute("select count(*) from work_cell").fetchone()==(394668,) and c.execute("select count(*) from investment_cell").fetchone()==(6830,)
 c.executescript("""
 create table site_inventory_v9(source_id text primary key not null,legacy_id text unique references source_registry(source_id),title text not null,url text not null,availability text not null,file_sha256 text unique,file_bytes integer,normalized_count integer,count_unit text,site_scope text not null,checked_on text not null,check((availability='Acquired')=(file_sha256 is not null)));
 create table site_collection_link_v9(source_id text not null references site_inventory_v9,collection_id text not null references collection_registry,exact_url integer not null,declared_link integer not null,primary key(source_id,collection_id),check(exact_url=1 or declared_link=1));
 create table survey_release(product text primary key not null references site_inventory_v9(source_id),digest text unique not null,title text not null,url text not null,download text not null,captured text not null,modified text not null,first_year integer not null,last_year integer not null,source_rows integer not null,ns_cells integer not null,suppressed integer not null,review_due text not null,cadence text not null,missing integer not null);
 create table survey_series(series_id integer primary key,product text not null references survey_release,vector text not null,coordinate text not null,geography text not null,dguid text not null,age_group text,sex text,gender text,population_group text,indicator text,statistic text not null,unit text not null,unit_id text not null,scale text not null,scale_id text not null,unique(product,vector),unique(product,coordinate));
 create table survey_cell(series_id integer not null references survey_series,year integer not null,csv_record integer not null,token text not null,value_decimal text,status text not null,symbol text not null,terminated text not null,decimals integer not null,primary key(series_id,year),check((token='' and value_decimal is null) or (token!='' and value_decimal is not null))) without rowid;
 create table survey_note(product text not null references survey_release,note_id text not null,note text not null,primary key(product,note_id));
 create table survey_mapping(product text not null references survey_release,position integer not null,publisher_field text not null,target_field text not null,primary key(product,position),unique(product,target_field));
 create table survey_interval(estimate_id integer not null,lower_id integer not null,upper_id integer not null,year integer not null,availability text not null,primary key(estimate_id,year),unique(lower_id,year),unique(upper_id,year),foreign key(estimate_id,year) references survey_cell(series_id,year),foreign key(lower_id,year) references survey_cell(series_id,year),foreign key(upper_id,year) references survey_cell(series_id,year));
 """)
 cat=json.load(open('catalogue8.json'));assert cat['databaseSha256']==site
 prior=json.load(open('retained.json'))
 registry={i:(title,u,json.loads(r)) for i,title,u,r in c.execute('select source_id,title,url,record_json from source_registry')}
 links={k:json.loads(r) for k,r in c.execute('select collection_id,record_json from collection_registry')}
 assert len(registry)==143 and len(prior)==32
 for path,h,n,b in c.execute('select * from retained_collection_documents'):
  if isinstance(b,str):b=b.encode()
  assert len(b)==n and hashlib.sha256(b).hexdigest()==h
 for src0 in cat['sources']:
  i=src0['id'];u=src0['url'];title=src0['title'];flags=src0['status'];h=size=n=unit=None
  matches=[]
  if i in registry:
   assert registry[i][:2]==(title,u) and registry[i][2]['status']==flags and not flags['acquired']
   for k,r in links.items():
    exact=u in r['sourceURLs'];decl=i in r['relatedSourceIds']
    if exact or decl: matches.append((i,k,exact,decl))
   count=c.execute('select count(*) from evidence_records where source_id=?',(i,)).fetchone()[0]
   assert bool(count)==flags['normalized']
   if count:state='Reviewed text';n=count;unit='Evidence records';scope='Reviewed extracts'
   elif matches:state='Related collection';scope='Collection links only'
   else:state='Catalogue only';scope='Source information'
  else:
   _,_,h,size=prior[i]
   assert (h,size)==(src0['sha256'],src0['bytes']) and flags['acquired']
   state='Acquired';scope='Explore data' if flags['published'] else 'Metadata only'
   n=src0['count'];unit=src0.get('countUnit','Normalized rows' if src0['table'].startswith('research_') else 'Source cells')
  c.execute('insert into site_inventory_v9 values(?,?,?,?,?,?,?,?,?,?,?)',(i,i if i in registry else None,title,u,state,h,size,n,unit,scope,'2026-12-12'))
  c.executemany('insert into site_collection_link_v9 values(?,?,?,?)',matches)
 series={};pairs={}
 for p in products:
  z=zipfile.ZipFile('primary.zip' if p=='13100986' else 'access.zip')
  r=json.loads(z.read(p+'.json'));b=z.read(p+'.zip')
  assert r['status']==200 and r['requests']==1 and hashlib.sha256(b).hexdigest()==r['sha256'] and len(b)==int(r['length'])
  f=zipfile.ZipFile(io.BytesIO(b));assert not f.testzip()
  lines=f.read(p+'_MetaData.csv').decode('utf-8-sig').splitlines()
  m=next(csv.reader([lines[1]]));assert m[1]==p and m[6] in ('Annual','Occasional')
  dt=parsedate_to_datetime(r['modified']).date()
  c.execute('insert into site_inventory_v9 values(?,?,?,?,?,?,?,?,?,?,?)',(p,None,m[0],m[3],'Acquired',r['sha256'],len(b),0,'Source cells','Explore data','2026-12-12'))
  c.execute('insert into survey_release values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(p,r['sha256'],m[0],m[3],r['url'],r['finished'],dt.isoformat(),int(m[7][:4]),int(m[8][:4]),0,0,0,dt.replace(year=dt.year+1).isoformat(),m[6],0))
  for line in lines[lines.index('"Note ID",Note')+1:]:
   if not line.strip():break
   k,note=line.split(',',1);assert k.isdigit() and note.startswith('"') and note.endswith('"'),line
   c.execute('insert into survey_note values(?,?,?)',(p,k,note[1:-1]))
  for line in lines[lines.index('"Correction ID","Correction Date","Correction Note"')+1:]:
   if not line.strip():continue
   k,day,note=line.split(',',2)
   c.execute('insert into survey_note values(?,?,?)',(p,'Correction '+k.strip('"'),day.strip('"')+' '+note.rstrip(',')[1:-1]))
  rows=csv.reader(io.TextIOWrapper(f.open(p+'.csv'),encoding='utf-8-sig',newline=''));h=next(rows)
  fields=['year','geography','dguid']+[{'Age group':'age_group','Sex':'sex','Gender':'gender','Population group':'population_group','Indicators':'indicator','Statistics':'statistic','Characteristics':'statistic'}[k.strip()] for k in h[3:-11]]+['unit','unit_id','scale','scale_id','vector','coordinate','token','status','symbol','terminated','decimals']
  assert h[-11:]==['UOM','UOM_ID','SCALAR_FACTOR','SCALAR_ID','VECTOR','COORDINATE','VALUE','STATUS','SYMBOL','TERMINATED','DECIMALS']
  for i,k in enumerate(h):c.execute('insert into survey_mapping values(?,?,?,?)',(p,i+1,k,fields[i]))
  n=missing=sup=0
  for i,a in enumerate(rows,1):
   if a[1]!='Nova Scotia':continue
   assert len(a)==len(fields)
   row=dict(zip(fields,a));x=a[-5];v=a[-7]
   dim=(p,v,a[-6],a[1],a[2],*[row.get(k) for k in ['age_group','sex','gender','population_group','indicator','statistic']],*a[-11:-7])
   if (p,v) not in series:
    key=len(series)+1;series[p,v]=(key,dim)
    c.execute('insert into survey_series values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(key,*dim))
   key,prev=series[p,v];assert dim==prev
   assert (x and Decimal(x).is_finite()) or (not x and a[-4] in ('x','..','F'))
   c.execute('insert into survey_cell values(?,?,?,?,?,?,?,?,?)',(key,a[0],i,x,str(Decimal(x)) if x else None,*a[-4:]))
   n+=1;missing+=not x;sup+=a[-4]=='x'
   stat=row['statistic']
   if p!='13100836' and not stat.startswith('Statistically'):
    assert stat in ('Percentage','Percent','Number of persons') or '95% confidence interval' in stat
    k=(p,*a[:len(h)-12],*a[-11:-7])
    target=pairs.setdefault(k,{})
    flag=stat.split()[0] if '95%' in stat else 'Value'
    assert flag not in target
    target[flag]=(key,x)
  c.execute('update survey_release set source_rows=?,ns_cells=?,suppressed=?,missing=? where product=?',(i,n,sup,missing,p))
  c.execute('update site_inventory_v9 set normalized_count=? where source_id=?',(n,p))
  print(p,i,n,missing,flush=True)
 for group,g in pairs.items():
  assert len(g)==3,(group,g)
  (v,x),(l,a),(h,b)=[g[k] for k in ('Value','Low','High')]
  if x and a and b:
   assert Decimal(a)<=Decimal(x)<=Decimal(b),(group,g)
   state='Complete'
  else:state='Incomplete' if x else 'No estimate'
  c.execute('insert into survey_interval values(?,?,?,?,?)',(v,l,h,group[1],state))
 for t in old:
  assert c.execute(f'select count(*) from "{t}"').fetchone()==c.execute(f'select count(*) from old."{t}"').fetchone()
  for a,b in [('main','old'),('old','main')]:
   assert not c.execute(f'select * from {a}."{t}" except select * from {b}."{t}" limit 1').fetchone(),t
 assert not c.execute("select type,name,sql from old.sqlite_master except select type,name,sql from main.sqlite_master").fetchall()
 assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
 print(c.execute('select availability,count(*) from survey_interval group by availability').fetchall())
 c.commit();c.close();print(sha(out))
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Assertions required')
 build(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
