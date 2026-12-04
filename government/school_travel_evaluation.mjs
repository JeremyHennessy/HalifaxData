/** Offline conditional aggregate evaluation; no acquisition, ranking or adoption. */
export const RESEARCH_GIT_BLOB = "d868747809d8d769584bc599c6afe061623a2cf4";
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
