"""Read pinned 2026-27 budget volumes offline. Never replace the source database."""
from pathlib import Path
import json,hashlib,sqlite3,sys,re,shutil,zipfile,subprocess,collections
from decimal import Decimal as D,ROUND_HALF_UP
from lxml import html
from replay134 import verify
from occupation13 import ro,sha
BASE='a6428dfd8f47d3cae5a42c81d29238f748578101ee0a7fd03920f400e9206adb'
BUNDLE='bfbceaf1c8aa3446c9d5a61fe3189eaf937ff8d65d112f317519fecb6678b405'
NAMES=['treasury_document','treasury_line','treasury_value','treasury_revision','treasury_staff','treasury_update','treasury_program','site_inventory_v14']
titles={
 'estimates':('Budget 2026–27 · Estimates and supplementary detail','February estimates','Departmental budgets, funded staff and supplementary schedules. A later addendum changes some amounts.'),
 'addendum':('Budget 2026–27 Addendum','March addendum','Amended estimates and fiscal plan. The tables include historical comparisons. Projections can be revised.'),
 'feb26':('February 2026 · Additional appropriations','February schedule','2025–26 authorizations through February. The September year-end order is a different event.'),
 'sept26':('September 2026 · First budget update and prior-year results','September release','Selected numbers in the September 24 release. Amounts are rounded. This announcement does not contain the full audited accounts.')}
def sid(n):return 'fiscal-document-02' if n=='addendum' else 'ns-treasury-'+n
def file(n):return n+('.html' if n=='sept26' else '.pdf')
def short(x):return ' '.join(x.split())
def read():
 assert sha('treasury.zip')==BUNDLE
 z=zipfile.ZipFile('treasury.zip')
 for n in titles:
  r=json.loads(z.read(n+'.json'));b=z.read(file(n))
  assert r['sha256']==hashlib.sha256(b).hexdigest() and r['bytes']==len(b) and r['status']==200 and r['run']=='48999303366'
  if n=='sept26':yield n,r,[short(x.text_content()) for x in html.fromstring(b).xpath('//p|//li')]
  else:
   pages=subprocess.run(['pdftotext','-layout','-','-'],input=b,capture_output=True,check=True).stdout.decode().split('\f')
   assert not pages.pop().strip()
   assert len(pages)=={'estimates':209,'addendum':70,'feb26':1}[n]
   yield n,r,pages
schema="""
create table site_inventory_v14(source_id text primary key,baseline_id text unique references source_registry(source_id),title text not null,url text,availability text not null,site_scope text not null,digest text,file_bytes integer,captured text,checked_on text,review_due text,check((availability="Acquired")=(digest is not null and file_bytes>0 and captured is not null and review_due is not null))) without rowid;
create table treasury_document(document text primary key,source_id text not null unique references site_inventory_v14(source_id) deferrable initially deferred,title text not null,edition text not null,url text not null,digest text unique not null,file_bytes integer not null,captured text not null,last_modified text not null,pdf_pages integer,scope text not null,review_due text not null) without rowid;
create table treasury_line(line_id text primary key,document text not null references treasury_document,pdf_page integer not null,source_line integer not null,department text not null,schedule text not null,section text,label text not null,resolution text,marker text,url text not null,unique(document,pdf_page,source_line)) without rowid;
create table treasury_value(cell_id text primary key,line_id text not null references treasury_line,slot integer not null,fiscal_year text not null,stage text not null,unit text not null,token text not null,value_decimal text,amount_cad integer,budget_id text unique references budget_cells(id),unique(line_id,slot)) without rowid;
create table treasury_revision(department text primary key,original_id text unique not null references treasury_value,amended_id text unique not null references treasury_value,summary_id text unique not null references treasury_value,original_cad integer not null,amended_cad integer not null,change_cad integer not null,check(amended_cad-original_cad=change_cad)) without rowid;
create table treasury_program(original_id text primary key references treasury_value,amended_id text not null unique references treasury_value,department text not null references treasury_revision,label text not null,section text,original_cad integer,amended_cad integer,change_cad integer,check(amended_cad-original_cad=change_cad)) without rowid;
create table treasury_staff(department text not null,fiscal_year text not null,stage text not null,summary_id text unique not null references treasury_value,detail_id text unique not null references treasury_value,net_fte text not null,primary key(department,fiscal_year,stage)) without rowid;
create table treasury_update(item text primary key,document text not null references treasury_document,locator text not null,fiscal_year text not null,stage text not null,label text not null,token text not null,unit text not null,amount_cad integer not null,order_id text unique references appropriation_orders(order_id),entities integer,order_cad integer,rounding_gap_cad integer,detail text not null) without rowid;
"""
wrap={'estimates':{(17,15),(18,28),(22,14),(80,17),(83,18),(84,19),(103,26),(103,38),(107,37),(147,19),(147,21),(152,43),(155,19),(155,21),(155,33),(155,35),(158,30),(159,25),(160,25),(161,19),(168,32),(169,24),(183,41),(183,44),(190,17),(192,19)},'addendum':{(43,19),(43,21),(48,43),(52,41),(52,44),(59,17),(61,19)}}
tok=r'(?:\([\d,]+(?:\.\d+)?\)|-?[\d,]+(?:\.\d+)?%?|---|-)'
def val(t):
 if t in ['---','-']:return None
 return D(t.replace('(','-').replace(')','').replace(',','').replace('%',''))
def cad(v,u):
 if v==None or u in ('Percent','FTE','Unspecified'):return None
 z=v*{'CAD thousands':1000,'CAD millions':10**6,'CAD billions':10**9,'CAD':1}[u]
 assert z==int(z)
 return int(z)
y0=['2025-26','2025-26','2026-27'];y1=['2027-28','2028-29','2029-30']
def schedules(c,n,r,pages):
 prior=list(c.execute('select id,label,fiscal_year,stage,raw_token,raw_value,provenance from budget_cells order by rowid'))
 used=0;counts=collections.Counter()
 for p,s in enumerate(pages,1):
  if n=='estimates' and p<16 or n=='addendum' and p in [1,6,10,11]:continue
  a=n=='addendum' and p<=9
  years=(['2023-24','2024-25']+y0 if p in (8,9) else y0+y1 if p==7 else y0[2:]+y1 if p==5 else y0) if a else y0
  width=len(years)
  rx=re.compile(r'^(.*?)(?<!\S)'+r'\s+'.join(['('+tok+')']*width)+r'\s*(\([AB]\))?\s*$')
  lines=s.splitlines()
  if not lines:continue
  dept='General Revenue Fund' if a or (n=='estimates' and p<=30) else short(lines[0])
  if a:title={2:'2.1 · Operating budget',3:'2.2 · Highlights',4:'2.3 · Net debt and GDP',5:'3.1 · Reduction targets',7:'3.2 · Fiscal plan',8:'5.8 · Expense history',9:'5.9 · Expense shares'}[p]
  elif dept=='General Revenue Fund':title={16:'Departmental expenses',17:'Restructuring and tax credits',18:'Pensions and debt costs',19:'Capital purchases',20:'Amortization',21:'Long-term debt',22:'Contingency',23:'Statutory capital',25:'Funded staff'}.get(p,'Ordinary revenue')
  else:title='Department summary' if 'Departmental Expenses Summary' in s else 'Supplementary detail'
  section=None;position=0;active=False
  for ln,line in enumerate(lines,1):
   l=short(line)
   if not l:continue
   if ' '.join(years) in l:active=True
   if p==5 and a and 'Chart' in l:break
   m=rx.match(line)
   if not m:
    if 'Estimate' in l and 'Forecast' in l:section=l.split('Estimate')[0].strip() or None
    elif active and len(l)<85 and not l.endswith('.') and '2025-26' not in l and (ln==len(lines) or (p,ln+1) not in wrap[n]) and not (a and p in (2,7) and l in ('Net Income from Government','Consolidation and Accounting')):section=l
    continue
   assert active,(n,p,l)
   if not a:assert re.search(r'Estimate\s+Forecast\s+Estimate',s)
   position+=1
   k=short(m[1]);vs=m.groups()[1:-1];mark=m.groups()[-1];reso=None
   if (p,ln) in wrap[n] or a and p in [2,7] and k in ['Business Enterprises','Adjustments']:k=short(lines[ln-2])+' '+k
   if re.search(r'\s\d{1,2}$',k):k,reso=k.rsplit(' ',1)
   if k.startswith('Resolution #'):reso=k.split('#')[1];k=short(lines[ln-2])
   if not k:k='Unlabelled line · '+str(ln)
   if k.startswith(('Total','Gross Expenses','Ordinary Recoveries','Less:')) and not a and title=='Department summary':section='Summary'
   if ('Funded Staff' in k or 'Staff Funded' in k or 'FTE' in k):section='Funded staff'
   if a and p==4:section='LTC accounting comparison' if position>6 else 'Headline presentation'
   if a and p==5:section='Fiscal stability plan'
   if a and p==7:section='Projection table'
   if a and p in (2,3):
    k=prior[used][1] if prior[used][1].lower()==k.lower() else k
    assert prior[used][1]==k,(k,prior[used])
   if a:
    unit='Percent' if '%' in vs[0] else 'Unspecified' if p==5 else 'CAD millions' if p in [4,7] else 'CAD thousands'
   else:
    unit='FTE' if n=='estimates' and p==25 or 'Funded Staff' in k or 'Staff Funded' in k or 'FTE' in k else 'CAD thousands'
    assert all(t=='---' or ('.' in t)==(unit=='FTE') for t in vs),(n,p,k,unit,vs)
   lid=f'{n}-{p:03}-{ln:03}'
   c.execute('insert into treasury_line values(?,?,?,?,?,?,?,?,?,?,?)',(lid,n,p,ln,dept,title,section,k,reso,mark,r['url']+'#page='+str(p)))
   for j,(fy,t) in enumerate(zip(years,vs)):
    stage='Historical actual' if fy<'2025-26' else ('Prior estimate' if j==years.index(fy) else 'Prior forecast') if fy=='2025-26' else 'Reduction target' if p==5 else 'Plan projection' if fy>'2026-27' else 'Original estimate' if n=='estimates' else 'Amended estimate'
    v=val(t);prev=None
    if a and p in (2,3):
     prev,_,y,st,raw,v0,prov=prior[used];proof=json.loads(prov)
     assert (y,raw,proof['pdfPage'],proof['columnIndex'],proof['sourcePdfSha256'])==(fy,t,p,j,r['sha256'])
     assert st==['estimate_as_presented_in_addendum','forecast_as_presented_in_addendum','amended_estimate'][j] and (v is None and v0 is None or D(v0)==v)
     used+=1
    c.execute('insert into treasury_value values(?,?,?,?,?,?,?,?,?,?)',(lid+'-'+str(j+1),lid,j+1,fy,stage,unit,t,str(v) if v!=None else None,cad(v,unit),prev))
    counts[p]+=1
 if n=='addendum':assert used==219
 print(n,len(counts),sum(counts.values()),[(k,v) for k,v in counts.items() if k<12])
def relations(c):
 def ask(q,params=()):return list(c.execute('select cell_id,label,value_decimal,amount_cad,fiscal_year,stage from treasury_value join treasury_line using(line_id) where '+q,params))
 def single(q,params):
  items=ask(q,params);assert len(items)==1,(q,params,items);return items[0]
 for slot in (1,2,3):
  original=ask("document='estimates' and pdf_page=16 and slot=?",(slot,))
  assert len(original)==23
  total=next(r for r in original if r[1].startswith('Unlabelled'))
  assert sum(r[3] for r in original if r!=total)==total[3]
  revised=0
  for oid,dept,_,orig,year,st in original:
   if oid==total[0]:continue
   aid,_,_,amend,yr,_=single("document='addendum' and pdf_page=3 and slot=? and label=?",(slot,dept))
   mid,_,_,comp,fy,_=single("document='addendum' and pdf_page=8 and slot=? and label=?",(slot+2,dept))
   assert year==yr==fy and comp==amend
   if slot==3:c.execute('insert into treasury_revision values(?,?,?,?,?,?,?)',(dept,oid,aid,mid,orig,amend,amend-orig))
   else:assert orig==amend
   revised+=amend
  assert revised==single("document='addendum' and pdf_page=2 and label='Departmental Expenses' and slot=?",(slot,))[3]
  staff=ask("document='estimates' and pdf_page=25 and slot=?",(slot,))
  assert len(staff)==22
  overall=next(r for r in staff if r[1].startswith('Unlabelled'))
  assert sum(D(r[2]) for r in staff if r!=overall)==D(overall[2])
  for sid0,dept,x,_,year,st in staff:
   if sid0==overall[0]:continue
   did,_,v,_,yr,s=single("document='estimates' and department=? and schedule='Department summary' and label='Total - Departmentally Funded Staff' and slot=?",(dept,slot))
   assert (v,yr,s)==(x,year,st)
   c.execute('insert into treasury_staff values(?,?,?,?,?,?)',(dept,yr,s,sid0,did,v))
 print('Revisions',list(c.execute('select department,change_cad from treasury_revision where change_cad<>0')))
 assert c.execute('select sum(change_cad) from treasury_revision').fetchone()[0]==53592000
 for slot in range(1,7):
  plan={x[1]:D(x[2]) if x[2] else None for x in ask("document='addendum' and pdf_page=7 and slot=?",(slot,))}
  assert len(plan)==18,plan
  for when in ['Before','After']:
   assert (plan['Net Debt - '+when+' Contingency']/plan['Nominal GDP']*100).quantize(D('.1'),rounding=ROUND_HALF_UP)==plan['Net Debt-to-GDP Ratio - '+when+' Contingency']
  residual=plan['Total Revenues']-plan['Total Expenses']+plan['Consolidation and Accounting Adjustments']-plan['Provincial Surplus (Deficit) - Before Contingency']
  assert abs(residual)<=D('0.2')
  print(slot,'rounded statement gap in millions',residual)
def programs(c):
 for d,o,a,gap in c.execute('select department,original_cad,amended_cad,change_cad from treasury_revision where change_cad<>0 order by department'):
  def prog(n):
   seq=[]
   for k,label,section,value in c.execute("select cell_id,label,section,amount_cad from treasury_line join treasury_value using(line_id) where department=? and document=? and slot=3 and schedule='Department summary' order by pdf_page,source_line",(d,n)):
    if label.startswith('Total - Departmental Expenses'):
     assert sum(x[3] for x in seq if x[3]!=None and not x[1].startswith('Total '))==value
     return seq
    seq.append((k,label,section,value))
   raise AssertionError(d)
  if d=='Public Service':
   def office(n,p):
    records=list(c.execute("select cell_id,label,amount_cad from treasury_value join treasury_line using(line_id) where document=? and pdf_page=? and slot=3 and department='Public Service' order by source_line",(n,p)))
    total=next(value for k,label,value in records if label=='Total - Office of Addictions and Mental Health')
    assert sum(x[2] for x in records[-6:-1])==total==records[-1][2]
    return records[-6:-1]
   for x,y in zip(office('estimates',171),office('addendum',41)):
    assert x[1]==y[1]
    c.execute('insert into treasury_program values(?,?,?,?,?,?,?,?)',(x[0],y[0],d,x[1],'Office of Addictions and Mental Health',x[2],y[2],y[2]-x[2]))
   assert c.execute('select sum(change_cad) from treasury_program where department=?',(d,)).fetchone()[0]==gap
   continue
  revised=prog('addendum')
  assert revised
  prior=prog('estimates')
  assert len(prior)==len(revised)
  assert sum(r[3] for r in prior if r[3]!=None)==o and sum(r[3] for r in revised if r[3]!=None)==a
  deltas=[]
  for (oid,name,sec,before),(aid,title,group,after) in zip(prior,revised):
   assert (name,sec)==(title,group) and (before==None)==(after==None),(d,name,sec,title,group)
   diff=after-before if before!=None else None
   if diff!=None:deltas.append(diff)
   c.execute('insert into treasury_program values(?,?,?,?,?,?,?,?)',(oid,aid,d,name,sec,before,after,diff))
  assert sum(deltas)==gap
 assert c.execute('select sum(change_cad) from treasury_program').fetchone()[0]==53592000
def update(c,n,pages):
 def add(key,loc,fy,stage,label,token,unit,amount,detail,order=None,count=None):
  exact=gap=None
  if order:
   qty,exact,entities=c.execute('select count(*),sum(authorized_dollars),count(distinct entity) from order_line_review where order_id=? and fiscal_year=?',(order,fy)).fetchone()
   assert qty==entities==count and (D(exact)/10**6).quantize(D('.1'),rounding=ROUND_HALF_UP)*10**6==amount
   gap=amount-exact
  c.execute('insert into treasury_update values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(key,n,loc,fy,stage,label,token,unit,amount,order,count,exact,gap,detail))
 if n=='feb26':
  lines=pages[0].splitlines()
  amounts=[(i,x.group()) for i,l in enumerate(lines,1) for x in re.finditer(r'\$[\d,]{7,}',l)]
  assert len(amounts)==8
  vals=[int(t[1:].replace(',','')) for i,t in amounts]
  assert sum(vals[:4])==vals[6] and sum(vals[4:7])==vals[7]==1378330000
  for j,label in enumerate(['Advanced Education','Energy','Natural Resources','Public Works','September 2025','December 2025','February 2026','Total Additional Appropriations']):
   i,t=amounts[j];assert label in ' '.join(lines[i-4:i])
   add('feb-'+str(j+1),'PDF 1 · line '+str(i),'2025-26',['February department','Update total','Cumulative to February'][0 if j<4 else 1 if j<7 else 2],label,t,'CAD',vals[j],'The four departments sum to the February increment. The three updates sum to the cumulative amount. No payment is evidenced.')
 else:
  for idx,part,fy,stage,label,expected,detail,order in [
   (4,0,'2026-27','September forecast','Forecast deficit','1.4','Rounded forecast as of September 24. Later updates may supersede it.',None),
   (8,0,'2025-26','Reported result','Reported deficit','1.4','Rounded prior-year result in the release. Full financial statements are separate.',None),
   (9,0,'2025-26','Reported cost','One-time restructuring costs','592.6','One-time cost in the prior-year result.',None),
   (10,0,'2025-26','Reported increase','Increase in healthcare costs','384.6','Increase stated in the release. The comparison base is not identified here.',None),
   (11,0,'2025-26','Reported increase','Increase in seniors’ care costs','76.3','Increase stated in the release. The comparison base is not identified here.',None),
   (13,0,'2025-26','Year-end authorization','Additional appropriations','523.1','The order gives the exact amount. The news release rounds to $0.1 million.','oic-2026-335'),
   (14,0,'2026-27','First-quarter authorization','Additional appropriations','249.6','The order gives the exact amount. The news release rounds to $0.1 million.','oic-2026-336'),
   (15,0,'2025-26','Contingency used','Wildfire response','20.9','Part of Natural Resources expenses. Do not add twice.',None),
   (15,1,'2025-26','Contingency unused','Unused balance','179.1','Remaining portion of the $200 million contingency.',None),
   (16,0,'2026-27','Contingency provision','Current year provision','50','The release reported no use as of September 24, 2026.',None)]:
   l=pages[idx];m=list(re.finditer(r'\$([\d.]+)[ -](million|billion)',l))[part]
   assert m[1]==expected
   unit='CAD '+m[2]+'s';amount=cad(D(m[1]),unit)
   if 'deficit' in label:assert 'deficit' in l;amount=-amount
   count=int(re.search(r'(\d+) departments',l)[1]) if order else None
   add('sep-'+str(idx)+'-'+str(part),'p or li · '+str(idx+1),fy,stage,label,m.group(),unit,amount,detail,order,count)
def current_sources(c):
 assert sha('catalogue13.json')=='8a8d085dce3e42c01bd253c85512f222d489b780f997a678ee12290e33c32ec9'
 old=json.load(open('catalogue13.json'))
 history={y[0] for y in c.execute('select source_id from source_registry')}
 sources={x['id']:x.copy() for x in old['sources']}
 assert history<=set(sources) and len(history)==143
 receipts=json.load(open('originals_index13.json'))
 for n,sid0,title,ed,url,digest,sz,dt,mod,num,scope,due in c.execute('select * from treasury_document order by document'):
  if sid0 in sources:assert sources[sid0]['url']==url and not sources[sid0]['status']['acquired']
  sources[sid0]=dict(id=sid0,title=title,url=url,sha256=digest,bytes=sz,capturedAt=dt,reviewDue=due,availability='Acquired',siteScope='Explore data',checkedOn='2026-12-12')
  receipts[sid0]=['treasury.zip',file(n)]
 for sid0,x in sorted(sources.items()):
  if x['availability']=='Acquired':
   name,member=receipts[sid0]
   with zipfile.ZipFile(name) as z:b=z.read(member)
   assert hashlib.sha256(b).hexdigest()==x['sha256'] and len(b)==x['bytes']
   if not x.get('reviewDue'):
    assert x['siteScope']=='Metadata only'
    x['reviewDue']={'Business daily':'2026-12-14','Quarterly':'2026-12-31','Annual':'2027-11-01'}[x['cadence']]
  c.execute('insert into site_inventory_v14 values(?,?,?,?,?,?,?,?,?,?,?)',(sid0,sid0 if sid0 in history else None,x['title'],x.get('url'),x['availability'],x['siteScope'],x.get('sha256'),x.get('bytes'),x.get('capturedAt'),x.get('checkedOn'),x.get('reviewDue')))
 assert set(receipts)=={k for k,x in sources.items() if x['availability']=='Acquired'} and len(receipts)==51
def build(src,dest,expected=BASE):
 assert sha(src)==expected and not Path(dest).exists()
 prev=ro(src);initial=verify(prev)
 shutil.copyfile(src,dest)
 c=sqlite3.connect(dest);c.execute('pragma foreign_keys=ON')
 c.executescript('begin;'+schema)
 for n,r,pages in read():
  title,ed,scope=titles[n]
  c.execute('insert into treasury_document values(?,?,?,?,?,?,?,?,?,?,?,?)',(n,sid(n),title,ed,r['url'],r['sha256'],r['bytes'],r['finished'],r['modified'],len(pages) if n!='sept26' else None,scope,'2026-12-19' if n=='sept26' else '2027-03-01'))
  if n in ('estimates','addendum'):schedules(c,n,r,pages)
  else:update(c,n,pages)
 relations(c)
 programs(c)
 current_sources(c)
 c.commit();current=verify(c)
 assert current[0]==initial[0]+len(NAMES)
 print('tables fields',current)
 for t in NAMES:print(t,c.execute('select count(*) from '+t).fetchone()[0])
 c.close();print(sha(dest))
if __name__=='__main__':build(*sys.argv[1:])
