// Offline historical budget balance attribution. Run with Node: node fiscal-variance-20261215.mjs records.json publication-review.json
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
export function fiscalVariance(bundle,review){
 const need=(v,m)=>{if(!v)throw Error(m)};
 need(review.status==="accepted"&&review.bundleSha256==="549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07"&&bundle.sourcePdfSha256===review.sourcePdfSha256&&bundle.sourcePdfSha256==="70062dc21b08f9d30e7c4d474a0c3a21c925be197b7731c6ed8a3ffb43f23747"&&bundle.schemaVersion==="budget-addendum-tables-v1","Source scope mismatch");
 const labels=["Ordinary Revenues","Ordinary Recoveries","Net Income from Government Business Enterprises","Total Revenues","Departmental Expenses","Refundable Tax Credits","Pension Valuation Adjustment","Debt Servicing Costs","Total Expenses","Consolidation and Accounting Adjustments","Provincial Surplus (Deficit) - Before Contingency","Contingency","Provincial Surplus (Deficit) - After Contingency"];
 const cols=[["2025-26","estimate_as_presented_in_addendum"],["2025-26","forecast_as_presented_in_addendum"],["2026-27","amended_estimate"]];
 const used=new Set();
 function read(table,section,label,i){
  const matches=bundle.records.filter(x=>x.table===table&&x.section===section&&x.label===label&&x.provenance?.columnIndex===i);
  need(matches.length===1,"Missing or duplicate cell");
  const x=matches[0];
  need(typeof x.id==="string"&&!used.has(x.id)&&x.fiscalYearLabel===cols[i][0]&&x.stage===cols[i][1]&&x.currency==="CAD"&&x.unit==="CAD_thousands"&&x.multiplier===1000&&x.financialBasis==="budget_presentation_including_non_cash_adjustments"&&x.reportingPerimeter==="GRF presentation with separate consolidation/accounting adjustment; surplus rows include that adjustment"&&x.paymentEvidence===false&&x.latestForecastClaim===false&&x.provenance.sourcePdfSha256===bundle.sourcePdfSha256&&x.provenance.pdfPage===(table==="2.1"?2:3)&&typeof x.sourceLocator==="string","Cell scope mismatch");
  used.add(x.id);let value=null;
  if(x.presence==="source_dash")need(x.rawValue===null&&x.rawToken==="---"&&label==="Contingency","Unexpected dash");
  else {need(x.presence==="present"&&typeof x.rawValue==="string"&&/^-?\d+$/.test(x.rawValue)&&Number.isSafeInteger(Number(x.rawValue))&&Math.abs(Number(x.rawValue))<=100000000&&typeof x.rawToken==="string","Invalid value");let t=x.rawToken.replaceAll(",","");if(t.startsWith("(")&&t.endsWith(")"))t="-"+t.slice(1,-1);need(t===x.rawValue,"Token mismatch");value=Number(x.rawValue)}
  return {id:x.id,value,token:x.rawToken,locator:x.sourceLocator};
 }
 const stages=cols.map(([year,stage],i)=>{
  const cells=labels.map((l,j)=>read("2.1",j<4?"Revenues":"Expenses",l,i)),v=cells.map(x=>x.value);
  const dup=labels.map((l,j)=>[3,8,9,10,11,12].includes(j)?read("2.2","summary",l,i):null);
  need(dup.every((x,j)=>x===null||(x.value===v[j]&&x.token===cells[j].token)),"Duplicate summary differs");
  need(v.slice(0,3).reduce((s,x)=>s+x,0)===v[3]&&v.slice(4,8).reduce((s,x)=>s+x,0)===v[8]&&v[3]-v[8]+v[9]===v[10],"Fiscal identity does not reconcile");
  const impliedContingencyEffect=v[12]-v[10];need(v[11]===null||v[11]===impliedContingencyEffect,"Contingency differs");
  return {year,stage,cells:Object.fromEntries(labels.map((l,j)=>[l,cells[j]])),duplicateCells:dup.filter(Boolean),before:v[10],after:v[12],reportedContingency:v[11],impliedContingencyEffect};
 });
 function compare(a,b,scope){
  const x=stages[a],y=stages[b];let effects=labels.slice(0,3).map(l=>({label:l,effect:y.cells[l].value-x.cells[l].value})).concat(labels.slice(4,8).map(l=>({label:l,effect:x.cells[l].value-y.cells[l].value})),[{label:labels[9],effect:y.cells[labels[9]].value-x.cells[labels[9]].value}]);
  const before=y.before-x.before,after=y.after-x.after,contingency=y.impliedContingencyEffect-x.impliedContingencyEffect;
  need(effects.reduce((s,e)=>s+e.effect,0)===before&&before+contingency===after,"Variance bridge does not reconcile");
  return {scope,from:a,to:b,effects,before,after,contingencyEffectDifference:contingency,reportedContingencyDifference:x.reportedContingency===null||y.reportedContingency===null?null:y.reportedContingency-x.reportedContingency};
 }
 return {classification:"historical_same_document_budget_variance_not_actuals",unit:"CAD_thousands",sourcePdfSha256:bundle.sourcePdfSha256,sourceReviewId:review.evidenceId,uniqueSourceCells:used.size,stages,comparisons:[compare(0,1,"same_fiscal_year_estimate_to_forecast"),compare(1,2,"different_fiscal_year_and_stage_not_overrun")],actualExpenditure:null,currentForecast:null,limitations:["Source contingency dash stays null; displayed after-minus-before is a derived arithmetic effect, not observed spending or unused cash.","No causal explanation, current authority or service outcome is inferred."]};
}
if(process.argv[1]&&process.argv[1].endsWith('fiscal-variance-20261215.mjs')){
 const [a,b]=process.argv.slice(2).map(p=>readFileSync(p));
 const sha=x=>createHash('sha256').update(x).digest('hex');
 if(sha(a)!=='549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07'||sha(b)!=='96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9')throw Error('Exact reviewed source bytes required');
 console.log(JSON.stringify(fiscalVariance(JSON.parse(a),JSON.parse(b)),null,2));
}
