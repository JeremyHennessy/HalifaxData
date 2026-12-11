"""Normalize NS-only annual health records from two aggregate publisher tables."""
import csv,hashlib,io,json,shutil,sqlite3,sys,zipfile
from pathlib import Path
from decimal import Decimal
prior,folder,target=map(Path,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not target.exists() and sha(prior)=='a8cf02c4d0cd1123fbeebeaa5765fae1ebf9c588626e3fd89759e00ceec2f158'
shutil.copyfile(prior,target)
db=sqlite3.connect(target)
db.executescript("""
PRAGMA foreign_keys=ON;
CREATE TABLE health_series (
 series_id INTEGER PRIMARY KEY, digest TEXT NOT NULL REFERENCES statcan_vintages(digest),
 vector TEXT NOT NULL,coordinate TEXT NOT NULL,geography TEXT NOT NULL,dguid TEXT NOT NULL,
 sex TEXT NOT NULL,age_group TEXT,cause TEXT,measure TEXT NOT NULL,unit TEXT NOT NULL,unit_code TEXT NOT NULL,
 scale TEXT NOT NULL,scale_code TEXT NOT NULL,
 UNIQUE(digest,vector),UNIQUE(digest,coordinate),CHECK((age_group IS NULL)<>(cause IS NULL)));
CREATE TABLE health_observations (
 series_id INTEGER NOT NULL REFERENCES health_series(series_id), year INTEGER NOT NULL,csv_record INTEGER NOT NULL,
 token TEXT NOT NULL,value_decimal TEXT,status TEXT,symbol TEXT,terminated TEXT,decimals INTEGER NOT NULL,
 PRIMARY KEY(series_id,year));
""")
pins={'13100837':'e3703cfd342110773e51f7145e8d329465933ee86c63354522174e3966397963','13100933':'209b27d24731e4e55e8d99763319b1777e7659082c270ba54222bc9ca80c1e42'}
for pid,h in pins.items():
 life=pid=='13100837'
 scope='Nova Scotia' if life else 'Nova Scotia, place of residence'
 p=folder/(pid+'.zip')
 r=json.loads(p.with_suffix('.json').read_text())
 assert sha(p)==h==r['sha256'] and r['status']==200 and p.stat().st_size==r['bytes']
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  meta=list(csv.reader(io.StringIO(z.read(pid+'_MetaData.csv').decode('utf-8-sig'))))[1]
  assert meta[1]==pid and meta[6]=='Annual'
  reader=csv.reader(io.TextIOWrapper(z.open(pid+'.csv'),encoding='utf-8-sig'))
  header=next(reader)
  assert header==['REF_DATE','GEO','DGUID']+(['Age group','Sex','Element'] if life else ['Sex','Leading causes of death (ICD-10)','Characteristics'])+'UOM UOM_ID SCALAR_FACTOR SCALAR_ID VECTOR COORDINATE VALUE STATUS SYMBOL TERMINATED DECIMALS'.split()
  rows=[];series={}
  for i,x in enumerate(reader,1):
   assert len(x)==17
   if x[1]!=scope:continue
   y=int(x[0]);v=x[12];vec=x[10]
   assert (1980 if life else 2000)<=y<=2024 and x[2]=='2021A000212' and (Decimal(v).is_finite() if v else x[13]=='..')
   key=(h,vec,x[11],x[1],x[2],x[4] if life else x[3],x[3] if life else None,None if life else x[4],x[5],*x[6:10])
   assert series.setdefault(vec,key)==key
   rows.append((vec,y,i,v,str(Decimal(v)) if v else None,*x[13:]))
  assert len(rows)==(134865 if life else 15600)
  db.execute('insert into statcan_vintages values(?,?,?,?,?,?,?,?,?,?)',(h,pid,meta[0],meta[3],r['url'],r['finished'],r['modified'],r['bytes'],i,len(rows)))
  ids={vec:db.execute('insert into health_series values(NULL,?,?,?,?,?,?,?,?,?,?,?,?,?)',key).lastrowid for vec,key in series.items()}
  db.executemany('insert into health_observations values(?,?,?,?,?,?,?,?,?)',((ids[x[0]],*x[1:]) for x in rows))
  names=['year','geography','dguid']+(['age_group','sex','measure'] if life else ['sex','cause','measure'])+'unit unit_code scale scale_code vector coordinate token status symbol terminated decimals'.split()
  for j,(field,k) in enumerate(zip(header,names),1):
   rule='health_observations' if k in ('year','token','status','symbol','terminated','decimals') else 'health_series'
   db.execute('insert into statcan_csv_fields values(?,?,?,?,?)',(h,j,field,k,rule+' • '+('Parse integer' if k in ('year','decimals') else 'Preserve source token and derive exact decimal text or NULL' if k=='token' else 'Preserve original text')))
  print(pid,i,len(rows),len(series))
db.commit()
assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
db.close()
print(sha(target))
