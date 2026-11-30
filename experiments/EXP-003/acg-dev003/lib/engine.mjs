// ACG shared library · metering, expansion, search, induction, retention.
// Search/induction are generalised ports of the frozen M1-DEV-002 engine (frozen-src/engine.mjs 99818137…):
// same charging keys, same BFS-by-token-count order, same anti-unification and local MDL; the world is a parameter.
import {table,sameTable} from './worlds.mjs';
export class Limit extends Error{constructor(){super('budget');}}
export class Meter{
  constructor(cap){this.cap=cap;this.used=0;this.count={};this.local=Infinity;}
  charge=(key,n=1)=>{if(this.used+n>Math.min(this.cap,this.local))throw new Limit();this.used+=n;this.count[key]=(this.count[key]??0)+n;};
}
export const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
export const isVar=x=>typeof x==='string';
export function* bindings(arity,values=[0,1,2],prefix=[]){if(prefix.length===arity){yield prefix;return;}for(const k of values)yield* bindings(arity,values,[...prefix,k]);}
const arityOf=(op,lib)=>op.startsWith('s')||op.startsWith('m')?(lib.find(s=>s.id===op)?.arity??0):1;
export function expand(token,lib,charge=()=>{}){
  const [op,...args]=token;
  if(!(op.startsWith('s')))return [token];
  charge('expansion');
  const schema=lib.find(s=>s.id===op);if(!schema)throw Error('unknown '+op);
  return schema.body.flatMap(([head,...vs])=>expand([head,...vs.map(v=>isVar(v)?args[Number(v.slice(1))]:v)],lib,charge));
}
const legal=(word,world)=>word.every(([op,k])=>Number.isInteger(k)&&k>=0&&k<world.counts[op]);

// Token list policies for the search. Each token = {token, word, level, entry, binding}.
export function enumerateTokens(library,world,meter,{entries=library,filter=null}={}){
  const charge=meter.charge,out=[];
  for(const s of entries)for(const b of bindings(s.arity)){
    charge('binding');const word=expand([s.id,...b],library,charge);
    if(!legal(word,world)){charge('type_filter');continue;}
    if(filter&&!filter(s,b,word))continue;
    out.push({token:[s.id,...b],word,level:s.relations?.parents?.length?2:(s.id.startsWith('s')?1:0),entry:s.id,binding:b,expansionCharge:1+s.body.filter(t=>t[0].startsWith('s')).length});
  }
  return out;
}
export function tokenList(library,world,meter,policy,{seed=0,K=null,entries=null}={}){
  const atoms=world.atoms.map(t=>({token:t,word:[t],level:0,entry:null,binding:null,expansionCharge:0}));
  if(policy==='none')return atoms;
  let items=enumerateTokens(library,world,meter,{entries:entries??library});
  if(policy==='random'||policy==='randomK'){
    const r=rngLocal(seed^911);items=items.slice().sort(()=>r()-.5);if(K)items=items.slice(0,K);
  }else if(policy==='typeK'){
    items=items.filter(i=>i.word.length<=2);if(K)items=items.slice(0,K);
  }else if(policy==='all'){/* keep */}
  else if(Array.isArray(policy)){items=policy;}
  else if(policy!=='all')throw Error('policy '+policy);
  return [...items.reverse(),...atoms];
}
export function rngLocal(seed){let x=seed>>>0;return ()=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return x/4294967296;};}

// BFS over token counts; returns first k observation-consistent words passing `verify`.
export function search(task,library,world,meter,verify,{k=1,limit=65000,tokens=null,policy='all',seed=0,K=null,entries=null,onToken=null,canonical=true}={}){
  const {charge}=meter;meter.local=meter.used+limit;
  const list=tokens??tokenList(library,world,meter,policy,{seed,K,entries});
  const results=[],seenWords=new Set(),rejected=[],seen=new Map(),events=[];
  let candidates=0,status='exhausted';
  const queue=[{plan:[],word:[],sig:world.domain.slice(),length:0}];
  try{
    for(let cursor=0;cursor<queue.length;cursor++){
      const q=queue[cursor];if(q.length>=world.MAX)continue;
      for(const item of list){
        charge('candidate');candidates++;if(onToken)onToken(item,q);
        if(q.length+item.word.length>world.MAX)continue;
        charge('primitive',world.domain.length*item.word.length);
        const sig=q.sig.map(x=>item.word.reduce((y,t)=>world.step(y,t),x));
        const state=world.signature(sig),length=q.length+item.word.length;
        charge('semantic_index');
        const old=seen.get(state)??{min:Infinity,count:0},diversity=k===1?1:3;
        if(canonical&&(length>old.min+(k>1?1:0)||old.count>=diversity&&length>=old.min))continue;
        seen.set(state,{min:Math.min(length,old.min),count:length<old.min?1:old.count+1});
        const next={sig,length,word:[...q.word,...item.word],plan:[...q.plan,item.token]};
        queue.push(next);
        if(next.length&&task.examples.every(([x,y])=>{charge('observation');return next.sig[x]===y;})){
          const key=JSON.stringify(next.word);
          if(!seenWords.has(key)){
            charge('contract',next.word.length*world.domain.length);
            events.push({word:next.word,plan:next.plan,passed:Boolean(verify(next.word))});
            if(verify(next.word)){results.push(next);seenWords.add(key);}
            else if(rejected.length<20)rejected.push(next.word);
          }
          if(results.length>=k){status='quota';return {results,rejected,candidates,status,events,tokensInList:list.length};}
        }
      }
    }
  }catch(e){if(!(e instanceof Limit))throw e;status='budget';}
  finally{meter.local=Infinity;}
  return {results,rejected,candidates,status,events,tokensInList:list.length};
}
// Verifies a candidate word using the learner's public semantics (paid) against the task examples + full contract.
export const validateWord=(word,world,truth)=>{const t=table(world,word);return t!==null&&sameTable(t,truth);};

// ---------- induction (port of frozen induce; world-parameterised) ----------
function anti(a,b,charge){
  const map=new Map(),body=[],pairs=[];
  for(let i=0;i<a.length;i++){
    charge('anti_unify');
    if(a[i][0]!==b[i][0]||a[i].length!==b[i].length)return null;
    const term=[a[i][0]];
    for(let j=1;j<a[i].length;j++){
      charge('variable_binding');const x=a[i][j],y=b[i][j],key=x+':'+y;
      if(x===y){term.push(x);continue;}
      if(!map.has(key)){map.set(key,'v'+map.size);pairs.push([x,y]);}
      term.push(map.get(key));
    }
    body.push(term);
  }
  return map.size>0&&map.size<=2?{body,arity:map.size,witnesses:[pairs.map(p=>p[0]),pairs.map(p=>p[1])]}:null;
}
export function match(body,segment,charge=()=>{}){
  const args=[];
  for(let i=0;i<body.length;i++){
    charge('rewrite_match');if(body[i][0]!==segment[i]?.[0]||body[i].length!==segment[i].length)return null;
    for(let j=1;j<body[i].length;j++){
      charge('rewrite_binding');const x=body[i][j],y=segment[i][j];
      if(!isVar(x)){if(x!==y)return null;continue;}
      const k=Number(x.slice(1));if(args[k]!==undefined&&args[k]!==y)return null;args[k]=y;
    }
  }
  return args;
}
export function rewrite(word,lib,charge=()=>{}){
  const output=[];
  for(let i=0;i<word.length;){
    let found=false;
    for(const s of lib){if(s.relations?.parents?.length)continue;const a=match(s.body,word.slice(i,i+s.body.length),charge);if(a){output.push([s.id,...a]);i+=s.body.length;found=true;break;}}
    if(!found)output.push(word[i++]);
  }
  return output;
}
export const bits=word=>1+word.length+word.reduce((n,t)=>n+6+3*(t.length-1),0);
function saving(fragments,candidate,charge){
  let gain=0,support=0;const byTask=new Map();
  for(const x of fragments){charge('mdl_scan');const args=match(candidate.body,x.seq,charge);if(args&&!byTask.has(x.task)){byTask.set(x.task,args);gain+=bits(x.seq)-bits([[0,...args]]);support++;}}
  return {support,deltaBits:gain-bits(candidate.body)-4,bindings:[...byTask.values()]};
}
export function propose(history,library,meter,mode,stage,seed){
  const {charge}=meter,fragments=new Map(),proposed=new Map();
  const source=history.flatMap(h=>h.paths.map((p,i)=>({task:h.id,path:i,seq:p.word})));
  for(const x of source){
    const seq=mode==='R1'&&stage>0?rewrite(x.seq,library,charge):x.seq;
    for(let i=0;i<seq.length;i++)for(let n=2;n<=4&&i+n<=seq.length;n++){
      charge('fragment');const slice=seq.slice(i,i+n),shape=slice.map(t=>t[0]+'/'+t.length).join('|');
      const bucket=fragments.get(shape)??[];if(bucket.length<28)bucket.push({...x,seq:slice,start:i,end:i+n});fragments.set(shape,bucket);
    }
  }
  for(const bucket of fragments.values())for(let i=0;i<bucket.length;i++)for(let j=i+1;j<bucket.length;j++){
    charge('pair');if(bucket[i].task===bucket[j].task)continue;
    const c=anti(bucket[i].seq,bucket[j].seq,charge);if(!c)continue;
    const key=JSON.stringify(c.body);if(proposed.has(key)||library.some(s=>equal(s.body,c.body)))continue;
    const score=saving(bucket,c,charge);
    const parents=[...new Set(c.body.map(t=>t[0]).filter(x=>x.startsWith('s')))];
    proposed.set(key,{...c,...score,parents,stage,provenance:[{task:bucket[i].task,path:bucket[i].path,seq:bucket[i].seq},{task:bucket[j].task,path:bucket[j].path,seq:bucket[j].seq}],version:1});
  }
  const proposals=[...proposed.values()],r=rngLocal(seed);
  if(mode==='random')for(const c of proposals)c.random=r();
  const objective=mode==='random'?'random':mode==='frequency'?'support':'deltaBits';
  proposals.sort((a,b)=>{charge('selection_compare');return b[objective]-a[objective];});
  // frozen ordering rule: top-3 by objective, one exploration slot for non-positive, then the rest
  const ordered=[...proposals.slice(0,3),...proposals.slice(3).filter(c=>c.deltaBits<=0).slice(0,1),...proposals.slice(3).filter(c=>c.deltaBits>0)];
  return {ordered,bucketCount:fragments.size,proposalCount:proposals.length};
}
// Validation of a candidate against the finite contract: every legal binding must expand and the learner's
// public-execution table must equal the table of the expanded word (two interpreters agree). Charge as frozen.
export function validateCandidate(item,pool,world,meter){
  let valid=0,counter=null;const tables={};
  for(const b of bindings(item.arity)){
    const word=expand([item.id,...b],pool,meter.charge);
    meter.charge('schema_contract',Math.max(1,world.domain.length*word.length));
    const t=table(world,word);
    if(t!==null){valid++;tables[JSON.stringify(b)]=t;}else if(!counter)counter={binding:b,word};
  }
  return {valid,counter,tables};
}
export function induce(history,library,meter,mode,stage,validate,seed,world,{capacity=8,perBatch=4,minSupport=2,accept=null}={}){
  const {charge}=meter;
  const {ordered,bucketCount,proposalCount}=propose(history,library,meter,mode,stage,seed);
  const saved=[],notes=[];
  for(const c of ordered){
    charge('retention');
    if(library.length+saved.length>=capacity||saved.length>=perBatch||c.support<minSupport){notes.push({...c,status:'outside_capacity_or_support'});continue;}
    const item={...c,id:'s'+(library.length+saved.length)};const pool=[...library,...saved,item];
    const v=validateCandidate(item,pool,world,meter);
    if(v.counter||v.valid<2){notes.push({...item,status:'failed_contract',counter:v.counter,valid:v.valid});continue;}
    charge('library_store',Math.ceil(bits(item.body)/8));
    const obj=accept?accept(item,pool,v):{...item,valid:v.valid,accepted:true,relations:{parents:(item.parents??[]).map(id=>({id,version:1}))}};
    saved.push(obj);notes.push({...item,status:'accepted',valid:v.valid});
  }
  return {saved,notes,bucketCount,proposalCount};
}
export function exactSkills(history,library,meter,stage,{capacity=8}={}){
  const {charge}=meter,saved=[];
  for(const h of history)for(const p of h.paths.slice(0,1)){
    charge('index_update');if(saved.length+library.length>=capacity||p.word.length<2)continue;
    if([...library,...saved].some(s=>equal(s.body,p.word)))continue;
    charge('library_store',Math.ceil(bits(p.word)/8));
    saved.push({id:'s'+(saved.length+library.length),body:p.word,arity:0,stage,relations:{parents:[]},provenance:[{task:h.id}],version:1,accepted:true});
  }
  return saved;
}
