"""Independent SQL tree enumeration and keyed source readback."""
from fields17 import *
from itertools import zip_longest
c=ro('fields17.sqlite');parent=ro('recruit16.sqlite')
assert verify(c)==(117,1131) and sha('recruit16.sqlite')==base17
assert sha('fields17.sqlite')=='f0088ad1b8c0321545f6f3051f1f3f309155e81b754ef2636bc34206cb85a477'
for t, in parent.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
 q='select * from "'+t+'"'
 assert all(a==b for a,b in zip_longest(parent.execute(q),c.execute(q))),t
print('All 113 parent tables matched.')
n=0
for k,payload in c.execute('select collection_id,payload from collection_registry join retained_collection_documents on path=source_path'):
 q="""select fullkey,type,atom,case when type='array' then json_array_length(value) end from json_tree(cast(? as text))"""
 paths=collections.defaultdict(list)
 for full,kind,atom,size in c.execute(q,(payload,)):
  p=re.sub(r'\[\d+\]','[]',full.replace('"',''))
  paths[p].append((kind,atom,size))
 assert len(paths)==c.execute('select count(*) from path_presence where collection_id=?',(k,)).fetchone()[0]
 for p,par,kind,total,eligible,missing,nulls,empty,lists in c.execute('select json_path,parent_path,structure,observations,eligible,absent,nulls_found,blank_strings,empty_lists from path_presence where collection_id=?',(k,)):
  assert par==(None if p=='$' else p[:-2] if p.endswith('[]') else p.rsplit('.',1)[0]),(k,p,par)
  rows=paths[p]; assert total==len(rows) and missing==eligible-total
  assert eligible==(1 if p=='$' else sum(z[2] for z in paths[par]) if p.endswith('[]') else len(paths[par]))
  assert nulls==sum(z[0]=='null' for z in rows) and empty==sum(z[1]=='' for z in rows) and lists==sum(z[2]==0 for z in rows)
  assert kind==('Only nulls' if nulls==total else rows[0][0].title() if rows[0][0] in ('array','object') else 'Value')
  n+=total
assert n==119840
print('SQLite JSON tree matched every occurrence in 2,038 paths across 26 collections.',n)
a=docs(c)['foundation'];checked=0
for path,t,col,num in c.execute('select json_path,target_table,target_field,values_checked from foundation_field'):
 group,sub=path[2:].split('[].')
 pk=next(y[1] for y in c.execute('pragma table_info('+t+')') if y[5])
 assert num==len(a[group])
 for r in a[group]:
  value=c.execute("select json_extract(?,?)",(json.dumps(r),'$.'+sub)).fetchone()[0]
  assert c.execute('select '+col+' from '+t+' where '+pk+'=?',(r['id'],)).fetchone()==(value,)
  checked+=1
assert checked==1099
assert c.execute('select count(*) from fiscal_amount_test a join fiscal_facts f using(fact_id,metric,stage,unit,multiplier,source_id,evidence_id) join evidence_records using(source_id,evidence_id) where a.derived_cad=f.value_cad and a.stored_cad=f.value_cad and a.reported=f.raw_value and f.period_label=a.period and round(cast(f.raw_value as real)*f.multiplier)=a.derived_cad').fetchone()==(29,)
assert list(c.execute("select stage,department_sum_cad,foundation_cad,difference_cad from fiscal_revision_test order by stage"))==[('amended_estimate',17823982000,17823982000,0),('original_estimate',17770390000,17770390000,0)]
assert c.execute("select count(*),sum(v.amount_cad),sum(w.amount_cad),sum(w.amount_cad-v.amount_cad) from treasury_revision r join treasury_value v on r.original_id=v.cell_id join treasury_value w on r.amended_id=w.cell_id").fetchone()==(22,17770390000,17823982000,53592000)
print('All 1,099 keyed values, 29 dollar conversions and 44 department inputs matched.')
