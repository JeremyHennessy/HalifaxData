// Offline synthetic two-attempt timing study. No collection, persistent adoption or empirical validation.
function study(){
  function check(ok,msg){if(!ok)throw Error(msg)}
  // A two-attempt budget, one launch per tick, fixed declared feedback upper bound.
  // Outcomes are available only when their pending item matures, before that tick's launch.
  function simulate(mode,bound,deadline,lags,outcomes){
    let launches=[], pending=[], known=0, first=null;
    for(let t=0;t<=deadline;t++){
      for(const item of pending.filter(x=>x.due===t)){
        known+=outcomes[item.i]; if(known&&first===null)first=t;
      }
      pending=pending.filter(x=>x.due!==t);
      if(launches.length===2||t+bound>deadline)continue;
      const eligible=launches.length===0||mode==="fixed"||
        (known===0&&(pending.length===0||(mode==="deadline"&&t===deadline-bound)));
      if(eligible){
        const i=launches.length; launches.push(t);pending.push({i,due:t+lags[i]});
      }
    }
    check(!pending.length,"late outcome");
    return {attempts:launches.length,completed:known,first,launches};
  }
  let result={cases:0,lowerCost:0,objectiveLoss:0,laterFirstCompletion:0,
    fewerCompletions:0,stagedObjectiveLoss:0,overlapRescues:0};
  for(let bound=1;bound<=4;bound++)for(let a=1;a<=bound;a++)for(let b=1;b<=bound;b++)
    for(let deadline=0;deadline<=9;deadline++)for(let x=0;x<=1;x++)for(let y=0;y<=1;y++){
      const inputs=[bound,deadline,[a,b],[x,y]];
      const fixed=simulate("fixed",...inputs),staged=simulate("staged",...inputs),adaptive=simulate("deadline",...inputs);
      // Separate closed form: first attempt at zero if safe; second fixed attempt at one
      // if safe. Adaptive skips it only when the first success is known by the last safe launch.
      const n=Number(deadline>=bound)+Number(deadline>=bound+1);
      const m=n-Number(n===2&&x===1&&a<=deadline-bound);
      const expected=m===0?0:x+(m===2?y:0);
      check(fixed.attempts===n&&adaptive.attempts===m&&adaptive.completed===expected,"oracle mismatch");
      check(adaptive.attempts<=fixed.attempts,"resource overrun");
      result.cases++;
      result.lowerCost+=Number(adaptive.attempts<fixed.attempts);
      result.objectiveLoss+=Number(fixed.completed>0&&adaptive.completed===0);
      result.fewerCompletions+=Number(adaptive.completed<fixed.completed);
      result.laterFirstCompletion+=Number(adaptive.first!==null&&fixed.first!==null&&adaptive.first>fixed.first);
      result.stagedObjectiveLoss+=Number(fixed.completed>0&&staged.completed===0);
      result.overlapRescues+=Number(staged.completed===0&&adaptive.completed>0);
    }
  check(result.objectiveLoss===0,"first completion lost");
  const counterexample={bound:2,deadline:3,lags:[2,2],outcomes:[0,1]};
  const args=[2,3,[2,2],[0,1]];
  return {result,counterexample,example:Object.fromEntries(["fixed","staged","deadline"].map(k=>[k,simulate(k,...args)]))};
}
console.log(JSON.stringify(study(),null,2));
