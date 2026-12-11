"""Offline only. python extend4.py V3_SQLITE MERGED_ZIP_DIRECTORY OUTPUT"""
import csv,hashlib,io,json,shutil,sqlite3,sys,zipfile,re
from pathlib import Path
from decimal import Decimal
prior,folder,target=map(Path,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not target.exists() and sha(prior)=='a165d2610ec4039464a441f063eb54739e084846bc04e544b35c185a272ecb8b'
shutil.copyfile(prior,target)
db=sqlite3.connect(target)
db.executescript("""
PRAGMA foreign_keys=ON;
CREATE TABLE statcan_series(
 digest TEXT NOT NULL REFERENCES statcan_vintages(digest), vector TEXT NOT NULL,
 coordinate TEXT NOT NULL, dguid TEXT NOT NULL, sector TEXT, display_basis TEXT,
 industry TEXT, gender TEXT, prices TEXT, measure TEXT NOT NULL, unit TEXT NOT NULL, scale TEXT NOT NULL,
 first_year INTEGER NOT NULL,last_year INTEGER NOT NULL,source_cells INTEGER NOT NULL,numeric_cells INTEGER NOT NULL,
 PRIMARY KEY(digest,vector), UNIQUE(digest,coordinate));
CREATE TABLE ns_economic_balance_checks(
 digest TEXT NOT NULL, year INTEGER NOT NULL, sector TEXT NOT NULL,
 revenue_vector TEXT NOT NULL,expenditure_vector TEXT NOT NULL,balance_vector TEXT NOT NULL,
 residual_millions INTEGER NOT NULL,
 PRIMARY KEY(digest,year,sector),
 FOREIGN KEY(digest,year,revenue_vector) REFERENCES statcan_ns_cells(digest,year,vector),
 FOREIGN KEY(digest,year,expenditure_vector) REFERENCES statcan_ns_cells(digest,year,vector),
 FOREIGN KEY(digest,year,balance_vector) REFERENCES statcan_ns_cells(digest,year,vector));
CREATE TABLE ns_gdp_comparisons(
 year INTEGER PRIMARY KEY NOT NULL, income_digest TEXT NOT NULL, income_vector TEXT NOT NULL, expenditure_digest TEXT NOT NULL, expenditure_vector TEXT NOT NULL,
 difference_millions INTEGER NOT NULL,
 FOREIGN KEY(income_digest,year,income_vector) REFERENCES statcan_ns_cells(digest,year,vector),
 FOREIGN KEY(expenditure_digest,year,expenditure_vector) REFERENCES statcan_ns_cells(digest,year,vector));
""")
pins={'10100023': 'ad0b2f6e0e521650750a2f3dfe2c479560f9a31ab4c55a0ffbc95a6626fefcc8', '17100005': 'fe0199629d63a98b410d8a2a9300a1a94fe7f575d55f7dd99f27d49993ad45b9', '36100221': 'c5f89880abe58d5ddcdfe13ac0f3e6b5154e5b64162fa6f2e3059d479cbb6485', '36100222': 'fc1af9b0de0ba21ba5de85beaba358f3ffad710a3361188887ec7497da66edf8', '36100450': '25c125f17deb636f8985597653dc38303105e0c72fd32e04663297516b9914ef'}
sizes={'10100023':4864,'17100005':22572,'36100221':630,'36100222':11508,'36100450':7408}
extra={}
for pid,h in pins.items():
 p=folder/(pid+'.zip')
 r=json.loads(p.with_suffix('.json').read_text())
 assert sha(p)==h==r['sha256'] and r['status']==200 and p.stat().st_size==r['bytes']
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  meta=list(csv.reader(io.StringIO(z.read(pid+'_MetaData.csv').decode('utf-8-sig'))))[1]
  assert meta[1]==pid and meta[6]=='Annual'
  reader=csv.reader(io.TextIOWrapper(z.open(pid+'.csv'),encoding='utf-8-sig'))
  header=next(reader)
  assert header[:3]==['REF_DATE','GEO','DGUID'] and header[-11:]=='UOM UOM_ID SCALAR_FACTOR SCALAR_ID VECTOR COORDINATE VALUE STATUS SYMBOL TERMINATED DECIMALS'.split()
  dims={'Public sector components':'sector','Display value':'display_basis','North American Industry Classification System (NAICS 2022)':'industry','Statement of operations and balance sheet':'measure','Gender':'gender','Age group':'measure','Prices':'prices','Estimates':'measure','Levels of government':'sector'}
  keys=[dims[k] for k in header[3:-11]]
  names=['year','geography','dguid']+keys+'unit unit_code scale scale_code vector coordinate token status symbol terminated decimals'.split()
  rows=[]
  for i,x in enumerate(reader,1):
   assert len(x)==len(header)
   if x[1]!='Nova Scotia':continue
   a=dict(zip(keys,x[3:-11]))
   v=x[-5]
   assert re.fullmatch('[0-9]{4}',x[0]) and (Decimal(v).is_finite() if v else x[-4]=='..')
   ex=tuple(a.get(k) for k in ['industry','gender','prices'])
   assert extra.setdefault((h,x[-7]),ex)==ex
   rows.append((h,i,*x[:3],a.get('sector'),a.get('display_basis'),a['measure'],*x[-11:-4],str(Decimal(v)) if v else None,*x[-4:]))
  assert len(rows)==sizes[pid]
  db.execute('INSERT INTO statcan_vintages VALUES(?,?,?,?,?,?,?,?,?,?)',(h,pid,meta[0],meta[3],r['url'],r['finished'],r['modified'],r['bytes'],i,len(rows)))
  db.executemany('INSERT INTO statcan_ns_cells VALUES('+','.join(['?']*20)+')',rows)
  for j,(field,key) in enumerate(zip(header,names),1):
   rule={'year':'Four-digit year to integer','decimals':'Precision to integer','geography':'Filter GEO exactly Nova Scotia','token':'Keep verbatim and derive value_decimal. Empty is NULL.'}.get(key,'Preserve source text')
   if key in ('industry','gender','prices'): rule='Preserve in statcan_series by digest and vector. Exact match required.'
   db.execute('insert into statcan_csv_fields values(?,?,?,?,?)',(h,j,field,key,rule))
for h,v,c,g,s,b,m,u,sc,lo,hi,n,k in db.execute('select digest,vector,coordinate,dguid,sector,display_basis,measure,unit,scale,min(year),max(year),count(*),count(value_decimal) from statcan_ns_cells group by digest,vector,coordinate,dguid,sector,display_basis,measure,unit,scale'):
 db.execute('insert into statcan_series values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(h,v,c,g,s,b,*extra.get((h,v),(None,None,None)),m,u,sc,lo,hi,n,k))
assert db.execute('select count(*) from statcan_ns_cells left join statcan_series using(digest,vector) where first_year is null').fetchone()[0]==0
for pid in ['10100023','36100450']:
 ent=pid=='10100023'
 h=pins[pid]
 keys=['Revenue [1]','Expense [2]','Net operating balance'] if ent else ['General governments revenue','General governments expenditure','General governments surplus or deficit']
 groups={}
 for y,s,m,v,val,u,scale,b in db.execute('select year,sector,measure,vector,value_decimal,unit,scale,display_basis from statcan_ns_cells where digest=?',(h,)):
  if (ent and (y==2007 or b!='Transactions and other economic flows')) or m not in keys:continue
  group=groups.setdefault((y,s),{})
  assert m not in group and val is not None and (u,scale)==('Dollars','millions')
  group[m]=(v,int(val))
 for (y,s),g in sorted(groups.items()):
  (rv,rev),(ev,exp),(bv,bal)=[g[k] for k in keys]
  delta=rev-exp-bal
  assert abs(delta)<=1,(pid,y,s,delta)
  if ent:db.execute('insert into ns_operating_checks values(?,?,?,?,?,?,?,?,?)',(h,y,s,rv,ev,bv,'revenue − expense − reported balance',str(delta),'CAD millions'))
  else:db.execute('insert into ns_economic_balance_checks values(?,?,?,?,?,?,?)',(h,y,s,rv,ev,bv,delta))
 print(pid,len(groups))
for y in range(1981,2026):
 a=[]
 for pid in ['36100221','36100222']:
  h=pins[pid]
  row=db.execute("""select vector,value_decimal from statcan_ns_cells join statcan_series using(digest,vector,measure,unit,scale) where digest=? and year=? and measure='Gross domestic product at market prices' and (prices='Current prices' or prices is null) and scale='millions' and unit='Dollars'""",(h,y)).fetchall()
  assert len(row)==1
  a.append((h,*row[0]))
 delta=int(a[0][2])-int(a[1][2])
 db.execute('insert into ns_gdp_comparisons values(?,?,?,?,?,?)',(y,*a[0][:2],*a[1][:2],delta))
db.commit()
assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
db.close()
print(sha(target))
