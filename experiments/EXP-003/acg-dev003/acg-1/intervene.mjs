// ACG-1 · Frozen-library causal intervention.
// Same frozen R1/720k libraries, same tasks, same probe budget; only the token policy changes.
// Policy 'on' must reproduce the archived final-checkpoint probes byte-for-byte (positive control).
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {atoms,counts,domain,MAX,publicStep,signature,random} from './frozen-src/world.mjs';
import {split,visible,check} from './frozen-src/oracle.mjs';
import {Meter,expand} from './frozen-src/engine.mjs';

const here=path.dirname(fileURLToPath(import.meta.url));
const frozen=JSON.parse(fs.readFileSync(path.join(here,'frozen-data','r1-720k-frozen.json'),'utf8'));
export const POLICIES=['on','off','flat','filler','shuffle'];
export const PROBE_BUDGET=65000;

function* bindings(arity,prefix=[]){ if(prefix.length===arity){yield prefix;return;} for(let k=0;k<3;k++)yield* bindings(arity,[...prefix,k]); }

// Enumerate (entry,binding,word) exactly as the frozen search does, charging binding+expansion at build time.
function enumerate(library,meter){
  const {charge}=meter,items=[];
  for(const s of library)for(const b of bindings(s.arity)){
    charge('binding');
    const word=expand([s.id,...b],library,charge);
    if(word.some(([op,k])=>k>=counts[op])){charge('type_filter');continue;}
    items.push({entry:s,binding:b,word,level:s.parents.length?2:1,
      expansionCharge:1+s.body.filter(t=>t[0].startsWith('s')).length});
  }
  return items;
}

export function tokenList(library,policy,seed,meter){
  const charge=meter.charge;
  const atoms_=atoms.map(t=>({token:t,word:[t],level:0,expansionCharge:0,filler:false}));
  if(policy==='on'){
    const items=enumerate(library,meter);
    return [...items.map(i=>({token:[i.entry.id,...i.binding],word:i.word,level:i.level,filler:false})).reverse(),...atoms_];
  }
  if(policy==='off'){
    const items=enumerate(library.filter(s=>!s.parents.length),meter);
    return [...items.map(i=>({token:[i.entry.id,...i.binding],word:i.word,level:1,filler:false})).reverse(),...atoms_];
  }
  if(policy==='flat'){
    const items=enumerate(library,meter); // same build-time charges as 'on'
    return [...items.map(i=>({token:i.level===2?['m'+i.entry.id+'_'+i.binding.join('')]:[i.entry.id,...i.binding],word:i.word,level:i.level,filler:false,flat:i.level===2})).reverse(),...atoms_];
  }
  if(policy==='filler'||policy==='shuffle'){
    // Same as 'on' but L2 slots are replaced by duplicates (filler) or relocated (shuffle).
    const items=enumerate(library,meter);
    const rng=random(seed^(policy==='filler'?911:4241));
    const libOnly=library.filter(s=>!s.parents.length);
    const pool=enumerate(libOnly,{charge:()=>{}}).filter(i=>!i.word.some(([op,k])=>k>=counts[op]));
    const byLen=new Map();for(const p of pool){const a=byLen.get(p.word.length)??[];a.push(p);byLen.set(p.word.length,a);}
    const rev=items.slice().reverse();
    const out=[];
    for(const it of rev){
      if(it.level===2&&policy==='filler'){
        let cand=byLen.get(it.word.length);
        if(!cand){const lens=[...byLen.keys()].sort((a,b)=>Math.abs(a-it.word.length)-Math.abs(b-it.word.length));cand=byLen.get(lens[0]);}
        const src=cand[Math.floor(rng()*cand.length)];
        charge('binding');charge('expansion',it.expansionCharge); // keep build-time ledger equal to 'on'
        out.push({token:['fill',src.entry.id,...src.binding],word:src.word,level:1,filler:true,replaces:{entry:it.entry.id,binding:it.binding,wordLength:it.word.length,srcLength:src.word.length}});
      }else out.push({token:[it.entry.id,...it.binding],word:it.word,level:it.level,filler:false});
    }
    if(policy==='shuffle'){
      const l2=out.filter(t=>t.level===2),rest=out.filter(t=>t.level!==2);
      for(const t of l2){const i=Math.floor(rng()*(rest.length+1));rest.splice(i,0,t);}
      return [...rest,...atoms_];
    }
    return [...out,...atoms_];
  }
  throw Error('policy');
}

// Mirrors frozen search() with k=1; records per-level attribution events.
export function searchControlled(task,tokens,meter,{limit=PROBE_BUDGET}={}){
  const {charge}=meter; meter.local=meter.used+limit;
  const results=[],seenWords=new Set(),seen=new Map(),rejected=[];
  const attr={l2InList:tokens.filter(t=>t.level===2).length,fillerInList:tokens.filter(t=>t.filler).length,
    l2Generated:0,l2Dedup:0,l2Consistent:0,l2Answer:false,fillerGenerated:0,candidates:0,queueNodes:0,firstAnswerTokenLevel:null};
  let status='exhausted';
  const queue=[{plan:[],word:[],sig:domain,length:0}];
  try{
    for(let cursor=0;cursor<queue.length;cursor++){
      const q=queue[cursor];attr.queueNodes++;
      if(q.length>=MAX)continue;
      for(const item of tokens){
        charge('candidate');attr.candidates++;
        if(q.length+item.word.length>MAX)continue;
        charge('primitive',domain.length*item.word.length);
        const sig=q.sig.map(x=>item.word.reduce((y,[op,p])=>publicStep(y,op,p),x));
        const state=signature(sig),length=q.length+item.word.length;
        charge('semantic_index');
        const old=seen.get(state)??{min:Infinity,count:0};
        if(length>old.min||old.count>=1&&length>=old.min){if(item.level===2)attr.l2Dedup++;continue;}
        seen.set(state,{min:Math.min(length,old.min),count:length<old.min?1:old.count+1});
        if(item.level===2)attr.l2Generated++;if(item.filler)attr.fillerGenerated++;
        const next={sig,length,word:[...q.word,...item.word],plan:[...q.plan,item.token]};
        queue.push(next);
        if(next.length&&task.examples.every(([x,y])=>{charge('observation');return next.sig[x]===y;})){
          if(item.level===2)attr.l2Consistent++;
          const key=JSON.stringify(next.word);
          if(!seenWords.has(key)){
            charge('contract',next.word.length*domain.length);
            results.push(next);seenWords.add(key);
            if(item.level===2||next.plan.some(t=>t[0].startsWith('m')))attr.l2Answer=true;
            attr.firstAnswerTokenLevel=item.level;status='quota';
            return {results,rejected,candidates:attr.candidates,status,attr};
          }
        }
      }
    }
  }catch(e){if(!(e&&e.message==='budget'))throw e;status='budget';}
  finally{meter.local=Infinity;}
  return {results,rejected,candidates:attr.candidates,status,attr};
}

const frames=['development','held','retained'];
export function probeAll(seed,library,policy){
  const data=split(seed),out={};
  for(const set of frames){
    out[set]=[];
    const rows=set==='retained'?data.trainA.slice(0,4):data[set];
    for(const task of rows){
      const m=new Meter(PROBE_BUDGET);
      const tokens=tokenList(library,policy,seed,m);
      const r=searchControlled(visible(task),tokens,m,{limit:PROBE_BUDGET});
      const answer=r.results[0]?.word??null;
      out[set].push({id:task.id,kind:task.kind,answer,pass:answer!==null&&check(task,answer),status:r.status,units:m.used,plan:r.results[0]?.plan??null,attr:r.attr});
    }
  }
  return out;
}

function main(outDir){
  const rows=[],reproduction={matched:0,matchedRuns:0,total:0,mismatches:[]};
  for(const run of frozen.runs){
    for(const policy of POLICIES){const res=probeAll(run.seed,run.library,policy);rows.push({seed:run.seed,policy,res});
      if(policy==='on'){let ok=true;const orig=run.finalCheckpoint;
        for(const set of frames)for(let i=0;i<orig[set].length;i++){reproduction.total++;const a=orig[set][i],b=res[set][i];
          if(a.id!==b.id||a.pass!==b.pass||a.units!==b.units||JSON.stringify(a.plan)!==JSON.stringify(b.plan)){ok=false;reproduction.mismatches.push({seed:run.seed,set,i,origUnits:a.units,newUnits:b.units,origPlan:a.plan,newPlan:b.plan});}
          else reproduction.matched++;}
        reproduction.matchedRuns+=ok?1:0;}
      if(policy==='flat'){ // identical after mapping macro ids back to L2 tokens
        let ok=true;const orig=run.finalCheckpoint;const norm=p=>(p??[]).map(t=>typeof t[0]==='string'&&t[0].startsWith('ms')?[t[0].slice(1,-0).replace(/_(\d)$/,(_m,d)=>'')&&t[0].slice(1).split('_')[0],...t[0].split('_')[1].split('').map(Number)]:t);
        for(const set of frames)for(let i=0;i<orig[set].length;i++){const a=orig[set][i],b=res[set][i];
          if(a.id!==b.id||a.pass!==b.pass||a.units!==b.units||JSON.stringify(norm(a.plan))!==JSON.stringify(norm(b.plan))){ok=false;reproduction.flatMismatches??=[];reproduction.flatMismatches.push({seed:run.seed,set,i,origUnits:a.units,newUnits:b.units,origPlan:a.plan,newPlan:b.plan});}}
        reproduction.flatMatchedRuns=(reproduction.flatMatchedRuns??0)+(ok?1:0);}}
  }
  fs.mkdirSync(outDir,{recursive:true});
  fs.writeFileSync(path.join(outDir,'intervention-raw.json'),JSON.stringify({policies:POLICIES,reproduction,rows})+'\n');
  const agg={};
  for(const row of rows)for(const set of frames){
    const k=[row.policy,set].join(':');const a=agg[k]??={n:0,pass:0,units:0,l2Answer:0,l2AnswerPass:0,budgetStops:0,l2Dedup:0,l2Generated:0,l2Consistent:0,queueNodes:0,candidates:0,fillerInList:0,fillerGenerated:0};
    for(const p of row.res[set]){a.n++;a.pass+=p.pass;a.units+=p.units;a.budgetStops+=p.status==='budget';a.l2Dedup+=p.attr.l2Dedup;a.l2Generated+=p.attr.l2Generated;a.l2Consistent+=p.attr.l2Consistent;a.queueNodes+=p.attr.queueNodes;a.candidates+=p.attr.candidates;a.fillerInList+=p.attr.fillerInList;a.fillerGenerated+=p.attr.fillerGenerated;
      if(p.attr.l2Answer){a.l2Answer++;a.l2AnswerPass+=p.pass;}}
  }
  for(const a of Object.values(agg)){a.coverage=a.pass/a.n;a.meanUnits=a.units/a.n;}
  const transitions=[];
  for(const run of frozen.runs){
    const by=Object.fromEntries(rows.filter(r=>r.seed===run.seed).map(r=>[r.policy,r.res]));
    for(const set of frames)for(let i=0;i<by.on[set].length;i++){
      const on=by.on[set][i];const rec={seed:run.seed,set,id:on.id,kind:on.kind,on:{pass:on.pass,plan:on.plan,units:on.units,status:on.status,l2Answer:on.attr.l2Answer}};
      let changed=false;
      for(const pol of ['off','flat','filler','shuffle']){const x=by[pol][set][i];rec[pol]={pass:x.pass,plan:x.plan,units:x.units,status:x.status,l2Answer:x.attr.l2Answer};if(x.pass!==on.pass)changed=true;}
      if(changed||on.attr.l2Answer)transitions.push(rec);
    }
  }
  const totals=Object.fromEntries(POLICIES.map(p=>{const r=rows.filter(x=>x.policy===p);return [p,{heldPass:r.reduce((n,x)=>n+x.res.held.filter(q=>q.pass).length,0),heldN:r.reduce((n,x)=>n+x.res.held.length,0),
    devPass:r.reduce((n,x)=>n+x.res.development.filter(q=>q.pass).length,0),retainedPass:r.reduce((n,x)=>n+x.res.retained.filter(q=>q.pass).length,0),
    heldUnitsPerRun:r.reduce((n,x)=>n+x.res.held.reduce((m,q)=>m+q.units,0),0)/r.length,l2Answers:r.reduce((n,x)=>n+x.res[frames[0]].concat(x.res.held,x.res.retained).filter(q=>q.attr.l2Answer).length,0)}];}));
  fs.writeFileSync(path.join(outDir,'intervention-summary.json'),JSON.stringify({reproduction,totals,agg,transitions},null,1)+'\n');
  console.log(JSON.stringify({reproduction:{...reproduction,mismatches:reproduction.mismatches.slice(0,5)},totals,transitions:transitions.length},null,1));
}
if(process.argv[1]===fileURLToPath(import.meta.url))main(process.argv[2]??path.join(here,'runs','acg1-intervention'));
