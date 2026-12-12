"""Append product-local dimensions and verified CSV-to-SQL lineage with no new publisher requests."""
from vacancy10 import *
def description(label,p):
 clean=label.strip()
 lookup={
 'REF_DATE':'Period of the estimate. The coverage and frequency of this release determine how to read it.',
 'GEO':'Geographic area of the estimate. Avoid adding a province to its component regions.',
 'DGUID':'Statistics Canada geographic identifier including the vintage. Compare boundaries before joining different vintages.',
 'UOM':'Unit of measure for this series. Read together with the scale before using the value.',
 'UOM_ID':'Identifier for the published unit, distinct from the reporting scale.',
 'SCALAR_FACTOR':'Magnitude of a reported value. For example, a value in millions must be multiplied by one million to express base units.',
 'SCALAR_ID':'Identifier for the reporting scale. Use the named scalar factor for interpretation.',
 'VECTOR':'Identifier for a time series. Link only within this product release and keep the reference period.',
 'COORDINATE':'Ordered member identifiers separated by dots. Resolve each position inside the same product and dimension.',
 'VALUE':'Published numeric token before rescaling. Empty values remain null. See STATUS and SYMBOL. The decimal field preserves the amount separately.',
 'STATUS':'Quality, suppression or availability flag. A blank flag supplies no special status. The meaning depends on the table.',
 'SYMBOL':'Publisher symbol qualifying this value, separate from the status flag.',
 'TERMINATED':'Source indicator of a series ending. A blank does not guarantee another release.',
 'DECIMALS':'Number of displayed decimal places in the published value.',
 'Age group':'Age interval of the population measured. A total and its component ages overlap.',
 'Sex':'Sex classification supplied by the source. Do not substitute a separate gender dimension.',
 'Gender':'Gender grouping used in this table. Totals overlap their component groups.',
 'Prices':'Price basis for the expenditure estimate. Separate current dollars, volume measures and change rates.',
 'Products and product groups':'Consumer Price Index basket category or aggregate. Component indexes are not additive.',
 'Public sector components':'Institutional perimeter of the government account. Check consolidation and eliminate overlaps before aggregation.',
 'Display value':'Presentation of a financial amount such as a stock or a change. Use congruent period and basis.',
 'Statement of operations and balance sheet':'Government finance statistic identifying a flow, stock, balance or component. Parent rows can include subordinate rows.',
 'Canadian Classification of Functions of Government (CCOFOG)':'Function served by government spending. A function may span several departments.',
 'Summary statistics':'Annual financial measure for nursing and residential care establishments. Separate amounts, percentages and ownership scopes.',
 'Levels of government':'Government sector or reporting level. Consolidated results overlap the constituent governments.',
 'Estimates':'Economic account line. Totals and component estimates must be compared on a common basis.',
 'Element':'Life table quantity at the selected age and sex. Survivors refer to the hypothetical life table cohort.',
 'Leading causes of death (ICD-10)':'Cause group as defined in the source mortality classification. All causes overlap the individual groups.',
 'Indicators':'Health survey outcome. Read the target population, reference period and conditioning in the source notes.',
 'Characteristics':'Mortality measure, including counts or rate bases. Verify the unit before comparison.' if p=='13100933' else 'Survey measure, including estimates or confidence limits. Bounds describe uncertainty and are not separate outcomes.',
 'Statistics':'Vacancies, payroll jobs, rates or offered wages according to table coverage. Check seasonal treatment.' if p.startswith('14') else 'Survey statistic or confidence limit for the selected population or health indicator.',
 'Population group':'Target population for this indicator. Subgroups can have different denominators.',
 'Components of population growth':'Demographic event or net flow. Apply the published sign convention and align the stock dates.',
 'Labour force characteristics':'Labour force measure. Population, employment and rates have different denominators.',
 'Usual hours worked':'Normal hours measure for the indicated job scope. Check total versus average and weekly units.',
 'Actual hours worked':'Hours worked during the reference period, including the effect of absences and overtime. Check the job scope.',
 'Class of worker':'Employment relationship, such as employee or self-employed. A class total can contain the subgroups.',
 'Wages':'Earnings measure for the selected population. Keep hourly and weekly bases separate.',
 'Overtime':'Overtime measure distinguishing workers, hours and payment arrangements as specified by the category.',
 'Type of work':'Work schedule category such as full-time or part-time, including any total.',
 'National Occupational Classification':'NOC 2021 occupation, based on duties. A matching NAICS code is unrelated. Historical job titles were converted before 2023 Q4.',
 'North American Industry Classification System (NAICS)':'Industry of the establishment. Check the NAICS edition for this product. An industry includes many occupations.',
 'North American Industry Classification System (NAICS 2022)':'Industry of the government business enterprise under NAICS 2022. Codes must stay within this classification.',
 'Type of asset':'Investment asset class. Use comparable assets and distinguish tangible from intellectual property.',
 'Type of ownership':'Public or private ownership, or their total. Public ownership does not isolate provincial government spending.',
 'Capital and repair expenditures':'Investment or repair spending category. Keep intentions, preliminary amounts and actual spending separate.'}
 if clean=='REF_DATE':
  if p in ('14100371','14100432'):return 'Reference month in YYYY-MM. Keep monthly adjusted and unadjusted data separate.'
  if p in ('14100442','14100444','14100398','17100040'):return 'Calendar quarter identified by its first month in YYYY-MM.'
  if p=='17100008':return 'Annual demographic interval July 1 to June 30, labelled by the two calendar years.'
  if p=='17100009':return 'Date of the population stock at the start of a quarter.'
  if p=='17100005':return 'Calendar year of the July 1 population stock.'
 if clean=='GEO' and p=='13100933':return 'Usual place of residence of the deceased, distinct from place of occurrence.'
 return lookup[clean]

base10='60831158215b64a475e81a6e9bf0636673c59ba28223458198ae9cb7058b22ea'
def catalog():
 assert sha('catalogue10.json')=='e04264224ccb45721119e9c778e5d5857cdd0ce86b6ef24dd31d99201e89209e'
 return {x['id']:x for x in json.load(open('catalogue10.json'))['sources'] if x['id'].isdigit() and x['status']['acquired']}

def blobs():
 for p,(a,m) in sorted(json.load(open('originals_index10.json')).items()):
  if not p.isdigit():continue
  b=zipfile.ZipFile(a).read(m)
  z=zipfile.ZipFile(io.BytesIO(b))
  yield p,hashlib.sha256(b).hexdigest(),z.read(p+'_MetaData.csv').decode('utf-8-sig').splitlines(),next(csv.reader(io.TextIOWrapper(z.open(p+'.csv'),encoding='utf-8-sig')))

tables={s['id']:s['table'] for s in json.load(open('catalogue10.json'))['sources'] if s['status']['acquired']}
def mappings(c,p,h,f):
 t=tables[p];pr=t.split('_')[0]
 if pr=='provincial':return ['period','geography','dguid']+['measure','industry','gender','age_group'][:len(f)-14]+['unit','unit_code','scale','scale_code','vector','coordinate','token','status','symbol','terminated','decimals']
 mapname='statcan_csv_fields' if pr in ('statcan','health') else 'vacancy_field' if pr=='vacancy' else pr+'_mapping'
 k,v=('digest',h) if pr in ('statcan','health') else ('product',p)
 pairs=list(c.execute(f'select publisher_field,target_field from {mapname} where {k}=? order by position',(v,)))
 assert [x[0] for x in pairs]==f,(p,f,pairs)
 return [x[1] for x in pairs]
def series(c,p,h,dims):
 t=tables[p];pr=t.split('_')[0];st=pr+'_series'
 if pr=='statcan':
  q='select vector,coordinate,geo,'+','.join(dims[1:])+' from statcan_series join (select digest,vector,min(geography) as geo from statcan_ns_cells group by digest,vector having count(distinct geography)=1) using(digest,vector) where digest=?'
  return list(c.execute(q,(h,)))
 k,v=('digest',h) if pr=='health' else ('product',p)
 return list(c.execute('select vector,coordinate,'+','.join(dims)+' from '+st+' where '+k+'=?',(v,)))
def build(src,dest,approved=None):
 assert not dest.exists()
 identity=sha(src);assert identity==base10 or identity==approved
 sources=catalog();assert len(sources)==37
 assert sha('originals_index10.json')==dict((l.split()[1],l.split()[0]) for l in open('SHA256SUMS10'))['originals_index10.json']
 shutil.copyfile(src,dest)
 c=sqlite3.connect(dest,uri=True);c.execute('pragma foreign_keys=on')
 c.execute('attach database ? as old',(src.resolve().as_uri()+'?mode=ro',))
 old=old_tables(c);assert len(old)==(78 if identity==base10 else 134 if identity=='6791d2124654373c746dbd7a185810c5b736cc08e3a8f80b928bd1be363135d5' else 132)
 c.executescript("""
 create table cube_product(product text primary key not null,digest text unique not null,title text not null,cell_table text not null,series_table text not null,source_url text not null,review_due text,coverage text not null,ns_cells integer not null);
 create table cube_field(product text not null references cube_product,position integer not null,publisher_field text not null,target_table text not null,target_field text not null,sql_type text not null,meaning text not null,primary key(product,position),unique(product,publisher_field));
 create table cube_dimension(product text not null,dimension_id integer not null,dimension_name text not null,position integer not null,note_refs text,definition_refs text,primary key(product,dimension_id),unique(product,position),foreign key(product,position) references cube_field(product,position));
 create table cube_member(product text not null,dimension_id integer not null,member_id integer not null,member_name text not null,classification_code text,parent_id integer,terminated text,note_refs text,definition_refs text,primary key(product,dimension_id,member_id),foreign key(product,dimension_id) references cube_dimension,foreign key(product,dimension_id,parent_id) references cube_member(product,dimension_id,member_id) deferrable initially deferred);
 create table cube_vector(product text not null references cube_product,vector text not null,coordinate text not null,geography text not null,primary key(product,vector),unique(product,coordinate));
 create table cube_link(product text not null,vector text not null,dimension_id integer not null,member_id integer not null,primary key(product,vector,dimension_id),foreign key(product,vector) references cube_vector,foreign key(product,dimension_id,member_id) references cube_member) without rowid;
 create table halifax_cpi(product text not null, csv_record integer unique not null,year integer not null,geography text not null,dguid text not null,measure text not null,unit text not null,unit_code text not null,scale text not null,scale_code text not null,vector text not null,coordinate text not null,token text not null,value_decimal text not null,status text not null,symbol text not null,terminated text not null,decimals integer not null,primary key(product,year,vector),foreign key(product,vector) references cube_vector);
 create table cpi_comparison(product text not null,year integer not null,city_vector text not null,digest text not null,province_vector text not null,city_index text not null,province_index text not null,primary key(product,year,city_vector),unique(digest,year,province_vector),foreign key(product,year,city_vector) references halifax_cpi,foreign key(digest,year,province_vector) references statcan_ns_cells(digest,year,vector));
 """)
 cols={t:{r[1]:r[2] for r in c.execute('pragma table_info("'+t+'")')} for t in old}
 for p,h,m,f in blobs():
  s=sources[p];assert h==s['sha256']
  t=tables[p];st=t.split('_')[0]+'_series'
  c.execute('insert into cube_product values(?,?,?,?,?,?,?,?,?)',(p,h,s['title'],t,st,s['url'],s.get('reviewDue'),s['coverage'],s['count']))
  fields=mappings(c,p,h,f)
  if p.startswith('17') and t=='provincial_cells' or p=='14100023':
   assert f==json.loads(c.execute("select headers from provincial_release where product=?",(p,)).fetchone()[0])
  for j,(label,key) in enumerate(zip(f,fields),1):
   target=t if key in cols[t] else st
   c.execute('insert into cube_field values(?,?,?,?,?,?,?)',(p,j,label,target,key,cols[target][key],description(label,p)))
  i=next(i for i,v in enumerate(m) if v.startswith('"Dimension ID","Member Name"'))
  j=next(j for j,v in enumerate(m) if v.startswith('"Dimension ID","Dimension name"'))
  dims=[next(csv.reader([l])) for l in m[j+1:i] if l.strip()]
  assert len(dims)==len(f)-13
  for n,(key,name,notes,definitions) in enumerate(dims,1):
   assert int(key)==n
   pos=2 if n==1 else n+2
   assert (n==1 and name.startswith('Geography')) or name==f[pos-1]
   c.execute('insert into cube_dimension values(?,?,?,?,?,?)',(p,n,name,pos,notes or None,definitions or None))
  mem={}
  for l in m[i+1:]:
   if not l.strip():break
   a=next(csv.reader([l]));assert len(a)==8
   dim,label,code,mid,parent,term,notes,refs=a;mem[int(dim),mid]=a
   c.execute('insert into cube_member values(?,?,?,?,?,?,?,?,?)',(p,dim,mid,label,code or None,parent or None,term or None,notes or None,refs or None))
  for (n,k),a in mem.items():
   seen=set()
   while k:
    assert k not in seen
    seen.add(k);k=mem[n,k][4]
  raw=series(c,p,h,[fields[1]]+fields[3:-11])
  for v,coord,*values in raw:
   codes=coord.split('.');assert len(values)==len(codes)==len(dims)
   c.execute('insert into cube_vector values(?,?,?,?)',(p,v,coord,values[0]))
   for idx,(member,value) in enumerate(zip(codes,values),1):
    a=mem[idx,member]
    assert value in (a[1],a[1]+' '+a[2]),(p,v,coord,value,a[1:3])
    c.execute('insert into cube_link values(?,?,?,?)',(p,v,idx,member))
  print(p,len(f),len(mem),len(raw),flush=True)
 p='18100005';digest=sources[p]['sha256']
 archive,member=json.load(open('originals_index10.json'))[p]
 z=zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(archive).read(member)))
 rows=csv.reader(io.TextIOWrapper(z.open(p+'.csv'),encoding='utf-8-sig'));next(rows)
 provincial={(str(y),name,u,coord.split('.')[1]):(v,x) for y,name,u,coord,v,x in c.execute("select year,measure,unit,coordinate,vector,token from statcan_ns_cells where digest=? and geography='Nova Scotia'",(digest,))}
 city=set()
 for j,r in enumerate(rows,1):
  if r[1]!='Halifax, Nova Scotia':continue
  y,g,geo,measure,unit,uid,scale,sid,v,coord,x,status,symbol,term,dec=r
  assert geo=='2011S0503205' and scale=='units' and x and D(x)>0
  if v not in city:
   city.add(v);c.execute('insert into cube_vector values(?,?,?,?)',(p,v,coord,g))
   for dim,(mid,label) in enumerate(zip(coord.split('.'),[g,measure]),1):
    assert c.execute('select member_name from cube_member where product=? and dimension_id=? and member_id=?',(p,dim,mid)).fetchone()==(label,)
    c.execute('insert into cube_link values(?,?,?,?)',(p,v,dim,mid))
  c.execute('insert into halifax_cpi values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(p,j,y,g,geo,measure,unit,uid,scale,sid,v,coord,x,str(D(x)),status,symbol,term,dec))
  pair=provincial.get((y,measure,unit,coord.split('.')[1]))
  if pair:
   assert pair[1]
   c.execute('insert into cpi_comparison values(?,?,?,?,?,?,?)',(p,y,v,digest,pair[0],x,pair[1]))
 assert len(city)==6 and c.execute('select count(*) from halifax_cpi').fetchone()==(312,) and c.execute('select count(*) from cpi_comparison').fetchone()==(275,)
 for t in sorted(old):
  assert c.execute(f'select count(*) from main."{t}"').fetchone()==c.execute(f'select count(*) from old."{t}"').fetchone()
  for x,y in [('main','old'),('old','main')]:assert not c.execute(f'select * from {x}."{t}" except select * from {y}."{t}" limit 1').fetchone(),t
 assert not c.execute('select type,name,sql from old.sqlite_master except select type,name,sql from main.sqlite_master').fetchall()
 assert not c.execute('pragma foreign_key_check').fetchall() and c.execute('pragma integrity_check').fetchall()==[('ok',)]
 print({t:c.execute('select count(*) from '+t).fetchone()[0] for t in ['cube_product','cube_field','cube_dimension','cube_member','cube_vector','cube_link']})
 c.commit();c.close();print(sha(dest))
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
