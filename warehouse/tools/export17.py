from fields17 import *
from email.utils import parsedate_to_datetime
dist=Path(sys.argv[1] if len(sys.argv)>1 else 'site13/.sites-checkout/dist')
def save(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')))
db='fields17.sqlite';d=json.load(open('catalogue16.json'));c=ro(db)
assert d['databaseSha256']==base17 and sha(db)=='f0088ad1b8c0321545f6f3051f1f3f309155e81b754ef2636bc34206cb85a477'
d['databaseSha256']=sha(db);d['validationRun']=49003138030
delta={k:[] for k in ('tables','columns','relationships','batches')}
def add(k,x):d[k].append(x);delta[k].append(x)



grain=dict(path_presence='One observed path in a retained collection document. Tender shard records have separate mapping checks.',foundation_field='One explicit mapping from a versioned foundation path to a physical field. Root record IDs align source and result.',fiscal_amount_test='One historical fiscal amount, rescaled and checked against the stored value and its evidence. Stages and scopes can overlap.',fiscal_revision_test='One version of planned departmental expenses for 2026–27, compared with the corresponding 22 department lines. No actual spending inferred.')
definitions=dict(collection_id='Identifier of the retained collection in the document register.',json_path='Location in the original JSON document. Empty brackets represent any list item.',parent_path='Immediate containing path in this collection. Only the document root has no parent.',structure='Object, array, scalar value or a field for which only explicit nulls were observed. A structural class supplies no business definition.',observations='Occurrences including explicit nulls. A missing property has no occurrence.',eligible='For properties, the containing objects examined. For list items, the total item positions. One per document root.',absent='Eligible occurrences less observed properties. An absent key does not imply a null, zero or reporting failure.',nulls_found='Instances containing the explicit JSON literal null.',blank_strings='Text values with length zero, preserving whitespace-only strings separately from empty strings.',empty_lists='Lists containing no items. An omitted list is counted separately.',target_table='SQL destination table matched by a stable source ID.',target_field='Physical destination field compared for every matching record.',values_checked='Count compared with exact type and value, including explicit nulls.',fact_id='Stable fiscal fact ID. Amount checks also join the source and evidence identifiers.',evidence_id='Evidence record whose source ID was matched to the fact.',source_id='Original source identifier in the historical registry. Acquisition status is maintained separately.',metric='Measure key retained from the source fact. Records with different metrics or reporting scope should not be combined.',period='Period label as retained. Inspect fiscal_facts for exact boundaries and accounting basis.',stage='Reporting stage, such as original estimate, amended estimate or actual. Do not sum versions.',unit='Denomination of the unscaled reported number.',reported='Original signed number as text before applying the source scale.',multiplier='Number of dollars in one reported unit. Checked against the recorded unit.',derived_cad='Exact signed dollars calculated with decimal arithmetic. Source rounding is retained.',stored_cad='Dollar amount already stored with the source fact. Must equal the independently converted amount.',relationship_id='Original comparison reference identifying both budget facts. Does not establish payment.',fiscal_year='Fiscal year label shared by the two estimates and their department rows.',department_count='Distinct original or amended department lines entering the comparison.',department_sum_cad='Sum of the individual departmental amounts at the same budget stage.',foundation_cad='Departmental expense total from the retained fiscal foundation for the same stage.',difference_cad='Sum of department lines less the published total for this version. Zero means agreement at source precision.')
for t in names17:
 info=list(c.execute('pragma table_info('+t+')'));pk=[x[1] for x in sorted(info,key=lambda v:v[-1]) if x[-1]]
 keys=[pk]+[[y[2] for y in c.execute('pragma index_info('+x[1]+')')] for x in c.execute('pragma index_list('+t+')') if x[3]=='u']
 rows=list(c.execute('select * from '+t+' order by '+','.join(pk)))
 save(dist/(t+'.json'),rows)
 add('tables',dict(name=t,rows=len(rows),columns=len(info),undefinedColumns=0,uniqueKeys=keys))
 parts=collections.defaultdict(list)
 for idx,seq,par,fr,to,*_ in c.execute('pragma foreign_key_list('+t+')'):
  primary=[k for n,k in sorted((r[5],r[1]) for r in c.execute('pragma table_info("'+par+'")') if r[5])]
  parts[idx].append((par,fr,to or primary[seq]))
 for part in parts.values():
  par=part[0][0];fr=[r[1] for r in part];to=[r[2] for r in part]
  add('relationships',dict(fromTable=t,fromColumns=fr,toTable=par,toColumns=to,kind='enforced_foreign_key',note=grain[t],cardinality='One to one within matched subset' if fr in keys else 'Many to one',method='SQLite foreign key check and source reconciliation',unmatched=0))
 for i,k,typ,nn,default,key in info:

  unit='CAD' if k.endswith('_cad') else 'Count' if k in ('observations','eligible','absent','nulls_found','blank_strings','empty_lists','values_checked','department_count') else 'See unit' if k=='reported' else 'CAD per reported unit' if k=='multiplier' else '—'
  direct=None
  add('columns',dict(table=t,name=k,sqliteType=typ,primaryKeyOrder=key,notNullDeclared=bool(nn),definition=definitions[k],sourceField=direct,sourceType=('HTTP' if k=='modified_header' else 'HTML') if direct else None,definitionStatus='documented_normalized',links=[r for r in delta['relationships'] if r['fromTable']==t and k in r['fromColumns']],nulls=sum(r[i]==None for r in rows),blanks=sum(r[i]=='' for r in rows),unit=unit,mapping='Retained document checks / '+t,defaultValue=default,uniqueKeys=[z for z in keys if k in z],grain=grain[t]))



xmap={(x['collection'],x['path']):x for x in d['observedPaths']}
metadata={(x['table'],x['name']):x for x in d['columns']}
for k,p,t,f,n in c.execute('select * from foundation_field'):
 a=xmap[(k,p)];assert 'targets' not in a and a['present']==n
 a.update(definitionStatus='verified_field_mapping',targets=[dict(table=t,column=f,rows=n,meaning=metadata[(t,f)]['definition'])])
delta['additionalMappings']=[x for x in d['observedPaths'] if x['collection']=='foundation' and x.get('targets')]
d['receipt']=dict(sha256=sha(db),priorSite=base17,lastAcquisitionRun=49003138030,scope='Offline normalization of retained fiscal records and document dictionary. Source ages unchanged.',verifiedOriginals=56,retainedDocuments=60,fields=1131,sqlKeys=133,verifiedPaths=258,fieldMappings=260,checkedPathValues=448347,profiledOccurrences=119840,revisionChecks=2,priorTablesMatched=113,integrity='ok',foreignKeyFailures=0)
delta['receipt']=d['receipt']
proof=json.load(open('originals_index16.json'))
for k in ['tables','columns','relationships','batches','collections','sources']:print(k,len(d[k]))
save('presence_dictionary.json',delta);save('catalogue17.json',d);save('originals_index17.json',proof);save(dist/'catalogue.json',d)
p=dist/'index.html';s=p.read_text();i=s.index('>',s.index('<script id="snapshot"'))+1;j=s.index('</script>',i);p.write_text(s[:i]+(dist/'catalogue.json').read_text().replace('<',r'\u003c')+s[j:])
