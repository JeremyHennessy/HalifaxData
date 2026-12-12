from recruitment16 import *
from email.utils import parsedate_to_datetime
dist=Path(sys.argv[1] if len(sys.argv)>1 else 'site13/.sites-checkout/dist')
def save(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')))
db='recruit16.sqlite';d=json.load(open('catalogue15.json'));c=ro(db)
assert d['databaseSha256']==base16 and sha(db)=='a7543fd608335af3cb382479ba9a0ebfd1e9b3120bbc913556d0625b848d0639'
d['databaseSha256']=sha(db);d['validationRun']=49003138030
delta={k:[] for k in ('tables','columns','relationships','batches')}
def add(k,x):d[k].append(x);delta[k].append(x)


grain=dict(recruit_source='One verified original containing dedicated physician recruitment figures.',recruit_zone='One printed row per fiscal year. Provincial totals overlap their geographic components. IWK appears separately only in 2025–26.',recruit_release='One dated announcement for 2024–25. The IWK count is a subset of specialists.',recruit_reconciliation='One fiscal year of physician recruitment compared with annual report evidence and the sum of the geographic rows.',site_inventory_v16='One registration at Site version 16. A verified landing page cannot establish acquisition of every document linked from it.')
definitions=dict(source_id='Persistent registry identifier for the captured page or research lead.',previous_id='Related entry in the preceding Site inventory. Null for new references.',title='Descriptive name of the capture or registration.',url='Publisher page at the time of acquisition.',availability='Acquired requires the original file to match its stored hash and size. A related collection is supporting evidence only.',site_scope='Scope of the information available for this registration on the Site.',digest='SHA-256 of the retained bytes.',file_bytes='Length of the captured file.',captured='UTC timestamp when the page was retrieved.',checked_on='Review date independent of report period.',review_due='Planned internal review date. Does not predict release timing.',fiscal_year='Recruitment period ending in March of the second year.',row_id='Stable combination of the stated year and geographic or total label.',zone='Zone, separate IWK row or provincial grand total, exactly as presented.',family='Family medicine starts as stated in the referenced row. The reconciliation table uses the provincial grand total.',specialists='Specialist starts in the stated reporting scope.',starts='Gross physician starts. Includes family medicine and specialists. This differs from the change in the workforce.',locator='One-based HTML table and row including the header, or paragraph number in main content.',scope_note='How IWK is represented for the selected reporting year.',net_gain='Reported net increase in physicians after departures. This differs from the total number of new arrivals.',iwk_specialists='Specialist starts at IWK already included in the provincial total. No zone assignment is inferred.',zone_total_id='Published provincial total on the accountability page.',announcement_id='Supporting original announcement, where retained.',annual_check_id='Original independent check on the general annual report. Retained even when the components disagree.',annual_family='Family doctor count as printed in the general annual report. May disagree with the specific recruitment sources.',annual_net_id='Net gain taken from the general annual report when a dedicated announcement was unavailable.',zone_family_sum='Sum of family medicine starts across all rows other than the grand total.',zone_specialist_sum='Sum of specialists across all rows other than the grand total.',zone_starts_sum='Sum of the printed local and separate IWK starts, excluding the grand total.',zone_gap='Sum of local rows less the provincial grand total in people. An unexplained gap must not be allocated to a zone.',assessment='Evidence supporting the chosen breakdown and remaining limitations.')
for t in names16:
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
  unit='Physicians' if k in ('family','specialists','starts','net_gain','iwk_specialists','annual_family','zone_family_sum','zone_specialist_sum','zone_starts_sum','zone_gap') else {'reported':'See indicator','calculated':'See indicator','difference':'See indicator','file_bytes':'Bytes','value_decimal':'See unit','token':'See unit','entities':'Entities','pdf_pages':'Pages','fiscal_year':'Fiscal year','review_due':'Date','checked_on':'Date','captured':'Timestamp'}.get(k,'—')
  direct={'zone':'Zone','family':'Family Medicine','specialists':'Specialists','starts':'Grand Total'}.get(k) if t=='recruit_zone' else None
  add('columns',dict(table=t,name=k,sqliteType=typ,primaryKeyOrder=key,notNullDeclared=bool(nn),definition=definitions[k],sourceField=direct,sourceType=('HTTP' if k=='modified_header' else 'HTML') if direct else None,definitionStatus='documented_normalized',links=[r for r in delta['relationships'] if r['fromTable']==t and k in r['fromColumns']],nulls=sum(r[i]==None for r in rows),blanks=sum(r[i]=='' for r in rows),unit=unit,mapping='Source inventory' if t.startswith('site') else 'Nova Scotia Health / '+t,defaultValue=default,uniqueKeys=[z for z in keys if k in z],grain=grain[t]))


proof=json.load(open('originals_index15.json'))
d['recruitCredit']='Nova Scotia Health recruitment reporting and 2024–25 announcement. Independent comparison with the general annual reports. No endorsement.'
for k,sid,title,url,r,tree in bundle():
 proof[sid]=['recruitment16.zip',k+'.html']
 zones=k=='zones';table='recruit_zone' if zones else 'recruit_release';count=11 if zones else 1
 due=c.execute('select review_due from recruit_source where source_id=?',(sid,)).fetchone()[0]
 m=dict(id=sid,title=title,url=url,publisher='Nova Scotia Health',group='Healthcare & social outcomes',geography='Province',format='HTML',cadence='Annual' if zones else 'Announcement',terms='Publisher copyright. The captured pages remain private.',attribution=d['recruitCredit'],scope='Only the two recruitment tables are normalized. Linked files are separate.' if zones else '2024–25 recruitment announcement. IWK specialists are included in the provincial total.',table=table,count=count,capturedAt=r['finished'],sha256=r['sha256'],bytes=r['bytes'],workflow='https://github.com/JeremyHennessy/HalifaxData/actions/runs/'+str(run16),commit=commit16,coverage='2024–25 to 2025–26' if zones else '2024–25',reviewedOn='2026-12-12',download=url,publisherRowsUpdatedAt=None,scheduledRefresh=False,countUnit='Table rows' if zones else 'Announcement',sourceURLs=[url],status='Verified capture · see reconciliation',httpLastModified=r['modified'],reviewDue=due,reviewMethod='Internal review of the dated capture. HTTP metadata is separate from publication.',verifiedOn='2026-12-12',freshness='Dated release')
 x=dict(m,availability='Acquired',siteScope='Explore data',rowsVerified=count,recordUnit=m['countUnit'],checkedOn='2026-12-12',relatedCollections=[],status=dict(registered=True,acquired=True,normalized=True,published=True,monitored=False))
 if zones:
  earlier=next(a for a in d['sources'] if a['id']==sid)
  assert earlier['availability']=='Catalogue only' and earlier['url']==url
  d['sources'][d['sources'].index(earlier)]=x
 else:d['sources'].append(x)
 d['collections'].append(m);add('batches',m)
lead=next(a for a in d['sources'] if a['id']=='guide-103')
lead.update(availability='Related collection',siteScope='Collection links only',relatedCollections=['guide-099','nsh-recruitment-release-2025'],limitations=['The recruitment tables and announcement are available. The separately linked annual recruitment PDFs have not been ingested.'])
d['receipt']=dict(sha256=sha(db),priorSite=base16,acquisitionRun=run16,artifact=16629281049,encryptedArtifactSha256='5f3365b6a4f17788b083a30a17a634652e95deb0e950c89391aefb2fe2f0c5a6',scope='Private Site warehouse. Research database remains separate.',priorTablesPreserved=108,annualReports=3,zoneRowsIncludingTotals=11,yearsCompared=2,zoneGap2024=2,zoneGap2025=0,unavailable='Separate 2025–26 physician portal announcement. No HTTP status. No retry.',originalsVerified=56,integrity='ok',foreignKeyErrors=0)
delta['receipt']=d['receipt']
for k in ['tables','columns','relationships','batches','collections','sources']:print(k,len(d[k]))
save('recruitment_dictionary.json',delta);save('catalogue16.json',d);save('originals_index16.json',proof);save(dist/'catalogue.json',d)
p=dist/'index.html';s=p.read_text();i=s.index('>',s.index('<script id="snapshot"'))+1;j=s.index('</script>',i);p.write_text(s[:i]+(dist/'catalogue.json').read_text().replace('<',r'\u003c')+s[j:])
