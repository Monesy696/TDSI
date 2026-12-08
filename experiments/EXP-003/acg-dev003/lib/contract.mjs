// ACG shared library · abstraction objects with applicability contracts (ACG-2).
// Four evidence levels are kept separate: formal legality (type), behaviour table on the finite domain
// (table), a lossy closed-form contract (contract), and task-level net benefit (measured elsewhere).
import {table,sameTable} from './worlds.mjs';
import {bindings,expand,bits,rngLocal} from './engine.mjs';
const mod11=x=>((x%11)+11)%11;
const inv=a=>{for(let i=1;i<11;i++)if(mod11(a*i)===1)return i;return null;};

export function adoptFrozen(e,lib){return {...e,version:e.version??1,relations:{parents:(e.parents??[]).map(id=>({id,version:lib?.find(x=>x.id===id)?.version??1}))},status:e.accepted?'accepted-no-contract':'candidate'};}
export function features(world,t){
  const image=new Set(t),idem=t.every((y,i)=>t[y]===y);
  const f={imageSize:image.size,injective:image.size===world.domain.length,idempotent:idem,fixedPoints:t.filter((y,i)=>y===i).length};
  if(world.name==='z11'){
    // Bounded contract language: at most MAX_REGIONS affine/constant regions; irregular tables become 'other'.
    const MAX_REGIONS=3,N=world.domain.length,regions=[];let i=0;
    const fit=j=>{ // affine or constant fit on inputs i..j, exact or null
      if(j===i)return {a:0,b:t[i]};
      if(t.slice(i,j+1).every(y=>y===t[i]))return {a:0,b:t[i]};
      const ia=inv(mod11(j-i));if(ia===null)return null;
      const a=mod11(ia*mod11(t[j]-t[i])),b=mod11(t[i]-a*i);
      return t.slice(i,j+1).every((y,k)=>mod11(a*(i+k)+b)===y)?{a,b}:null;
    };
    while(i<N){
      let end=i,best=fit(i);
      for(let j=i+1;j<N;j++){const f=fit(j);if(!f)break;end=j;best=f;}
      regions.push({lo:i,hi:end,rule:best.a===0?{kind:'const',b:best.b}:{kind:'affine',a:best.a,b:best.b}});i=end+1;
    }
    f.regions=regions;f.regionCount=regions.length;f.overflow=regions.length>MAX_REGIONS;
    if(f.overflow)f.regions=regions.slice(0,MAX_REGIONS); // inputs beyond the third region are 'other'
  }else{
    const byLen=new Map();
    t.forEach((y,i)=>{const L=world.domain[i].length;byLen.set(L,(byLen.get(L)??new Set()).add(y.length));});
    f.lengthMap=Object.fromEntries([...byLen].map(([L,s])=>[L,[...s].sort()]));
    f.image=[...image];
  }
  return f;
}
// Build the object from an induced candidate after validation. Tables are those already paid for.
export function makeObject(cand,pool,world,meter,extra={}){
  const tables={},contract={},words={};pool=pool.some(p=>p.id===cand.id)?pool:[...pool,cand];
  for(const b of bindings(cand.arity)){
    const word=expand([cand.id,...b],pool,meter?.charge??(()=>{}));
    const t=table(world,word);if(!t)continue;
    tables[JSON.stringify(b)]=t;words[JSON.stringify(b)]=word;contract[JSON.stringify(b)]=features(world,t);
  }
  const observed=[...new Set((cand.provenance??[]).flatMap(p=>p.seq?matchArgs(cand.body,p.seq):[]).flat())];
  return {id:cand.id,version:1,body:cand.body,arity:cand.arity,stage:cand.stage,
    parameters:Array.from({length:cand.arity},(_,i)=>({name:'v'+i,observed:observed.filter(v=>Number.isInteger(v)),validated:[...bindings(cand.arity)].map(b=>b[i]).filter((v,i,a)=>a.indexOf(v)===i)})),
    types:{input:world.name,output:world.name,binding:'integer head parameter 0..counts-1'},
    relations:{parents:(cand.parents??[]).map(id=>({id,version:pool.find(p=>p.id===id)?.version??1})),
      after:[...new Set((cand.provenance??[]).flatMap(p=>p.seq?[p.seq.at(-1)?.[0]]:[]))],
      before:[...new Set((cand.provenance??[]).flatMap(p=>p.seq?[p.seq[0]?.[0]]:[]))]},
    domain:{world:world.name,states:world.domain.length,defined:'all'},
    contract,deps:(cand.parents??[]).map(id=>({id,version:pool.find(p=>p.id===id)?.version??1})),
    evidence:{support:cand.support,deltaBits:cand.deltaBits,valid:cand.valid??Object.keys(tables).length,provenanceTasks:[...new Set((cand.provenance??[]).map(p=>p.task))],
      method:'finite-domain public execution; two interpreters agree'},
    counterexamples:[],costs:{storageBytes:JSON.stringify({body:cand.body,contract}).length},provenance:cand.provenance??[],status:'candidate',...extra,tables,words};
}
function matchArgs(body,seq){const args=[];for(let i=0;i<body.length&&i<seq.length;i++)for(let j=1;j<body[i].length;j++){const x=body[i][j];if(typeof x==='string')args[Number(x.slice(1))]=seq[i][j];}return args.filter(v=>v!==undefined);}
// Applicability predictors. `examples` are [inputIndex, outputValue] pairs visible to the learner.
export function predict(obj,binding,examples,world,level){
  const key=JSON.stringify(binding);
  if(binding.length!==obj.arity||binding.some(v=>!Number.isInteger(v)||v<0||v>2))return {applicable:false,reason:'type',cost:1};
  const word=obj.words?.[key]??expand([obj.id,...binding],[obj],()=>{});
  if(word.length>world.MAX||word.some(([op,k])=>!(k<world.counts[op])))return {applicable:false,reason:'length/type',cost:1};
  if(level==='type')return {applicable:true,reason:'type',cost:1};
  const t=obj.tables[key];if(!t)return {applicable:null,reason:'no-table',cost:1};
  if(level==='table'){
    for(const [x,y] of examples)if(t[x]!==y)return {applicable:false,reason:'example-mismatch',cost:examples.length};
    return {applicable:true,reason:'examples-match-table',cost:examples.length};
  }
  if(level==='contract'){
    const f=obj.contract[key];let undetermined=false;const cost=()=>examples.length+2;
    if(!f)return {applicable:null,reason:'no-contract',cost:1};
    for(const [x,y] of examples){
      if(world.name==='strings'&&!f.image.includes(y))return {applicable:false,reason:'image',cost:cost()};
      if(world.name==='z11'){
        const r=f.regions.find(r=>x>=r.lo&&x<=r.hi);
        const p=r?(r.rule.kind==='const'?r.rule.b:mod11(r.rule.a*x+r.rule.b)):null;
        if(p===null){undetermined=true;continue;}
        if(p!==y)return {applicable:false,reason:'region-rule',cost:cost()};
      }else{
        const L=world.domain[x].length,out=f.lengthMap[L];
        if(!out)return {applicable:false,reason:'length-map',cost:cost()};
        if(!out.includes(y.length))return {applicable:false,reason:'length-change',cost:cost()};
        undetermined=true; // string contract predicts length only, not content
      }
    }
    if(f.injective){const seen=new Map();for(const [x,y] of examples){if(seen.has(y)&&seen.get(y)!==x)return {applicable:false,reason:'injectivity',cost:cost()};seen.set(y,x);}}
    return {applicable:undetermined?null:true,reason:undetermined?'contract-partial':'contract',cost:cost()};
  }
  throw Error('level');
}
// Harness-side revalidation after a world change: recompute tables and compare.
export function revalidate(obj,world,meter,pool=[obj]){
  let changed=0;const fresh={};
  for(const b of bindings(obj.arity)){
    const word=expand([obj.id,...b],pool,meter.charge);meter.charge('schema_contract',Math.max(1,world.domain.length*word.length));
    const t=table(world,word);fresh[JSON.stringify(b)]=t;
    if(!sameTable(obj.tables[JSON.stringify(b)]??[],t??[]))changed++;
  }
  return {changed,fresh};
}
// Independent test instances for applicability prediction (harness holds truth; learner sees examples only).
export function contractTests(world,objects,seed,{perObject=6,exampleCount=5}={}){
  const r=rngLocal(seed),instances=[];
  const pick=a=>a[Math.floor(r()*a.length)];
  const examplesOf=t=>{const idx=[...world.domain.keys()].sort(()=>r()-.5).slice(0,exampleCount);return idx.map(i=>[i,t[i]]);};
  const synonyms=new Map();
  if(world.name==='z11'){ // index short words by table for synonym construction
    for(const a of world.atoms)for(const b of world.atoms){const t=table(world,[a,b]);const k=t.join();synonyms.set(k,[...(synonyms.get(k)??[]),[a,b]]);}
  }
  for(const obj of objects){
    const legal=[...bindings(obj.arity)].filter(b=>obj.tables[JSON.stringify(b)]);
    if(!legal.length)continue;
    const chosen=[...legal].sort(()=>r()-.5).slice(0,Math.ceil(perObject/2));
    for(const b of chosen){
      const key=JSON.stringify(b),t=obj.tables[key];
      const push=(kind,truth,ex,applicable,meta={})=>instances.push({id:'ct-'+instances.length,kind,object:obj.uid??obj.id,binding:b,examples:ex,truth,applicable,...meta});
      const ex=examplesOf(t);
      push('satisfy',t,ex,true);
      const syn=synonyms.get(t.join())?.find(w=>JSON.stringify(obj.words[JSON.stringify(b)])!==JSON.stringify(w));
      if(syn)push('synonym',t,ex,true,{witness:syn});
      const mutated=ex.map(([x,y],i)=>i===0?[x,world.domain[(world.domain.indexOf(y)+1)%world.domain.length]]:[x,y]);
      push('feature_violate',t.map((y,i)=>i===ex[0][0]?mutated[0][1]:y),mutated,false,{violatedInput:ex[0][0]});
      const wrong=t.map((y,i)=>ex.some(([x])=>x===i)?y:pick(world.domain.filter(v=>v!==y)));
      push('sample_consistent_wrong',wrong,ex,false);
      const word=obj.words[key];
      const m=word[Math.floor(r()*word.length)].slice();const alt=[...word];const idx=alt.indexOf(m);alt[idx]=[m[0],(m[1]+1)%world.counts[m[0]]];
      if(JSON.stringify(alt)!==JSON.stringify(word)){const tt=table(world,alt);if(tt&&!sameTable(tt,t))push('near_syntax',tt,examplesOf(tt),false,{witness:alt});}
      const other=legal.find(x=>JSON.stringify(x)!==key&&!sameTable(obj.tables[JSON.stringify(x)],t));
      if(other)push('param_cross',obj.tables[JSON.stringify(other)],examplesOf(obj.tables[JSON.stringify(other)]),false,{otherBinding:other});
      if(word.length<world.MAX){const ext=[...word,pick(world.atoms)];const tt=table(world,ext);if(tt&&!sameTable(tt,t))push('compose_fail',tt,examplesOf(tt),false,{witness:ext});}
    }
  }
  return instances;
}
