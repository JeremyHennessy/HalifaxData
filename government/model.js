function exactNonnegative(value,max,label){if(!Number.isSafeInteger(value)||value<0||value>max)throw new RangeError(label+" must be a bounded nonnegative integer");return value;}

export function cents(text){if(typeof text!=="string"||!(/^(0|[1-9][0-9]{0,8})(\.[0-9]{1,2})?$/.test(text)))throw new RangeError("Enter a nonnegative CAD amount, up to two decimals.");const [d,p=""]=text.split(".");return Number(d)*100+Number(p.padEnd(2,"0"));}

export function simulateAssessment({historicalCount,budgetCents,unitCostCents,staffCapacity}){
const n=exactNonnegative(historicalCount,1000000,"Historical count"),budget=exactNonnegative(budgetCents,99999999999,"Scenario budget"),cost=exactNonnegative(unitCostCents,99999999999,"Assumed cost"),staff=exactNonnegative(staffCapacity,1000000,"Staff capacity");if(cost===0)throw new RangeError("Cost must be positive; unsupported free work is not assumed.");
const budgetCapacity=Math.floor(budget/cost),completed=Math.min(n,staff,budgetCapacity),spend=completed*cost;
return {modelVersion:"assessment-capacity-v1",classification:"exploratory_arithmetic_not_prediction",horizon:"one hypothetical year",observed:{historicalCount:n,observationDate:null,currentBacklog:null},assumptions:{budgetCents:budget,unitCostCents:cost,staffCapacity:staff,newlyDiscoveredFacilities:0,scope:"Only historical never-assessed group; no inflows; no real staffing or costs inferred"},result:{budgetCapacity,completed,remaining:n-completed,spendCents:spend,unallocatedCents:budget-spend},noIntervention:{completed:0,remaining:n,spendCents:0,interpretation:"Counterfactual no additional assessments under this exercise, not forecast of actual government"},limitations:["Not current backlog, safety risk, predictive forecast, actual expenditure or verified savings.","User-selected cost and staffing are hypothetical CAD inputs.","No evidence of facility-level priority, overlap, procurement capacity, new demand or legal/fiscal approval."],decisionStatus:"not_authorized",realWorldActionAllowed:false};}

export function checkDecision({mode,authorityId,registry}){const entry=registry.register.find(x=>x.id===authorityId);return{mode,authorityId,status:"blocked_pending_review",reason:!["realistic","integrated"].includes(mode)?"Unknown mode":!entry?"Unmapped authority":"Action-level legal, fiscal, operational and independent audit review not established",assumedAdditionalAuthority:mode==="integrated",realWorldActionAllowed:false};}

export function verifyMap(m){if(m.mapping.length!==139||new Set(m.mapping.map(x=>x.id)).size!==139||m.collections.length!==26)throw Error("Mapping count mismatch");for(const r of m.mapping){if(!r.departments.length||r.departments.some(d=>!Object.hasOwn(m.departments,d)))throw Error("Unmapped reference: "+r.id);}for(const c of m.collections){if(c.completeSourceCoverage||c.scheduledRefreshConfigured||c.departments.some(d=>!Object.hasOwn(m.departments,d)))throw Error("Invalid collection routing");}return true;}

export function compareAssessmentAlternatives(input){
 const full=simulateAssessment(input);
 const specs=[['no_additional_work','No additional assessments',{budgetCents:0,staffCapacity:0}],['half_envelope','Half assumed budget',{budgetCents:Math.floor(input.budgetCents/2)}],['full_envelope','Full assumed budget',{}]];
 return specs.map(([id,label,changes])=>{const o=id==='full_envelope'?full:simulateAssessment({...input,...changes});return {id,label,assumptions:o.assumptions,result:o.result};});
}

export function evaluateMatchedSchoolTravel(input){
 const need=(ok,msg)=>{if(!ok)throw new Error(msg);};
 const keys=["pilotBefore","pilotAfter","comparisonBefore","comparisonAfter"];
 need(input&&typeof input==="object"&&!Array.isArray(input),"Input required");
 need(input.classification==="conditional_aggregate_evaluation","Conditional evaluation required");
 need(input.matchedWindows===true&&input.commonModeDefinition===true&&input.costHorizonMatchesPost===true,"Common observation and cost basis required");
 need(Number.isSafeInteger(input.incrementalCostCents),"Explicit signed incremental cost in cents required");
 const cells=keys.map(k=>{const x=input[k];need(x&&Number.isSafeInteger(x.activeTrips)&&Number.isSafeInteger(x.totalTrips)&&x.totalTrips>0&&x.activeTrips>=0&&x.activeTrips<=x.totalTrips,"Valid aggregate trip counts required: "+k);return [BigInt(x.activeTrips),BigInt(x.totalTrips)];});
 const gcd=(a,b)=>{a=a<0n?-a:a;while(b){[a,b]=[b,a%b];}return a;};
 const rational=(n,d)=>{need(d!==0n,"Zero denominator");if(d<0n){n=-n;d=-d;}const g=gcd(n,d);return [n/g,d/g];};
 const sub=(a,b)=>rational(a[0]*b[1]-b[0]*a[1],a[1]*b[1]);
 const out=a=>({numerator:a[0].toString(),denominator:a[1].toString()});
 const effect=sub(sub(cells[1],cells[0]),sub(cells[3],cells[2]));
 const standardized=rational(effect[0]*cells[1][1],effect[1]);
 return {classification:"conditional_matched_change_not_validated_causal_effect",activeShareChangePercentagePoints:out(rational(effect[0]*100n,effect[1])),standardizedIncrementalActiveTripEquivalents:out(standardized),incrementalCostCents:input.incrementalCostCents,costPerPositiveIncrementalTripCents:standardized[0]>0n?out(rational(BigInt(input.incrementalCostCents)*standardized[1],standardized[0])):null,empiricalValidationEstablished:false,causalEffectEstablished:false,optionRanked:false,actualDecisionAdopted:false,simulatedDecisionAdopted:false,modelAdmissionAllowed:false,actualLedgerPostings:[]};
}
