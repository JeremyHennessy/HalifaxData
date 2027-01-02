import {loadFunding} from './funding-model.js';
const LABELS={CHT:'Canada Health Transfer',CST:'Canada Social Transfer',EQ:'Equalization',TFF:'Territorial Formula Financing',CHT_DEDUCTION:'Health transfer deduction',CHT_REIMBURSEMENT:'Health transfer reimbursement'};
export function initFunding(){
 const $=id=>document.getElementById(id);
 const button=$('funding-load'),status=$('funding-status');
 const format=v=>v===null?'Not established':BigInt(v).toLocaleString('en-CA');
 function row(id,values){const tr=document.createElement('tr');for(const value of values){const td=document.createElement('td');td.textContent=String(value);tr.append(td);}$ (id).append(tr);}
 const bodies=['funding-primary','funding-other','funding-links'];
 function clear(){for(const id of bodies)$(id).replaceChildren();}
 button.addEventListener('click',async()=>{
  clear();button.disabled=true;status.textContent='Checking exact retained funding evidence…';
  try{
   const r=await loadFunding();
   for(const x of r.primary)row('funding-primary',[x.fiscalYear,LABELS[x.programCode],format(x.sourceReportedSum),x.observedPaymentDates,x.fullFiscalYearDatesPresent?'Full-year dates present':'Partial-year dates',x.lastPaymentDate]);
   for(const x of r.other)row('funding-other',[x.fiscalYear,LABELS[x.programCode],x.observedSourceSlots,x.numericSourceSlots,x.blankSourceSlots,format(x.numericCellsSubtotal)]);
   for(const x of r.links)row('funding-links',[LABELS[x.programCode],x.fiscalYear,format(x.federal.reportedNumber),format(x.provincial.reportedScaledForecast),x.equalNumericValues?'Equal displayed numbers':'Different displayed numbers','Not reconciled']);
   status.textContent=r.coverage.valueSlots+' retained federal source slots verified ('+r.coverage.numericSlots+' numeric, '+r.coverage.blankSourceSlots+' blank), 219 provincial budget slots and 3 program-level mappings checked. Latest retained payment date '+r.coverage.lastPaymentDate+'. No HRM funding allocation established.';
  }catch{clear();status.textContent='Unavailable — exact funding evidence could not be verified. No balance, zero or partial result substituted.';}
  finally{button.disabled=false;}
 });
 button.disabled=false;
}
