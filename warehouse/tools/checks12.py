from fiscal12 import *
def check(c):
 docs12=docs(c)
 profiles=collections.defaultdict(collections.Counter);sizes=collections.Counter()
 def walk(k,p,x):
  kind={type(None):'null',int:'number',float:'number',bool:'boolean',str:'string',dict:'object',list:'array'}[type(x)]
  profiles[k,p][kind]+=1
  if isinstance(x,dict):
   for f,y in x.items():walk(k,p+'.'+f,y)
  elif isinstance(x,list):
   sizes[k,p]+=len(x)
   for y in x:walk(k,p+'[]',y)
 for key,doc in docs12.items():walk(key,'$',doc)
 loaded={(k,p):(json.loads(t),n,e) for k,p,t,n,e in c.execute("select collection_id,json_path,observed_types_json,present_count,element_count from observed_field_profiles")}
 for pair,(types,count,els) in loaded.items():
  q=profiles[pair];assert types==q and count==sum(q.values()) and els==sizes.get(pair),(pair,types,q,count,els,sizes.get(pair))
 print('Reproduced JSON profiles',len(loaded),'computed',len(profiles))
 for k in ['work','investment','survey']:
  assert not c.execute(f'select product,position,publisher_field,target_field from {k}_mapping except select product,position,publisher_field,target_field from cube_field').fetchall()
  for pid,num,sup,start,end in c.execute(f'select product,ns_cells,suppressed,first_year,last_year from {k}_release'):
   assert (num,sup,start,end)==c.execute(f"select count(*),sum(status='x'),min(year),max(year) from {k}_series join {k}_cell using(series_id) where product=?",(pid,)).fetchone()
 for p,n,b in c.execute('select product,ns_cells,missing from provincial_release'):
  assert (n,b)==c.execute('select count(*),sum(value_decimal is null) from provincial_cells join provincial_series using(series_id) where product=?',(p,)).fetchone()
 for p,n,b in c.execute('select product,ns_cells,missing from survey_release'):
  assert (n,b)==c.execute('select count(*),sum(value_decimal is null) from survey_cell join survey_series using(series_id) where product=?',(p,)).fetchone()
 for y,op,cl,b,d,i,e,t,m,s,r in c.execute('select period,opening,closing,births,deaths,immigrants,net_emigration,net_temporary,net_interprovincial,component_sum,residual from growth_bridge'):
  assert b-d+i-e+t+m==s and cl-op-s==r
 for row in c.execute('select * from care_operating_reconciliation'):
  rev,cost,wages,reported=map(D,row[7:11]);out,share,error,bound=map(D,row[12:])
  calc=rev-cost if row[2]=='public control' else (rev-cost)/rev*100
  assert abs(out-calc)<D('1e-22') and abs(wages/cost*100-share)<D('1e-22') and abs(out-reported)==error and error<=bound,row
 facts={x:int(v)*int(m) for x,v,m in c.execute('select id,raw_value,multiplier from health_expense_cells')}
 for b,a,x,y,diff in c.execute('select base_fact_id,actual_fact_id,base_cad,actual_cad,change_cad from nshealth_expense_change'):
  assert (facts[b],facts[a],y-x)==(x,y,diff)
 for _,end,fc,ft,cb,ob,n,s,o,total,ref,diff in c.execute('select * from nshealth_expense_stress'):
  a=facts[fc];b=facts[ft]-a
  def grow(base,bp):return (D(base)*(1+D(bp)/10000)**n).quantize(D(1),rounding=ROUND_HALF_UP)
  assert int(end[:4])==2026+n and s==grow(a,cb) and o==grow(b,ob) and s+o==total and ref==grow(a,300)+grow(b,300) and total-ref==diff
 for i in c.execute('select total_m,public_m,private_m,residual_m,assessment from investment_balance'):
  x,y,z,d=map(D,i[:4]);assert x-y-z==d and i[4]==('Exact' if not d else 'Within rounding bound' if abs(d)<=D('0.15') else 'Review required')
 for t,query,n in [('employment',"select matched_token,u.token,a.token,p.token from work_employment_link l join work_cell u on l.usual_id=u.series_id and l.year=u.year join work_cell a on l.actual_id=a.series_id and l.year=a.year join provincial_cells p on l.employment_id=p.series_id and l.period=p.period",1755),('confidence intervals',"select availability,e.value_decimal,l.value_decimal,h.value_decimal from survey_interval s join survey_cell e on s.estimate_id=e.series_id and e.year=s.year join survey_cell l on s.lower_id=l.series_id and l.year=s.year join survey_cell h on s.upper_id=h.series_id and h.year=s.year",9840)]:
  records=list(c.execute(query));assert len(records)==n
  for a,b,d,f in records:
   if t=='employment':assert a==b==d==f
   elif a=='Complete':assert D(d)<=D(b)<=D(f)
   else:assert a=='No estimate' and b is None
 print('Verified mapped headers, coverage, 55 population equations, 21 care checks, 38 NS Health changes, 27 sensitivities, 120 capital checks, 1755 employment matches, 9840 survey intervals')
 for oid,j,n in c.execute('select order_id,reported_supplemental_total,fiscal_year from appropriation_orders'):
  assert int(j)==c.execute('select sum(authorized_dollars) from order_line_review where order_id=? and fiscal_year=?',(oid,n)).fetchone()[0]
 assert not c.execute('select clause_id from order_line_review left join budget_line_comparison using(clause_id) group by clause_id having count(budget_id)<>comparisons').fetchall()
 for a,b,name,label,year,yr,x,y,val,m,delta,amt,s,t in c.execute('select r.clause_id,b.id,r.entity,b.label,r.fiscal_year,b.fiscal_year,r.column_i_dollars,r.authorized_dollars,b.raw_value,b.multiplier,q.column_i_minus_budget,q.amount_dollars,q.stage,b.stage from order_line_review r join budget_line_comparison q using(clause_id) join budget_cells b on q.budget_id=b.id'):
  assert (name==label or (name,label)==('Seniors and Long Term Care','Seniors and Long-term Care')) and year==yr and x-int(val)*m==delta and int(val)*m==amt and s==t
 allstages=c.execute('select stage,count(*),sum(column_i_minus_budget=0) from budget_line_comparison group by 1 order by 1').fetchall()
 assert [(n,s) for _,n,s in allstages]==[(10,10),(11,2),(11,4)]
 print('Order comparison pairs and equal values',allstages)
 for year,total,done in [(2021,26,26),(2022,57,48),(2023,32,22)]:
  assert c.execute('select sum(reportedTotal),sum(reportedCompleted) from provincial_audit_status where auditYear=?',(year,)).fetchone()==(total,done)
  assert c.execute("select count(*) from provincial_followup_ref join provincial_audit_status on audit_row=id where auditYear=? and historical_status='Completed'",(year,)).fetchone()==(done,)
 assert c.execute("select count(*), count(distinct rec_number) from provincial_followup_ref where group_name='Shared 2024'").fetchone()==(3,1)
 assert c.execute("select count(*),sum(historical_status='Completed'),count(status_as_of) from hrm_followup_item").fetchone()==(32,14,0)
 assert c.execute("select count(*) from provincial_followup_ref where support_collection='ambulance'").fetchone()==(2,)
 assert c.execute("select count(*) from provincial_followup_ref where support_collection='housing-audit'").fetchone()==(4,)
 print('Audit cohorts and separate HRM totals passed')
if __name__=='__main__':
 c=connect(sys.argv[1]);print(verify(c));check(c)
