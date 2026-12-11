"""Offline, deterministic. python normalize.py PRIOR CUBES_DIR NEW_FILE"""
import csv,hashlib,io,json,shutil,sqlite3,sys,zipfile,re
from pathlib import Path
from decimal import Decimal
prior,folder,target=map(Path,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not target.exists() and sha(prior)=='6babed4564a5a777563da960824ace72bce9ba85d97a3d83043eaa893c8d6abf'
shutil.copyfile(prior,target)
db=sqlite3.connect(target)
db.executescript("""
PRAGMA foreign_keys=ON;
CREATE TABLE statcan_vintages(digest TEXT PRIMARY KEY NOT NULL,product TEXT NOT NULL,title TEXT NOT NULL,documentation TEXT NOT NULL,download TEXT NOT NULL,captured TEXT NOT NULL,modified TEXT,bytes INTEGER NOT NULL,source_rows INTEGER NOT NULL,ns_rows INTEGER NOT NULL);
CREATE TABLE statcan_ns_cells(digest TEXT NOT NULL REFERENCES statcan_vintages(digest),csv_record INTEGER NOT NULL,year INTEGER NOT NULL,geography TEXT NOT NULL,dguid TEXT,sector TEXT,display_basis TEXT,measure TEXT NOT NULL,unit TEXT NOT NULL,unit_code TEXT,scale TEXT NOT NULL,scale_code TEXT,vector TEXT NOT NULL,coordinate TEXT NOT NULL,token TEXT,value_decimal TEXT,status TEXT,symbol TEXT,terminated TEXT,decimals INTEGER,PRIMARY KEY(digest,year,vector),UNIQUE(digest,csv_record));
""")
for pid,n in [('10100017',4976),('10100024',1400),('18100005',6271)]:
 p=folder/(pid+'.zip')
 r=json.loads(p.with_suffix('.json').read_text())
 h=sha(p)
 assert h==r['sha256'] and r['status']==200 and p.stat().st_size==r['bytes']
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  meta=list(csv.reader(io.StringIO(z.read(pid+'_MetaData.csv').decode('utf-8-sig'))))[1]
  assert meta[1]==pid and meta[6]=='Annual'
  reader=csv.reader(io.StringIO(z.read(pid+'.csv').decode('utf-8-sig')))
  header=next(reader)
  assert header[:3]==['REF_DATE','GEO','DGUID'] and header[-11:]=='UOM UOM_ID SCALAR_FACTOR SCALAR_ID VECTOR COORDINATE VALUE STATUS SYMBOL TERMINATED DECIMALS'.split()
  rows=[]
  for i,x in enumerate(reader,1):
   assert len(x)==len(header)
   if x[1]!='Nova Scotia':continue
   sector=x[3] if pid!='18100005' else None
   basis=x[4] if pid=='10100017' else None
   v=x[-5]
   assert re.fullmatch('[0-9]{4}',x[0]) and (not v or Decimal(v).is_finite())
   rows.append((h,i,*x[:3],sector,basis,*x[-12:-4],str(Decimal(v)) if v else None,*x[-4:]))
  assert len(rows)==n
  db.execute('INSERT INTO statcan_vintages VALUES(?,?,?,?,?,?,?,?,?,?)',(h,pid,meta[0],meta[3],r['url'],r['finished'],r['modified'],r['bytes'],i,n))
  db.executemany('INSERT INTO statcan_ns_cells VALUES('+','.join(['?']*20)+')',rows)
  print(pid,i,n)
db.commit()
assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
db.close()
print(sha(target))
