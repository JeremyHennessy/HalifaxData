"""Offline normalization of six additional Nova Scotia series groups from pinned archives."""
import csv,hashlib,io,json,shutil,sqlite3,sys,zipfile,re
from pathlib import Path
from decimal import Decimal
prior,folder,target=map(Path,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert not target.exists() and sha(prior)=='305fd73cf070a09be8047e2e20f0734cac5d3c95c0f065bb90f643e583dc7916'
shutil.copyfile(prior,target)
db=sqlite3.connect(target)
db.executescript("""
PRAGMA foreign_keys=ON;
CREATE TABLE ns_operating_checks(
 digest TEXT NOT NULL, year INTEGER NOT NULL, sector TEXT NOT NULL,
 revenue_vector TEXT NOT NULL,expense_vector TEXT NOT NULL,result_vector TEXT NOT NULL,
 formula TEXT NOT NULL, residual TEXT NOT NULL, residual_unit TEXT NOT NULL,
 PRIMARY KEY(digest,year,sector),
 FOREIGN KEY(digest,year,revenue_vector) REFERENCES statcan_ns_cells(digest,year,vector),
 FOREIGN KEY(digest,year,expense_vector) REFERENCES statcan_ns_cells(digest,year,vector),
 FOREIGN KEY(digest,year,result_vector) REFERENCES statcan_ns_cells(digest,year,vector));
CREATE TABLE statcan_csv_fields(
 digest TEXT NOT NULL REFERENCES statcan_vintages(digest),position INTEGER NOT NULL,
 publisher_field TEXT NOT NULL, target_field TEXT NOT NULL, mapping_rule TEXT NOT NULL,
 PRIMARY KEY(digest,position), UNIQUE(digest,publisher_field));
""")
pins={'13100101': 'da0245ca074d0b5f954094d5eb9a6a6e1175de090f81346baaac5f338a792bcb', '10100018': '52e2606ca148abfe60b98bd764f23a12462bbcee2718b0a0e0fc1757a20e5010', '10100019': '1e7526dc7f8030cc2b075f250a5fc4334dcef70a6f72453750f346139282514f', '10100020': '784cc0c91f008d0fd17dfe204617f6c97c19542059214a86fbfdfa5341d1df53', '10100147': '26489055ec94a6210340a5537e661e1365a6b848cb5ef33def04734597213c0e', '13100102': '3d58d4f80a87540c82eafbe7de80b94bebc4b2e26e6e8831399ccd8a34556b57'}
sizes={'10100018':2470,'10100019':6612,'10100020':3806,'10100147':5248,'13100101':40,'13100102':44}
for pid,expected in pins.items():
 p=folder/(pid+'.zip')
 r=json.loads(p.with_suffix('.json').read_text())
 h=sha(p)
 assert h==expected==r['sha256'] and r['status']==200 and p.stat().st_size==r['bytes']
 with zipfile.ZipFile(p) as z:
  assert z.testzip() is None
  meta=list(csv.reader(io.StringIO(z.read(pid+'_MetaData.csv').decode('utf-8-sig'))))[1]
  assert meta[1]==pid and meta[6]=='Annual'
  reader=csv.reader(io.StringIO(z.read(pid+'.csv').decode('utf-8-sig')))
  header=next(reader)
  assert header[:3]==['REF_DATE','GEO','DGUID'] and header[-11:]=='UOM UOM_ID SCALAR_FACTOR SCALAR_ID VECTOR COORDINATE VALUE STATUS SYMBOL TERMINATED DECIMALS'.split()
  finance=pid.startswith('10')
  assert header[3:-11]==(['Public sector components','Display value','Statement of operations and balance sheet'] if finance else ['North American Industry Classification System (NAICS)','Summary statistics'])
  rows=[]
  for i,x in enumerate(reader,1):
   assert len(x)==len(header)
   if x[1]!='Nova Scotia':continue
   v=x[-5]
   assert re.fullmatch('[0-9]{4}',x[0]) and (Decimal(v).is_finite() if v else x[-4]=='..')
   rows.append((h,i,*x[:4],x[4] if finance else None,*x[-12:-4],str(Decimal(v)) if v else None,*x[-4:]))
  assert len(rows)==sizes[pid]
  db.execute('INSERT INTO statcan_vintages VALUES(?,?,?,?,?,?,?,?,?,?)',(h,pid,meta[0],meta[3],r['url'],r['finished'],r['modified'],r['bytes'],i,len(rows)))
  db.executemany('INSERT INTO statcan_ns_cells VALUES('+','.join(['?']*20)+')',rows)
for h,pid in db.execute('select digest,product from statcan_vintages'):
 with zipfile.ZipFile(folder/(pid+'.zip')) as z:
  assert sha(folder/(pid+'.zip'))==h
  header=next(csv.reader(io.TextIOWrapper(z.open(pid+'.csv'),encoding='utf-8-sig')))
  names=['year','geography','dguid']+(['sector','display_basis'] if len(header)==17 else ['sector'] if len(header)==16 else [])+'measure unit unit_code scale scale_code vector coordinate token status symbol terminated decimals'.split()
  assert len(header)==len(names)
  for j,(field,key) in enumerate(zip(header,names),1):
   rule={'year':'Four-digit reference year to integer','decimals':'Published precision to integer','geography':'Exact Nova Scotia filter','token':'Preserve verbatim. Also parse finite decimal text to value_decimal, empty becomes SQL NULL.'}.get(key,'Preserve publisher text including blanks')
   db.execute('insert into statcan_csv_fields values(?,?,?,?,?)',(h,j,field,key,rule))
 if pid in ('18100005','10100024'):continue
 finance=pid.startswith('10')
 keys=['Revenue [1]','Expense [2]','Net operating balance'] if finance else ['Operating revenue','Operating expenses','Operating profit margin' if pid=='13100102' else 'Operating surplus or deficit']
 groups={}
 for y,s,m,v,val,u,scale,b in db.execute('select year,sector,measure,vector,value_decimal,unit,scale,display_basis from statcan_ns_cells where digest=?',(h,)):
  if (finance and (y==2007 or b!='Transactions and other economic flows')) or m not in keys:continue
  group=groups.setdefault((y,s),{})
  assert m not in group and val is not None
  assert (u,scale)==(('Percent','units') if m=='Operating profit margin' else ('Dollars','millions'))
  group[m]=(v,Decimal(val))
 for (y,s),g in sorted(groups.items()):
  (rv,rev),(ev,exp),(bv,bal)=[g[k] for k in keys]
  margin=pid=='13100102'
  diff=((rev-exp)*100/rev if margin else rev-exp)-bal
  assert abs(diff)<=(Decimal('1') if finance else Decimal('0.1')),(pid,y,s,diff)
  db.execute('insert into ns_operating_checks values(?,?,?,?,?,?,?,?,?)',(h,y,s,rv,ev,bv,'100 × (revenue − expense) / revenue − reported margin' if margin else 'revenue − expense − reported balance',str(diff.quantize(Decimal('0.0001')) if margin else diff),'percentage points' if margin else 'CAD millions'))
 print(pid,len(groups))
db.commit()
assert db.execute('pragma integrity_check').fetchone()==('ok',) and not db.execute('pragma foreign_key_check').fetchall()
db.close()
print(sha(target))
