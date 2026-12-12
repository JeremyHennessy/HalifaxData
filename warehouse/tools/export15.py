from capacity15 import *
from email.utils import parsedate_to_datetime
dist=Path(sys.argv[1] if len(sys.argv)>1 else 'site13/.sites-checkout/dist')
def save(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')))
db='capacity15.sqlite';d=json.load(open('catalogue14.json'));c=ro(db)
assert d['databaseSha256']==base15 and sha(db)=='0f892a8585d4b11db56b8f42e22ea3afde7997598308ecbe524fe5cc81f9faf7'
d['databaseSha256']=sha(db);d['validationRun']=49002216014
delta={k:[] for k in ('tables','columns','relationships','batches')}
def add(k,x):d[k].append(x);delta[k].append(x)

grain=dict(care_report='One captured annual report from Nova Scotia Health, including the review date and content hash.',care_indicator='One selected aggregate indicator and the population or reporting body to which it applies.',care_annual='One reported figure per indicator and fiscal year when selected. Missing records do not imply zero. See the qualifier and any warning.',care_check='One arithmetic comparison using a reported total and the corresponding components or prior-year figure.',site_inventory_v15='One registration at Site version 15. Earlier inventory tables preserve earlier acquisition states.')
definitions=dict(source_id='Persistent Site source identifier. The 2025–26 annual report retains its original guide entry.',previous_id='Matching version 14 entry. Empty for newly registered reports.',title='Display title of the report or registration.',url='Publisher page at capture. Content may change.',availability='Acquired requires size and SHA-256 agreement. The other states describe leads, text extracts or related material.',site_scope='Level of information accessible in this release.',digest='SHA-256 digest of the captured source bytes.',file_bytes='Size in bytes of the retained original.',captured='UTC retrieval timestamp.',checked_on='Date the source was reviewed.',review_due='Internal checkpoint for a new release or correction. No guarantee of a publisher update.',modified_header='HTTP Last-Modified response. May reflect the request time. It does not establish publication date.',fiscal_year='Reporting year ended in March. Some entries are snapshots or partial periods.',metric='Stable measure identifier within this series of annual reports.',label='Name of the quantity captured. Read with scope and units.',category='Subject area used to group measures.',unit='Native scale or counting unit. People, visits, procedures and days must remain separate.',scope='Geographic or institutional reporting scope. A provincial licence is distinct from employment.',interpretation='Interpretation specific to this measure, including possible overlap and limits on comparison.',fact_id='Identifier for the report year and indicator.',locator='One-based list element in the HTML document or paragraph within main, followed by a one-based position in whitespace-normalized text.',text_digest='SHA-256 of the whitespace-normalized source element, including its descendants.',token='Printed numeric part with thousands separators and decimal places. Read together with qualifier and unit.',value_decimal='Exact decimal text in the native unit. An approximate or bounded figure remains approximate or bounded.',qualifier='Marks a point-in-time count, bound, rounded value or partial period where applicable.',warning='Known discrepancy, scope concern or partial coverage. Blank means no extra warning for that row.',check_id='Year and comparison tested.',reported_id='Reported total or increase being tested.',first_id='First component, or the current year total in a change calculation.',second_id='Second component, or the previous year total in a change calculation.',third_id='Third component in the nursing recruitment total, if applicable.',formula='Arithmetic on the referenced facts. Historical totals may reflect different publication vintages.',reported='Published count or published change being checked.',calculated='Sum of listed components or subtraction of two published totals. Diagnostic only.',difference='Calculated less reported in the native counting unit. A nonzero result needs clarification.',outcome='Equal when both numbers agree exactly. Difference does not establish which input should be corrected.')
for t in names15:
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
  unit='CAD' if k.endswith('_cad') else {'reported':'See indicator','calculated':'See indicator','difference':'See indicator','file_bytes':'Bytes','value_decimal':'See unit','token':'See unit','entities':'Entities','pdf_pages':'Pages','fiscal_year':'Fiscal year','review_due':'Date','checked_on':'Date','captured':'Timestamp'}.get(k,'—')
  direct={'token':'Printed figure','modified_header':'Last-Modified'}.get(k)
  add('columns',dict(table=t,name=k,sqliteType=typ,primaryKeyOrder=key,notNullDeclared=bool(nn),definition=definitions[k],sourceField=direct,sourceType=('HTTP' if k=='modified_header' else 'HTML') if direct else None,definitionStatus='documented_normalized',links=[r for r in delta['relationships'] if r['fromTable']==t and k in r['fromColumns']],nulls=sum(r[i]==None for r in rows),blanks=sum(r[i]=='' for r in rows),unit=unit,mapping='Source inventory' if t.startswith('site') else 'Nova Scotia Health / '+t,defaultValue=default,uniqueKeys=[z for z in keys if k in z],grain=grain[t]))

proof=json.load(open('originals_index14.json'))
d['careCredit']='Nova Scotia Health annual reports, 2023–24 to 2025–26. Selected figures and independent calculations. No endorsement.'
for i,year in enumerate(years):
 y,source,title,url,h,sz,dt,mod,due=c.execute('select * from care_report where fiscal_year=?',(year,)).fetchone()
 proof[source]=['health15.zip',files[i]+'.html']
 count=c.execute('select count(*) from care_annual where fiscal_year=?',(year,)).fetchone()[0]
 m=dict(id=source,title=title,url=url,publisher='Nova Scotia Health',group='Healthcare & social outcomes',geography='Province',format='HTML',cadence='Annual',terms='Publisher copyright. The captured pages remain private.',attribution=d['careCredit'],scope='Selected organization-reported figures. Review each period and comparison warning before using a number.',table='care_annual',count=count,capturedAt=dt,sha256=h,bytes=sz,workflow='https://github.com/JeremyHennessy/HalifaxData/actions/runs/'+str(run15),commit=commit15,coverage=y,reviewedOn='2026-12-12',download=url,publisherRowsUpdatedAt=None,scheduledRefresh=False,countUnit='Reported figures',sourceURLs=[url],status='Source checked · see reconciliations',httpLastModified=mod,reviewDue=due,reviewMethod='Annual internal review. HTTP response time does not date the published results.',verifiedOn='2026-12-12',freshness='Dated release')
 x=dict(m,availability='Acquired',siteScope='Explore data',rowsVerified=count,recordUnit=m['countUnit'],checkedOn='2026-12-12',relatedCollections=[],status=dict(registered=True,acquired=True,normalized=True,published=True,monitored=False))
 if i==2:
  earlier=next(v for v in d['sources'] if v['id']==source)
  assert earlier['availability']=='Catalogue only' and earlier['url']==url
  x['relatedCollections']=earlier['relatedCollections']
  d['sources'][d['sources'].index(earlier)]=x
 else:d['sources'].append(x)
 d['collections'].append(m);add('batches',m)
d['receipt']=dict(sha256=sha(db),priorSite=base15,acquisitionRun=run15,artifact=16628109084,encryptedArtifactSha256='509312c229f10af1fd59a6c55f41562e0d69699d130431f4a3f8a0a7ace7a182',scope='Private Site warehouse. Research database remains separate.',priorTablesPreserved=103,indicators=45,reportedFigures=122,comparisons=8,matched=5,openDifferences=3,originalsVerified=54,integrity='ok',foreignKeyErrors=0)
delta['receipt']=d['receipt']
for k in ['tables','columns','relationships','batches','collections','sources']:print(k,len(d[k]))
save('capacity_dictionary.json',delta);save('catalogue15.json',d);save('originals_index15.json',proof);save(dist/'catalogue.json',d)
p=dist/'index.html';s=p.read_text();i=s.index('>',s.index('<script id="snapshot"'))+1;j=s.index('</script>',i);p.write_text(s[:i]+(dist/'catalogue.json').read_text().replace('<',r'\u003c')+s[j:])
