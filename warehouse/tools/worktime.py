"""Append the four provincial extracts to a new copy. Original parent is read only."""
import sys,sqlite3,zipfile,io,hashlib,csv,json,shutil
from pathlib import Path
from decimal import Decimal
from email.utils import parsedate_to_datetime
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
site='321f7e2f45248611f6e4bcc32d0a8d0593746f08dea185fc9cc6fd6ce1d876d9'
master='c8ab6af9d9f81e96802cebd202076f01f2829dabe5664caba8ea6046e9eb93fc'
def build(src,out):
 assert __debug__ and not out.exists() and sha(src) in (site,master)
 assert sha('work.zip')=='29f1c4b1f0821a5219285d241feb4410a5557f0156e386443921904d076e8656'
 z=zipfile.ZipFile('work.zip')
 shutil.copyfile(src,out)
 c=sqlite3.connect(out,uri=True);c.execute('pragma foreign_keys=on')
 c.execute('attach database ? as old',(src.resolve().as_uri()+'?mode=ro',))
 old=[t for t, in c.execute("select name from old.sqlite_master where type='table' and name not like 'sqlite_%'")]
 assert len(old)==(50 if sha(src)==site else 104)
 c.executescript("""
 create table work_release(product text primary key not null,digest text unique not null,title text not null,url text not null,download text not null,captured text not null,modified text not null,first_year integer not null,last_year integer not null,source_rows integer not null,ns_cells integer not null,suppressed integer not null,review_due text not null);
 create table work_series(series_id integer primary key,product text not null references work_release,vector text not null,coordinate text not null,geography text not null,dguid text not null,measure text not null,worker_class text,work_type text,industry text not null,gender text not null,age_group text,unit text not null,unit_id text not null,scale text not null,scale_id text not null,unique(product,vector),unique(product,coordinate));
 create table work_cell(series_id integer not null references work_series,year integer not null,csv_record integer not null,token text not null,value_decimal text,status text not null,symbol text not null,terminated text not null,decimals integer not null,primary key(series_id,year),check((token='' and value_decimal is null) or (token!='' and value_decimal is not null))) without rowid;
 create table work_note(product text not null references work_release,note_id integer not null,note text not null,primary key(product,note_id));
 create table work_mapping(product text not null references work_release,position integer not null,publisher_field text not null,target_field text not null,primary key(product,position),unique(product,target_field));
 """)
 series={}
 for p in ['14100035','14100037','14100064','14100076']:
  r=json.loads(z.read(p+'.json'));b=z.read(p+'.zip')
  assert r['status']==200 and r['requests']==1 and hashlib.sha256(b).hexdigest()==r['sha256'] and len(b)==int(r['length'])
  f=zipfile.ZipFile(io.BytesIO(b))
  meta=list(csv.reader(io.StringIO(f.read(p+'_MetaData.csv').decode('utf-8-sig'))));m=meta[1]
  assert m[1]==p and m[6]=='Annual'
  dt=parsedate_to_datetime(r['modified']).date()
  c.execute('insert into work_release values(?,?,?,?,?,?,?,?,?,?,?,?,?)',(p,r['sha256'],m[0],m[3],r['url'],r['finished'],dt.isoformat(),int(m[7][:4]),int(m[8][:4]),0,0,0,dt.replace(year=dt.year+1).isoformat()))
  for a in meta[meta.index(['Note ID','Note'])+1:]:
   if not any(a):break
   if len(a)!=2:
    raw=next(x for x in f.read(p+'_MetaData.csv').decode().splitlines() if x.startswith(a[0]+',"Given that the non-binary'))
    assert raw.endswith('"')
    a=[a[0],raw.split(',',1)[1][1:-1]]
   assert a[0].isdigit()
   c.execute('insert into work_note values(?,?,?)',(p,*a))
  rows=csv.reader(io.TextIOWrapper(f.open(p+'.csv'),encoding='utf-8-sig',newline=''));h=next(rows)
  fields=['year','geography','dguid','measure']+(['worker_class'] if 'Class of worker' in h else ['work_type'] if 'Type of work' in h else [])+['industry','gender']+(['age_group'] if 'Age group' in h else [])+['unit','unit_id','scale','scale_id','vector','coordinate','token','status','symbol','terminated','decimals']
  assert len(h)==len(fields) and h[-11:]==['UOM','UOM_ID','SCALAR_FACTOR','SCALAR_ID','VECTOR','COORDINATE','VALUE','STATUS','SYMBOL','TERMINATED','DECIMALS']
  for i,k in enumerate(h):c.execute('insert into work_mapping values(?,?,?,?)',(p,i+1,k,fields[i]))
  n=missing=0
  for i,a in enumerate(rows,1):
   if a[1]!='Nova Scotia':continue
   assert len(a)==len(fields)
   row=dict(zip(fields,a));x=a[-5];v=a[-7]
   dim=(p,v,a[-6],a[1],a[2],a[3],row.get('worker_class'),row.get('work_type'),row['industry'],row['gender'],row.get('age_group'),*a[-11:-7])
   if (p,v) not in series:
    key=len(series)+1;series[p,v]=(key,dim)
    c.execute('insert into work_series values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(key,*dim))
   key,prev=series[p,v];assert dim==prev
   assert (x and Decimal(x).is_finite()) or (not x and a[-4] in ('x','..'))
   c.execute('insert into work_cell values(?,?,?,?,?,?,?,?,?)',(key,a[0],i,x,str(Decimal(x)) if x else None,*a[-4:]))
   n+=1;missing+=a[-4]=='x'
  c.execute('update work_release set source_rows=?,ns_cells=?,suppressed=? where product=?',(i,n,missing,p))
  print(p,i,n,missing,flush=True)
 c.execute("""create table work_employment_link(usual_id integer not null,actual_id integer not null,employment_id integer not null,year integer not null,period text not null,matched_token text not null,primary key(usual_id,year),unique(actual_id,year),unique(employment_id,period),foreign key(usual_id,year) references work_cell(series_id,year),foreign key(actual_id,year) references work_cell(series_id,year),foreign key(employment_id,period) references provincial_cells(series_id,period),check(cast(year as text)=period))""")
 matches=list(c.execute("""
select u.series_id,a.series_id,p.series_id,u.year,u.token,a.token,p.token
from (select * from work_series join work_cell using(series_id) where product='14100035' and measure='Total employed, all hours' and worker_class='Total employed') u
join (select * from work_series join work_cell using(series_id) where product='14100037' and measure='Total employed, all hours' and worker_class='Total employed') a using(industry,gender,dguid,unit,scale,year)
join (select * from provincial_series join provincial_cells using(series_id) where product='14100023' and measure='Employment' and age_group='15 years and over') p on p.industry=u.industry and p.gender=u.gender and p.dguid=u.dguid and p.unit=u.unit and p.scale=u.scale and p.period=cast(u.year as text)
 order by 1,4"""))
 assert len(matches)==1755 and sum(x[4]=='' for x in matches)==15
 for u,a,e,y,x,x2,x3 in matches:
  assert x==x2==x3
  c.execute('insert into work_employment_link values(?,?,?,?,?,?)',(u,a,e,y,str(y),x))
 for t in old:
  assert c.execute(f'select count(*) from "{t}"').fetchone()==c.execute(f'select count(*) from old."{t}"').fetchone()
  for a,b in [('main','old'),('old','main')]:
   assert not c.execute(f'select * from {a}."{t}" except select * from {b}."{t}" limit 1').fetchone()
 assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
 c.commit();c.close();print(sha(out))
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Assertions required')
 build(*map(Path,sys.argv[1:]))
