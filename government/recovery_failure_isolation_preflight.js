// Offline synthetic launch-slot failure isolation; no municipal action, actual data or empirical claim.
function study(){
 const ok=(v,m)=>{if(!v)throw Error(m)};
 function run(ps,policy){
  const p=ps.map(x=>({...x,n:0,done:0,first:null,breach:null}));
  const pending=[],launches=[],events=[];
  let frozen=false;
  const queue=()=>p.flatMap((x,i)=>x.breach!==null&&policy==="isolate"||x.done>=1?[]:Array.from({length:x.lags.length-x.n},()=>({i,last:x.deadline-x.bound}))).sort((a,b)=>a.last-b.last||a.i-b.i);
  const fit=(q,t)=>q.every((j,k)=>t+k<=j.last);
  if(!fit(queue(),0))return {admit:false};
  const end=Math.max(...p.map(x=>x.deadline));
  for(let t=0;t<=end;t++){
   for(let k=pending.length-1;k>=0;k--){
    const a=pending[k],x=p[a.i];
    if(a.due===t){if(t<=x.deadline&&x.outcomes[a.n]){x.done++;if(x.first===null)x.first=t;}events.push({type:"result",i:a.i,n:a.n,t});pending.splice(k,1);}
   }
   for(const a of pending){const x=p[a.i];if(t>=a.start+x.bound&&x.breach===null){x.breach=t;events.push({type:"breach",i:a.i,t});if(policy==="global")frozen=true;}}
   const q=queue();if(frozen||!q.length)continue;
   ok(fit(q,t),"remaining launch feasibility");
   const i=q[0].i,x=p[i];
   if(pending.some(a=>a.i===i)&&fit(q,t+1))continue;
   const n=x.n++;
   launches.push({i,n,t});pending.push({i,n,start:t,due:t+x.lags[n]});
  }
  const cost=p.reduce((s,x)=>s+x.n*x.cost,0);
  return {admit:true,cost,launches,events,rows:p.map(x=>({n:x.n,done:x.done,first:x.first,breach:x.breach}))};
 }
 function oracle(ps,counts=ps.map(()=>0),t=0){
  if(counts.every((n,i)=>n===ps[i].lags.length))return true;
  return ps.some((p,i)=>counts[i]<p.lags.length&&t+p.bound<=p.deadline&&oracle(ps,counts.map((n,j)=>n+Number(i===j)),t+1));
 }
 const c={fixtures:0,admitted:0,rejected:0,observedBreachCases:0,healthyGoalComparisons:0,healthyGoalsRestored:0,healthyGoalLoss:0,healthyOracleMismatch:0,extraAllocationCases:0,lessAllocationCases:0,equalAllocationCases:0,allValidParity:0,multiBreachCases:0,missedBreachedProgramGoals:0};
 let example=null;
 for(let da=2;da<=7;da++)for(let db=2;db<=7;db++)for(let dc=2;dc<=7;dc++)
 for(let mask=0;mask<8;mask++)for(let outcomes=0;outcomes<64;outcomes++){
  const ps=[da,db,dc].map((deadline,i)=>({deadline,bound:1+(i===1?1:0),cost:[3,7,11][i],lags:[1+(i===1?1:0)+((mask>>i)&1),1],outcomes:[(outcomes>>(2*i))&1,(outcomes>>(2*i+1))&1]}));
  const g=run(ps,"global"),a=run(ps,"isolate");c.fixtures++;
  ok(g.admit===a.admit&&a.admit===oracle(ps),"admission oracle mismatch");
  if(!a.admit){c.rejected++;continue;}c.admitted++;
  for(const r of [g,a]){
   ok(new Set(r.launches.map(x=>x.t)).size===r.launches.length,"slot overlap");
   ok(r.launches.every(x=>x.t+ps[x.i].bound<=ps[x.i].deadline),"unsafe launch");
   ok(r.cost===r.launches.reduce((s,x)=>s+ps[x.i].cost,0),"cost mismatch");
   ok(r.rows.every((x,i)=>x.n<=ps[i].lags.length&&x.done<=x.n),"cohort exceeded");
  }
  ok(a.launches.every(x=>a.rows[x.i].breach===null||x.t<a.rows[x.i].breach),"launch after own breach");
  const breaches=a.rows.filter(x=>x.breach!==null).length;
  if(breaches)c.observedBreachCases++;
  if(breaches>1)c.multiBreachCases++;
  if(mask===0){ok(JSON.stringify(g)===JSON.stringify(a),"valid bound parity");c.allValidParity++;}
  if(a.cost>g.cost)c.extraAllocationCases++;else if(a.cost<g.cost)c.lessAllocationCases++;else c.equalAllocationCases++;
  for(let i=0;i<3;i++){
   if((mask>>i)&1){if(a.rows[i].breach!==null&&a.rows[i].done===0)c.missedBreachedProgramGoals++;continue;}
   c.healthyGoalComparisons++;
   const attainable=ps[i].outcomes.some(Boolean);
   if(Boolean(a.rows[i].done)!==attainable)c.healthyOracleMismatch++;
   if(g.rows[i].done&&!a.rows[i].done)c.healthyGoalLoss++;
   if(!g.rows[i].done&&a.rows[i].done){c.healthyGoalsRestored++;if(!example)example={ps,g,a};}
  }
 }
 ok(c.healthyOracleMismatch===0&&c.healthyGoalLoss===0,"healthy objective regression");
 return {c,example};
}
console.log(JSON.stringify(study(), null, 2));
