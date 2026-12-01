import {LABELS,loadProcurement,selectObservations} from './procurement-model.js';

export function initProcurement(){
 const $=id=>document.getElementById(id);
 const status=$('procurement-status'),button=$('procurement-load'),label=$('procurement-label'),year=$('procurement-year'),prev=$('procurement-prev'),next=$('procurement-next');
 const table=$('procurement-summary'),body=$('procurement-rows');
 let report=null,page=1;
 function row(parent,values){const tr=document.createElement('tr');for(const v of values){const td=document.createElement('td');td.textContent=String(v??'Not reported');tr.append(td);}parent.append(tr);}
 function render(){
  if(!report)return;
  const selected=selectObservations(report,{label:label.value,year:year.value,page});
  body.replaceChildren();
  for(const r of selected.rows)row(body,[r.tenderId,r.sourceRowId,r.dateFields.tender_start_date,r.dateFields.tender_close_date,r.dateFields.awarded_date,r.reportedAmount,Object.entries(r.categories).filter(([,v])=>v==='Y').map(([k])=>k).join(', ')]);
  $('procurement-page').textContent=selected.total.toLocaleString('en-CA')+' observations · page '+selected.page+' of '+selected.pageCount;
  prev.disabled=page===1;next.disabled=page===selected.pageCount;
 }
 function chooseLabel(){
  year.replaceChildren(new Option('All reported award years',''));
  for(const y of Object.keys(report.summaries.find(s=>s.label===label.value).reportedAwardYearCounts))year.append(new Option(y,y));
  page=1;render();
 }
 function clear(){
  report=null;page=1;table.replaceChildren();body.replaceChildren();$('procurement-page').textContent='No verified observations loaded.';
  $('procurement-overlap').textContent='';label.replaceChildren();year.replaceChildren();
  label.disabled=year.disabled=prev.disabled=next.disabled=true;
 }
 button.addEventListener('click',async()=>{
  clear();button.disabled=true;status.textContent='Checking exact retained evidence…';
  try{
   report=await loadProcurement({onProgress:(n,total)=>{status.textContent='Verifying retained shard '+n+' of '+total+'…';}});
   for(const s of report.summaries)row(table,[s.label,s.observationCount,s.distinctTenderStrings,s.repeatedTenderStrings,s.amountPresenceAndSign.reportedZero,s.amountPresenceAndSign.reportedNegative,s.amountPresenceAndSign.unreported,s.dateSequence.nonsequential,s.dateSequence.unknown,s.firstReportedAwardDate,s.lastReportedAwardDate]);
   $('procurement-overlap').textContent=report.overlaps.map(o=>o.left+' / '+o.right+': '+o.sharedTenderStrings+' shared tender strings').join('; ')+'. String overlap or absence of overlap does not establish legal-entity identity.';
   for(const l of LABELS)label.append(new Option(l,l));label.disabled=year.disabled=false;chooseLabel();
   status.textContent=report.verifiedObservationCount.toLocaleString('en-CA')+' observations verified across '+report.verifiedShardCount+' retained shards; snapshot captured '+report.capturedOn+'. Only exact selected publisher labels are displayed. No refresh or current spending calculation.';
  }catch{clear();status.textContent='Unavailable — complete retained procurement evidence could not be verified. No partial counts or zero values substituted.';}
  finally{button.disabled=false;}
 });
 label.addEventListener('change',chooseLabel);
 year.addEventListener('change',()=>{page=1;render();});
 prev.addEventListener('click',()=>{page--;render();});next.addEventListener('click',()=>{page++;render();});
 button.disabled=false;
}
