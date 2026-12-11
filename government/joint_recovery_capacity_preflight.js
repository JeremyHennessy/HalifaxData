// Isolated synthetic shared-capacity preflight; no source requests or municipal actions.
function study(){
  // Joint synthetic service scheduling. No empirical timing or money estimates.
  const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
  function simulate(programs,adaptive){
    const rows=programs.map(p=>({...p, launched:0,known:0,first:null}));
    const pending=[], launches=[];
    const end=Math.max(...rows.map(p=>p.deadline));
    const queue=()=>rows.flatMap((p,i)=>Array.from({length:adaptive&&p.known>=p.target?0:p.lags.length-p.launched},()=>({i,last:p.deadline-p.bound}))).sort((a,b)=>a.last-b.last||a.i-b.i);
    const feasible=(q,t)=>q.every((j,k)=>t+k<=j.last);
    if(!feasible(queue(),0))return {admitted:false};
    let violation=false, violationAt=null;
    for(let t=0;t<=end;t++){
      for(let j=pending.length-1;j>=0;j--){
        const x=pending[j],p=rows[x.i];
        if(x.due===t){
          if(t<=p.deadline){p.known+=p.outcomes[x.attempt];if(p.known&&p.first===null)p.first=t;}
          pending.splice(j,1);
        }
      }
      if(pending.some(x=>t>=x.started+rows[x.i].bound)){
        violation=true;if(violationAt===null)violationAt=t;
      }
      const q=queue();
      if(violation||q.length===0)continue;
      assert(feasible(q,t),"invariant broken");
      const i=q[0].i,p=rows[i];
      const waiting=pending.some(x=>x.i===i);
      if(adaptive&&waiting&&feasible(q,t+1))continue;
      const attempt=p.launched++;
      launches.push({t,i,attempt});
      pending.push({i,attempt,started:t,due:t+p.lags[attempt]});
    }
    return {admitted:true,violation,violationAt,launches,allocation:rows.reduce((s,p)=>s+p.launched*p.cost,0),rows:rows.map(p=>({attempts:p.launched,completed:p.known,goal:p.known>=p.target,first:p.first}))};
  }
  const seq=(n,m)=>Array.from({length:m**n},(_,k)=>Array.from({length:n},(_,i)=>Math.floor(k/m**i)%m));
  let counts={fixtures:0,rejected:0,admitted:0,lowerAllocation:0,goalLoss:0,fewerCompletions:0,laterCompletion:0,violationsDetected:0,deadlineOnlyLossWithBadBound:0};
  let example=null,badExample=null;
  // Separate admission oracle: enumerate all interleavings of attempts for 2 programs.
  function oracle(p,t=0,a=0,b=0){
    if(a===p[0].lags.length&&b===p[1].lags.length)return true;
    return (a<p[0].lags.length&&t+p[0].bound<=p[0].deadline&&oracle(p,t+1,a+1,b))||
      (b<p[1].lags.length&&t+p[1].bound<=p[1].deadline&&oracle(p,t+1,a,b+1));
  }
  for(const n of [2,3])for(const boundA of [1,2])for(const boundB of [1,2])
  for(let da=2;da<=7;da++)for(let db=2;db<=7;db++)
  for(const oa of seq(n,2))for(const ob of seq(n,2))
  for(const la0 of seq(n,boundA))for(const lb0 of seq(n,boundB)){
    const p=[{bound:boundA,deadline:da,lags:la0.map(v=>v+1),outcomes:oa,cost:3,target:1},
      {bound:boundB,deadline:db,lags:lb0.map(v=>v+1),outcomes:ob,cost:7,target:1}];
    const f=simulate(p,false),a=simulate(p,true);
    counts.fixtures++;
    assert(f.admitted===oracle(p)&&a.admitted===f.admitted,"admission mismatch");
    if(!f.admitted){counts.rejected++;continue}
    counts.admitted++;
    assert(!a.violation&&!f.violation,"valid bound incorrectly rejected");
    assert(a.allocation<=f.allocation,"allocation overrun");
    for(const r of [a,f]){
      assert(new Set(r.launches.map(x=>x.t)).size===r.launches.length,"shared slot overrun");
      assert(r.launches.every(x=>x.t+p[x.i].bound<=p[x.i].deadline),"late planned launch");
    }
    const loss=f.rows.some((x,i)=>x.goal&&!a.rows[i].goal);
    counts.goalLoss+=Number(loss);assert(!loss,"objective lost");
    counts.lowerAllocation+=Number(a.allocation<f.allocation);
    counts.fewerCompletions+=Number(f.rows.some((x,i)=>x.completed>a.rows[i].completed));
    counts.laterCompletion+=Number(f.rows.some((x,i)=>x.first!==null&&a.rows[i].first!==null&&a.rows[i].first>x.first));
    if(!example&&a.allocation<f.allocation&&a.rows.every(x=>x.goal))example={p,f,a};
  }
  // Deliberately invalid lag contract. Check the stop mechanism, not deadline preservation.
  for(let da=3;da<=7;da++)for(let db=3;db<=7;db++)for(const oa of seq(2,2))for(const ob of seq(2,2)){
    const p=[{bound:1,deadline:da,lags:[2,1],outcomes:oa,cost:3,target:1},{bound:1,deadline:db,lags:[1,1],outcomes:ob,cost:7,target:1}];
    const a=simulate(p,true);
    if(!a.admitted||!a.violation)continue;
    counts.violationsDetected++;
    assert(a.launches.every(x=>x.t<a.violationAt),"launch after observed bound breach");
    // Compare against the same simulation under a valid conservative bound, not omniscience.
    const corrected=p.map((x,i)=>i===0?{...x,bound:2}:x);
    const valid=simulate(corrected,false);
    if(valid.admitted&&valid.rows.some((x,i)=>x.goal&&!a.rows[i].goal)){
      counts.deadlineOnlyLossWithBadBound++;
      if(!badExample)badExample={p,a,valid};
    }
  }
  return {counts,example,badExample};
}
console.log(JSON.stringify(study(), null, 2));
