"""Nova Scotia Labour Force Survey. Replay from originals and compare three independent table extracts."""
from vacancy10 import sha,Path,zipfile,hashlib,csv,io,collections,sqlite3,D,parsedate_to_datetime,json,sys,shutil,re
from stats11v12 import description
from replay134 import verify
base='0224edff80cf9e1d36ba6fb49ebe2a8eb52b862fa40e887c3fd7f01511518040'
artifact='462a28ed2b0250121957ebbd9711ed9906a16343dfc04d5add945c7ba1b76de6'
commit='153aab3c8c9118ecb412a2ebca02f7ed3e7c2d41'
run='48998598378'
spec={'14100408':(759330,69030),'14100409':(911196,82836),'14100412':(2823150,256650),'14100416':(534105,48555),'14100417':(6098004,554364)}
cell='occupation_cell';series='occupation_series'
append=['cube_product','cube_field','cube_dimension','cube_member','cube_vector','cube_link']
new=['occupation_release','occupation_note',series,cell,'occupation_employment_check']
def ro(path):
 return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True)
def meaning(h,p):
 custom={
 'National Occupational Classification (NOC)':'NOC 2021 grouping based on job duties. Groups can overlap. An occupation can appear in several industries.',
 'Wages':'Published employee counts, mean or median hourly or weekly rate, or gender wage ratio. Use the specified unit.',
 'Gender':'Published gender category. Men+ and Women+ include allocated non-binary respondents. Refer to the notes about historical sex data.',
 'Labour force characteristics':'Labour force participation counts, employment, unemployment and proportions as labelled. Use the published denominator.',
 'STATUS':'A blank flag accompanies published estimates here. x indicates a confidential value and .. an unavailable value. Both remain null.',
 'GEO':'Labour Force Survey geography. This extract selects Nova Scotia only.',
 'REF_DATE':'Calendar year of an annual Labour Force Survey estimate. Weekly hours are averaged across reference periods.',
 'UOM':'Publisher measurement unit. Persons in thousands already contains the multiplier. Current dollars are nominal.',
 'SCALAR_FACTOR':'Separate multiplier on the reported unit. Do not multiply a persons-in-thousands count twice.'}
 return custom[h] if h in custom else description(h,p)
def raw(z,p):
 r=json.loads(z.read(p+'.json'));b=z.read(p+'.zip')
 assert r['url']=='https://www150.statcan.gc.ca/n1/tbl/csv/'+p+'-eng.zip' and r['run']==run and r['commit']==commit and r['status']==200 and r['requests']==1
 assert len(b)==int(r['length'])==r['bytes']==r['received'] and hashlib.sha256(b).hexdigest()==r['sha256']
 zz=zipfile.ZipFile(io.BytesIO(b));assert set(zz.namelist())=={p+'.csv',p+'_MetaData.csv'}
 m=zz.read(p+'_MetaData.csv').decode('utf-8-sig').splitlines()
 return r,zz,m
def clean(s):return next(csv.reader([s]))
def build(src,dest,approved=None):
 assert not dest.exists() and sha('occupation.zip')==artifact
 identity=sha(src);assert identity==base or identity==approved
 parent=(90,873) if identity==base else (146,1337)
 assert verify(ro(src))==parent
 shutil.copyfile(src,dest);c=sqlite3.connect(dest,uri=True)
 c.execute('pragma foreign_keys=on');c.execute('attach database ? as old',(src.resolve().as_uri()+'?mode=ro',));c.execute('pragma cache_size=-120000')
 c.executescript("""
 create table occupation_release(product text primary key not null references cube_product(product),digest text not null unique references cube_product(digest),title text not null,url text not null,download text not null,file_bytes integer not null,captured text not null,modified text not null,first_year integer not null,last_year integer not null,source_rows integer not null,ns_cells integer not null,numeric_count integer not null,suppressed integer not null,unavailable integer not null,review_due text not null,check(ns_cells=numeric_count+suppressed+unavailable));
 create table occupation_note(product text not null references occupation_release,kind text not null,note_id integer not null,note_date text,note text not null,primary key(product,kind,note_id));
 create table occupation_series(series_id integer primary key,product text not null references occupation_release,vector text not null,coordinate text not null,geography text not null,dguid text not null,measure text not null,occupation text not null,gender text not null,age_group text,work_type text,unit text not null,unit_id text not null,scale text not null,scale_id text not null,unique(product,coordinate),unique(product,vector),foreign key(product,vector) references cube_vector(product,vector));
 create table occupation_cell(series_id integer not null references occupation_series,year integer not null,csv_record integer not null,token text not null,value_decimal text,status text not null,symbol text not null,terminated text not null,decimals integer not null,primary key(series_id,year),check((token='' and value_decimal is null and status in ('x','..')) or (token<>'' and value_decimal is not null and token=value_decimal and status=''))) without rowid;
 create table occupation_employment_check(usual_id integer not null,actual_id integer not null,employment_id integer not null,year integer not null,result text not null,primary key(usual_id,year),unique(actual_id,year),unique(employment_id,year),foreign key(usual_id,year) references occupation_cell,foreign key(actual_id,year) references occupation_cell,foreign key(employment_id,year) references occupation_cell) without rowid;
 """)
 old=[t for t, in c.execute("select name from old.sqlite_master where type='table' and name not like 'sqlite_%'")]
 c.execute('begin');c.execute('pragma defer_foreign_keys=on')
 z=zipfile.ZipFile('occupation.zip')
 sid=0
 for p,(national,expected) in spec.items():
  r,zz,m=raw(z,p);title,code,_,url,_,archive,freq,start,end,*rest=clean(m[1])
  assert code==p and freq=='Annual' and url.endswith(p+'01')
  start,end=int(start[:4]),int(end[:4]);mod=parsedate_to_datetime(r['modified']).date();due=mod.replace(year=mod.year+1).isoformat()
  c.execute('insert into cube_product values(?,?,?,?,?,?,?,?,?)',(p,r['sha256'],title,cell,series,url,due,f'{start}–{end}',expected))
  f=csv.reader(open(p+'ns.csv',newline=''));header=next(f)[1:]
  assert header==clean(zz.open(p+'.csv').readline().decode('utf-8-sig'))
  fields=['year','geography','dguid','measure']+(['work_type'] if p=='14100417' else [])+['occupation','gender']+(['age_group'] if p in ('14100412','14100417') else [])+['unit','unit_id','scale','scale_id','vector','coordinate','token','status','symbol','terminated','decimals']
  assert len(fields)==len(header)
  typ={row[1]:(t,row[2]) for t in (cell,series) for row in c.execute('pragma table_info('+t+')')}
  for pos,(field,h) in enumerate(zip(fields,header),1):
   t,dt=typ[field]
   c.execute('insert into cube_field values(?,?,?,?,?,?,?)',(p,pos,h,t,field,dt,meaning(h,p)))
  j=next(i for i,l in enumerate(m) if l.startswith('"Dimension ID","Dimension name"'))
  i=next(i for i,l in enumerate(m) if l.startswith('"Dimension ID","Member Name"'))
  dims=[clean(l) for l in m[j+1:i] if l];assert len(dims)==len(fields)-13
  for dim,name,notes,refs in dims:
   pos=2 if dim=='1' else int(dim)+2
   assert (dim=='1' and name=='Geography') or header[pos-1]==name
   c.execute('insert into cube_dimension values(?,?,?,?,?,?)',(p,dim,name,pos,notes or None,refs or None))
  mem={}
  for l in m[i+1:]:
   if not l:break
   dim,name,code,k,par,term,ns,refs=clean(l);mem[int(dim),k]=(name,code,par)
   c.execute('insert into cube_member values (?,?,?,?,?,?,?,?,?)',(p,dim,k,name,code or None,par or None,term or None,ns or None,refs or None))
  for n,k in mem:
   seen=set()
   while k:
    assert k not in seen
    seen.add(k);k=mem[n,k][2]
  j=m.index('"Note ID",Note');i=m.index('"Correction ID","Correction Date","Correction Note"')
  for l in m[j+1:i]:
   if not l:continue
   idx,txt=l.split(',',1);assert idx.isdigit() and txt.startswith('"') and txt.endswith('"'),l
   c.execute('insert into occupation_note values (?,?,?,?,?)',(p,'Note',int(idx),None,txt[1:-1].replace('""','"')))
  for l in m[i+1:]:
   if l:
    idx,dt,txt,*_=clean(l);c.execute('insert into occupation_note values (?,?,?,?,?)',(p,'Correction',idx,dt,txt))
  refs={};counts=collections.Counter();stack=[];prev=0
  for line in f:
   idx=int(line[0]);a=line[1:];assert prev<idx<=national and len(a)==len(fields);prev=idx
   year=int(a[0]);assert start<=year<=end and a[1]=='Nova Scotia'
   v,coord,x,flag,symbol,term,prec=a[-7:]
   if x:assert D(x).is_finite() and not flag
   else:assert flag in ('x','..')
   counts[flag]+=1
   shape=tuple(a[1:-5])
   if v not in refs:
    sid+=1;refs[v]=(sid,shape)
    row=dict(zip(fields,a))
    c.execute('insert into cube_vector values (?,?,?,?)',(p,v,coord,a[1]))
    vals=[a[1],*a[3:-11]];parts=coord.split('.');assert len(vals)==len(parts)==len(dims)
    for n,(code,value) in enumerate(zip(parts,vals),1):
     label,cls,_=mem[n,code];assert value in (label,label+' '+cls),(p,n,code,value,label,cls)
     c.execute('insert into cube_link values (?,?,?,?)',(p,v,n,code))
    c.execute('insert into occupation_series values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(sid,p,v,coord,a[1],a[2],a[3],row['occupation'],row['gender'],row.get('age_group'),row.get('work_type'),*a[-11:-7]))
   key,first=refs[v];assert first==shape
   stack.append((key,year,idx,x,x or None,flag,symbol,term,int(prec)))
   if len(stack)>=10000:c.executemany('insert into occupation_cell values(?,?,?,?,?,?,?,?,?)',stack);stack=[]
  c.executemany('insert into occupation_cell values(?,?,?,?,?,?,?,?,?)',stack)
  assert sum(counts.values())==expected
  c.execute('insert into occupation_release values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(p,r['sha256'],title,url,r['url'],r['bytes'],r['finished'],str(mod),start,end,national,expected,counts[''],counts['x'],counts['..'],due))
  print(p,len(refs),counts,flush=True)
 group={}
 for idx,p,occ,gender,dguid,u,scale in c.execute("""select series_id,product,occupation,gender,dguid,unit,scale from occupation_series where (product in ('14100408','14100409') and measure='Total employed, all hours') or (product='14100416' and measure='Employment')"""):
  g=group.setdefault((occ,gender,dguid,u,scale),{})
  assert p not in g;g[p]=idx
 for scope,g in group.items():
  if len(g)!=3:print('Unmatched scope',scope,g);continue
  ids=tuple(g[p] for p in ('14100408','14100409','14100416'))
  ys=[{y:(x,f) for y,x,f in c.execute('select year,token,status from occupation_cell where series_id=?',(key,))} for key in ids]
  assert ys[0].keys()==ys[1].keys()==ys[2].keys()
  for y in sorted(ys[0]):
   tokens=[a[y] for a in ys]
   status='Missing input' if not all(x[0] for x in tokens) else 'Equal' if len(set(tokens))==1 else 'Different'
   c.execute('insert into occupation_employment_check values (?,?,?,?,?)',(*ids,y,status))
 print(c.execute('select result,count(*) from occupation_employment_check group by result').fetchall())
 assert not c.execute('select type,name,sql from old.sqlite_master except select type,name,sql from main.sqlite_master').fetchall()
 for t in old:
  assert re.fullmatch('[A-Za-z0-9_]+',t)
  for a,b in (('old','main'),('main','old')):
   condition=" where product not in ("+','.join("'"+p+"'" for p in spec)+")" if t in append else ''
   assert not c.execute(f'select * from {a}."{t}" {condition} except select * from {b}."{t}" {condition} limit 1').fetchone(),t
  assert c.execute(f'select count(*) from old."{t}"').fetchone()==c.execute(f'select count(*) from main."{t}" {condition}').fetchone()
 assert not c.execute('pragma foreign_key_check').fetchall()
 c.commit();c.close();print(sha(dest),verify(ro(dest)))
if __name__=='__main__':build(Path(sys.argv[1]),Path(sys.argv[2]),*sys.argv[3:])
