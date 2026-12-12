from checks12 import *
from paths12 import sourcepaths,tenderpaths
grains={
 'collection_registry':'One reviewed collection. Its count uses the named reporting unit, which can differ from SQL row counts.',
 'evidence_records':'One retained fiscal evidence entry. A reference can support several facts.',
 'fact_relationships':'One comparison between fiscal facts under the retained accounting conditions.',
 'fiscal_field_dictionary':'One field in the fiscal fact register. Apply the source basis and stage when comparing amounts.',
 'fiscal_metric_dictionary':'One fiscal measure. The same measure can occur in different periods and accounting perimeters.',
 'investigations':'One retained investigation of a fiscal question, including alternatives to the initial interpretation.',
 'normalized_field_dictionary':'One normalized column with a source descriptor. Resolve paths in their own collection and record context.',
 'observed_field_profiles':'One JSON path in one reviewed projection. Array members can contribute multiple occurrences per document.',
 'reported_symbols':'One symbol with its source-specific financial interpretation.',
 'retained_collection_documents':'One archived projection or shard. Its digest covers the exact stored bytes.',
 'source_registry':'One of the 143 historical source registrations. Check the current source directory for acquisition status.',
 'warehouse_metadata':'One key and value about the historical build and its evidence scope.',
 'care_operating_reconciliation':'One year and control group for nursing and residential care. Public results use dollars in millions. Private results use a percentage of revenue.',
 'growth_bridge':'One Nova Scotia demographic year from July 1 to June 30. The residual reconciles component growth to the change in July 1 population.',
 'nshealth_expense_change':'One NS Health component and comparison within the service or expense object classification. Both views cover the same spending.',
 'nshealth_expense_stress':'One illustrative NS Health scenario and fiscal year. Component growth compounds from March 2026 and each amount is rounded to the nearest dollar before addition.',
 'nshealth_model_contract':'One scope rule or assumption for the NS Health cost illustration. Service and staffing effects remain unknown.',
 'statcan_dimension_members':'One category in a release and dimension. Local member numbers can be reused in other products.',
 'statcan_metadata_notes':'One publisher note in the original archive. Match both file digest and note number.',
 'work_employment_link':'One annual employment comparison in thousands of people across usual hours, actual hours and labour statistics. A shared blank remains missing.',
 'investment_balance':'One year, release stage and measure. The comparison tests total tangible investment against the public and private ownership amounts.',
 'site_collection_link_v9':'One source and collection association recorded in version 9. Either an explicit reference or a URL match can establish this link.',
 'site_inventory_v9':'One of 180 source entries in the frozen version 9 snapshot. Later acquisitions appear in the current directory.',
 'survey_interval':'One estimated measure, population and year with its published 95% bounds. Missing estimates remain missing.',
 'order_line_review':'One clause of a Nova Scotia supplemental appropriation order. Authorization alone provides no evidence of spending.',
 'budget_line_comparison':'One appropriation clause compared with one expense line at one stage in Addendum Table 2.2. Equal amounts do not establish equivalent accounting treatment.',
 'provincial_followup_ref':'One explicitly identified recommendation number per organization and audit. A number can occur for multiple organizations.',
 'hrm_followup_item':'One historical Halifax recommendation from a 2024 audit covered in the October 2026 follow-up. Its precise status date is unknown.'}
for prefix,subject in [('work','work hours, pay or overtime'),('investment','capital or repair expenditure'),('survey','health survey'),('provincial','population or employment')]:
 for suffix,detail in [('series','series per publisher vector and product. Read the unit and magnitude together.'),('release','file per product. The reference period and the date of file modification have different meanings.'),('cell','observation per series and reference period. Preserve blank tokens and status flags.'),('note','note per product and note identifier. Apply limitations only in the original product context.'),('mapping','CSV column per product and ordinal position. Check the normalized table and data type in Publisher fields.')]:
  if prefix=='provincial' and suffix=='mapping':continue
  grains[prefix+'_'+suffix+('s' if prefix=='provincial' and suffix in ('cell','note') else '')]='One '+subject+' '+detail
specific={
 'growth_bridge.period':'Demographic year. For example, 2025/2026 spans July 1, 2025 to June 30, 2026.',
 'growth_bridge.residual':'Closing population minus opening population minus component growth. Fifty years have nonzero residuals. A calculated zero does not establish a reported value.',
 'care_operating_reconciliation.absolute_residual':'Absolute difference between computed and printed results. Use millions of dollars for public control and percentage points for private control.',
 'care_operating_reconciliation.wage_share_percent':'Wages and benefits divided by operating expense, multiplied by 100.',
 'nshealth_expense_stress.reference_envelope_cad':'Illustrative cost if both components grew 3% annually from the 2026 base. No funding approval is implied.',
 'nshealth_expense_change.comparison':'Basis for the 2026 comparison. The 2025 amount is the reclassified comparative and the budget uses the aligned presentation in Note 24.',
 'nshealth_expense_change.change_cad':'2026 recognized expense less the selected baseline, in nominal Canadian dollars. Positive values indicate higher cost.',
 'investment_balance.assessment':'Exact for zero difference. Absolute differences up to $0.15 million fall within the rounding tolerance. Larger differences require review.',
 'work_employment_link.matched_token':'Common source token across the three aligned employment series. The 15 shared blanks contain no published estimate.',
 'statcan_dimension_members.member_definitions':'Publisher definition references for this member. All entries in the retained legacy table are blank.',
 'site_inventory_v9.checked_on':'Halifax calendar date of the historical registry review. For current evidence consult the file capture and publisher modification dates.',
 'observed_field_profiles.semantic_status':'Structural review state captured at import. Verified mappings added later appear in the current dictionary under Paths.',
 'collection_registry.expected_sha256':'Digest of the retained projection file. A match verifies those bytes only.',
 'normalized_field_dictionary.source_path':'Publisher field or relative path in a retained source document. Resolve nested records against the full paths in the dictionary.'}
units={'wage_share_percent':'Percent','expense_millions':'Millions of CAD','revenue_millions':'Millions of CAD','wages_millions':'Millions of CAD','absolute_residual':'Millions of CAD or percentage points','rounding_bound':'Millions of CAD or percentage points','reported_result':'See result_unit','computed_result':'See result_unit','source_rows':'Rows','ns_cells':'Source cells','suppressed':'Source cells','missing':'Source cells','file_bytes':'Bytes','elapsed_years':'Years','csv_record':'Row number','column_i_dollars':'CAD, inferred','authorized_dollars':'CAD, inferred','amount_dollars':'CAD','column_i_minus_budget':'CAD, inferred','comparisons':'Budget lines'}
newdefs={
 'clause_id':'Order and letter key of the retained clause. Use it to retrieve the two original schedule tokens.',
 'order_id':'Identifier of the order that contains this clause.',
 'fiscal_year':'Fiscal year of the authorization. Keep each order in its own year.',
 'entity':'Appropriated entity as printed. The text alone cannot establish a permanent agency identity.',
 'order_date':'Date printed on the order. This may follow the end of the fiscal year.',
 'column_i_dollars':'Schedule column I as printed in dollars. Its accounting basis remains unresolved. Currency is inferred from context.',
 'authorized_dollars':'Additional amount authorized in column II. Currency is inferred from the order. No payment is established.',
 'match_rule':'Comparison of the line labels within the same fiscal year. Only case, whitespace and hyphens may differ.',
 'comparisons':'Count of comparable budget stages. Zero indicates that the expense table contains no corresponding label.',
 'clause_page':'PDF page in the order attachment containing the schedule row.',
 'order_url':'Official order attachment referenced in the preserved source.',
 'budget_id':'Identifier of the exact expense cell used from Table 2.2.',
 'stage':'Estimate, forecast or amended estimate as printed in the addendum. Each is a distinct comparison.',
 'budget_label':'Expense label printed in Table 2.2 of the addendum.',
 'amount_dollars':'Expense value converted from the published thousands of dollars using the recorded multiplier of 1,000.',
 'column_i_minus_budget':'Schedule column I less the corresponding budget amount after scaling. A positive value means column I is higher. This test cannot establish an overrun.',
 'budget_url':'Official budget addendum with the source page reference.',
 'audit_row':'Identifier of the organization and audit in the provincial follow-up table.',
 'rec_number':'Recommendation identifier as text. Preserve the difference between 1.1 and 1.10.',
 'group_name':'Separates the 2021–23 follow-up from the one additional 2024 recommendation shared by three organizations.',
 'historical_status':'Status reported in this historical review. Current implementation has not been assessed here.',
 'support_collection':'Retained evidence for the number. Four housing items and two ambulance items have explicit links to separate reviewed collections.',
 'support_page':'Page in the provincial follow-up report supporting the status. For ambulance entries this is the specific follow-up page.',
 'assurance_as_of':'Cutoff for the follow-up. Limited assurance applies to assessed completions. The auditor gave no assurance on incomplete items.',
 'report_date':'Publication date of the provincial follow-up report.',
 'source_url':'Official follow-up report cited by this retained collection.',
 'item_id':'Unique identifier for this Halifax audit and recommendation.',
 'collection_id':'Identifier of the reviewed Halifax follow-up source.',
 'audit_id':'Identifier of the original Halifax audit in the municipal review.',
 'audit_title':'Short title of the original Halifax audit.',
 'audit_month':'Year and month of the original audit.',
 'recommendation':'Number within the identified Halifax audit. Other audits reuse these numbers.',
 'report_month':'Month printed on the cover of the Halifax follow-up.',
 'status_as_of':'Date at which implementation was assessed. Left null because the report does not establish an exact observation date.',
 'printed_page':'Page number printed in the municipal report.',
 'pdf_page':'One-based PDF page including front matter.'}
def save(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')))
def generate(db='accountability12.sqlite'):
 d=json.load(open('catalogue11.json'))
 assert sha('catalogue11.json')=='d46675ae57799f5e278019686e3968510a10d368ecd572ed0c12f7aed84fcf4a'
 assert sha(db)=='0224edff80cf9e1d36ba6fb49ebe2a8eb52b862fa40e887c3fd7f01511518040'
 assert d['databaseSha256']==site
 c=connect(db);assert verify(c)==(90,873)
 check(c)
 delta=dict(columns=[],tables=[],relationships=[],fieldsReviewed=[],paths=[])
 d['databaseSha256']=sha(db)
 for x in d['columns']:
  if x['definitionStatus']!='technical_definition':continue
  t=x['table'];k=x['name'];key=t+'.'+k
  assert x['definition'].strip() and x['definition'].strip()!=k
  x['definition']=specific.get(key,x['definition']);x['grain']=grains[t]
  x['unit']=units.get(k,'Basis points' if k.endswith('_bp') else 'CAD' if k.endswith('_cad') else 'Millions of CAD' if k.endswith('_m') else x['unit'])
  if t=='work_employment_link' and k=='matched_token':x['unit']='Thousands of persons'
  x['definitionStatus']='documented_warehouse'
  if t.endswith('_series') or t.endswith('_cell') or t=='provincial_cells':
   hdr=list(c.execute('select product,publisher_field from cube_field where target_table=? and target_field=? order by product',(t,k)))
   if hdr:
    x['sourceField']=' / '.join(dict.fromkeys(h for p,h in hdr));x['sourceType']='CSV';x['productHeaders']=dict(hdr)
  delta['fieldsReviewed'].append(x)
 assert len(delta['fieldsReviewed'])==319
 for t in extra:
  ti=list(c.execute('pragma table_info('+t+')'));tx=list(c.execute('select * from '+t))
  keys=[[y[2] for y in c.execute('pragma index_info('+x[1]+')')] for x in c.execute('pragma index_list('+t+')') if x[2]]
  delta['tables'].append(dict(name=t,rows=len(tx),columns=len(ti),undefinedColumns=0,uniqueKeys=keys))
  refs=[]
  for fk,seq,other,left,right,*_ in c.execute('pragma foreign_key_list('+t+')'):
   assert seq==0
   right=right or next(r[1] for r in c.execute('pragma table_info('+other+')') if r[5])
   assert not c.execute(f'select * from {t} l left join {other} r on l.{left}=r.{right} where r.{right} is null limit 1').fetchone()
   refs.append(dict(fromTable=t,fromColumns=[left],toTable=other,toColumns=[right],kind='enforced_foreign_key',cardinality='One to one within matched subset' if [left] in keys else 'Many to one',unmatched=0,method='SQLite key and retained source record verification',note=grains[t]))
  delta['relationships'].extend(refs)
  for i,k,typ,nn,default,pk in ti:
   delta['columns'].append(dict(table=t,name=k,sqliteType=typ,primaryKeyOrder=pk,notNullDeclared=bool(nn),definition=newdefs[k],sourceField=None,sourceType='Reviewed projection',definitionStatus='documented_normalized',links=[r for r in refs if k in r['fromColumns']],nulls=sum(a[i] is None for a in tx),blanks=sum(a[i]=='' for a in tx),unit=units.get(k,'—'),mapping='Reviewed evidence / '+t,defaultValue=default,uniqueKeys=[kk for kk in keys if k in kk],grain=grains[t]))
 for k in ('columns','tables','relationships'):d[k].extend(delta[k])
 pro={ (a['collection'],a['path']):a for a in d['observedPaths']}
 for col,path,t,k,n in sourcepaths(c):
  x=pro[col,path];x['definitionStatus']='verified_field_mapping'
  x.setdefault('targets',[]).append(dict(table=t,column=k,rows=n))
 delta['paths']=[x for x in pro.values() if x.get('targets')];assert len(delta['paths'])==218
 more=tenderpaths(c);d['observedPaths'].extend(more);delta['paths'].extend(more)
 defined={(x['table'],x['name']):x for x in d['columns']}
 for x in delta['paths']:
  for t in x['targets']:
   v=defined[t['table'],t['column']];t['meaning']=v['definition']
   if v['table']=='hrm_followup_item':v['sourceField']=x['path']
 assert len(d['observedPaths'])==2049 and len(defined)==873
 d['receipt']=dict(sha256=sha(db),priorSite=site,priorTablesPreserved=86,integrity='ok',foreignKeyErrors=0,originalsVerified=42,statisticalFiles=37,sqlKeys=sum(x['kind']=='enforced_foreign_key' for x in d['relationships']),tables=len(d['tables']),columns=len(d['columns']),checkedPaths=229,verifiedJsonValues=447248,scope='Retained projections. No new source credit. Separate private research database not modified.')
 delta['receipt']=d['receipt']
 save('catalogue12.json',d);save('fiscal_dictionary12.json',delta)
 print(d['receipt'],len(d['relationships']),sha('catalogue12.json'))
if __name__=='__main__':generate()
