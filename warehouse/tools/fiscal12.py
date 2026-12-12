"""Use the retained, reviewed historical projections only. Compare labels without asserting entity equivalence."""
import sqlite3, sys, json, hashlib, re, collections, shutil
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
from replay134 import verify
from vacancy10 import sha
site='a48e7567d305de76a98cdc1f11cd7280abff2091c2046bacf3be19325e140295'
extra=['order_line_review','budget_line_comparison','provincial_followup_ref','hrm_followup_item']
def connect(p):
 return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
def norm(s):
 return ' '.join(s.casefold().replace('-',' ').split())
def docs(c):
 data={}
 for key,rev,p,h,sz,b in c.execute('select collection_id,review_id,path,sha256,bytes,payload from collection_registry join retained_collection_documents on path=source_path and expected_sha256=sha256'):
  if isinstance(b,str):b=b.encode()
  assert len(b)==sz and hashlib.sha256(b).hexdigest()==h
  r=json.loads(b)
  if key in ('hrm-audits','audits','authorizations','ambulance','housing-audit'):
   assert r['publication']['allowed'] and r['publication']['reviewId']==rev
  data[key]=r
 return data
def completed(s):
 out=[]
 for term in (s or '').split(', '):
  if not term:continue
  m=re.fullmatch(r'1\.(\d+)(?: to 1\.(\d+))?',term);assert m
  lo=int(m[1]);hi=int(m[2] or m[1]);assert 0<lo<=hi<=100
  out.extend('1.'+str(i) for i in range(lo,hi+1))
 assert len(set(out))==len(out)
 return out
def build(src,out,approved=None):
 assert not out.exists()
 identity=sha(src);assert identity==site or identity==approved
 parent=(86,834) if identity==site else (142,1298)
 assert verify(connect(src))==parent
 shutil.copyfile(src,out)
 c=sqlite3.connect(out,uri=True);c.execute('pragma foreign_keys=on')
 c.execute('attach database ? as old',(src.resolve().as_uri()+'?mode=ro',))
 d=docs(c)
 c.executescript("""
 create table order_line_review(
 clause_id text primary key not null references appropriation_clauses(clause_id), order_id text not null references appropriation_orders(order_id),
 fiscal_year text not null,entity text not null,order_date text not null,column_i_dollars integer not null,authorized_dollars integer not null,
 match_rule text not null,comparisons integer not null,clause_page integer not null,order_url text not null);
 create table budget_line_comparison(
 clause_id text not null references order_line_review, budget_id text not null unique references budget_cells(id),
 stage text not null,budget_label text not null,amount_dollars integer not null,column_i_minus_budget integer not null, budget_url text not null,
 primary key(clause_id,stage));
 create table provincial_followup_ref(
 audit_row text not null references provincial_audit_status(id), rec_number text not null, group_name text not null,
 historical_status text not null, support_collection text not null references collection_registry(collection_id), support_page integer not null,
 assurance_as_of text not null,report_date text not null, source_url text not null, primary key(audit_row,rec_number));
 create table hrm_followup_item(
 item_id text primary key not null, collection_id text not null references collection_registry(collection_id),audit_id text not null,
 audit_title text not null,audit_month text not null, recommendation integer not null, historical_status text not null,
 report_month text not null, status_as_of text, printed_page integer not null,pdf_page integer not null,source_url text not null,
 unique(audit_id,recommendation));
 """)
 budget=d['budget']['records'];assert len(budget)==219
 for b in budget:
  assert c.execute('select "table",section,label,fiscal_year,stage,raw_token,raw_value,multiplier,payment_evidence from budget_cells where id=?',(b['id'],)).fetchone()==tuple(b[k] for k in ['table','section','label','fiscalYearLabel','stage','rawToken','rawValue','multiplier','paymentEvidence'])
 for o in d['authorizations']['orders']:
  total=0
  for a in o['records']:
   cid=a['id'];year=a['fiscalYear'];name=a['appropriatedEntityAsReported'];i=a['columnIAsReported'];j=int(a['rawValue'])
   assert year==o['fiscalYear'] and not a['paymentEvidence'] and a['multiplier']==1
   assert int(i['rawToken'].replace(',',''))==int(i['rawValue']) and int(a['rawToken'].replace(',',''))==j
   assert c.execute('select order_id,appropriated_entity,fiscal_year,column_i_raw_token,column_ii_raw_token,payment_evidence from appropriation_clauses where clause_id=?',(cid,)).fetchone()==(o['id'],name,year,i['rawToken'],a['rawToken'],0)
   total+=j
   candidates=[b for b in budget if b['table']=='2.2' and b['section']=='Expenses' and b['fiscalYearLabel']==year and norm(name)==norm(b['label'])]
   rule='No corresponding label' if not candidates else 'Same label' if all(b['label']==name for b in candidates) else 'Case or hyphen differs'
   if rule=='Case or hyphen differs':assert name=='Seniors and Long Term Care' and candidates[0]['label']=='Seniors and Long-term Care'
   c.execute('insert into order_line_review values (?,?,?,?,?,?,?,?,?,?,?)',(cid,o['id'],year,name,o['orderDate'],int(i['rawValue']),j,rule,len(candidates),a['sourceLocator']['pdfSchedulePage'],o['pdfURL']))
   for b in candidates:
    assert b['multiplier']==1000 and b['currency']=='CAD' and b['presence']=='present' and not b['paymentEvidence']
    value=int(b['rawValue'])*1000
    c.execute('insert into budget_line_comparison values (?,?,?,?,?,?,?)',(cid,b['id'],b['stage'],b['label'],value,int(i['rawValue'])-value,b['sourceURL']))
  assert total==int(o['reportedSupplementalTotal'])
 audits=d['audits']; refs={}
 for k,group in [('housing-audit','recommendations'),('ambulance','recommendationLinks')]:
  r=d[k];f=r['followUpSource']
  assert f['sha256']==audits['sourceSha256'] and f['url']==audits['sourceURL']
  assert f['acceptedBundleSha256']==c.execute("select expected_sha256 from collection_registry where collection_id='audits'").fetchone()[0]
  for x in r[group]:
   l=x.get('followUp',x); key=(f['recordId'],x['sourceRecommendationId'])
   assert l.get('targetRecordId',l.get('followUpRecordId'))==key[0] and l.get('targetBundleSha256',l.get('followUpAcceptedBundleSha256'))==f['acceptedBundleSha256']
   assert l['statusAsOf']==audits['limitedAssuranceAsOf'] and not l['currentComplianceVerified']
   refs[key]=(k,l.get('status',l.get('historicalStatus')),l.get('followUpLocator',{}).get('pdfPage'))
 for r in audits['records']:
  row=r['id'];numbers=completed(r['completedRecommendationNumbersAsReported']);assert len(numbers)==r['reportedCompleted']
  assert r['reportedTotal']==r['reportedCompleted']+r['reportedNotCompleted']
  assert not r['currentStatusVerified']
  assert c.execute('select reportedCompleted,reportedTotal,completedRecommendationNumbersAsReported,assuranceAsOf from provincial_audit_status where id=?',(row,)).fetchone()==(len(numbers),r['reportedTotal'],r['completedRecommendationNumbersAsReported'],audits['limitedAssuranceAsOf'])
  def add(number,status,k,page,section='2021–23'):
   c.execute('insert into provincial_followup_ref values (?,?,?,?,?,?,?,?,?)',(row,number,section,status,k,page,audits['limitedAssuranceAsOf'],audits['reportPublishedOn'],audits['sourceURL']))
  for n in numbers:
   k,status,page=refs.pop((row,n),('audits','reported_completed',None));assert status=='reported_completed'
   add(n,'Completed',k,page or r['pdfPage'])
  if r['auditYear']==2024:
   assert 'one shared recommendation 1.6' in ' '.join(audits['limits']) and not numbers and r['reportedNotCompleted']==1
   add('1.6','Not completed','audits',r['pdfPage'],'Shared 2024')
  for key in [key for key in refs if key[0]==row]:
   k,status,page=refs.pop(key)
   assert k=='ambulance' and status=='reported_not_completed' and key[1] in ('1.12','1.13')
   add(key[1],'Not completed',k,page)
 assert not refs
 h=d['hrm-audits'];assert h['statusObservationAsOf'] is None
 for a in h['audits']:
  rows=[r for r in h['records'] if r['auditId']==a['id']]
  assert len(rows)==a['reportedTotal']
  assert sorted(r['recommendationNumber'] for r in rows if r['statusAsReported']=='Completed')==a['completedRecommendationNumbers']
  assert len(a['completedRecommendationNumbers'])==a['reportedCompleted']
  for r in rows:
   assert not r['currentStatusVerified']
   c.execute('insert into hrm_followup_item values (?,?,?,?,?,?,?,?,?,?,?,?)',(r['id'],'hrm-audits',a['id'],a['auditTitle'],a['originalAuditMonth'],r['recommendationNumber'],r['statusAsReported'],h['reportMonth'],None,r['printedPage'],r['pdfPage'],h['sourceURL']))
 assert [c.execute('select count(*) from '+t).fetchone()[0] for t in extra]==[23,32,101,32]
 assert not c.execute('select type,name,sql from old.sqlite_master except select type,name,sql from main.sqlite_master').fetchall()
 for t, in c.execute("select name from old.sqlite_master where type='table' and name not like 'sqlite_%'"):
  assert re.fullmatch('[A-Za-z0-9_]+',t)
  assert c.execute(f'select (select count(*) from old."{t}")=(select count(*) from main."{t}")').fetchone()[0]
  for left,right in [('old','main'),('main','old')]:
   assert not c.execute(f'select * from {left}."{t}" except select * from {right}."{t}" limit 1').fetchone(),t
 c.commit();c.close()
 assert verify(connect(out))==(parent[0]+4,parent[1]+39)
 print(sha(out))
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
