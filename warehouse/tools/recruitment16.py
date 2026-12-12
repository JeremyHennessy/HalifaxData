"""Reconcile annual physician recruitment against the dedicated zone tables and 2024-25 release. Keep conflicting records."""
from capacity15 import *
base16='0f892a8585d4b11db56b8f42e22ea3afde7997598308ecbe524fe5cc81f9faf7'
bundle16='dbedfac54852da0b1a271891beeb49b4b8b2c014b402db12f9344d7ce7bc4f27'
commit16='ddc44e31bf4ffef96d41e7da1398e0255acbfde9'
run16=49003138030
names16=['site_inventory_v16','recruit_source','recruit_zone','recruit_release','recruit_reconciliation']
lookup16={'zones':('guide-099','Nova Scotia Health accountability · physician recruitment by zone','https://www.nshealth.ca/about-nova-scotia-health/reports-statistics-and-accountability'),'hire25':('nsh-recruitment-release-2025','Nova Scotia physician recruitment · 2024–25 results','https://www.nshealth.ca/news-and-notices/nova-scotia-recruits-253-new-doctors-net-gain-187')}
sql16="""
create table site_inventory_v16(source_id text primary key,previous_id text unique references site_inventory_v15(source_id),title text not null,url text,availability text not null,site_scope text not null,digest text,file_bytes integer,captured text,checked_on text,review_due text) without rowid;
create table recruit_source(source_id text primary key references site_inventory_v16,title text not null,url text not null,digest text not null unique,file_bytes integer not null,captured text not null,review_due text not null) without rowid;
create table recruit_zone(row_id text primary key,source_id text not null references recruit_source,fiscal_year text not null,zone text not null,family integer not null,specialists integer not null,starts integer not null,locator text not null,scope_note text not null,unique(fiscal_year,zone),check(family+specialists=starts)) without rowid;
create table recruit_release(source_id text primary key references recruit_source,fiscal_year text not null,family integer not null,specialists integer not null,starts integer not null,net_gain integer not null,iwk_specialists integer not null,locator text not null,check(starts=family+specialists and specialists>=iwk_specialists)) without rowid;
create table recruit_reconciliation(fiscal_year text primary key,zone_total_id text unique not null references recruit_zone,announcement_id text unique references recruit_release,annual_check_id text unique not null references care_check,annual_family integer not null,family integer not null,specialists integer not null,starts integer not null,net_gain integer not null,annual_net_id text unique references care_annual,zone_family_sum integer not null,zone_specialist_sum integer not null,zone_starts_sum integer not null,zone_gap integer not null,assessment text not null,check(zone_starts_sum-starts=zone_gap),check(starts=family+specialists)) without rowid;
"""
def bundle():
 assert sha('recruitment16.zip')==bundle16
 with zipfile.ZipFile('recruitment16.zip') as z:
  failed=json.loads(z.read('hire26.json'))
  assert failed.get('httpError')==None and failed['failureType']=='URLError' and failed['requests']==1 and failed['retryAllowed']==False and 'hire26.html' not in z.namelist()
  for k,(sid,title,url) in lookup16.items():
   r=json.loads(z.read(k+'.json'));b=z.read(k+'.html')
   assert r['status']==200 and r['requests']==1 and len(b)==r['bytes'] and r['sha256']==hashlib.sha256(b).hexdigest()
   assert r['commit']==commit16 and r['run']==str(run16) and url==r['url']
   yield k,sid,title,url,r,html.fromstring(b.decode())
def build16(src,dest,expected=base16):
 assert not Path(dest).exists() and sha(src)==expected
 initial=verify(ro(src))
 shutil.copyfile(src,dest)
 c=sqlite3.connect(dest);c.execute('pragma foreign_keys=on');c.executescript('begin;'+sql16)
 c.execute("insert into site_inventory_v16 select source_id,source_id,title,url,availability,site_scope,digest,file_bytes,captured,checked_on,review_due from site_inventory_v15 where source_id<>'guide-099'")
 assert c.execute("select url,availability from site_inventory_v15 where source_id='guide-099'").fetchone()==(lookup16['zones'][2],'Catalogue only')
 assert c.execute("select url,availability from site_inventory_v15 where source_id='guide-103'").fetchone()==(lookup16['zones'][2],'Catalogue only')
 c.execute("update site_inventory_v16 set availability='Related collection',site_scope='Collection links only' where source_id='guide-103'")
 for k,sid,title,url,r,tree in bundle():
  due='2027-01-12' if k=='zones' else '2027-07-01'
  c.execute('insert into site_inventory_v16 values(?,?,?,?,?,?,?,?,?,?,?)',(sid,sid if k=='zones' else None,title,url,'Acquired','Explore data',r['sha256'],r['bytes'],r['finished'],'2026-12-12',due))
  c.execute('insert into recruit_source values(?,?,?,?,?,?,?)',(sid,title,url,r['sha256'],r['bytes'],r['finished'],due))
  if k=='zones':
   tables=tree.xpath('//table');assert len(tables)==2
   for idx,table in enumerate(tables):
    y=['2025-26','2024-25'][idx]
    caption=short(table.xpath('./caption')[0].text_content());assert ('FY 2025 - 2026','FY 2024 - 2025')[idx] in caption
    data=[[short(x.text_content()) for x in row.xpath('./th|./td')] for row in table.xpath('.//tr')]
    assert data[0]==['Zone','Family Medicine','Specialists','Grand Total']
    assert [x[0] for x in data[1:]]==['Central','Eastern','Northern','Western']+(['IWK'] if idx==0 else [])+['Grand Total']
    sums=[sum(int(row[j]) for row in data[1:-1]) for j in range(1,4)]
    assert [a-int(b) for a,b in zip(sums,data[-1][1:])]==([0,0,0] if idx==0 else [2,0,2])
    for pos,row in enumerate(data[1:],2):
     label=row[0]
     note='Includes a separate IWK row in this year.' if idx==0 else 'No separate IWK row. The release includes 18 IWK specialists within the total. Allocation by zone is unspecified.'
     c.execute('insert into recruit_zone values(?,?,?,?,?,?,?,?,?)',(y+' '+label,sid,y,label,*map(int,row[1:]),'Table '+str(idx+1)+' · row '+str(pos),note))
  else:
   a,b=[short(x.text_content()) for x in tree.xpath('//main//p')[:2]]
   assert 'April 1, 2024 and March 31, 2025' in a
   total=int(re.search(r'([0-9]+) new doctors',a)[1]);net=int(re.search(r'net gain of ([0-9]+)',a)[1])
   total2,family,sp,iwk=map(int,re.findall('[0-9]+',b))
   assert total==total2 and 'family doctors' in b and 'specialists' in b and 'IWK Health Centre' in b
   c.execute('insert into recruit_release values(?,?,?,?,?,?,?,?)',(sid,'2024-25',family,sp,total,net,iwk,'Main paragraphs 1 and 2'))
 for y in ('2024-25','2025-26'):
  rowid,fam,sp,total=c.execute("select row_id,family,specialists,starts from recruit_zone where fiscal_year=? and zone='Grand Total'",(y,)).fetchone()
  check,ref,a,b=c.execute("select check_id,reported_id,first_id,second_id from care_check where check_id=?",(y+' Physician recruits',)).fetchone()
  def pick(key,metric):
   return int(c.execute('select value_decimal from care_annual where fact_id=? and fiscal_year=? and metric=?',(key,y,metric)).fetchone()[0])
  assert (pick(ref,'phys_hires'),pick(b,'sp_hires'))==(total,sp)
  family_old=pick(a,'fp_hires');announcement=net_id=None
  if y=='2024-25':
   announcement,f,s,t,net=c.execute('select source_id,family,specialists,starts,net_gain from recruit_release where fiscal_year=?',(y,)).fetchone()
   assert (f,s,t)==(fam,sp,total)==(89,164,253) and family_old==253 and net==187
   note='The published grand total and the recruitment release both give 89 family doctors. The four zone rows add to 91. The two-person gap cannot be attributed to any zone. The original annual report lists 253 for family doctors and also 253 for all starts. Both published entries are retained.'
  else:
   net_id=c.execute("select fact_id from care_annual where fiscal_year=? and metric='net_phys'",(y,)).fetchone()[0]
   net=pick(net_id,'net_phys')
   assert (fam,sp,total,net)==(111,167,278,199) and family_old==fam
   note='The annual report and dedicated table agree on the recruitment breakdown. Net gain comes from the annual report.'
  zf,zs,zt=c.execute("select sum(family),sum(specialists),sum(starts) from recruit_zone where fiscal_year=? and zone<>'Grand Total'",(y,)).fetchone()
  c.execute('insert into recruit_reconciliation values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(y,rowid,announcement,check,family_old,fam,sp,total,net,net_id,zf,zs,zt,zt-total,note))
 c.commit()
 assert verify(c)==(initial[0]+5,initial[1]+50),(verify(c),initial)
 print(verify(c),list(c.execute('select fiscal_year,family,specialists,starts,net_gain from recruit_reconciliation')))
 c.close();print(sha(dest))
if __name__=='__main__':build16(*sys.argv[1:])
