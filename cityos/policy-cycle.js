import {cents} from '../government/model.js';
import {isStatic} from './evidence.js';
import {browserEvidence,evaluateBrowserCycle} from './browser-cycle.js';
import {historyPanel} from './history-view.js';

const el=(tag,text='',cls='')=>{const n=document.createElement(tag);if(text!=='')n.textContent=String(text);if(cls)n.className=cls;return n;};
const money=n=>new Intl.NumberFormat('en-CA',{style:'currency',currency:'CAD'}).format(n/100);
const fmt=n=>n===null||n===undefined?'Unknown':String(n);
function section(title){const s=el('section','','section');s.append(el('h2',title));return s;}
function table(headers,rows){const w=el('div','','table-wrap'),t=el('table'),h=el('thead'),tr=el('tr'),b=el('tbody');w.tabIndex=0;w.setAttribute('role','region');w.setAttribute('aria-label','Scenario result table');for(const v of headers){const c=el('th',v);c.scope='col';tr.append(c);}h.append(tr);for(const r of rows){const tr=el('tr');for(const v of r)tr.append(el('td',fmt(v)));b.append(tr);}t.append(h,b);w.append(t);return w;}
function detail(title,data){const d=el('details');d.append(el('summary',title),el('pre',JSON.stringify(data,null,2)));return d;}
const nextDate=(date,days)=>{const d=new Date(date+'T00:00:00Z');d.setUTCDate(d.getUTCDate()+days);return d.toISOString().slice(0,10);};
const roles=['legal','finance','science','audit'],poolIds=['shared_staff_hours','shared_equipment_hours','shared_servicing_review_slots'],departments=['hrm-facilities','hrm-transit','hrm-planning'];
export function cyclePanel(ctx,opts){
 const panel=section('Coordinated government cycle'),form=el('form'),fields={},output=el('div'),status=el('p','Checking local scenario engine availability…','muted');status.setAttribute('role','status');
 const run=el('button','Evaluate government cycle','primary');run.type='submit';run.disabled=true;
 const example=el('button','Load explicit synthetic assumptions');example.type='button';const exportButton=el('button','Export scenario configuration');exportButton.type='button';
 const groups=[];
 function group(title){const g=el('div');g.append(el('h3',title));const grid=el('div','','form-grid');g.append(grid);groups.push(g);return grid;}
 function field(g,key,label,{type='text',options,optional=false}={}){
  const input=el(options?'select':'input');input.id='cycle-'+key;input.name=key;if(options){for(const [v,l] of options)input.append(new Option(l,v));}else{input.type=type;input.required=!optional;if(type==='number'){input.min='0';input.step='1';input.max='100000000';}if(type==='text')input.maxLength=80;}
  fields[key]=input;const l=el('label',label);l.htmlFor=input.id;const wrapper=el('div','','field');wrapper.append(l,input);g.append(wrapper);return input;
 }
 const common=group('Mandate and evaluation window');
 field(common,'mode','Authority mode',{options:[['realistic','Realistic municipal'],['integrated','Integrated experimental (no extra legal power)']]});
 field(common,'sharedBudget','Shared assumed budget (CAD)');
 field(common,'start','Proposed window start',{type:'date'});field(common,'end','Window end, exclusive',{type:'date'});
 const alternatives=id=>[[id,'No additional program'],['half_envelope','Half envelope'],['full_envelope','Full envelope']];
 const a=group('Public works · assessment');
 field(a,'aBudget','Assumed envelope (CAD)');field(a,'aCost','Cost per assessment (CAD)');field(a,'aCap','Assumed assessment capacity',{type:'number'});field(a,'aAlt','Consider alternative',{options:alternatives('no_additional_work')});
 const m=group('Transportation · on-time observations');
 for(const [key,label] of [['mN','Synthetic observations'],['mK','Synthetic on-time count'],['mTarget','Target in basis points (8500 = 85%)'],['mCap','Attempt capacity']])field(m,key,label,{type:'number'});
 field(m,'mBudget','Assumed envelope (CAD)');field(m,'mCost','Cost per attempt (CAD)');field(m,'mAlt','Consider alternative',{options:alternatives('no_additional_work')});
 const h=group('Housing · supported completions');
 for(const [key,label] of [['hEligible','Eligible units'],['hPlanning','Planning capacity'],['hServicing','Servicing capacity'],['hConstruction','Construction capacity']])field(h,key,label,{type:'number'});
 field(h,'hBudget','Assumed envelope (CAD)');field(h,'hCost','Support per unit (CAD)');field(h,'hAlt','Consider alternative',{options:alternatives('no_additional_program')});
 const shared=group('Shared resource assumptions · blank means unknown');
 for(const pool of poolIds){field(shared,'cap-'+pool,'Total '+pool.replace(/_/g,' '),{type:'number',optional:true});for(const dept of departments)field(shared,dept+'-'+pool,dept.replace('hrm-','')+' demand · '+pool.replace(/_/g,' '),{type:'number',optional:true});}
 const review=group('Fictional review (never independent approval)');
 for(const role of roles)field(review,role,role,{options:[['not_reviewed','Not reviewed'],['no_concern_assumed','Assume no concern'],['concern_assumed','Assume concern']]});
 field(review,'votes','Optional fictional votes: comma-separated yes/no/abstain/absent (3–25 seats)',{optional:true});
 const read=k=>fields[k].value.trim(),integer=k=>{const v=read(k);if(!/^\d+$/.test(v)||!Number.isSafeInteger(Number(v)))throw Error('Enter explicit nonnegative integer for '+k);return Number(v);},nullable=k=>read(k)===''?null:integer(k);
 function config(){
  const votes=read('votes')?read('votes').split(',').map(v=>v.trim()):null;
  if(votes&&(votes.length<3||votes.length>25||votes.some(v=>!['yes','no','abstain','absent'].includes(v))))throw Error('Use 3–25 explicit fictional votes or leave blank.');
  return {schemaVersion:'offline-government-cycle-v1',cutoff:ctx.cutoff,mode:read('mode'),sharedEnvelopeCents:cents(read('sharedBudget')),
   assessment:{budgetCents:cents(read('aBudget')),unitCostCents:cents(read('aCost')),staffCapacity:integer('aCap'),alternativeId:read('aAlt')},
   mobility:{observations:integer('mN'),onTime:integer('mK'),targetBasisPoints:integer('mTarget'),attemptCapacity:integer('mCap'),budgetCents:cents(read('mBudget')),costPerAttemptCents:cents(read('mCost')),alternativeId:read('mAlt')},
   housing:{eligibleUnits:integer('hEligible'),planningCapacity:integer('hPlanning'),servicingCapacity:integer('hServicing'),constructionCapacity:integer('hConstruction'),budgetCents:cents(read('hBudget')),supportPerUnitCents:cents(read('hCost')),alternativeId:read('hAlt')},
   opinions:Object.fromEntries(roles.map(k=>[k,read(k)])),votes,window:{startInclusive:read('start'),endExclusive:read('end')},
   resourceCapacities:Object.fromEntries(poolIds.map(k=>[k,nullable('cap-'+k)])),
   resourceDemands:Object.fromEntries(departments.map(d=>[d,Object.fromEntries(poolIds.map(k=>[k,nullable(d+'-'+k)]))]))};
 }
 example.addEventListener('click',()=>{const values={sharedBudget:'400000',aBudget:'250000',aCost:'5000',aCap:'60',aAlt:'full_envelope',mN:'100',mK:'71',mTarget:'8500',mCap:'20',mBudget:'50000',mCost:'1000',mAlt:'half_envelope',hEligible:'20',hPlanning:'15',hServicing:'12',hConstruction:'8',hBudget:'100000',hCost:'12500',hAlt:'full_envelope',start:nextDate(ctx.cutoff,1),end:nextDate(ctx.cutoff,366)};
  for(const [k,v] of Object.entries(values))fields[k].value=v;for(const pool of poolIds){fields['cap-'+pool].value='';for(const dept of departments)fields[dept+'-'+pool].value='';}for(const r of roles)fields[r].value='not_reviewed';fields.votes.value='';fields.mode.value='realistic';output.replaceChildren();});
 exportButton.addEventListener('click',()=>{try{const raw=JSON.stringify(config(),null,2),url=URL.createObjectURL(new Blob([raw],{type:'application/json'})),a=el('a');a.href=url;a.download='halifax-hypothetical-cycle.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){output.replaceChildren(el('p',e.message,'notice'));}});
 form.addEventListener('submit',async e=>{
  e.preventDefault();run.disabled=true;output.replaceChildren();status.textContent='Replaying exact offline government engine…';
  try{
   const assumptions=config();
   let data;
   if(isStatic())data=await evaluateBrowserCycle(assumptions,opts);
   else{const response=await fetch(new URL('api/cycle',import.meta.url),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(assumptions),signal:ctx.signal,redirect:'error'});
   data=await response.json();if(!response.ok)throw Error(data.error??'Scenario rejected.');}
   if(data.persisted!==false||data.summary.realWorldActionAllowed!==false||data.summary.actualDecisionAdopted!==false||data.summary.actualLedgerPostings.length!==0)throw Error('Unexpected actual-action state; result withheld.');
   if(ctx.signal.aborted)return;
   const s=data.summary,b=s.budgetCheck;
   status.textContent=isStatic()?'Browser scenario arithmetic completed. No canonical history or adoption.':'Read-only engine evaluation completed. No history write or adoption.';
   output.append(el('h3','Coordinated comparison'),table(['Budget check','Hypothetical value'],[['Shared assumed envelope',money(b.assumedSharedEnvelopeCents)],['Requested envelopes',money(b.requestedDepartmentEnvelopesCents)],['Envelope shortfall',money(b.envelopeShortfallCents)],['Fictional review',s.fictionalReview.status],['Fictional ballot',s.fictionalBallot?.status??'Not requested'],['Shared resource status',s.resourceCheck]]),el('h3','Prospective evaluation protocol'),table(['Metric','AI Halifax conditional bounds','No-additional-program bounds','Real Halifax'],s.prospectiveMetrics.map(m=>[m.metricId,m.aiHalifaxConditional.lower+'–'+m.aiHalifaxConditional.upper,m.noAdditionalProgramConditional.lower+'–'+m.noAdditionalProgramConditional.upper,'Unknown'])),el('h3','Resource checks'),table(['Pool','Assumed capacity','Known demand lower bound','Exact assumed demand','Status'],data.resources.map(r=>[r.poolId,r.assumedCapacity,r.knownAssumedDemandLowerBound,r.exactAssumedDemand,r.status])),el('p','Common model horizon and actual capacity remain unverified. No actual independent review, funding or outcome is established.','notice'),detail('Exact departmental alternatives and assumptions',data.departments),detail('Replay identity and complete result',s),detail('Submitted synthetic configuration',assumptions));
   if(isStatic())output.append(detail('Retained evidence and browser limits',{evidence:data.retainedEvidence,context:data.historicalContext,limits:data.limitations}));
  }catch(e){if(!ctx.signal.aborted){status.textContent='Scenario unavailable or rejected.';output.append(el('p',e.message,'notice'));}}
  finally{if(!ctx.signal.aborted)run.disabled=false;}
 });
 const actions=el('div','','toolbar');actions.append(example,exportButton,run);form.append(...groups,actions);panel.append(el('p','Uses the existing offline Python cycle through an explicit same-origin loopback bridge. No private database is opened. Blank shared resources are unknown. Fictional review and votes cannot establish independent or legal approval.'),status,form,output);
 if(isStatic()){
  status.textContent='Checking exact retained scenario context…';
  panel.append(el('p','The public workbench evaluates conditional arithmetic in the browser. Canonical Python snapshot and history replay remains local: python3 -m government.cycle < halifax-hypothetical-cycle.json. Browser results are not stored canonical decisions.','notice'));
  browserEvidence(opts).then(()=>{if(!ctx.signal.aborted){run.disabled=false;status.textContent='Browser scenario engine available; exact retained context checked.';}}).catch(()=>{if(!ctx.signal.aborted)status.textContent='Required retained scenario evidence unavailable. Browser evaluation blocked.';});return panel;
 }
 fetch(new URL('api/capabilities',import.meta.url),{signal:ctx.signal,redirect:'error'}).then(r=>r.ok?r.json():Promise.reject(Error('unavailable'))).then(v=>{if(ctx.signal.aborted)return;if(v.mode!=='local_read_only'||v.realWorldActionAllowed!==false||v.persisted!==false)throw Error('unsafe');run.disabled=false;status.textContent='Local read-only engine available. Declare explicit hypothetical assumptions.';}).catch(()=>{if(!ctx.signal.aborted)status.textContent='Local engine unavailable in this host. Export a configuration for the existing offline runner; no fake results.';});
 panel.append(historyPanel(ctx));
 return panel;
}
