"""Append the three capital extracts to a new copy. Original parent is read only."""
import sys,sqlite3,zipfile,io,hashlib,csv,json,shutil
from pathlib import Path
from decimal import Decimal
from email.utils import parsedate_to_datetime
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
site='4a306b340a745ef80edc9521c9c74685db25ece88c1b86976ca12882cba2c18d'
master='c8ab6af9d9f81e96802cebd202076f01f2829dabe5664caba8ea6046e9eb93fc'
def build(src,out):
 assert __debug__ and not out.exists() and sha(src) in (site,master)
 assert sha('invest.zip')=='af30a6accd50fa17d1ba6b7a279a0404c0891d6808ccefd8a8cfb9848c5152a0'
 z=zipfile.ZipFile('invest.zip')
 shutil.copyfile(src,out)
 c=sqlite3.connect(out,uri=True);c.execute('pragma foreign_keys=on')
 c.execute('attach database ? as old',(src.resolve().as_uri()+'?mode=ro',))
 old=[t for t, in c.execute("select name from old.sqlite_master where type='table' and name not like 'sqlite_%'")]
 assert len(old)==(56 if sha(src)==site else 104)
 c.executescript("""
 create table investment_release(product text primary key not null,digest text unique not null,title text not null,url text not null,download text not null,captured text not null,modified text not null,first_year integer not null,last_year integer not null,source_rows integer not null,ns_cells integer not null,suppressed integer not null,review_due text not null);
 create table investment_series(series_id integer primary key,product text not null references investment_release,vector text not null,coordinate text not null,geography text not null,dguid text not null,measure text,industry text,ownership text,asset text,unit text not null,unit_id text not null,scale text not null,scale_id text not null,unique(product,vector),unique(product,coordinate));
 create table investment_cell(series_id integer not null references investment_series,year integer not null,csv_record integer not null,token text not null,value_decimal text,status text not null,symbol text not null,terminated text not null,decimals integer not null,stage text not null,primary key(series_id,year),check((token='' and value_decimal is null) or (token!='' and value_decimal is not null))) without rowid;
 create table investment_note(product text not null references investment_release,note_id integer not null,note text not null,primary key(product,note_id));
 create table investment_mapping(product text not null references investment_release,position integer not null,publisher_field text not null,target_field text not null,primary key(product,position),unique(product,target_field));
 """)
 series={}
 for p in ['34100035','34100038','34100040']:
  r=json.loads(z.read(p+'.json'));b=z.read(p+'.zip')
  assert r['status']==200 and r['requests']==1 and hashlib.sha256(b).hexdigest()==r['sha256'] and len(b)==int(r['length'])
  f=zipfile.ZipFile(io.BytesIO(b))
  meta=list(csv.reader(io.StringIO(f.read(p+'_MetaData.csv').decode('utf-8-sig'))));m=meta[1]
  assert m[1]==p and m[6]=='Annual'
  dt=parsedate_to_datetime(r['modified']).date()
  c.execute('insert into investment_release values(?,?,?,?,?,?,?,?,?,?,?,?,?)',(p,r['sha256'],m[0],m[3],r['url'],r['finished'],dt.isoformat(),int(m[7][:4]),int(m[8][:4]),0,0,0,dt.replace(year=dt.year+1).isoformat()))
  lines=f.read(p+'_MetaData.csv').decode('utf-8-sig').splitlines()
  for line in lines[lines.index('"Note ID",Note')+1:]:
   if not line.strip():break
   k,note=line.split(',',1)
   assert k.isdigit() and note.startswith('"') and note.endswith('"')
   c.execute('insert into investment_note values(?,?,?)',(p,k,note[1:-1]))
  rows=csv.reader(io.TextIOWrapper(f.open(p+'.csv'),encoding='utf-8-sig',newline=''));h=next(rows)
  fields=['year','geography','dguid']+({'34100035':['measure','industry'],'34100038':['measure','ownership'],'34100040':['industry','asset']}[p])+['unit','unit_id','scale','scale_id','vector','coordinate','token','status','symbol','terminated','decimals']
  assert len(h)==len(fields) and h[-11:]==['UOM','UOM_ID','SCALAR_FACTOR','SCALAR_ID','VECTOR','COORDINATE','VALUE','STATUS','SYMBOL','TERMINATED','DECIMALS']
  for i,k in enumerate(h):c.execute('insert into investment_mapping values(?,?,?,?)',(p,i+1,k,fields[i]))
  n=missing=0
  for i,a in enumerate(rows,1):
   if a[1]!='Nova Scotia':continue
   assert len(a)==len(fields)
   row=dict(zip(fields,a));x=a[-5];v=a[-7]
   dim=(p,v,a[-6],a[1],a[2],row.get('measure'),row.get('industry'),row.get('ownership'),row.get('asset'),*a[-11:-7])
   stage='Intentions' if a[0]==m[8][:4] else 'Preliminary actual' if int(a[0])==int(m[8][:4])-1 else 'Actual'
   assert a[-11]=='Dollars' and a[-9]=='millions' and a[-1]=='1'
   if (p,v) not in series:
    key=len(series)+1;series[p,v]=(key,dim)
    c.execute('insert into investment_series values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(key,*dim))
   key,prev=series[p,v];assert dim==prev
   assert (x and Decimal(x).is_finite()) or (not x and a[-4] in ('x','..','F'))
   c.execute('insert into investment_cell values(?,?,?,?,?,?,?,?,?,?)',(key,a[0],i,x,str(Decimal(x)) if x else None,*a[-4:],stage))
   n+=1;missing+=a[-4]=='x'
  c.execute('update investment_release set source_rows=?,ns_cells=?,suppressed=? where product=?',(i,n,missing,p))
  print(p,i,n,missing,flush=True)
 c.execute("""create table investment_balance(total_id integer not null,public_id integer not null,private_id integer not null,year integer not null,stage text not null,measure text not null,total_m text not null,public_m text not null,private_m text not null,residual_m text not null,assessment text not null,primary key(total_id,year),unique(public_id,year),unique(private_id,year),foreign key(total_id,year) references investment_cell(series_id,year),foreign key(public_id,year) references investment_cell(series_id,year),foreign key(private_id,year) references investment_cell(series_id,year))""")
 groups={}
 for key,y,st,measure,cat,token in c.execute("""select series_id,year,stage,measure,coalesce(ownership,industry),token from investment_cell join investment_series using(series_id) where ownership is not null or industry='All Industries' order by year,measure,series_id"""):
  g=groups.setdefault((y,st,measure),{})
  assert cat not in g and token
  g[cat]=(key,token)
 assert len(groups)==120
 for (y,st,m),g in groups.items():
  (i,t),(j,a),(k,b)=[g[x] for x in ['All Industries','Public','Private']]
  diff=Decimal(t)-Decimal(a)-Decimal(b)
  flag='Exact' if not diff else 'Within rounding bound' if abs(diff)<=Decimal('0.15') else 'Review required'
  c.execute('insert into investment_balance values(?,?,?,?,?,?,?,?,?,?,?)',(i,j,k,y,st,m,t,a,b,str(diff),flag))
 for t in old:
  assert c.execute(f'select count(*) from "{t}"').fetchone()==c.execute(f'select count(*) from old."{t}"').fetchone()
  for a,b in [('main','old'),('old','main')]:
   assert not c.execute(f'select * from {a}."{t}" except select * from {b}."{t}" limit 1').fetchone()
 assert c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
 c.commit();c.close();print(sha(out))
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Assertions required')
 build(*map(Path,sys.argv[1:]))
