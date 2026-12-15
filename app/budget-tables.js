import {verifiedJSON} from './tenders.js';
const keys=["checks", "coverage", "limitations", "records", "schemaVersion", "sourceId", "sourcePdfSha256", "sourceURL", "visualReview"],rowKeys=["currency", "financialBasis", "fiscalYearLabel", "id", "label", "latestForecastClaim", "multiplier", "paymentEvidence", "presence", "provenance", "rawToken", "rawValue", "reportingPerimeter", "section", "sourceLocator", "sourceURL", "stage", "table", "unit"];
const exact=(v,keys)=>v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).sort().join('|')===[...keys].sort().join('|');
export function validateBudgetTables(b,review){
 if(!exact(b,keys)||b.schemaVersion!=='budget-addendum-tables-v1'||review.status!=='accepted'||b.sourcePdfSha256!==review.sourcePdfSha256||b.coverage.completeDocument!==false||b.coverage.publicationDateVerified!==false)throw new Error('Unreviewed budget scope');
 const ids=new Set(),rows=new Set();let present=0;for(const r of b.records){if(!exact(r,rowKeys)||ids.has(r.id)||r.currency!=='CAD'||r.unit!=='CAD_thousands'||r.multiplier!==1000||r.paymentEvidence!==false||r.latestForecastClaim!==false||!['amended_estimate','estimate_as_presented_in_addendum','forecast_as_presented_in_addendum'].includes(r.stage)||r.provenance.sourcePdfSha256!==b.sourcePdfSha256)throw new Error('Unverified budget value');const columns=[['2025-26','estimate_as_presented_in_addendum'],['2025-26','forecast_as_presented_in_addendum'],['2026-27','amended_estimate']];const expected=columns[r.provenance.columnIndex];if(!expected||r.fiscalYearLabel!==expected[0]||r.stage!==expected[1]||!['2.1','2.2'].includes(r.table)||r.provenance.pdfPage!==({'2.1':2,'2.2':3})[r.table])throw new Error('Budget column or source page mismatch');ids.add(r.id);rows.add(JSON.stringify([r.table,r.section,r.label]));
  if(r.presence==='source_dash'){if(r.rawValue!==null||r.rawToken!=='---')throw new Error('Dash must remain nonnumeric');}
  else if(r.presence==='present'&&typeof r.rawValue==='string'&&/^-?\d+$/.test(r.rawValue)){present++;let token=r.rawToken.replaceAll(',','');if(token.startsWith('(')&&token.endsWith(')'))token='-'+token.slice(1,-1);if(token!==r.rawValue)throw new Error('Original token mismatch');}else throw new Error('Invalid budget presence');
 }if(ids.size!==b.coverage.slots||present!==b.coverage.present||rows.size!==b.coverage.rows)throw new Error('Incomplete budget scope');return b;
}
export function filterBudgetTables(rows,{query='',stage='',table=''}={}){const q=query.trim().toLowerCase();return rows.filter(r=>(!q||(r.label+' '+r.section+' '+r.id).toLowerCase().includes(q))&&(!stage||r.stage===stage)&&(!table||r.table===table));}
export async function getBudgetTables(signal,fetcher=fetch){const review=await verifiedJSON('data/budget-tables/publication-review.json',null,null,signal,fetcher);if(review.status!=='accepted'||!/^[a-f0-9]{64}$/.test(review.bundleSha256))throw new Error('Budget table review unavailable');return{review,bundle:validateBudgetTables(await verifiedJSON('data/budget-tables/records.json',review.bundleSha256,null,signal,fetcher),review)};}

// Historical, same-document departmental subtotal bridge; the caller uses CityOS exact-byte loadEvidence.
export function departmentalBudgetBridge(doc){
 const require=(condition,message)=>{if(!condition)throw Error(message);};
 const b=doc?.bundle,r=doc?.receipt;
 require(doc?.entry?.id==='province-budget'&&doc.artifactSha256==='549807f3e2d26e9398d91abb663e6973c8c531a0d1ec7e2e69e702e0bbe21b07'&&doc.receiptSha256==='96570b9b759e238b538445527c8bfe383b8fe23e5b9038461ee6318b282202b9'&&r?.status==='accepted'&&r.bundleSha256===doc.artifactSha256&&r.sourcePdfSha256===b?.sourcePdfSha256&&b?.sourcePdfSha256==='70062dc21b08f9d30e7c4d474a0c3a21c925be197b7731c6ed8a3ffb43f23747'&&b.schemaVersion==='budget-addendum-tables-v1','Exact reviewed provincial budget document required');
 const labels=['Advanced Education','Agriculture','Communities, Culture, Tourism and Heritage','Cyber Security and Digital Solutions','Education and Early Childhood Development','Emergency Management','Energy','Environment and Climate Change','Finance and Treasury Board','Fisheries and Aquaculture','Growth and Development','Health and Wellness','Justice','Labour, Skills and Immigration','Municipal Affairs','Natural Resources','Opportunities and Social Development','Public Service','Public Works','Seniors and Long-term Care','Service Nova Scotia','Restructuring Costs'];
 const columns=[['2025-26','estimate_as_presented_in_addendum'],['2025-26','forecast_as_presented_in_addendum'],['2026-27','amended_estimate']];
 const ids=new Set();
 const cell=(table,label,i)=>{
  const matches=b.records.filter(x=>x.table===table&&x.section==='Expenses'&&x.label===label&&x.provenance?.columnIndex===i);
  require(matches.length===1,'Missing or duplicate provincial budget cell');
  const x=matches[0],value=Number(x.rawValue);
  require(typeof x.id==='string'&&!ids.has(x.id)&&x.fiscalYearLabel===columns[i][0]&&x.stage===columns[i][1]&&x.currency==='CAD'&&x.unit==='CAD_thousands'&&x.multiplier===1000&&x.financialBasis==='budget_presentation_including_non_cash_adjustments'&&x.reportingPerimeter==='GRF presentation with separate consolidation/accounting adjustment; surplus rows include that adjustment'&&x.paymentEvidence===false&&x.latestForecastClaim===false&&x.presence==='present'&&typeof x.rawValue==='string'&&/^\d+$/.test(x.rawValue)&&Number.isSafeInteger(value)&&value<=100000000&&typeof x.rawToken==='string'&&x.rawToken.replaceAll(',','')===x.rawValue&&x.provenance.sourcePdfSha256===b.sourcePdfSha256&&x.provenance.pdfPage===(table==='2.1'?2:3)&&typeof x.sourceLocator==='string'&&typeof x.sourceURL==='string','Provincial expense cell scope or value mismatch');
  ids.add(x.id);return {value,id:x.id,sourceLocator:x.sourceLocator,sourceURL:x.sourceURL};
 };
 const rows=labels.map(label=>{const cells=columns.map((_,i)=>cell('2.2',label,i));return {label,cells,forecastChange:cells[1].value-cells[0].value};});
 const totals=columns.map((_,i)=>cell('2.1','Departmental Expenses',i));
 require(columns.every((_,i)=>rows.reduce((sum,x)=>sum+x.cells[i].value,0)===totals[i].value),'Departmental lines do not reconcile to reported subtotal');
 const change=totals[1].value-totals[0].value;
 const healthChange=rows.find(x=>x.label==='Health and Wellness').forecastChange;
 const careChange=rows.find(x=>x.label==='Seniors and Long-term Care').forecastChange;
 return {classification:'historical_budget_vintage_comparison_not_actual_spending',unit:'CAD_thousands',columns:columns.map(([fiscalYearLabel,stage])=>({fiscalYearLabel,stage})),rows,totals,forecastChange:change,healthChange,careChange,combinedHealthCareChange:healthChange+careChange,otherNetChange:change-healthChange-careChange,source:{artifactSha256:doc.artifactSha256,receiptSha256:doc.receiptSha256,sourcePdfSha256:b.sourcePdfSha256,reviewId:r.evidenceId,reviewedOn:r.reviewedOn},actualExpenditure:null,serviceOutcome:null,currentForecast:null};
}
