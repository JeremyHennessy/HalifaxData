"""Private read-only March 2026 fiscal-plan bridge; no publication or source access.
Run: python plan_bridge.py SITE_V17.zip output.json
Requires Python standard library and pdftotext. No new publisher request.
"""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path
import hashlib, io, json, re, sqlite3, subprocess, sys, tempfile, zipfile

ARCHIVE='80acf43a5a50a91ca8a07c325a818b483e90fd47037acfe8e984553a850c75ae'
DB='f0088ad1b8c0321545f6f3051f1f3f309155e81b754ef2636bc34206cb85a477'
PDF='70062dc21b08f9d30e7c4d474a0c3a21c925be197b7731c6ed8a3ffb43f23747'
YEARS=('2026-27','2027-28','2028-29','2029-30')
# Exact original row labels, with their ending text in Poppler's wrapped lines.
FIELDS={6:('ordinary_revenue','Ordinary Revenues'),7:('recoveries','Ordinary Recoveries'),9:('enterprise_income','Business Enterprises'),10:('revenue','Total Revenues'),12:('department_expense','Departmental Expenses'),13:('tax_credits','Refundable Tax Credits'),14:('pension_adjustment','Pension Valuation Adjustment'),15:('debt_service','Debt Servicing Costs'),16:('expense','Total Expenses'),19:('consolidation','Adjustments'),20:('balance_before','Provincial Surplus (Deficit) - Before Contingency'),21:('debt_before','Net Debt - Before Contingency'),22:('gdp','Nominal GDP'),23:('ratio_before','Net Debt-to-GDP Ratio - Before Contingency'),24:('contingency','Contingency'),25:('balance_after','Provincial Surplus (Deficit) - After Contingency'),26:('debt_after','Net Debt - After Contingency'),27:('ratio_after','Net Debt-to-GDP Ratio - After Contingency')}
TOKEN=re.compile(r'\(?[\d,]+(?:\.\d+)?%?\)?|(?<!\S)-(?!\S)')

def require(ok,reason):
    if not ok: raise ValueError(reason)

def sha(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def decimal(token):
    require(bool(re.fullmatch(r'(?:\([\d,]+(?:\.\d+)?\)|[\d,]+(?:\.\d+)?%?)',token)),f'Invalid token {token}')
    if token.startswith('('):return -Decimal(token[1:-1].replace(',',''))
    return Decimal(token.rstrip('%').replace(',',''))

def load(archive):
    require(sha(archive)==ARCHIVE,'Unexpected Site archive identity')
    with tempfile.TemporaryDirectory() as tmp,zipfile.ZipFile(archive) as z:
        root=Path(tmp)
        db=root/'fields17.sqlite'; pdf=root/'addendum.pdf'
        with z.open('fields17.sqlite') as f,db.open('wb') as out:
            import shutil; shutil.copyfileobj(f,out)
        with zipfile.ZipFile(io.BytesIO(z.read('treasury.zip'))) as orig:
            pdf.write_bytes(orig.read('addendum.pdf'))
        require(sha(db)==DB and sha(pdf)==PDF,'Source member identity mismatch')
        txt=subprocess.check_output(['pdftotext','-f','7','-l','7','-layout',str(pdf),'-'],text=True)
        require(all(y in txt for y in YEARS) and '($ millions)' in txt and 'Table 3.2' in txt,'Source page or unit mismatch')
        source={}
        for line,(key,label) in FIELDS.items():
            hits=[s.strip()[len(label):] for s in txt.splitlines() if s.strip().startswith(label+' ')]
            require(len(hits)==1,f'Nonunique PDF row {key}')
            tokens=TOKEN.findall(hits[0]);require(len(tokens)==6,f'Unexpected PDF columns {key}')
            source[line]=tokens[2:]
        c=sqlite3.connect(f'file:{db}?mode=ro',uri=True);c.row_factory=sqlite3.Row
        require(c.execute('pragma quick_check').fetchall()[0][0]=='ok','SQLite integrity failed')
        rows=c.execute('''SELECT l.source_line,l.label,l.document,l.pdf_page,l.schedule,l.url,v.* FROM treasury_value v JOIN treasury_line l USING(line_id) WHERE l.document='addendum' AND l.pdf_page=7 AND v.fiscal_year IN (?,?,?,?) ORDER BY l.source_line,v.fiscal_year''',YEARS).fetchall()
        require(len(rows)==72,'Unexpected plan row count')
        result={y:{} for y in YEARS};refs={y:{} for y in YEARS}
        for r in rows:
            line=r['source_line'];year=r['fiscal_year'];key=FIELDS[line][0]
            require(key not in result[year] and r['token']==source[line][YEARS.index(year)],'Normalized cell differs from PDF or duplicates key')
            require(r['stage']==('Amended estimate' if year==YEARS[0] else 'Plan projection') and r['schedule']=='3.2 · Fiscal plan','Vintage mismatch')
            val=decimal(r['token']);require(val==Decimal(r['value_decimal']),'Normalized decimal mismatch')
            if key.startswith('ratio'):
                require(r['unit']=='Percent' and r['amount_cad'] is None,'Ratio unit mismatch');result[year][key]=int(val*10) # tenths of percentage points
            else:
                require(r['unit']=='CAD millions' and r['amount_cad']==int(val*1000000),'Money unit mismatch');result[year][key]=r['amount_cad']
            refs[year][key]={'cell_id':r['cell_id'],'pdf_page':r['pdf_page'],'source_line':line,'token':r['token'],'unit':r['unit']}
        require(all(set(v)=={a[0] for a in FIELDS.values()} for v in result.values()),'Incomplete plan')
        require(sha(db)==DB and sha(pdf)==PDF,'Parent changed')
        c.close()
    return result,refs

def ratio(debt,gdp):
    return int((Decimal(debt)*1000/Decimal(gdp)).quantize(Decimal(1),rounding=ROUND_HALF_UP))

def checks(plan):
    result={}
    for year,v in plan.items():
        a={
          'revenue_component_residual_cad':v['revenue']-v['ordinary_revenue']-v['recoveries']-v['enterprise_income'],
          'expense_component_residual_cad':v['expense']-v['department_expense']-v['tax_credits']-v['pension_adjustment']-v['debt_service'],
          'before_contingency_balance_residual_cad':v['balance_before']-(v['revenue']-v['expense']+v['consolidation']),
          'after_contingency_balance_residual_cad':v['balance_after']-v['balance_before']-v['contingency'],
          'before_ratio_residual_tenths_pp':v['ratio_before']-ratio(v['debt_before'],v['gdp']),
          'after_ratio_residual_tenths_pp':v['ratio_after']-ratio(v['debt_after'],v['gdp'])}
        # Rows shown to one decimal million: independent rounding can yield residuals.
        require(all(abs(x)<=200000 for k,x in a.items() if k.endswith('_cad')) and all(abs(x)<=1 for k,x in a.items() if k.endswith('_pp')),'Unexpected published-plan residual')
        result[year]=a
    return result

def scenario(plan, changes):
    """Amounts in whole CAD, incremental to plan, not program-specific recommendations.
    Positive revenue_gain improves balance. Positive expenses worsen it. All non-deficit
    movement and GDP held at published path; incremental balance fully affects net debt.
    No automatic compounding/borrowing-rate, tax feedback, savings, or service claims.
    """
    require(set(changes)==set(YEARS[1:]),'Three future years required')
    output=[];previous=plan[YEARS[0]]['debt_after'];adjustment=0
    for i,year in enumerate(YEARS[1:],1):
        v=plan[year];baseprev=plan[YEARS[i-1]]['debt_after'];a=changes[year]
        require(set(a)=={'revenue_gain','expense_increase','implementation_cost'},'Invalid scenario fields')
        require(all(type(n) is int and abs(n)<=10_000_000_000 for n in a.values()) and a['implementation_cost']>=0,'Invalid signed scenario amounts')
        net=a['revenue_gain']-a['expense_increase']-a['implementation_cost'];balance=v['balance_after']+net
        # D_t = D_(t-1) - balance_t + residual_t. Residual is arithmetic, not causal explanation.
        residual=v['debt_after']-baseprev+v['balance_after'];debt=previous-balance+residual
        adjustment-=net
        require(debt>=0,'Scenario leaves supported nonnegative net-debt domain')
        require(debt==v['debt_after']+adjustment,'Debt bridge does not balance')
        output.append({'fiscal_year':year,'published_plan_balance_cad':v['balance_after'],'published_plan_net_debt_cad':v['debt_after'],'plan_non_deficit_stock_flow_residual_cad':residual,'incremental_inputs_cad':a,'conditional_balance_cad':balance,'conditional_net_debt_cad':debt,'conditional_debt_to_gdp_tenths_pp':ratio(debt,v['gdp']),'incremental_net_debt_cad':adjustment})
        previous=debt
    return output

def build(archive):
    plan,refs=load(archive);audit=checks(plan)
    def uniform(rev,exp,once=0):return {y:{'revenue_gain':rev,'expense_increase':exp,'implementation_cost':once if i==0 else 0} for i,y in enumerate(YEARS[1:])}
    fixtures={'published_plan_no_change':uniform(0,0),'illustrative_fiscal_pressure':uniform(-100000000,150000000),'illustrative_revenue_expense_offset':uniform(100000000,-100000000,25000000),'illustrative_balance_threshold':{y:{'revenue_gain':-plan[y]['balance_after'],'expense_increase':0,'implementation_cost':0} for y in YEARS[1:]}}
    results={k:scenario(plan,v) for k,v in fixtures.items()}
    # Independent cumulative signed-change oracle and rational ratio rounding.
    checks_n=0
    for k,rs in results.items():
        net=0
        for row in rs:
            y=row['fiscal_year'];a=fixtures[k][y];net+=a['revenue_gain']-a['expense_increase']-a['implementation_cost']
            require(row['conditional_net_debt_cad']==plan[y]['debt_after']-net,'Independent debt delta mismatch')
            f=Fraction(row['conditional_net_debt_cad']*1000,plan[y]['gdp']); require(row['conditional_debt_to_gdp_tenths_pp']==(2*f.numerator+f.denominator)//(2*f.denominator),'Independent ratio mismatch'); checks_n+=2
    # Stress malformed scenarios and validate zero scenario exactly matches all published debt/balance values.
    require(all(r['conditional_net_debt_cad']==r['published_plan_net_debt_cad'] and r['conditional_balance_cad']==r['published_plan_balance_cad'] for r in results['published_plan_no_change']),'Plan not reproduced')
    bad=[]
    import copy
    for mutation in ['missing_year','extra_key','negative_implementation','float','bool','oversize','negative_net_debt']:
        d=uniform(0,0);x=d[YEARS[1]]
        if mutation=='missing_year': del d[YEARS[1]]
        elif mutation=='extra_key':x['unused']=0
        elif mutation=='negative_implementation':x['implementation_cost']=-1
        elif mutation=='float':x['revenue_gain']=0.0
        elif mutation=='bool':x['expense_increase']=False
        elif mutation=='oversize':x['revenue_gain']=10_000_000_001
        elif mutation=='negative_net_debt':d=uniform(10_000_000_000,-10_000_000_000)
        try:scenario(plan,d)
        except ValueError:bad.append(mutation)
        else:raise ValueError('Malformed scenario accepted')
    return {'classification':'private_historical_plan_and_conditional_sensitivity_not_forecast','source_archive_sha256':ARCHIVE,'source_database_sha256':DB,'source_pdf_sha256':PDF,'source_page':7,'source_table':'3.2','source_vintage':'March addendum 2026-27; not latest in-year forecast','source_title_discrepancy':'Printed title says projections 2025-26 to 2028-29; actual column headers include 2029-30. Use column headers.','source_cells_verified':72,'published_plan':plan,'source_cells':refs,'published_rounding_residuals':audit,'scenarios':results,'independent_checks':checks_n,'invalid_cases_rejected':bad,'new_publisher_requests':0,'publication_authorized':False,'private_parent_mutated':False,'limitations':['Baseline values rounded to displayed precision; retain residuals, never force balancing.','Non-deficit stock-flow residual is unexplained arithmetic, not an estimate of capital spending or other identified causes.','Scenario net debt assumes every incremental balance change flows into net debt and all other movements and GDP unchanged. No endogenous interest, growth, service or behavioural response.','No policy feasibility, actual spending, latest forecast, audited ledger admission, service protection or realized savings established.','This Site database is not the separate 242-table private research parent.']}

if __name__=='__main__':
    require(len(sys.argv)==3,'Usage: plan_bridge.py SITE_V17.zip output.json')
    Path(sys.argv[2]).write_text(json.dumps(build(sys.argv[1]),sort_keys=True,indent=2)+'\n')
