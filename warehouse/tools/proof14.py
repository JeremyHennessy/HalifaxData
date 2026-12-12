from treasury14 import *
import fitz
c=ro(sys.argv[1])
z=zipfile.ZipFile('treasury.zip')
for n in ['estimates','addendum']:
 doc=fitz.open(stream=z.read(n+'.pdf'),filetype='pdf')
 fails=[];exam=0
 for page in doc:
  p=page.number+1
  words=page.get_text("words")
  for lid, in c.execute('select line_id from treasury_line where document=? and pdf_page=?',(n,p)):
   fields=list(c.execute("select token from treasury_value where line_id=? order by slot",(lid,)))
   tokens=[t[0] for t in fields];exam+=len(tokens)
   def found():
    for w in words:
     if w[4]!=tokens[0]:continue
     group=sorted([v for v in words if abs(v[1]-w[1])<2.5 and v[0]>=w[0]-0.1])
     if [v[4] for v in group][:len(tokens)]==tokens:return True
   if not found():fails.append((lid,tokens))
 assert not fails and exam==dict(estimates=5469,addendum=2383)[n]
 print(n,exam,len(fails),fails[:7])
assert verify(c)==(103,1002)
assert c.execute('select count(*) from treasury_value where budget_id is not null').fetchone()==(219,)
assert c.execute('select count(*) from treasury_value where value_decimal is null and token in ("---","-")').fetchone()==(259,)
assert c.execute('select count(*) from treasury_staff').fetchone()==(63,)
assert c.execute('select count(*),sum(change_cad) from treasury_program where change_cad<>0').fetchone()==(15,53592000)
for department,delta in c.execute('select department,change_cad from treasury_revision where change_cad<>0'):
 assert c.execute('select sum(change_cad) from treasury_program where department=?',(department,)).fetchone()==(delta,)
assert list(c.execute('select change_cad from treasury_program where department="Seniors and Long-term Care" and label in ("Home Care","Long-term Care") order by label'))==[(23622000,),(9658000,)]
assert c.execute("select count(*) from treasury_program where change_cad is null").fetchone()[0]>0
assert c.execute('select count(*) from treasury_value where amount_cad is not null and unit in ("Unspecified","Percent","FTE")').fetchone()==(0,)
assert c.execute('select sum(amount_cad) from treasury_update where stage like "Contingency u%"').fetchone()==(200000000,)
assert c.execute('select sum(amount_cad) from treasury_update where stage="Update total"').fetchone()==(1378330000,)
assert c.execute('select sum(amount_cad) from treasury_update where stage="February department"').fetchone()==(47411000,)
assert list(c.execute('select entities,order_cad,rounding_gap_cad from treasury_update where order_id is not null order by order_id'))==[(12,523086000,14000),(11,249635000,-35000)]
doc=fitz.open(stream=z.read('feb26.pdf'),filetype='pdf')
for (tok0,) in c.execute('select token from treasury_update where document="feb26"'):assert tok0 in doc[0].get_text()
text=short(html.fromstring(z.read('sept26.html')).text_content())
for (tok0,) in c.execute('select token from treasury_update where document="sept26"'):assert tok0 in text
print('All 7852 PDF tokens, 18 release entries and relationship controls passed.')
if len(sys.argv)>2:
 assert sha(sys.argv[2])==BASE
 prev=ro(sys.argv[2])
 for (t,) in prev.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
  statement='select * from "'+t+'"'
  from itertools import zip_longest
  assert all(a==b for a,b in zip_longest(prev.execute(statement),c.execute(statement))),t
 print('All 95 parent tables preserved row for row.')
assert c.execute('select count(*),count(digest),count(baseline_id),count(review_due) from site_inventory_v14').fetchone()==(193,51,143,51)
assert c.execute('select count(*) from treasury_document join site_inventory_v14 using(source_id,digest,file_bytes,captured,review_due,url)').fetchone()==(4,)
print('Current register matches 143 baseline IDs and 51 verified captures.')
