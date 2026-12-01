import {getFacilities} from '../app/hrm-facilities.js';
import {getTransit} from '../app/transit.js';
import {getCapital} from '../app/hrm-capital.js';
import {getContext} from '../app/source-references.js';
import {cents,simulateAssessment,checkDecision,verifyMap,compareAssessmentAlternatives} from './model.js';
import {initTreasury} from './treasury.js';
import {initHistoricalOperations} from './operations.js';
import {initProcurement} from './procurement.js';
import {initFunding} from './funding.js';
import {initUtilityApprovalTrace} from './utility-approval.js';
const $=id=>document.getElementById(id);
const el=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n;};
const num=n=>Number(n).toLocaleString('en-CA');
const cad=n=>new Intl.NumberFormat('en-CA',{style:'currency',currency:'CAD'}).format(n/100);
async function read(path){const r=await fetch(path);if(!r.ok)throw Error('Unavailable: '+path);return r.json();}
function fact(root,title,value,note,route){const card=el('article','');card.className='fact';card.append(el('h3',title),el('strong',value),el('p',note));if(route){const a=el('a','Inspect retained evidence');a.href='index.html'+route;card.append(a);}root.append(card);}
function status(text){$('state').textContent=text;}
async function start(){
 const [map,authority]=await Promise.all([read('government/source-map.json'),read('government/authority.json')]);verifyMap(map);
 $('baseline').textContent=map.baselineCommit;
 const registry=await getContext('source-references');
 const source=registry.bundle??registry;
 if(!Array.isArray(source.references)||source.references.length!==139||!source.references.every((r,i)=>((r,m)=>r.id===m.id&&r.titleAsInventory===m.title&&r.officialURL===m.originalURL&&r.inventoryPriority===m.priority&&r.jurisdiction===m.jurisdiction&&(r.availabilityNote??null)===(m.availabilityNote??null)&&r.reviewedSubsetAvailable===m.coverageAtFrozenCheckpoint.reviewedSubset&&r.retainedCaptureEvidenceVerified===m.coverageAtFrozenCheckpoint.retainedCapture&&r.normalizedSubsetAvailable===m.coverageAtFrozenCheckpoint.normalizedSubset&&r.publishedSubsetAtCheckpoint===m.coverageAtFrozenCheckpoint.publishedSubset&&r.ongoingRefreshVerified===m.coverageAtFrozenCheckpoint.ongoingRefresh)(r,map.mapping[i])))throw Error('Reference identity mismatch');
 $('source-count').textContent=num(map.mapping.length)+' original references; '+num(map.collections.length)+' reviewed collection entries in repository catalogue. No source refresh configured.';
 const select=$('department');select.append(new Option('All departments',''));
 Object.entries(map.departments).forEach(([key,d])=>select.append(new Option(d.name,key)));
 function showSources(){const query=$('search').value.toLowerCase().trim(),dept=select.value;const rows=map.mapping.filter(r=>(!dept||r.departments.includes(dept))&&(!query||[r.id,r.title,r.jurisdiction].join(' ').toLowerCase().includes(query)));$('source-results').textContent=rows.length+' matching references';const body=$('sources');body.replaceChildren();for(const r of rows){const tr=el('tr','');for(const v of [r.id,r.title,r.priority,r.jurisdiction,r.coverageAtFrozenCheckpoint.reviewedSubset?'Reviewed exact-reference subset (frozen)':'No exact-reference reviewed subset established (frozen)',r.availabilityNote??'No clearance inferred'])tr.append(el('td',v));body.append(tr);}const gaps=$('gaps');gaps.replaceChildren();for(const [key,d] of Object.entries(map.departments).filter(([k])=>!dept||k===dept)){const a=el('article','');a.append(el('h3',d.name));const ul=el('ul','');d.gaps.forEach(g=>ul.append(el('li',g)));a.append(ul);gaps.append(a);}}
 select.addEventListener('change',showSources);$('search').addEventListener('input',showSources);showSources();
 for(const r of authority.roles){const li=el('li',r.id.toUpperCase()+': '+r.responsibility);$('roles').append(li);}
 for(const r of authority.register){const a=el('article','');a.append(el('h3',r.domain),el('p','Authorizer: '+r.authorizer),el('p','Funder: '+r.funder),el('p','Operator: '+r.operator),el('p','Regulator: '+r.regulator),el('p','Review status: '+r.status+' — '+r.locator));if(r.source){const link=el('a','Authority research source');link.href=r.source;link.rel='noopener noreferrer';a.append(link);}$('authority').append(a);}
 $('mode').addEventListener('change',()=>{$('mode-note').textContent=authority.modes[$('mode').value]+'; all decision execution remains blocked.';});
 $('mode').dispatchEvent(new Event('change'));
 for(const c of map.collections){const item=el('li',c.title+' — '+num(c.count)+' '+c.countUnit+' (review '+c.reviewedOn+')');const a=el('a',' Evidence');a.href='index.html'+c.route;item.append(a);$('collections').append(item);}
 const treasury=initTreasury();
 const operations=initHistoricalOperations();
 initProcurement();
 initFunding();
 initUtilityApprovalTrace();
 const loaded=await Promise.allSettled([getFacilities(),getTransit(),getCapital()]);
 const root=$('facts');let facility=null;
 for(const [i,r] of loaded.entries()){if(r.status!=='fulfilled'){fact(root,['Facilities','Transit','Capital'][i],'Unavailable','Evidence integrity gate failed; no zero substituted.',null);continue;}const b=r.value.bundle;
 if(i===0){facility=b.groups.find(g=>g.id==='never-assessed').count;fact(root,'Facility assessment',''+facility,'Historical never-assessed count. Observation date and current backlog unknown.','#/hrm-facilities');}
 if(i===1){const t=b.reliabilityContext.currentYearTarget;fact(root,'Transit reliability',t.actualPercent+'% vs '+t.percent+'%','2024/25 conventional-bus observed timepoints; not live service.','#/transit');}
 if(i===2){fact(root,'Capital audit sample',b.reportedTotal.projectsTested+' projects','Sampled budget/workplan evidence only; no complete capital ledger.','#/hrm-capital');}}
 if(facility===null){$('simulate').disabled=true;$('result').textContent='Simulation unavailable: no admitted historical facility evidence.';}else{$('simulate').disabled=false;$('scenario').addEventListener('submit',e=>{e.preventDefault();try{const input={historicalCount:facility,budgetCents:cents($('budget').value),unitCostCents:cents($('cost').value),staffCapacity:Number($('capacity').value)};const output=simulateAssessment(input);const alternatives=compareAssessmentAlternatives(input);const decision=checkDecision({mode:$('mode').value,authorityId:'hrm-facilities',registry:authority});$('result').replaceChildren(el('h3','Exploratory result — no real-world decision'),el('p','Historical exercise: '+output.result.completed+' assessments, '+output.result.remaining+' remaining; '+cad(output.result.spendCents)+' allocated and '+cad(output.result.unallocatedCents)+' unallocated.'),el('p','No-intervention comparison: 0 additional assessments. Not a forecast.'),el('p',decision.reason),el('pre',JSON.stringify({output,decision},null,2)));const root=$('alternative-results');root.replaceChildren(el('h3','Independent alternatives — no selection or adoption'));for(const a of alternatives){const item=el('article','');item.dataset.alternative=a.id;item.append(el('h4',a.label),el('p',a.result.completed+' assessments; '+a.result.remaining+' remaining historical cohort'),el('p',cad(a.assumptions.budgetCents)+' assumed envelope; '+cad(a.result.spendCents)+' planned allocation; '+cad(a.result.unallocatedCents)+' unused assumed capacity'));root.append(item);}}catch(error){$('result').textContent=error.message;$('alternative-results').replaceChildren();}});}
 await Promise.all([treasury,operations]);
 status(loaded.every(r=>r.status==='fulfilled')?'Historical evidence integrity checks passed in this browser. Prototype only.':'Partial historical evidence; failed panels unavailable.');
}
start().catch(e=>status('Preview unavailable: '+e.message));
