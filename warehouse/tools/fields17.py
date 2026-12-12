"""Coverage of stored document paths and normalized fiscal fields. Offline, immutable parent."""
from fiscal12 import docs
from recruitment16 import *
base17='a7543fd608335af3cb382479ba9a0ebfd1e9b3120bbc913556d0625b848d0639'
names17=['path_presence','foundation_field','fiscal_amount_test','fiscal_revision_test']
sql17="""
create table path_presence(collection_id text not null,json_path text not null,parent_path text,structure text not null,observations integer not null,eligible integer not null,absent integer not null,nulls_found integer not null,blank_strings integer not null,empty_lists integer not null,primary key(collection_id,json_path),foreign key(collection_id,json_path) references observed_field_profiles(collection_id,json_path),foreign key(collection_id,parent_path) references path_presence(collection_id,json_path) deferrable initially deferred,check(eligible=absent+observations and absent>=0 and nulls_found+blank_strings+empty_lists<=observations)) without rowid;
create table foundation_field(collection_id text not null,json_path text not null,target_table text not null,target_field text not null,values_checked integer not null,primary key(collection_id,json_path),unique(target_table,target_field),foreign key(collection_id,json_path) references path_presence(collection_id,json_path),check(collection_id='foundation')) without rowid;
create table fiscal_amount_test(fact_id text primary key references fiscal_facts(fact_id),evidence_id text not null references evidence_records(evidence_id),source_id text not null references source_registry(source_id),metric text not null,period text not null,stage text not null,unit text not null,reported text not null,multiplier integer not null,derived_cad integer not null,stored_cad integer not null,check(derived_cad=stored_cad)) without rowid;
create table fiscal_revision_test(stage text primary key,relationship_id text not null references fact_relationships(relationship_id),fact_id text not null unique references fiscal_amount_test(fact_id),fiscal_year text not null,department_count integer not null,department_sum_cad integer not null,foundation_cad integer not null,difference_cad integer not null,check(department_sum_cad-foundation_cad=difference_cad)) without rowid;
"""
def profile(document):
 seen=collections.defaultdict(list);parents={}
 def visit(node,path='$',parent=None):
  assert parents.setdefault(path,parent)==parent
  seen[path].append(node)
  if type(node)==dict:
   for key,item in node.items():
    assert not any(k in key for k in '.[]')
    visit(item,path+'.'+key,path)
  if type(node)==list:
   for item in node:visit(item,path+'[]',path)
 visit(document)
 types={type(None):'null',list:'array',dict:'object',str:'string',int:'number',float:'number',bool:'boolean'}
 for path,values in sorted(seen.items()):
  counts=collections.Counter(types[type(x)] for x in values)
  n=len(values);p=parents[path];isArray='array' in counts
  elements=sum(map(len,values)) if isArray else None
  if path=='$':eligible=1
  elif path.endswith('[]'):eligible=sum(map(len,seen[p]))
  else:eligible=sum(type(x)==dict for x in seen[p])
  structure='Array' if isArray else 'Object' if 'object' in counts else 'Only nulls' if counts['null']==n else 'Value'
  yield path,dict(counts),elements,(p,structure,n,eligible,eligible-n,counts['null'],values.count(''),values.count([]))
keys17={'sources':('source_registry','source_id'),'evidenceRecords':('evidence_records','evidence_id'),'investigations':('investigations','investigation_id'),'relationships':('fact_relationships','relationship_id'),'reportedSymbols':('reported_symbols','symbol_id'),'moneyFacts':('fiscal_facts','fact_id')}
def build17(src,dest,expected=base17):
 assert sha(src)==expected and not Path(dest).exists()
 prev=verify(ro(src));shutil.copyfile(src,dest)
 c=sqlite3.connect(dest);c.execute('pragma foreign_keys=ON');c.executescript(sql17)
 data=docs(c);assert len(data)==26
 observed={(k,p):(json.loads(ty),n,t) for k,p,ty,n,t in c.execute('select collection_id,json_path,observed_types_json,present_count,element_count from observed_field_profiles')}
 for k,doc in sorted(data.items()):
  for p,ty,e,row in profile(doc):
   o=observed.pop((k,p))
   assert o==(ty,row[2],e),(k,p,o,ty,row[2],e)
   c.execute('insert into path_presence values(?,?,?,?,?,?,?,?,?,?)',(k,p,*row))
 assert not observed
 f=data['foundation']
 for root,(table,key) in keys17.items():
  raw={x['id']:x for x in f[root]}
  q=c.execute('select * from '+table)
  columns=[r[0] for r in q.description]
  db={x[0]:dict(zip(columns,x)) for x in q}
  assert len(raw)==len(f[root]) and set(raw)==set(db)
  if root!='moneyFacts':
   assert all(raw[r]==json.loads(db[r]['record_json']) for r in raw)
  fields={'id':key}
  if root=='sources':fields.update(title='title',url='url')
  if root=='evidenceRecords':fields.update(sourceId='source_id')
  if root=='moneyFacts':
   fields.update({x:re.sub('[A-Z]',lambda m:'_'+m[0].lower(),x) for x in f[root][0] if x not in ('period','id')})
   fields.update({'period.'+x:'period_'+x for x in ('start','label','end')});fields['period.asOf']='as_of'
   assert set(fields.values())==set(columns)-{'value_cad'}
  for path,col in sorted(fields.items()):
   for ident,r in raw.items():
    v=r
    for part in path.split('.'):v=v[part]
    assert v==db[ident][col] and type(v)==type(db[ident][col]),(root,col,ident)
   c.execute('insert into foundation_field values(?,?,?,?,?)',('foundation','$.%s[].%s'%(root,path),table,col,len(raw)))
 evidence={x['id']:x['sourceId'] for x in f['evidenceRecords']}
 for row in sorted(f['moneyFacts'],key=lambda x:x['id']):
  assert row['sourceId']==evidence[row['evidenceId']] and row['currency']=='CAD'
  factor={'CAD_thousands':1000,'CAD_millions':1000000}[row['unit']];assert row['multiplier']==factor
  amount=D(row['rawValue'])*factor;assert amount==int(amount)
  actual=c.execute('select value_cad from fiscal_facts where fact_id=?',(row['id'],)).fetchone()[0]
  c.execute('insert into fiscal_amount_test values(?,?,?,?,?,?,?,?,?,?,?)',(row['id'],row['evidenceId'],row['sourceId'],row['metric'],row['period']['label'],row['stage'],row['unit'],row['rawValue'],factor,int(amount),actual))
 link,=f['relationships']
 assert link['type']=='same_metric_budget_version_comparison' and link['inferredPaymentLink'] is False
 factors={x['id']:x for x in f['moneyFacts']}
 pair=[factors[link[x]] for x in ('fromFactId','toFactId')]
 assert link['evidenceIds']==[r['evidenceId'] for r in pair]
 assert all(pair[0][k]==pair[1][k] for k in ('entity','period','metric','accountingBasis','reportingPerimeter','jurisdiction','measureType','currency'))
 sums=c.execute('select count(*),sum(original_cad),sum(amended_cad),sum(change_cad) from treasury_revision').fetchone()
 assert sums==(22,17770390000,17823982000,53592000)
 for r,stage,slot,total in zip(pair,['original_estimate','amended_estimate'],['original','amended'],sums[1:3]):
  assert r['stage']==stage and r['metric']=='departmental_expenses' and r['period']['label']=='2026-27'
  items=c.execute(f'select v.fiscal_year,v.stage,r.{slot}_cad,v.amount_cad from treasury_revision r join treasury_value v on v.cell_id=r.{slot}_id').fetchall()
  assert len(items)==sums[0] and all(y=='2026-27' and s.lower().replace(' ','_')==stage and a==b for y,s,a,b in items),items[:1]
  val=c.execute('select derived_cad from fiscal_amount_test where fact_id=?',(r['id'],)).fetchone()[0]
  assert val==total
  c.execute('insert into fiscal_revision_test values(?,?,?,?,?,?,?,?)',(stage,link['id'],r['id'],r['period']['label'],sums[0],total,val,total-val))
 c.commit()
 for statement in ['select structure,count(*),sum(observations),sum(absent),sum(nulls_found),sum(blank_strings),sum(empty_lists) from path_presence group by structure','select count(*),sum(values_checked) from foundation_field','select * from fiscal_revision_test']:
  print(c.execute(statement).fetchall())
 assert verify(c)==(prev[0]+4,prev[1]+34)
 print(verify(c));c.close();print(sha(dest))
if __name__=='__main__':build17(*sys.argv[1:])
