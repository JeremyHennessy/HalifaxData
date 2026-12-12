"""Reproduce the December 12 JVWS append from the pinned archive. Use Python 3.11+."""
import sqlite3, hashlib, zipfile, io, csv, re, json, sys, shutil, collections
from decimal import Decimal as D, ROUND_HALF_UP
from email.utils import parsedate_to_datetime
from datetime import timedelta
from pathlib import Path
if not __debug__:raise RuntimeError("Assertions required")
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
base='1d728cc9cf51d8781f7fecfba6a238d04c774874e5ef290f6be90f5f82892674'
artifact='d982dd6f22dcb41fd826b9fa933ec8b8ab7c2995933f6588b3ad54ed79068f01'
run='48991945549'
commit='0de7b558e223d856baddb55c05aa50b0a8886cef'
products=('14100371','14100398','14100432','14100442','14100444')
names=['Nova Scotia','Cape Breton, Nova Scotia','North Shore, Nova Scotia','Annapolis Valley, Nova Scotia','Southern, Nova Scotia','Halifax, Nova Scotia']
statuses={'A':'Excellent','B':'Very good','C':'Good','D':'Acceptable','E':'Use with caution','F':'Too unreliable to publish','x':'Suppressed for confidentiality','..':'Unavailable','':'No grade supplied'}
def old_tables(c):
 return {t for t, in c.execute("select name from old.sqlite_master where type='table' and name not like 'sqlite_%'")}
def build(src,dest,approved=None):
 assert not dest.exists()
 parent=sha(src)
 assert parent==base or parent==approved
 assert sha('vacancy.zip')==artifact
 shutil.copyfile(src,dest)
 c=sqlite3.connect(dest,uri=True)
 c.execute("pragma foreign_keys=on")
 c.execute("attach database ? as old",(src.resolve().as_uri()+'?mode=ro',))
 before=old_tables(c)
 assert len(before)==(70 if parent==base else 124)
 assert c.execute('select count(*) from survey_cell').fetchone()==(38842,)
 c.executescript("""
 create table vacancy_release(product text primary key not null,digest text not null unique,title text not null,url text not null,download text not null,captured text not null,modified text not null,frequency text not null,adjustment text not null,period_start text not null,period_end text not null,source_rows integer not null,ns_cells integer not null,missing integer not null,review_due text not null,file_bytes integer not null);
 create table vacancy_series(series_id integer primary key,product text not null references vacancy_release,vector text not null,coordinate text not null,geography text not null,dguid text not null,classification text,category text,statistic text not null,unit text not null,unit_id text not null,scale text not null,scale_id text not null,unique(product,vector),unique(product,coordinate));
 create table vacancy_status(status text primary key not null,meaning text not null,numeric_allowed integer not null check(numeric_allowed in (0,1)));
 create table vacancy_cell(series_id integer not null references vacancy_series,period text not null,csv_record integer not null,token text not null,value_decimal text,status text not null references vacancy_status,symbol text not null,terminated text not null,decimals integer not null,primary key(series_id,period),check((token='' and value_decimal is null and status in ('x','..','F')) or (token<>'' and value_decimal is not null and status not in ('x','..','F')))) without rowid;
 create table vacancy_field(product text not null references vacancy_release,position integer not null,publisher_field text not null,target_field text not null,primary key(product,position),unique(product,target_field));
 create table vacancy_note(product text not null references vacancy_release,note_id text not null,correction_date text,note text not null,primary key(product,note_id));
 create table vacancy_rate_check(rate_id integer not null,period text not null,vacancy_id integer not null,payroll_id integer not null,calculated_pct text,result text not null,primary key(rate_id,period),unique(vacancy_id,period),unique(payroll_id,period),foreign key(rate_id,period) references vacancy_cell(series_id,period),foreign key(vacancy_id,period) references vacancy_cell(series_id,period),foreign key(payroll_id,period) references vacancy_cell(series_id,period));
 create table vacancy_total_check(industry_id integer not null,period text not null,occupation_id integer not null,result text not null,primary key(industry_id,period),unique(occupation_id,period),foreign key(industry_id,period) references vacancy_cell(series_id,period),foreign key(occupation_id,period) references vacancy_cell(series_id,period));
 """)
 c.executemany('insert into vacancy_status values(?,?,?)',[(k,s,k not in ('x','..','F')) for k,s in statuses.items()])
 pair={};totals={};series={}
 outer=zipfile.ZipFile('vacancy.zip')
 for p in products:
  r=json.loads(outer.read(p+'.json'));b=outer.read(p+'.zip');h=hashlib.sha256(b).hexdigest()
  assert r['sha256']==h and int(r['length'])==r['bytes']==len(b) and r['status']==200 and r['requests']==1 and r['run']==run and r['commit']==commit
  z=zipfile.ZipFile(io.BytesIO(b));m=z.read(p+'_MetaData.csv').decode('utf-8-sig').splitlines();a=next(csv.reader([m[1]]))
  assert a[1]==p and p in a[3] and a[6] in ('Monthly','Quarterly')
  freq=a[6];adj='Unadjusted' if 'unadjusted' in a[0] else 'Seasonally adjusted'
  assert (p in ('14100398','14100432'))==(adj=='Seasonally adjusted') and 'adjusted for seasonality' in a[0]
  day=parsedate_to_datetime(r['modified']).date()
  due=day+timedelta(days=31 if freq=='Monthly' else 92)
  c.execute('insert into vacancy_release values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(p,h,a[0],a[3],r['url'],r['finished'],day.isoformat(),freq,adj,a[7][:7],a[8][:7],0,0,0,due.isoformat(),len(b)))
  breaks=[m.index('"Note ID",Note'),m.index('"Correction ID","Correction Date","Correction Note"')]
  for line in m[breaks[0]+1:breaks[1]]:
   if not line.strip():continue
   key,txt=line.split(',',1);assert key.isdigit() and txt[0]==txt[-1]=='"'
   c.execute('insert into vacancy_note values(?,?,?,?)',(p,key,None,txt[1:-1]))
  for line in m[breaks[1]+1:]:
   if not line.strip():continue
   key,dt,text,*rest=next(csv.reader([line]));assert key.isdigit() and not any(rest)
   c.execute('insert into vacancy_note values(?,?,?,?)',(p,'Correction '+key,dt,text))
  f=csv.reader(io.TextIOWrapper(z.open(p+'.csv'),encoding='utf-8-sig',newline=''))
  header=next(f)
  assert header[:3]==['REF_DATE','GEO','DGUID'] and header[-12:]==['Statistics','UOM','UOM_ID','SCALAR_FACTOR','SCALAR_ID','VECTOR','COORDINATE','VALUE','STATUS','SYMBOL','TERMINATED','DECIMALS']
  classification={'14100442':'NAICS 2022','14100444':'NOC 2021'}.get(p)
  assert len(header)==15+int(bool(classification))
  fields=['period','geography','dguid']+(['category'] if classification else [])+['statistic','unit','unit_id','scale','scale_id','vector','coordinate','token','status','symbol','terminated','decimals']
  c.executemany('insert into vacancy_field values(?,?,?,?)',[(p,i,s,k) for i,(s,k) in enumerate(zip(header,fields),1)])
  n=missing=0;periods=set();rows=[]
  for j,row in enumerate(f,1):
   if not row[1].endswith('Nova Scotia'):continue
   assert len(row)==len(header) and row[1] in names and row[2] in ['2016A000212','2021A000212']+['2021S050012'+str(i)+'0' for i in range(1,6)]
   dt,geo,dguid=row[:3];cat=row[3] if classification else None
   stat,u,uid,sc,sid,v,coord,x,status,sym,term,dec=row[-12:]
   assert sc=='units' and {'Job vacancies':'Number','Payroll employees':'Number','Job vacancy rate':'Percent','Average offered hourly wage':'Dollars'}[stat]==u
   assert dt[4]=='-' and (freq=='Monthly' or dt[5:] in ('01','04','07','10'))
   periods.add(dt);dim=(p,v,coord,geo,dguid,classification,cat,stat,u,uid,sc,sid)
   if (p,v) not in series:
    k=len(series)+1;series[p,v]=(k,dim)
    c.execute('insert into vacancy_series values(?,?,?,?,?,?,?,?,?,?,?,?,?)',(k,*dim))
   k,old=series[p,v];assert old==dim
   assert status in statuses and (not x)==(status in ('x','F','..'))
   if x:assert D(x).is_finite() and D(x)>=0
   rows.append((k,dt,j,x,str(D(x)) if x else None,status,sym,term,dec));n+=1;missing+=not x
   if len(rows)>=8000:c.executemany('insert into vacancy_cell values(?,?,?,?,?,?,?,?,?)',rows);rows=[]
   if p!='14100444' and stat!='Average offered hourly wage':
    group=pair.setdefault((p,dt,dguid,cat),{});assert stat not in group;group[stat]=(k,x)
   if geo=='Nova Scotia' and cat in ('Total, all industries','Total, all occupations') and stat in ('Job vacancies','Average offered hourly wage'):
    group=totals.setdefault((dt,dguid,stat,u,sc),{});assert p not in group;group[p]=(k,x,status)
  c.executemany('insert into vacancy_cell values(?,?,?,?,?,?,?,?,?)',rows)
  assert min(periods)==a[7][:7] and max(periods)==a[8][:7] and len(periods)==(132 if freq=='Monthly' else 44)
  c.execute('update vacancy_release set source_rows=?,ns_cells=?,missing=? where product=?',(j,n,missing,p))
  print(p,j,n,missing,len(periods),flush=True)
 for (_,dt,_,_),g in pair.items():
  (r,raw),(v,x),(w,y)=[g[t] for t in ['Job vacancy rate','Job vacancies','Payroll employees']]
  value=None;result='Not testable'
  if raw and x and y and D(x)+D(y)>0:
   value=str((D(100)*D(x)/(D(x)+D(y))).quantize(D('.1'),rounding=ROUND_HALF_UP))
   result='Matches displayed precision' if D(value)==D(raw) else 'Difference from displayed counts'
  c.execute('insert into vacancy_rate_check values(?,?,?,?,?,?)',(r,dt,v,w,value,result))
 for (dt,_,_,_,_),g in totals.items():
  (i,x,q),(o,y,s)=[g[t] for t in ('14100442','14100444')]
  result='Not testable' if not x or not y else 'Exact' if D(x)==D(y) else 'Different'
  c.execute('insert into vacancy_total_check values(?,?,?,?)',(i,dt,o,result))
 for t in sorted(before):
  assert c.execute(f'select count(*) from main."{t}"').fetchone()==c.execute(f'select count(*) from old."{t}"').fetchone()
  for x,y in [('main','old'),('old','main')]:assert not c.execute(f'select * from {x}."{t}" except select * from {y}."{t}" limit 1').fetchone(),t
 assert not c.execute('select type,name,sql from old.sqlite_master except select type,name,sql from main.sqlite_master').fetchall()
 for t in ('vacancy_rate_check','vacancy_total_check'):print(t,c.execute('select result,count(*) from '+t+' group by result').fetchall())
 assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchall()==[('ok',)]
 c.commit();c.close();print(sha(dest))
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
