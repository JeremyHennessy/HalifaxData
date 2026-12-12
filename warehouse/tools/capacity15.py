"""Private NS Health HTML inputs. Extract selected published aggregate metrics only."""
from treasury14 import *
import copy
base15='4a21bbf48d9e4da6f3c182a17e463c3f517c23d7047d8bac211a664cea880716'
bundle15='8e8fc9f310066771cbb37ed1b5bf7f84bef85a3b1a7577d5aed111b145bb2777'
commit15='a42e76253996a1582debb2a3aeeca44b9016eadb'
run15=49002216014
names15=['care_report','care_indicator','care_annual','care_check','site_inventory_v15']
years=['2023-24','2024-25','2025-26']
reg=['nsh-annual-2023-24','nsh-annual-2024-25','guide-104']
files=['ns24','ns25','ns26']
urls=['https://www.nshealth.ca/'+u+'-annual-report' for u in ['2023-24','20242025','202526']]
sql="""
create table site_inventory_v15(source_id text primary key,previous_id text unique references site_inventory_v14(source_id),title text not null,url text,availability text not null,site_scope text not null,digest text,file_bytes integer,captured text,checked_on text,review_due text) without rowid;
create table care_report(fiscal_year text primary key,source_id text unique not null references site_inventory_v15,title text not null,url text not null,digest text unique not null,file_bytes integer not null,captured text not null,modified_header text,review_due text not null) without rowid;
create table care_indicator(metric text primary key,label text not null,category text not null,unit text not null,scope text not null,interpretation text not null) without rowid;
create table care_annual(fact_id text primary key,fiscal_year text not null references care_report,metric text not null references care_indicator,locator text not null,text_digest text not null,token text not null,value_decimal text not null,qualifier text not null,warning text,unique(fiscal_year,metric)) without rowid;
create table care_check(check_id text primary key,reported_id text not null references care_annual,first_id text not null references care_annual,second_id text not null references care_annual,third_id text references care_annual,formula text not null,reported integer not null,calculated integer not null,difference integer not null,outcome text not null,check(calculated-reported=difference)) without rowid;
"""
# Indicator key, label, native unit, keyword guard, zero-based list index for each page and interpretation.
groups={
'Capacity':[
 ('beds','Staffed beds in operation','Beds','staffed and in operation',[22,30,30],'Report snapshots. Counts cannot establish available bed-days or occupancy.'),
 ('regional','Regional hospitals','Hospitals','Regional hospitals',[5]*3,'Count within the reporting organization.'),
 ('specialty','Specialty hospitals','Hospitals','Specialty hospital',[4]*3,'As classified in the annual report.'),
 ('locations','Community and other locations','Locations','Community and other locations',[6]*3,'Approximate count includes clinical, support and administration locations.')],
'Workforce':[
 ('employees','Employees','People','Employees',[14]*3,'Unionized and non-unionized employees. Do not combine with physician or recruitment counts.'),
 ('licensed','Licensed physicians','People','Licensed physicians',[15]*3,'Provincial registry figures cited by Nova Scotia Health. Includes both registered specialty groups.'),
 ('specialty_phys','Registered specialty other than family medicine','People','registered specialty (not family medicine)',[15]*3,'Registry category. A licence does not establish clinical hours.'),
 ('family_phys','Registered family medicine specialty','People','registered specialty is family medicine',[15]*3,'Registry category. No attachment rate can be inferred.'),
 ('residents','Medical residents','People','Medical residents',[16,24,24],'Reported provincial training count.'),
 ('students','Medical students','People','Medical students',[17,25,25],'Reported provincial training count.'),
 ('learners','Learners','People','Learners',[18,26,26],'May overlap the training categories.'),
 ('volunteers','Volunteers','People','Volunteers',[19,27,27],'Includes patient and family advisors.'),
 ('scientists','Affiliate research scientists','People','Affiliate research scientists',[20,28,28],'Affiliations need not denote employees.'),
 ('advisors','Patient and family advisors','People','Patient/Family Advisors',[21,29,29],'Included in the volunteer count.')],
'Recruitment':[
 ('fp_hires','Family physicians recruited','People','Family Physicians',[0,17,17],'Gross recruitment. The 2024–25 breakdown conflicts with the printed total.'),
 ('sp_hires','Specialists recruited','People','Specialists',[0,18,18],'Gross recruitment. The 2024–25 breakdown conflicts with the printed total.'),
 ('phys_hires','Physicians recruited','People','Total',[0,19,19],'Gross recruitment. The 2024–25 breakdown conflicts with the printed total.'),
 ('rn_hires','Registered nurses recruited','People','Registered Nurses',[0,21,21],'Recruitment is a flow and does not measure net workforce change.'),
 ('lpn_hires','Licensed practical nurses recruited','People','Licensed Practical Nurses',[0,22,22],'Recruitment is a flow and does not measure net workforce change.'),
 ('np_hires','Nurse practitioners recruited','People','Nurse Practitioners',[0,23,23],'Recruitment is a flow and does not measure net workforce change.'),
 ('nurse_hires','Nurses recruited','People','nurses were also recruited',[0,0,-13],'Reported in the annual narrative. Includes the three listed nursing categories.'),
 ('net_phys','Net gain in physicians','People','net gain',[0,0,-13],'Self-reported net gain. Cannot be reconstructed solely from gross recruitment.')],
'Care activity':[
 ('inpatient','Inpatient days','Days','Inpatient days',[23,31,31],'A flow of patient days. Do not divide by a point-in-time bed count to estimate occupancy.'),
 ('emergency','Emergency visits','Visits','Emergency visits',[24,32,32],'Visits can include the same patient more than once. The earliest release marks this figure with an asterisk.'),
 ('surgery','Surgeries','Procedures','Surgeries:',[25,33,33],'Independently published totals. The reported changes do not reconcile with consecutive totals.'),
 ('surgery_added','Additional surgeries reported','Procedures','additional surgeries',[26,34,34],'Reported year-over-year increase. An earlier baseline may have been revised. The reason for the difference is unknown.'),
 ('outpatient','Outpatient visits','Visits','Outpatient visits',[28,39,40],'Separate outpatient lab counts appear from 2024–25. Comparability and overlap are unresolved.'),
 ('outpatient_lab','Outpatient laboratory visits','Visits','Outpatient lab visits',[0,40,41],'Identical totals in the two releases. Overlap with overall outpatient visits is unknown.'),
 ('imaging','Diagnostic imaging exams','Exams','Diagnostic imaging exams',[29,41,42],'Counts examinations.'),
 ('virtual','Virtual care appointments','Appointments','Virtual care appointments',[30,0,43],'No matched figure selected from the intervening release.'),
 ('mobile','Mobile clinic visits','Visits','Mobile clinic visits',[31,44,45],'Reported clinic visits. Access points may overlap.'),
 ('urgent','Urgent treatment centre visits','Visits','Urgent treatment centre visits',[32,45,46],'Reported visits. Access points may overlap.'),
 ('language','Encounters with language interpretation','Encounters','Patient encounters supported by language interpretation',[36,48,49],'The 2024–25 report repeats this number under a patients label. Counted once as encounters.'),
 ('home','Home care clients','Clients','Continuing Care',[37,49,50],'Continuing Care reports clients receiving home care. The earliest wording mentions home care agencies.'),
 ('births','Births in Nova Scotia Health facilities','Births','Births (at Nova Scotia Health facilities)',[38,50,51],'Facility scope excludes other providers. First two figures cover partial periods.'),
 ('access','Appointments added at new and expanded access points','Appointments','appointments',[34,46,48],'Program definitions may change. These figures can overlap visits elsewhere.'),
 ('primary','Primary care attachment or resolution','People','Nova Scotians who',[0,42,44],'Includes cases resolved for other reasons. Cannot establish how many patients acquired a provider.')],
'Community funding':[
 ('budget','Reported annual budget','CAD billions','Annual Budget',[3]*3,'Rounded or bounded institutional budget. Do not equate this with an appropriation or audited expense.'),
 ('foundations','Foundations','Organizations','Foundations:',[7]*3,'Count of foundations in the release.'),
 ('auxiliaries','Auxiliaries','Organizations','Auxiliaries:',[8]*3,'Count of auxiliaries in the release.'),
 ('capital','Foundation and auxiliary funding for capital assets','CAD','to buy capital assets',[9]*3,'Reported funding for purchases.'),
 ('equipment','Funding for small equipment and programs','CAD','for small equipment and programs',[10]*3,'Reported support from foundations and auxiliaries.'),
 ('boards','Community health boards','Boards','Community Health Boards:',[11]*3,'Count of boards.'),
 ('grants','Wellness funds supported','Funds','Number of wellness funds',[12]*3,'Count of supported funds, distinct from dollar value.'),
 ('granted','Wellness funds granted','CAD','Monetary value of wellness funds',[13]*3,'Reported value of grants.')]}
def capture15(i):
 n=files[i]
 with zipfile.ZipFile('health15.zip') as z:r=json.loads(z.read(n+'.json'));b=z.read(n+'.html')
 assert r['commit']==commit15 and r['url']==urls[i] and r['status']==200 and r['requests']==1 and r['run']==str(run15)
 assert len(b)==r['bytes'] and hashlib.sha256(b).hexdigest()==r['sha256']
 return r,html.fromstring(b.decode())
def parse15(doc,j,i,k,guard):
 x=doc.xpath('//li')[j] if j>0 else doc.xpath('//main//p')[-j]
 s=short(x.text_content())
 assert guard in s,(k,j,s)
 if k in ['fp_hires','sp_hires','phys_hires']:assert 'Physicians recruited' in short(x.getparent().getparent().text_content())
 if k in ['rn_hires','lpn_hires','np_hires']:assert 'Nurses Recruited' in short(x.getparent().getparent().text_content())
 start=s.index(guard)+len(guard) if k in ['licensed','family_phys','specialty_phys','net_phys'] else 0
 if k=='nurse_hires':start=s.index('In addition,')
 if k=='access' and i==0:start=s.index('more than')
 if k=='volunteers':start=s.index(':')
 m=re.search(r'\d[\d,]*(?:\.\d+)?',s[start:])
 token=m.group();value=str(D(token.replace(',','')))
 loc=('li '+str(j+1) if j>0 else 'main p '+str(1-j))+' · character '+str(start+m.start()+1)
 flag='As reported';warning=None
 if k=='locations':flag='Approximate'
 if k=='budget':flag='3+ billion as printed' if i==0 else 'Rounded'
 if k=='access' and i==0:flag='More than'
 if k=='births' and i<2:flag=['Apr–Dec 2023','Apr 2024–Jan 2025'][i];warning='Partial period. Exclude from annual comparisons.'
 if k in ('fp_hires','sp_hires','phys_hires') and i==1:warning='Reported total and components disagree.'
 if k in ('surgery','surgery_added') and i>0:warning='Published change differs from consecutive totals.'
 if k=='outpatient':warning='Coverage of laboratory visits unresolved.'
 if k=='beds':flag='Report snapshot'
 return loc,hashlib.sha256(s.encode()).hexdigest(),token,value,flag,warning
def build15(src,dest,expected=base15):
 assert not Path(dest).exists() and sha(src)==expected and sha('health15.zip')==bundle15
 initial=verify(ro(src))
 shutil.copyfile(src,dest)
 c=sqlite3.connect(dest);c.execute('pragma foreign_keys=on');c.executescript('begin;'+sql)
 c.execute("insert into site_inventory_v15 select source_id,source_id,title,url,availability,site_scope,digest,file_bytes,captured,checked_on,review_due from site_inventory_v14 where source_id<>'guide-104'")
 assert c.execute("select url,availability from site_inventory_v14 where source_id='guide-104'").fetchone()==(urls[2],'Catalogue only')
 points={}
 for i,y in enumerate(years):
  r,doc=capture15(i)
  title='Nova Scotia Health annual report · '+y
  due='2027-07-01'
  c.execute('insert into site_inventory_v15 values(?,?,?,?,?,?,?,?,?,?,?)',(reg[i],reg[i] if i==2 else None,title,r['url'],'Acquired','Explore data',r['sha256'],r['bytes'],r['finished'],'2026-12-12',due))
  c.execute('insert into care_report values(?,?,?,?,?,?,?,?,?)',(y,reg[i],title,r['url'],r['sha256'],r['bytes'],r['finished'],r['modified'],due))
  for cat,metrics in groups.items():
   for k,label,unit,guard,idx,desc in metrics:
    if i==0:
     scope='Nova Scotia' if k in ('licensed','family_phys','specialty_phys','residents','students','net_phys') else 'Nova Scotia Health report'
     c.execute('insert into care_indicator values(?,?,?,?,?,?)',(k,label,cat,unit,scope,desc))
    j=idx[i]
    if not j:continue
    meta=parse15(doc,j,i,k,guard)
    fid=files[i]+'-'+k
    c.execute('insert into care_annual values(?,?,?,?,?,?,?,?,?)',(fid,y,k,*meta))
    points[i,k]=fid,D(meta[3])
 def compare(i,kind,reported,a,b,third=None):
  key,v=points[i,reported]
  id1,v1=points[i,a]
  diff=kind=='Surgery change'
  id2,v2=points[i-int(diff),b]
  id3,v3=points[i,third] if third else (None,0)
  answer=v1-v2 if diff else v1+v2+v3
  formula='Current total − prior total' if diff else 'Sum of components'
  assert all(x==int(x) for x in (answer,v))
  c.execute('insert into care_check values(?,?,?,?,?,?,?,?,?,?)',(years[i]+' '+kind,key,id1,id2,id3,formula,int(v),int(answer),int(answer-v),'Difference' if answer!=v else 'Equal'))
 for i in range(3):
  compare(i,'Licensed physicians','licensed','family_phys','specialty_phys')
  if i:
   compare(i,'Physician recruits','phys_hires','fp_hires','sp_hires')
   compare(i,'Surgery change','surgery_added','surgery','surgery')
 compare(2,'Nurse recruits','nurse_hires','rn_hires','lpn_hires','np_hires')
 print(list(c.execute('select check_id,reported,calculated,difference from care_check')))
 assert list(c.execute('select difference from care_check where difference<>0 order by check_id'))==[(164,),(178,),(247,)]
 c.commit()
 print(verify(c),[(t,c.execute('select count(*) from '+t).fetchone()[0]) for t in names15])
 c.close();print(sha(dest))
if __name__=='__main__':build15(*sys.argv[1:])
