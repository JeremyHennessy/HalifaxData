from recruitment16 import *
from itertools import zip_longest
c=ro('recruit16.sqlite')
assert verify(c)==(113,1097)
assert sha('capacity15.sqlite')==base16 and sha('recruit16.sqlite')=='a7543fd608335af3cb382479ba9a0ebfd1e9b3120bbc913556d0625b848d0639'
parent=ro('capacity15.sqlite')
for t, in parent.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
 sql0='select * from "'+t+'"'
 assert all(a==b for a,b in zip_longest(parent.execute(sql0),c.execute(sql0))),t
print('All 108 parent tables matched.')
for k,sid,title,url,r,tree in bundle():
 if k=='zones':
  for i,y in enumerate(('2025-26','2024-25')):
   rows=tree.xpath('//table')[i].xpath('.//tr')[1:]
   raw=[[short(a.text_content()) for a in tr.xpath('./td|./th')] for tr in rows]
   assert {t[0]:tuple(map(int,t[1:])) for t in raw}=={z:(f,s,t) for z,f,s,t in c.execute('select zone,family,specialists,starts from recruit_zone where fiscal_year=?',(y,))}
   assert all(int(t[1])+int(t[2])==int(t[3]) for t in raw)
 else:
  txt=short(tree.xpath('//main')[0].text_content())
  for phrase in ('253 new doctors','net gain of 187','89 are family doctors','164 are specialists','18 specialists who started work at the IWK'):assert phrase in txt
  assert c.execute("select family,specialists,starts,net_gain,iwk_specialists from recruit_release").fetchone()==(89,164,253,187,18)
assert list(c.execute('select annual_family,family,specialists,starts,net_gain,zone_family_sum,zone_specialist_sum,zone_starts_sum,zone_gap from recruit_reconciliation order by fiscal_year'))==[(253,89,164,253,187,91,164,255,2),(111,111,167,278,199,111,167,278,0)]
assert c.execute("select count(*),count(digest),count(previous_id),count(review_due) from site_inventory_v16").fetchone()==(196,56,195,56)
assert c.execute("select count(*) from recruit_source join site_inventory_v16 using(source_id,digest,file_bytes,captured,review_due,url)").fetchone()==(2,)
assert c.execute("select count(*) from site_inventory_v16 where availability='Catalogue only'").fetchone()==(131,)
assert c.execute("select count(*) from site_inventory_v16 where availability='Related collection'").fetchone()==(6,)
print('Verified 11 recruitment rows including 2 provincial totals, 5 facts in release, 2 annual comparisons. Preserved 2024–25 zone gap of 2.')
