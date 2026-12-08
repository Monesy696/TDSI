import {atoms,counts,domain,MAX,publicStep,signature,random} from './world.mjs';
export class Limit extends Error{}
export class Meter{
 constructor(cap){this.cap=cap;this.used=0;this.count={};this.local=Infinity;}
 charge=(key,n=1)=>{
  if(this.used+n>Math.min(this.cap,this.local))throw new Limit('budget');
  this.used+=n;this.count[key]=(this.count[key]??0)+n;
 };
}
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
const variable=x=>typeof x==='string';
const nArgs=(op,lib)=>op.startsWith('s')?lib.find(s=>s.id===op).arity:1;
export function expand(token,lib,charge=()=>{}){
 const [op,...args]=token;
 if(!op.startsWith('s'))return [token];
 charge('expansion');
 const schema=lib.find(s=>s.id===op);
 return schema.body.flatMap(([head,...vs])=>expand([head,...vs.map(v=>variable(v)?args[Number(v.slice(1))]:v)],lib,charge));
}
function* bindings(arity,prefix=[]){
 if(prefix.length===arity){yield prefix;return;}
 for(let k=0;k<3;k++)yield* bindings(arity,[...prefix,k]);
}
export function search(task,library,meter,verify,{k=1,limit=9000,canonical=true}={}){
 const {charge}=meter; meter.local=meter.used+limit;
 const original=domain, results=[], seenWords=new Set(), rejected=[];
 const queue=[{plan:[],word:[],sig:original,length:0}],seen=new Map();
 let candidates=0,status='exhausted';
 try{
  const tokens=atoms.map(token=>({token,word:[token]}));
  for(const s of library){
   for(const binding of bindings(s.arity)){
    charge('binding');
    const token=[s.id,...binding],word=expand(token,library,charge);
    if(word.some(([op,k])=>k>=counts[op])){charge('type_filter');continue;}
    tokens.unshift({token,word});
   }
  }
  for(let cursor=0;cursor<queue.length;cursor++){
   const q=queue[cursor];
   if(q.length>=MAX)continue;
   for(const item of tokens){
    charge('candidate');candidates++;
    if(q.length+item.word.length>MAX)continue;
    charge('primitive',domain.length*item.word.length);
    const sig=q.sig.map(x=>item.word.reduce((y,[op,p])=>publicStep(y,op,p),x));
    const state=signature(sig), length=q.length+item.word.length;
    charge('semantic_index');
    const old=seen.get(state)??{min:Infinity,count:0};
    const diversity=k===1?1:3;
    if(canonical&&(length>old.min+(k>1?1:0)||old.count>=diversity&&length>=old.min))continue;
    seen.set(state,{min:Math.min(length,old.min),count:length<old.min?1:old.count+1});
    const next={sig,length,word:[...q.word,...item.word],plan:[...q.plan,item.token]};
    queue.push(next);
   if(next.length&&task.examples.every(([x,y])=>{charge('observation');return next.sig[x]===y;})){
    const key=JSON.stringify(next.word);
    if(!seenWords.has(key)){
     charge('contract',next.word.length*domain.length);
     if(verify(next.word)){results.push(next);seenWords.add(key);}
     else if(rejected.length<20)rejected.push(next.word);
    }
    if(results.length>=k){status='quota';return {results,rejected,candidates,status};}
   }

   }
  }
 }catch(e){if(!(e instanceof Limit))throw e;status='budget';}
 finally{meter.local=Infinity;}
 return {results,rejected,candidates,status};
}
function anti(a,b,charge){
 const map=new Map(),body=[],pairs=[];
 for(let i=0;i<a.length;i++){
  charge('anti_unify');
  if(a[i][0]!==b[i][0]||a[i].length!==b[i].length)return null;
  const term=[a[i][0]];
  for(let j=1;j<a[i].length;j++){
   charge('variable_binding');
   const x=a[i][j],y=b[i][j],key=x+':'+y;
   if(x===y){term.push(x);continue;}
   if(!map.has(key)){map.set(key,'v'+map.size);pairs.push([x,y]);}
   term.push(map.get(key));
  }
  body.push(term);
 }
 return map.size>0&&map.size<=2?{body,arity:map.size,witnesses:[pairs.map(p=>p[0]),pairs.map(p=>p[1])]}:null;
}
function match(body,segment,charge){
 const args=[];
 for(let i=0;i<body.length;i++){
  charge('rewrite_match');
  if(body[i][0]!==segment[i]?.[0]||body[i].length!==segment[i].length)return null;
  for(let j=1;j<body[i].length;j++){
   charge('rewrite_binding');
   const x=body[i][j], y=segment[i][j];
   if(!variable(x)){if(x!==y)return null;continue;}
   const k=Number(x.slice(1));
   if(args[k]!==undefined&&args[k]!==y)return null;
   args[k]=y;
  }
 }
 return args;
}
function rewrite(word,lib,charge){
 const output=[];
 for(let i=0;i<word.length;){
  let found=false;
  for(const s of lib){
   if(s.parents.length)continue;
   const a=match(s.body,word.slice(i,i+s.body.length),charge);
   if(a){output.push([s.id,...a]);i+=s.body.length;found=true;break;}
  }
  if(!found)output.push(word[i++]);
 }
 return output;
}
// Prefix code: unary sequence size (n ones plus zero), fixed 6-bit token head,
// 1-bit argument variant and 2-bit argument; dictionary entries use same code.
// 6-bit head covers twelve public operations/values and the bounded dictionary.
const bits=word=>1+word.length+word.reduce((n,t)=>n+6+3*(t.length-1),0);
function saving(fragments,candidate,charge){
 // One nonoverlapping occurrence per distinct task. Count bodies, calls and residual sequence.
 let gain=0,support=0;
 const byTask=new Map();
 for(const x of fragments){
  charge('mdl_scan');
  const args=match(candidate.body,x.seq,charge);
  if(args&&!byTask.has(x.task)){byTask.set(x.task,args);gain+=bits(x.seq)-bits([[0,...args]]);support++;}
 }
 return {support,deltaBits:gain-bits(candidate.body)-4,bindings:[...byTask.values()]};
}
export function induce(history,library,meter,mode,stage,validate,seed){
 const {charge}=meter, fragments=new Map(),proposed=new Map(),notes=[];
 const source=history.flatMap(h=>h.paths.map((p,i)=>({task:h.id,path:i,seq:p.word})));
 for(const x of source){
  const seq=mode==='R1'&&stage>0?rewrite(x.seq,library,charge):x.seq;
  for(let i=0;i<seq.length;i++)for(let n=2;n<=4&&i+n<=seq.length;n++){
   charge('fragment');
   const slice=seq.slice(i,i+n), shape=slice.map(t=>t[0]+'/'+t.length).join('|');
   const bucket=fragments.get(shape)??[];
   if(bucket.length<28)bucket.push({...x,seq:slice,start:i,end:i+n});
   fragments.set(shape,bucket);
  }
 }
 for(const bucket of fragments.values()){
  for(let i=0;i<bucket.length;i++)for(let j=i+1;j<bucket.length;j++){
   charge('pair');
   if(bucket[i].task===bucket[j].task)continue;
   const c=anti(bucket[i].seq,bucket[j].seq,charge);if(!c)continue;
   const key=JSON.stringify(c.body);
   if(proposed.has(key)||library.some(s=>equal(s.body,c.body)))continue;
   const score=saving(bucket,c,charge);
   const parents=[...new Set(c.body.map(t=>t[0]).filter(x=>x.startsWith('s')))];
   proposed.set(key,{...c,...score,parents,stage,provenance:[bucket[i],bucket[j]],
    contract:{input:'integer 0..10',output:'integer 0..10',binding:'each argument 0..2; primitive arities apply'},version:1});
  }
 }
 const proposals=[...proposed.values()],rng=random(seed);
 if(mode==='random')for(const c of proposals)c.random=rng();
 const objective=mode==='random'?'random':mode==='frequency'?'support':'deltaBits';
 proposals.sort((a,b)=>{charge('selection_compare');return b[objective]-a[objective];});
 // Same one exploration slot in the four accepted candidates.
 const ordered=[...proposals.slice(0,3),...proposals.slice(3).filter(c=>c.deltaBits<=0).slice(0,1),
                ...proposals.slice(3).filter(c=>c.deltaBits>0)];
 const saved=[];
 for(const c of ordered){
  const id='s'+(library.length+saved.length);
  charge('retention');
  if(library.length+saved.length>=8||saved.length>=4||c.support<2){
   notes.push({...c,status:'outside_capacity_or_support'});continue;
  }
  const item={...c,id};
  const pool=[...library,...saved,item];
  let valid=0, counter=null;
  for(const binding of bindings(item.arity)){
   const word=expand([id,...binding],pool,charge);
   charge('schema_contract',Math.max(1,domain.length*word.length));
   if(validate(word))valid++;
   else if(!counter)counter={binding,word};
  }
  if(counter||valid<2){notes.push({...item,status:'failed_contract',counter,valid});continue;}
  charge('library_store',Math.ceil(bits(item.body)/8));
  saved.push({...item,valid,accepted:true});notes.push({...item,status:'accepted',valid});
 }
 return {saved,notes,bucketCount:fragments.size};
}
export function exactSkills(history,library,meter,stage){
 const {charge}=meter;
 const saved=[];
 for(const h of history)for(const p of h.paths.slice(0,1)){
  charge('index_update');
  if(saved.length+library.length>=8||p.word.length<2)continue;
  if([...library,...saved].some(s=>equal(s.body,p.word)))continue;
  charge('library_store',Math.ceil(bits(p.word)/8));
  saved.push({id:'s'+(saved.length+library.length),body:p.word,arity:0,stage,parents:[],provenance:[h.id],
              version:1,accepted:true});
 }
 return saved;
}
