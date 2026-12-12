from occupation13 import *
dist=Path('site13/.sites-checkout/dist')
def save(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')))
db='occupation13.sqlite';d=json.load(open('catalogue12.json'));c=ro(db)
assert d['databaseSha256']==base and sha(db)=='a6428dfd8f47d3cae5a42c81d29238f748578101ee0a7fd03920f400e9206adb'
d['databaseSha256']=sha(db);d['validationRun']=int(run)
delta={k:[] for k in ('tables','columns','relationships','batches')}
def add(k,x):d[k].append(x);delta[k].append(x)
grain=dict(occupation_release='One annual Statistics Canada table as captured. A revised release can change the full history.',occupation_note='One note or correction within a product and category. Note numbers can recur in different products.',occupation_series='One occupational series in Nova Scotia. Dimension totals and subgroups overlap.',occupation_cell='One annual estimate or explicit missing value per occupational series. Reference-week measures are not annual totals.',occupation_employment_check='One year, NOC label and gender group aligned across the employment and two hours tables, in thousands of persons.')
definitions=dict(product='Eight-digit Statistics Canada product number. Use this with the vector to identify a series.',digest='SHA-256 of the original CSV ZIP. References the same release in the source dictionary.',title='Publisher title for this Labour Force Survey table.',url='Source page for the captured table.',download='English-language ZIP URL at retrieval. A future response may differ.',file_bytes='Compressed length of the verified original.',captured='Time in UTC that the response was saved.',modified='File modification date from the HTTP header, independent of observation year.',first_year='First calendar year in this file.',last_year='Last calendar year in the release.',source_rows='National file data records outside the header, including all geographies.',ns_cells='Nova Scotia records including unavailable and confidential values.',numeric_count='Nova Scotia records with a published numeric estimate.',suppressed='Records with confidentiality flag x. Never infer suppressed counts by subtraction.',unavailable='Records flagged .. by the publisher. Keep these separate from confidentiality flags.',review_due='Internal check one year after file modification. This does not predict the next publication.',kind='Distinguishes numbered notes and historical corrections.',note_id='Source number within one table and note type.',note_date='Date of the correction where available.',note='Source note or correction including methodology and cautions.',series_id='Local key for a single combination of table, vector and classification dimensions.',vector='Source vector in the table. Some products measure employees only and others include the self-employed.',coordinate='Publisher member numbers in dimension order. Resolve inside this release.',geography='Province of the employment survey response.',dguid='Statistics Canada geographic key including the census vintage.',measure='Exact labour, wage, overtime or weekly hours measure. Check the population covered by each rate.',occupation='Published NOC 2021 group. Classifies work duties. This differs from the industry of the employer.',gender='Gender category as published. Refer to the historical notes for changes in classification.',age_group='Age range for wage and overtime estimates. Blank for products without this dimension.',work_type='Full-time, part-time or combined employee group in the wage product.',unit='Native unit including whether persons are already expressed in thousands.',unit_id='Numeric reference code for the measurement unit.',scale='Published magnitude, applied in addition to the unit only when required.',scale_id='Reference code for the publisher magnitude.',year='Observation year. Hours and overtime refer to annual averages of reference weeks.',csv_record='One-based record position within the original national CSV excluding the header.',token='Original VALUE text. A blank is a missing observation.',value_decimal='Exact decimal text at original published precision. Null for missing estimates.',status='x is suppressed for confidentiality and .. is unavailable. Blank means no reported flag.',symbol='Additional source display marker, if supplied.',terminated='Series termination marker, if supplied.',decimals='Decimal places for the published value.',usual_id='Usual hours table series for all employed people in this occupation and gender group.',actual_id='Actual hours table series for all employed people including those who worked zero hours.',employment_id='Employment series in the labour force characteristics table.',result='Equal requires three present and identical published values. Missing input means the comparison cannot be tested.')
chunks=[]
for t in append+new:
 info=list(c.execute('pragma table_info('+t+')'));pk=[x[1] for x in sorted(info,key=lambda v:v[-1]) if x[-1]]
 keys=[pk]+[[y[2] for y in c.execute('pragma index_info('+x[1]+')')] for x in c.execute('pragma index_list('+t+')') if x[3]=='u']
 count=c.execute('select count(*) from '+t).fetchone()[0]
 if t in new:
  add('tables',dict(name=t,rows=count,columns=len(info),undefinedColumns=0,uniqueKeys=keys))
  parts=collections.defaultdict(list)
  for idx,seq,par,fr,to,*_ in c.execute('pragma foreign_key_list('+t+')'):
   primary=[k for n,k in sorted((r[5],r[1]) for r in c.execute('pragma table_info("'+par+'")') if r[5])]
   parts[idx].append((par,fr,to or primary[seq]))
  for part in parts.values():
   par=part[0][0];fr=[r[1] for r in part];to=[r[2] for r in part]
   add('relationships',dict(fromTable=t,fromColumns=fr,toTable=par,toColumns=to,kind='enforced_foreign_key',note=grain[t],cardinality='One to one within matched subset' if fr in keys else 'Many to one',method='SQL foreign key validation and original CSV comparison',unmatched=0))
 else:
  next(x for x in d['tables'] if x['name']==t)['rows']=count
 nulls=collections.Counter();blanks=collections.Counter()
 def block(rows,name):
  for r in rows:
   for i,v in enumerate(r):
    if v is None:nulls[i]+=1
    elif v=='':blanks[i]+=1
  path=dist/(name+'.json');save(path,rows)
  assert [tuple(a) for a in json.load(open(path))]==rows
 if t==cell:
  for p in spec:
   by=collections.defaultdict(list)
   for r in c.execute('select occupation, a.* from occupation_cell a join occupation_series s using(series_id) where product=? order by a.year desc,a.series_id',(p,)):by[r[0]].append(r[1:])
   assert len(by)==(60 if p=='14100416' else 59)
   for j,(occ,rows) in enumerate(by.items()):
    name='noc-'+p+'-'+str(j);block(rows,name);chunks.append(dict(product=p,occupation=occ,rows=len(rows),name=name))
  assert sum(x['rows'] for x in chunks)==count
 else:block(list(c.execute('select * from '+t+' order by '+','.join(pk))),t)
 for i,k,typ,nn,default,key in info:
  if t in append:
   rec=next(a for a in d['columns'] if (a['table'],a['name'])==(t,k));rec.update(nulls=nulls[i],blanks=blanks[i]);continue
  src=', '.join(r[0] for r in c.execute('select distinct publisher_field from cube_field where target_table=? and target_field=? order by 1',(t,k))) or None
  if k=='value_decimal':src='VALUE'
  unit={'file_bytes':'Bytes','source_rows':'Rows','ns_cells':'Cells','numeric_count':'Cells','suppressed':'Cells','unavailable':'Cells','token':'See series unit and scale','value_decimal':'See series unit and scale','year':'Year','captured':'UTC'}.get(k,'—')
  add('columns',dict(table=t,name=k,sqliteType=typ,primaryKeyOrder=key,notNullDeclared=bool(nn),definition=definitions[k],sourceField=src,sourceType='CSV' if src else None,definitionStatus='documented_normalized',links=[r for r in delta['relationships'] if r['fromTable']==t and k in r['fromColumns']],nulls=nulls[i],blanks=blanks[i],unit=unit,mapping='Labour Force Survey / '+t,defaultValue=default,uniqueKeys=[z for z in keys if k in z],grain=grain[t]))
d['occupationChunks']=chunks
z=zipfile.ZipFile('occupation.zip')
for p,h,title,url,download,sz,dt,mod,a,b,n,count,num,sup,miss,due in c.execute('select * from occupation_release order by product'):
 r=json.loads(z.read(p+'.json'));coverage=f'{a}–{b}'
 scope={'14100408':'Main job hours. Definitions change in 1997.','14100409':'Use all workers for comparison with usual hours. Those working in the reference week are a separate population.','14100412':'Employees at work and weekly overtime by gender and age.','14100416':'Labour force by occupation. See source for historical comparability.','14100417':'Employee pay before deductions. Check the 2006 series break and whether the value is a ratio or dollar amount.'}[p]
 m=dict(id=p,title=title,url=url,publisher='Statistics Canada',group='Employment by occupation',geography='Province',format='CSV ZIP',cadence='Annual',terms=r['license'],scope=scope,missing=miss+sup,table=cell,count=count,capturedAt=dt,sha256=h,bytes=sz,workflow='https://github.com/JeremyHennessy/HalifaxData/actions/runs/'+run,commit=commit,coverage=coverage,reviewedOn='2026-12-12',download=download,sourceRows=n,publisherRowsUpdatedAt=mod,scheduledRefresh=False,countUnit='Source cells',sourceURLs=[url],status='Validated NS extract',httpLastModified=r['modified'],reviewDue=due,reviewMethod='Annual internal review following file modification.',verifiedOn='2026-12-12',freshness='Review due' if due<'2026-12-12' else 'Within review cycle')
 d['sources'].append(dict(m,availability='Acquired',siteScope='Explore data',rowsVerified=count,recordUnit='Source cells',checkedOn='2026-12-12',relatedCollections=[],status=dict(registered=True,acquired=True,normalized=True,published=True,monitored=False)))
 d['collections'].append(m);add('batches',m)
 d['attributions'].append('Adapted from Statistics Canada, '+title+', '+coverage+'. This does not constitute an endorsement by Statistics Canada of this product.')
d['receipt']=dict(sha256=sha(db),priorSite=base,acquisitionRun=int(run),artifact=16627017269,archive=artifact,scope='Private Site warehouse. Separate research file not merged.',priorTablesPreserved=90,extendedDictionaryTables=6,verifiedNewCells=1011435,numericNewCells=404209,confidential=425692,unavailable=181534,matchingEmployment=6371,untestableEmployment=532,originalsVerified=47,integrity='ok',foreignKeyErrors=0)
delta['receipt']=d['receipt']
for k in ['tables','columns','relationships','batches','collections','sources']:print(k,len(d[k]))
save('occupation_dictionary.json',delta);save('catalogue13.json',d);save(dist/'catalogue.json',d)
p=dist/'index.html';s=p.read_text();i=s.index('>',s.index('<script id="snapshot"'))+1;j=s.index('</script>',i);p.write_text(s[:i]+(dist/'catalogue.json').read_text().replace('<',r'\u003c')+s[j:])
