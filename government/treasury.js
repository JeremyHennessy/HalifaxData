import {verifiedJSON} from '../app/tenders.js';
import {validateMunicipal} from '../app/municipal.js';
import {validateCapital} from '../app/municipal-capital.js';
import {getTransitFinance} from '../app/transit-finance.js';
import {getWinter} from '../app/hrm-winter.js';

export const TREASURY_PINS={
 municipal:{artifact:'11e06c5f27b27eeb0f64075d94fa082ca2b9a7fb366b2385397ec81ceba6e628',receipt:'37cb0da41bb386099046454475af3e88d1530bd29ae33fd00628eb11707083de',reviewId:'fresh-municipal-fiscal-review-20261028'},
 'municipal-capital':{artifact:'4136b3b3cd3f48c8d6ebf044f5657f5a8825169b6af9983461ff044e8189109f',receipt:'8b90520786a3a96f82ab9d2dcc406bafae6079d25d4f331d9ae83ac140d27262',reviewId:'municipal-capital-assets-independent-review-20261028'}
};
async function retained(id,validate,signal,fetcher){
 const pin=TREASURY_PINS[id],root='data/'+id+'/';
 const review=await verifiedJSON(root+'publication-review.json',pin.receipt,null,signal,fetcher);
 if(review.status!=='accepted'||review.evidenceId!==pin.reviewId||review.bundleSha256!==pin.artifact)throw Error('Exact accepted Treasury receipt required');
 const b=await verifiedJSON(root+'records.json',pin.artifact,null,signal,fetcher,2000000);
 return {bundle:validate(b,review),review};
}
export async function loadOperating(signal,fetcher=fetch){
 const {bundle,review}=await retained('municipal',validateMunicipal,signal,fetcher);
 const rows=bundle.records.filter(r=>r.municipalityLabel==='HRM'&&r.municipalityType==='Regional Municipality').sort((a,b)=>a.fiscalYearLabel.localeCompare(b.fiscalYearLabel));
 if(rows.length!==11||new Set(rows.map(r=>r.fiscalYearLabel)).size!==11)throw Error('Exact HRM fiscal series unavailable');
 return {rows,review,limitations:bundle.limitations};
}
export async function loadCapitalAssets(signal,fetcher=fetch){
 const {bundle,review}=await retained('municipal-capital',validateCapital,signal,fetcher);
 const rows=bundle.records.filter(r=>r.sourceMunicipalityLabel==='Halifax Regional Municipality'&&r.rowRole==='municipality');
 if(rows.length!==1)throw Error('Exact HRM capital row unavailable');
 return {row:rows[0],review,source:bundle.source,limitations:bundle.limitations};
}
const el=(tag,text)=>{const node=document.createElement(tag);node.textContent=text;return node;};
const byId=id=>document.getElementById(id);
function row(body,values){const tr=el('tr','');values.forEach(v=>tr.append(el('td',String(v??'Unknown'))));body.append(tr);}
function status(id,text){byId(id).textContent=text;}
function link(id,path){const a=byId(id);a.href='index.html'+path;}
function failure(id){status(id,'Unavailable: historical evidence integrity/admission check failed. No missing value is treated as zero.');}
const measures={
 total_revenues:'Total revenues',total_expenditures:'Total expenditures',
 annual_surplus_deficit_:'Annual surplus / deficit',
 net_property_taxes_and_payments_in_lieu_of_taxes:'Net property taxes and payments in lieu of taxes',
 operating_surplus_deficit_before_financing_and_transfers:'Operating balance before financing and transfers',
 total_financing_and_transfers:'Total financing and transfers',
 transportation_services:'Transportation services',
 protective_services:'Protective services',
 general_government_services:'General government services',
 recreation_and_cultural_services:'Recreation and cultural services'
};
const label=k=>measures[k]??k.replace(/_+/g,' ').trim();
function showOperating(value){
 const years=byId('fiscal-year');
 for(const r of value.rows)years.append(new Option(r.fiscalYearLabel,r.fiscalYearLabel));
 years.value=value.rows.at(-1).fiscalYearLabel;
 function render(){
  const r=value.rows.find(x=>x.fiscalYearLabel===years.value),body=byId('fiscal-rows');body.replaceChildren();
  for(const [key,v] of Object.entries(r.measures))row(body,[label(key),v.presence==='missing'?'Not reported':v.rawValue,key]);
  status('fiscal-source','Exact source row: '+r.sourceRowId+' · Reviewed '+value.review.reviewedOn+' · Source unit and multiplier unknown; not a current budget or actual payment ledger.');
 }
 years.addEventListener('change',render);years.disabled=false;render();
 status('fiscal-status','11 historical HRM fiscal-year rows admitted; 23 measure slots per year. Revenue definitions changed from 2016/17.');
 link('fiscal-link','#/municipal');
}
function showCapital(value){
 const r=value.row;status('capital-status','Historical 2021–2022 consolidated-source capital-assets row; not current asset condition or project costs. Currency and scale not established.');
 for(const v of r.values)row(byId('capital-rows'),[v.sourceLabel,v.rawValue,v.measureType,v.asOf??(v.periodStart&&v.periodEnd?v.periodStart+' to '+v.periodEnd:'Unknown')]);
 link('capital-link','#/municipal-capital');
}
function showTransit(value){
 const b=value.bundle;
 for(const r of b.revenueRecords)row(byId('transit-money-rows'),[r.serviceAsReported,r.yearAsReported,r.actual,r.planned,r.isOverall?'Reported overall (overlaps components)':'Reported service component']);
 status('transit-money-status','2024/25 staff-reported actual and planned revenue, in source dollars. Overall overlaps components. Unknown currency and accounting basis; not cash receipts or complete funding.');
 link('transit-money-link','#/transit?view=finance');
}
function showWinter(value){
 for(const r of value.bundle.records.filter(r=>r.groupId==='costs'))row(byId('winter-rows'),[r.yearAsReported,r.declaredWeatherEvents,r.contractorCostRaw,r.inHouseCostRaw??'Not established']);
 status('winter-status','Historical audit context. Contractor costs in source-dollar millions; in-house costs unknown, so total cost and cost per event cannot be established.');
 link('winter-link','#/hrm-winter');
}
export async function initTreasury(){
 const tasks=[['fiscal-status',loadOperating,showOperating],['capital-status',loadCapitalAssets,showCapital],['transit-money-status',getTransitFinance,showTransit],['winter-status',getWinter,showWinter]];
 await Promise.all(tasks.map(async([id,load,show])=>{try{show(await load());}catch(error){failure(id);}}));
 status('treasury-state','Historical Treasury panels checked independently. Actual current balances remain unknown.');
}
