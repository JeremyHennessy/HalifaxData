from capacity15 import *
from itertools import zip_longest
c=ro('capacity15.sqlite')
assert verify(c)==(108,1047)
assert sha('treasury14.sqlite')==base15 and sha('capacity15.sqlite')=='0f892a8585d4b11db56b8f42e22ea3afde7997598308ecbe524fe5cc81f9faf7'
parent=ro('treasury14.sqlite')
for t, in parent.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
 stmt='select * from "'+t+'"'
 assert all(x==y for x,y in zip_longest(parent.execute(stmt),c.execute(stmt))),t
print('All 103 earlier tables preserved.')
checked=0
for i,y in enumerate(years):
 r,tree=capture15(i)
 assert c.execute('select count(*) from care_annual where fiscal_year=?',(y,)).fetchone()[0]==(35,42,45)[i]
 for loc,h,token,decimal in c.execute('select locator,text_digest,token,value_decimal from care_annual where fiscal_year=?',(y,)):
  tag,pos=loc.split(' · character ')
  label,ix=tag.rsplit(' ',1);element=tree.xpath('//'+label.replace(' ','//'))[int(ix)-1];text=' '.join(''.join(element.itertext()).split())
  assert hashlib.sha256(text.encode()).hexdigest()==h and text[int(pos)-1:int(pos)-1+len(token)]==token
  assert D(decimal)==D(token.replace(',',''))
  checked+=1
assert checked==122
for metric,values in [('beds',[3299,3421,3512]),('inpatient',[1164585,1192912,1218199]),('employees',[29173,30661,32049]),('surgery',[70272,73576,75360]),('surgery_added',[2172,3126,1537]),('emergency',[523961,561556,541331]),('home',[33969,35654,36638]),('licensed',[3256,3468,3745])]:
 assert [int(x[0]) for x in c.execute('select value_decimal from care_annual where metric=? order by fiscal_year',(metric,))]==values
assert c.execute("select count(*) from care_annual where metric='births' and warning is not null").fetchone()==(2,)
for check,reported,a,b,d,formula,x,y,diff,out in c.execute('select * from care_check'):
 def look(key):return int(c.execute('select value_decimal from care_annual where fact_id=?',(key,)).fetchone()[0])
 assert x==look(reported) and y==(look(a)-look(b) if 'prior' in formula else look(a)+look(b)+(look(d) if d else 0)) and diff==y-x
 assert (out=='Equal')==(diff==0)
assert list(c.execute("select outcome,count(*) from care_check group by outcome order by 1"))==[('Difference',3),('Equal',5)]
assert c.execute('select count(*),count(digest),count(previous_id),count(review_due) from site_inventory_v15').fetchone()==(195,54,193,54)
assert c.execute('select count(*) from care_report join site_inventory_v15 using(source_id,digest,file_bytes,captured,review_due,url)').fetchone()==(3,)
print('All 122 locators, eight calculations, annual control series, and current inventory passed.')
