import {loadUtilityApprovalTrace} from './utility-approval-model.js';
const LABEL={retained_decision_context_verified:'Reviewed decision context',retained_context_unavailable:'Retained context unavailable',no_retained_context:'No retained context in this package'};
export function initUtilityApprovalTrace(){
 const $=id=>document.getElementById(id),button=$('utility-approval-load'),status=$('utility-approval-status');
 const fmt=v=>Number(v).toLocaleString('en-CA',{maximumFractionDigits:2});
 function el(tag,text){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;}
 function row(parent,values){const tr=el('tr');for(const v of values)tr.append(el('td',String(v??'Not established')));parent.append(tr);}
 function clear(){$('utility-approval-rows').replaceChildren();$('utility-approval-details').replaceChildren();}
 button.addEventListener('click',async()=>{
  clear();button.disabled=true;status.textContent='Checking retained staff and regulatory evidence…';
  try{
   const r=await loadUtilityApprovalTrace();
   for(const p of r.rows){
    row($('utility-approval-rows'),[p.projectNumber,p.label,p.reportedMatterIds.join(', '),p.reportedDateText,fmt(p.staffBudget),fmt(p.cumulativeSpent),LABEL[p.approval.status]]);
    const d=el('details');d.append(el('summary',p.projectNumber+' — '+LABEL[p.approval.status]),el('p',p.approval.note));
    if(p.approval.facts){
     d.append(el('p','Review '+p.approval.reviewId+' · '+p.approval.reviewedOn+'. Source dollars; currency code not explicit. Amounts overlap; do not add.'));
     const wrapper=el('div');wrapper.className='scroll';const table=el('table'),thead=el('thead'),head=el('tr');
     for(const v of ['Source fact ID','Stage','Displayed amount','Source ID','PDF pages'])head.append(el('th',v));
     thead.append(head);table.append(thead);const body=el('tbody');
     for(const f of p.approval.facts)row(body,[f.id,f.stage,fmt(f.displayedAmount),f.sourceId,f.pdfPages.join(', ')]);
     table.append(body);wrapper.append(table);d.append(wrapper);
    }
    $('utility-approval-details').append(d);
   }
   status.textContent=r.selectedProjectCount+' selected closeouts; '+r.reportedMatterReferenceCount+' reported matter references. '+r.verifiedContextProjectCount+' projects have verified retained decision context covering '+r.verifiedContextMatterLowerBound+' matter references.'+(r.allExpectedRetainedContextsVerified?' All three expected retained contexts checked.':' Some retained contexts unavailable; verified counts are lower bounds.')+' No complete amendment history or current utility balance established.';
  }catch{clear();status.textContent='Unavailable — exact parent evidence could not be verified. No project counts or balances substituted.';}
  finally{button.disabled=false;}
 });
 button.disabled=false;
}
