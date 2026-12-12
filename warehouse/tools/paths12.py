from fiscal12 import *
def sourcepaths(c):
 data=docs(c);matches=[];tested=0
 paths={
 'budget_cells':('budget','records','id'),
 'appropriation_orders':('authorizations','orders','order_id'),
 'appropriation_clauses':('authorizations','orders[].records','clause_id'),
 'municipal_operating_observations':('municipal','records','id'),
 'municipal_capital_rows':('municipal-capital','records','id'),
 'municipal_capital_cells':('municipal-capital','records[].values','id'),
 'health_expense_cells':('nshealth','facts','id'),
 'physician_payment_categories':('physician-categories','records','id'),
 'federal_transfer_cells':('transfers','records','id'),
 'provincial_audit_status':('audits','records','id'),
 'supplier_associations':('suppliers','records','observation_id'),
 'hrm_followup_item':('hrm-audits','records','item_id')}
 known={(k,p):n for k,p,n in c.execute('select collection_id,json_path,present_count from observed_field_profiles')}
 def equivalent(x,y):
  if type(x) in (dict,list):return json.loads(y)==x
  if x is None:return y is None
  if type(x)==bool:return y==int(x)
  if x==y:return True
  if type(y)==str and str(x)==y:return True
  if type(x)==str and type(y) in (float,int) and re.fullmatch(r'-?[0-9.]+',x):return D(x)==D(str(y))
  return False
 for table,(key,path,idkey) in paths.items():
  mapping=dict(c.execute('select field_name,source_path from normalized_field_dictionary where table_name=?',(table,)))
  if table=='hrm_followup_item':mapping=dict(item_id='id',audit_id='auditId',historical_status='statusAsReported',recommendation='recommendationNumber',printed_page='printedPage',pdf_page='pdfPage')
  if table=='appropriation_clauses':mapping['clause_id']='id'
  src=data[key]
  if '[].' in path:
   a,b=path.split('[].');records=[(v,r) for r in src[a] for v in r[b]]
  else:records=[(r,None) for r in src[path]]
  keyfield=mapping[idkey]
  sql=c.execute('select * from '+table)
  rows=[dict(zip([r[0] for r in sql.description],r)) for r in sql]
  byid={r[idkey]:r for r in rows}
  assert len(rows)==len(byid)==len(records),table
  assert set(byid)=={r[keyfield] for r,p in records},table
  for field,k in mapping.items():
   jpath='$.'+path+'[].'+k
   parent=field in ('order_id','rowId') and table in ('appropriation_clauses','municipal_capital_cells')
   if parent:jpath='$.'+a+'[].id'
   if field=='assuranceAsOf':jpath='$.limitedAssuranceAsOf'
   if field=='reportPublishedOn':jpath='$.reportPublishedOn'
   if (key,jpath) not in known:print('Unmapped',table,field,jpath);continue
   n=0
   for r,p in records:
    if parent:x=p['id']
    elif field in ('assuranceAsOf','reportPublishedOn'):x=src[jpath[2:]]
    else:
     x=r
     for part in k.split('.'):x=x[part]
    v=byid[r[keyfield]][field]
    assert equivalent(x,v),(table,field,str(x)[:80],str(v)[:80])
    n+=1
   matches.append([key,jpath,table,field,n]);tested+=n
 print('Reviewed path links',len(matches),'paths',len(set((k,p) for k,p,*_ in matches)),'values',tested)
 return matches
if __name__=='__main__':sourcepaths(connect(sys.argv[1]))
def tenderpaths(c):
 index=docs(c)['tenders'];assert len(index['shards'])==34
 keys=list(c.execute("select field_name,source_path from normalized_field_dictionary where table_name='tender_observations' order by field_name"))
 assert len(keys)==11
 stored={r[0]:r[1:] for r in c.execute("select observation_id,"+','.join(k for k,v in keys)+" from tender_observations")}
 counts=collections.defaultdict(collections.Counter)
 seen=set()
 for item in index['shards']:
  digest,size,blob=c.execute('select sha256,bytes,payload from retained_collection_documents where path=?',('data/tenders/'+item['path'],)).fetchone()
  if isinstance(blob,str):blob=blob.encode()
  assert digest==item['sha256']==hashlib.sha256(blob).hexdigest() and size==len(blob)==item['bytes']
  rows=json.loads(blob)['records'];assert len(rows)==item['records']
  for r in rows:
   rid=r['id'];assert rid not in seen; seen.add(rid)
   for (k,p),v in zip(keys,stored[rid]):
    x=r
    for part in p.split('.'):x=x[part]
    assert x==v,(k,p,x,v)
    counts[p]['null' if x is None else 'string']+=1
 assert len(seen)==index['recordCount']==len(stored)==33670
 assert c.execute('select count(*) from supplier_associations s join tender_observations t using(observation_id,source_row_id)').fetchone()==(4658,)
 print('Verified 34 tender shards,',len(seen)*len(keys),'values, 4658 two-key supplier links')
 return [dict(collection='tenders',path='Shard file → $.records[].'+p,types=dict(counts[p]),present=len(seen),elementCount=None,definitionStatus='verified_field_mapping',targets=[dict(table='tender_observations',column=k,rows=len(seen))]) for k,p in keys]
if __name__=='__main__':tenderpaths(connect(sys.argv[1]))
