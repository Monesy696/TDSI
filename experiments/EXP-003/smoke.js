// EXP-003-SMOKE-001: deterministic synthetic design diagnostics; not confirmation.
function experiment() {
  "use strict";
  const config={version:"EXP-003-SMOKE-001",seeds:Array.from({length:24},(_,i)=>3100+i),steps:600,changeAt:300,verifyCosts:[1,3],losses:[6,30],fallback:2,execute:1,alpha:.12,fastAlpha:.35,slowAlpha:.035,initialFailure:.20,alphabet:6,maxExpanded:4,planLimit:2};
  const assert=(condition,message)=>{if(!condition)throw new Error(message)};
  const tests=[];
  function test(name,f){f();tests.push(name);}
  function rng(seed){let a=seed>>>0;return()=>{a=(Math.imul(1664525,a)+1013904223)>>>0;return a/4294967296;};}
  const scenarios=["certified","stationary_context","hidden_drift","unpredictable"];
  const policies=["direct","verify_all","periodic5","pooled_risk","context_ewma","context_adaptive","oracle_bound"];
  function events(seed,scenario){
    const random=rng(seed);
    return Array.from({length:config.steps},(_,i)=>{
      const node=Math.floor(random()*3),ctx=Math.floor(random()*2),loss=config.losses[Math.floor(random()*2)],v=config.verifyCosts[Math.floor(random()*2)];
      let q=[[.02,.30],[.08,.18],[.22,.04]][node][ctx];
      if(scenario==="certified")q=0;
      if(scenario==="unpredictable")q=.13;
      if(scenario==="hidden_drift"&&i>=config.changeAt){q=[[.38,.03],[.08,.38],[.03,.25]][node][ctx];}
      const bad=random()<q;
      return {node,ctx,loss,v,bad,q,certified:scenario==="certified",phase:i<config.changeAt?0:1};
    });
  }
  function runPolicy(es,policy){
    const init=()=>Array.from({length:6},()=>config.initialFailure);
    const pooled=Array.from({length:3},()=>config.initialFailure),estimate=init(),fast=init(),slow=init();
    const phases=Array.from({length:2},()=>({n:0,direct:0,audits:0,fallbacks:0,wrongDirect:0,highRiskDirect:0,highRiskWrong:0,resource:0,loss:0,total:0,estimatorUpdates:0,brier:0}));
    for(let i=0;i<es.length;i++){
      const e=es[i],k=e.node*2+e.ctx,rec=phases[e.phase];
      let predicted=null,verify=false;
      if(policy==="verify_all")verify=true;
      if(policy==="periodic5")verify=i%5===0;
      if(policy==="pooled_risk")predicted=pooled[e.node];
      if(policy==="context_ewma")predicted=estimate[k];
      if(policy==="context_adaptive")predicted=Math.max(fast[k],slow[k]);
      if(policy==="oracle_bound")predicted=e.q;
      if(predicted!==null){
        if(e.certified)predicted=0;
        verify=predicted*(e.loss-config.fallback)>e.v;
        rec.brier+=(predicted-Number(e.bad))**2;
      }
      rec.n++;rec.resource+=config.execute;
      if(verify){rec.audits++;rec.resource+=e.v;if(e.bad){rec.fallbacks++;rec.resource+=config.fallback;}}
      else {rec.direct++;if(e.loss===30)rec.highRiskDirect++;if(e.bad){rec.wrongDirect++;rec.loss+=e.loss;if(e.loss===30)rec.highRiskWrong++;}}
      const y=Number(e.bad);
      if(policy==="pooled_risk"){pooled[e.node]+=config.alpha*(y-pooled[e.node]);rec.estimatorUpdates++;}
      if(policy==="context_ewma"){estimate[k]+=config.alpha*(y-estimate[k]);rec.estimatorUpdates++;}
      if(policy==="context_adaptive"){fast[k]+=config.fastAlpha*(y-fast[k]);slow[k]+=config.slowAlpha*(y-slow[k]);rec.estimatorUpdates+=2;}
    }
    for(const r of phases){r.total=r.resource+r.loss;assert(r.direct+r.audits===r.n,"action count");assert(r.wrongDirect<=r.direct&&r.fallbacks<=r.audits,"outcome count");}
    const total=Object.fromEntries(Object.keys(phases[0]).map(k=>[k,phases[0][k]+phases[1][k]]));
    return {total,phases,hasPrediction:!["direct","verify_all","periodic5"].includes(policy)};
  }
  test("certified risk policies use no unnecessary audit",()=>{
    const es=events(3100,"certified");
    for(const p of ["pooled_risk","context_ewma","context_adaptive"]){
      const a=runPolicy(es,p).total;assert(a.audits===0&&a.loss===0&&a.resource===config.steps,p);
    }
  });
  test("perfect audit prevents simulated direct error losses",()=>{
    const e=events(3101,"hidden_drift"),r=runPolicy(e,"verify_all").total;
    assert(r.loss===0&&r.audits===e.length&&r.fallbacks===e.filter(x=>x.bad).length,"audit semantics");
  });
  test("fixed seed reproduces paired world",()=>assert(JSON.stringify(events(3103,"hidden_drift"))===JSON.stringify(events(3103,"hidden_drift")),"seed"));
  const trust=[];
  for(const seed of config.seeds)for(const scenario of scenarios){
    const es=events(seed,scenario);
    for(const policy of policies)trust.push({seed,scenario,policy,...runPolicy(es,policy)});
  }
  const mean=arr=>arr.reduce((a,b)=>a+b,0)/arr.length;
  const trustSummary=[];
  for(const scenario of scenarios)for(const policy of policies){
    const rows=trust.filter(x=>x.scenario===scenario&&x.policy===policy);
    const m=k=>mean(rows.map(x=>x.total[k]));
    trustSummary.push({scenario,policy,n:rows.length,mean_resource:m("resource"),mean_loss:m("loss"),mean_total:m("total"),mean_audits:m("audits"),mean_wrong_direct:m("wrongDirect"),mean_high_risk_wrong:m("highRiskWrong"),mean_estimator_updates:m("estimatorUpdates"),mean_brier:rows[0].hasPrediction?m("brier")/config.steps:null,post_change_total:mean(rows.map(x=>x.phases[1].total)),post_change_wrong_direct:mean(rows.map(x=>x.phases[1].wrongDirect))});
  }
  const trustPaired=scenarios.map(s=>{
    const deltas=config.seeds.map(seed=>{
      const a=trust.find(r=>r.seed===seed&&r.scenario===s&&r.policy==="context_adaptive").total;
      const b=trust.find(r=>r.seed===seed&&r.scenario===s&&r.policy==="context_ewma").total;
      return {seed,total:a.total-b.total,resource:a.resource-b.resource,loss:a.loss-b.loss,wrongDirect:a.wrongDirect-b.wrongDirect};
    });
    return {scenario:s,mean_total_delta:mean(deltas.map(x=>x.total)),mean_resource_delta:mean(deltas.map(x=>x.resource)),mean_loss_delta:mean(deltas.map(x=>x.loss)),wins:deltas.filter(x=>x.total<0).length,ties:deltas.filter(x=>x.total===0).length,losses:deltas.filter(x=>x.total>0).length,deltas};
  });
  // Abstract schemas are induced only from solved training traces, not target expressions.
  // Each action is [operation, parameter]. Equal varying columns become the same variable.
  function infer(traces){
    const width=traces[0].length,vars=[],schema=[];
    assert(traces.every(t=>t.length===width),"same trace length");
    for(let j=0;j<width;j++){
      const op=traces[0][j][0];
      assert(traces.every(t=>t[j][0]===op),"same operation shape");
      const col=traces.map(t=>t[j][1]);
      if(col.every(x=>x===col[0]))schema.push([op,{constant:col[0]}]);
      else {let i=vars.findIndex(v=>v.every((x,k)=>x===col[k]));if(i<0){i=vars.length;vars.push(col);}schema.push([op,{variable:i}]);}
    }
    return {schema,arity:vars.length,observations:traces.length,columnComparisons:width*traces.length};
  }
  function expand(schema,args){return schema.schema.map(([op,s])=>[op,"constant" in s?s.constant:args[s.variable]]);}
  const wrapTraces=[0,1,2].map(k=>[["L",k],["R",k]]);
  const schema1=infer(wrapTraces);
  function asWrapper(trace){
    if(trace.length!==2)return null;
    for(let k=0;k<config.alphabet;k++)if(JSON.stringify(expand(schema1,[k]))===JSON.stringify(trace))return ["W",k];
    return null;
  }
  const nestedTrain=[[0,1],[1,0],[2,1]].map(([a,b])=>[["L",a],["R",a],["L",b],["R",b]]);
  const compressed=nestedTrain.map(t=>[asWrapper(t.slice(0,2)),asWrapper(t.slice(2))]);
  assert(compressed.every(t=>t.every(Boolean)),"compress training");
  const schema2=infer(compressed);
  function unroll(abstract){return abstract.flatMap(([op,k])=>op==="W"?expand(schema1,[k]):[[op,k]]);}
  function evaluate(word,input){
    let out=input.slice();
    for(const [op,k] of word)out=op==="L"?[k,...out]:[...out,k];
    return out;
  }
  // Independent oracle uses prefix/suffix construction rather than executing transforms.
  function oracle(word,input){
    const left=word.filter(x=>x[0]==="L").map(x=>x[1]).reverse();
    const right=word.filter(x=>x[0]==="R").map(x=>x[1]);
    return [...left,...input,...right];
  }
  const inputs=[[99],[98,97]];
  const signature=word=>JSON.stringify(inputs.map(x=>oracle(word,x)));
  test("first schema shares varying parameter",()=>assert(schema1.arity===1&&schema1.schema[0][1].variable===schema1.schema[1][1].variable,"anti-unification"));
  test("second schema reconstructs nested demonstrations",()=>{for(let i=0;i<nestedTrain.length;i++){const params=compressed[i].map(t=>t[1]);assert(JSON.stringify(unroll(expand(schema2,params)))===JSON.stringify(nestedTrain[i]),"roundtrip");}});
  test("execution agrees with independent prefix/suffix oracle",()=>{for(let a=0;a<6;a++)for(let b=0;b<6;b++){const w=unroll(expand(schema2,[a,b]));for(const x of inputs)assert(JSON.stringify(oracle(w,x))===JSON.stringify(evaluate(w,x)),"oracle");}});
  const atoms=Array.from({length:config.alphabet},(_,k)=>[["L",k],["R",k]]).flat().map(x=>[x]);
  const exact=wrapTraces.concat(nestedTrain);
  const general=Array.from({length:6},(_,k)=>expand(schema1,[k]));
  const recursive=Array.from({length:6},(_,a)=>Array.from({length:6},(_,b)=>unroll(expand(schema2,[a,b])))).flat();
  const unique=words=>[...new Map(words.map(w=>[JSON.stringify(w),w])).values()];
  const modes=[{mode:"flat",symbols:atoms},{mode:"exact_skill",symbols:unique(atoms.concat(exact))},{mode:"param_schema",symbols:unique(atoms.concat(exact,general))},{mode:"recursive_schema",symbols:unique(atoms.concat(exact,general,recursive))}];
  function enumerate(symbols,limit){
    const output=new Set();let candidates=0,primitiveUnits=0,attempted=0;
    function visit(word,depth){if(depth===limit)return;for(const s of symbols){attempted++;const next=word.concat(s);if(next.length>config.maxExpanded)continue;candidates++;primitiveUnits+=next.length*inputs.length;output.add(signature(next));visit(next,depth+1);}}
    visit([],0);return {output,candidates,attempted,primitiveUnits};
  }
  // Test targets contain unseen parameter values and deliberately unstructured controls.
  const trainSig=new Set(exact.map(signature));
  const targetDefs=[];
  for(let a=0;a<6;a++)for(let b=0;b<6;b++)if(a>=3||b>=3){
    const w=[["L",a],["R",a],["L",b],["R",b]];
    targetDefs.push({family:"heldout_nested",a,b,word:w,signature:signature(w)});
    const control=[["L",a],["L",b],["R",(a+1)%6],["R",(b+2)%6]];
    targetDefs.push({family:"unstructured_control",a,b,word:control,signature:signature(control)});
  }
  for(let k=3;k<6;k++){const word=[["L",k],["R",k]];targetDefs.push({family:"heldout_single",k,word,signature:signature(word)});}
  const seen=new Set(),targets=targetDefs.filter(t=>{const key=t.family+"|"+t.signature;if(trainSig.has(t.signature)||seen.has(key))return false;seen.add(key);return true;});
  const full=enumerate(atoms,config.maxExpanded);
  test("all held-out targets reachable with same primitive language",()=>assert(targets.every(t=>full.output.has(t.signature)),"expressivity parity"));
  const abstraction=[];
  for(const a of modes.concat([{mode:"flat_full_depth_reference",symbols:atoms}])){
    for(const depth of a.mode==="flat_full_depth_reference"?[4]:[1,2]){
      const r=enumerate(a.symbols,depth);
      const byFamily=Object.fromEntries([...new Set(targets.map(x=>x.family))].map(f=>{
        const ts=targets.filter(t=>t.family===f);
        return [f,{total:ts.length,covered:ts.filter(t=>r.output.has(t.signature)).length}];
      }));
      abstraction.push({mode:a.mode,planLimit:depth,symbols:a.symbols.length,semanticCoverage:r.output.size,attempted:r.attempted,candidates:r.candidates,expandedPrimitiveProbeUnits:r.primitiveUnits,byFamily,coveredTargetIndices:targets.flatMap((t,i)=>r.output.has(t.signature)?[i]:[])});
    }
  }
  test("learned schema does not create primitive-unreachable semantics",()=>{for(const m of modes){const r=enumerate(m.symbols,2);assert([...r.output].every(x=>full.output.has(x)),m.mode);}});
  return {config,tests,trust,trustSummary,trustPaired,abstraction:{training:{wrapTraces,nestedTrain,compressed,schema1,schema2},targets,results:abstraction,limitations:["Representation reachability diagnostic, not blind synthesis or new problem-space growth.","Common high-level plan limit and expanded depth, not equal computational resources; full flat reference permits depth four.","Schema induction is ordinary anti-unification; no exclusive TDSI claim.","Training demonstrations are supplied solved traces equally to library variants; target family favors structural reuse by construction."]}};
}
console.log(JSON.stringify(experiment(),null,2));
