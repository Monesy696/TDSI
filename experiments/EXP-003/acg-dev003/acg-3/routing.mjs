// ACG-3 · Dynamic association, routing and fallback on frozen libraries.
// Same accepted libraries, same solver, same probe budget; only the per-task token selection changes.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {gzipSync} from 'node:zlib';
import {spawnSync} from 'node:child_process';
import {z11,sameTable} from '../lib/worlds.mjs';
import {Meter,search,enumerateTokens,expand,bindings,rngLocal,bits} from '../lib/engine.mjs';
import {makeObject} from '../lib/contract.mjs';
import {split,visible,check} from '../acg-1/frozen-src/oracle.mjs';

const here=path.dirname(fileURLToPath(import.meta.url));
const frozen=JSON.parse(fs.readFileSync(process.argv[2]??path.join(here,'..','acg-1','frozen-data','r1-720k-frozen.json'),'utf8'));
const extra=process.argv[3]?JSON.parse(fs.readFileSync(process.argv[3],'utf8')):null;
const out=process.argv[4]??path.join(here,'runs','acg3-routing');
const runs=[...frozen.runs.map(r=>({...r,arm:r.arm??'R1',cap:r.cap??720000})),...(extra?.runs??[])];
fs.mkdirSync(out,{recursive:true});
export const K=12,EXPLORE=2,PROBE=65000;
export const POLICIES=['flat','all','randomK','typeK','relevance-scan','relevance-index','relevance-index+fallback','relevance-index+explore'];

// Build objects (tables) once per library; this is the index build cost, reported separately.
function buildLibrary(run){
  const m=new Meter(1e12),pool=[];
  for(const e of run.library){const cand={...e,provenance:e.provenance??[],support:e.support??2,deltaBits:e.deltaBits??0};const o=makeObject(cand,pool,z11,m,{uid:[run.seed,run.arm,run.cap,e.id].join(':')});pool.push(o);}
  // tokens with words and tables
  const tokens=[];
  for(const o of pool)for(const b of bindings(o.arity)){const key=JSON.stringify(b);if(o.tables[key])tokens.push({token:[o.id,...b],word:o.words[key],level:o.relations.parents.length?2:1,entry:o.id,binding:b,table:o.tables[key],image:new Set(o.tables[key]),expansionCharge:1+o.body.filter(t=>t[0].startsWith('s')).length});}
  // inverted index: input -> output value -> tokens  (task->abstraction typed relation)
  const index=new Map();
  tokens.forEach((t,i)=>t.table.forEach((y,x)=>{const k=x+':'+y;const a=index.get(k)??[];a.push(i);index.set(k,a);}));
  // abstraction->abstraction relations: parent links and composition order seen in provenance
  const relations=pool.map(o=>({id:o.id,parents:o.relations.parents.map(p=>p.id),after:o.relations.after,before:o.relations.before}));
  return {pool,tokens,index,relations,buildUnits:m.used,buildBytes:Buffer.byteLength(JSON.stringify({tokens:tokens.map(t=>t.table),relations}))};
}
const score=(t,examples)=>{let alone=0,last=0;for(const [x,y] of examples){if(t.table[x]===y)alone++;if(t.image.has(y))last++;}return {score:alone*3+last,alone};};

function route(policy,lib,task,seed,meter){
  const atoms=z11.atoms.map(t=>({token:t,word:[t],level:0,entry:null,binding:null,expansionCharge:0}));
  let selected=null,direct=null,excluded=[],fallback=false;
  if(policy==='flat')return {tokens:atoms,direct:null,excluded:[],fallback:true,considered:0};
  if(policy==='all'||policy==='randomK'||policy==='typeK'){
    const items=enumerateTokens(lib.pool,z11,meter); // per-task enumeration charged (status quo)
    if(policy==='all')selected=items;
    else if(policy==='randomK'){const r=rngLocal(seed^911);selected=items.slice().sort(()=>r()-.5).slice(0,K);}
    else selected=items.filter(i=>i.word.length<=3&&i.binding.length<=1).slice(0,K);
    const ids=new Set(selected.map(t=>JSON.stringify(t.token)));excluded=items.filter(t=>!ids.has(JSON.stringify(t.token)));
    return {tokens:[...selected.slice().reverse(),...atoms],direct,excluded,fallback:selected.length===0,considered:items.length};
  }
  // relevance policies
  let items,scored;
  if(policy==='relevance-scan'){
    items=enumerateTokens(lib.pool,z11,meter); // no index: enumerate + expand per task; tables are fetched from the stored list
    const byKey=new Map(lib.tokens.map(t=>[t.token.join(),t]));
    scored=items.map(t=>{meter.charge('relevance_lookup',task.examples.length);const st=byKey.get(t.token.join());return {t,...score(st,task.examples)};});
  }else{
    // inverted index: 5 lookups give candidate tokens; alone-score from candidate tables; image membership needs the token's image (stored)
    const cand=new Map();
    for(const [x,y] of task.examples){meter.charge('index_lookup');const ids=lib.index.get(x+':'+y)??[];for(const i of ids)cand.set(i,(cand.get(i)??0)+1);}
    scored=[...cand.entries()].map(([i,alone])=>{meter.charge('relevance_lookup');const t=lib.tokens[i];let last=0;for(const [x,y] of task.examples)if(t.image.has(y))last++;return {t,alone,score:alone*3+last};});
    // tokens not in the index have alone=0; they are only reachable through the exploration share (sampled from the stored list)
    items=lib.tokens;
  }
  const perfect=scored.filter(s=>s.alone===task.examples.length);
  if(perfect.length){ // nominate/bind directly: first perfect token in library order
    const p=perfect.sort((a,b)=>lib.tokens.indexOf(a.t)-lib.tokens.indexOf(b.t))[0];direct=p.t;
    meter.charge('contract',direct.word.length*z11.domain.length); // the harness-equivalent contract check the frozen engine would pay
  }
  const ranked=scored.filter(s=>s.score>0).sort((a,b)=>b.score-a.score||lib.tokens.indexOf(a.t)-lib.tokens.indexOf(b.t));
  let chosen=ranked.slice(0,K).map(s=>s.t);
  if(policy==='relevance-index+explore'){
    const r=rngLocal(seed^4241),rest=items.filter(t=>!chosen.includes(t));chosen=[...ranked.slice(0,K-EXPLORE).map(s=>s.t),...rest.slice().sort(()=>r()-.5).slice(0,EXPLORE)];}
  if(policy==='relevance-index+fallback'&&ranked.length===0){fallback=true;chosen=[];}
  const ids=new Set(chosen.map(t=>t.token.join()));
  const all=items;excluded=(policy==='relevance-scan'?all:lib.tokens).filter(t=>!ids.has(t.token.join()));
  return {tokens:[...chosen.slice().reverse(),...atoms],direct,excluded,fallback,considered:policy==='relevance-scan'?all.length:scored.length};
}

function probe(policy,lib,seed,set,task){
  const m=new Meter(PROBE);
  const r=route(policy,lib,task,seed,m);
  if(r.direct){const pass=check(task,r.direct.word);m.charge('observation',z11.domain.length*r.direct.word.length);return {id:task.id,kind:task.kind,pass,status:'direct',units:m.used,plan:r.direct.token,usedEntries:r.direct.entry?[r.direct.entry]:[],direct:true,fallback:r.fallback,excluded:r.excluded.length,considered:r.considered};}
  const before=m.used;
  const s=search(visible(task),lib.pool,z11,m,()=>true,{limit:PROBE,tokens:r.tokens});
  const answer=s.results[0];
  const usedEntries=answer?[...new Set(answer.plan.filter(t=>t[0].startsWith('s')).map(t=>t[0]))]:[];
  return {id:task.id,kind:task.kind,pass:Boolean(answer)&&check(task,answer.word),status:s.status,units:m.used,plan:answer?.plan??null,usedEntries,direct:false,fallback:r.fallback,excluded:r.excluded.length,considered:r.considered,routingUnits:before,searchTokens:r.tokens.length-z11.atoms.length};
}

function main(){
  const libs=runs.map(run=>({run,lib:buildLibrary(run)}));
  const rows=[];const indexCost=[];
  for(const {run,lib} of libs){
    indexCost.push({seed:run.seed,arm:run.arm,cap:run.cap,entries:lib.pool.length,tokens:lib.tokens.length,buildUnits:lib.buildUnits,buildBytes:lib.buildBytes,relations:lib.relations.length});
    const data=split(run.seed);
    for(const policy of POLICIES){
      for(const [set,tasks] of [['development',data.development],['held',data.held],['retained',data.trainA.slice(0,4)]])
        for(const task of tasks)rows.push({seed:run.seed,arm:run.arm,cap:run.cap,set,policy,...probe(policy,lib,run.seed,set,task)});
    }
    // misleading library: +8 random arity-0 bodies (length 2-4), irrelevant by construction
    const r=rngLocal(run.seed^77);const junk=Array.from({length:8},(_,i)=>({id:'sx'+i,version:1,body:Array.from({length:2+Math.floor(r()*3)},()=>z11.atoms[Math.floor(r()*z11.atoms.length)]),arity:0,stage:0,parents:[],provenance:[],support:2,deltaBits:0,relations:{parents:[],before:[],after:[]}}));
    const junkRun={...run,library:[...run.library,...junk.map(j=>({...j,accepted:true}))]};
    const junkLib=buildLibrary(junkRun);
    for(const policy of ['all','relevance-index','relevance-index+fallback','relevance-index+explore'])
      for(const [set,tasks] of [['development',data.development],['held',data.held]]){
        for(const task of tasks)rows.push({seed:run.seed,arm:run.arm,cap:run.cap,set,policy:'junk:'+policy,...probe(policy,junkLib,run.seed,set,task)});
        for(const task of tasks)rows.push({seed:run.seed,arm:run.arm,cap:run.cap,set,policy:'junk4:'+policy,...probe(policy,buildLibrary({...junkRun,library:[...junkRun.library,...junkRun.library.map((e,i)=>({...e,id:'sd'+i}))]}),run.seed,set,task)});
      }
  }
  const agg={};
  for(const row of rows){const armGroup=['R1','A','R0','E'].includes(row.arm)?'all-arms':row.arm;
    for(const g of [armGroup,row.arm]){const k=[g,row.set,row.policy].join('|');const a=agg[k]??={n:0,pass:0,units:0,routing:0,direct:0,directPass:0,directWrong:0,fallback:0,excluded:0,considered:0,budget:0,searchTokens:0,usedL2:0,variant:null};
      if(row.variant){a.variant=row.variant;}
      a.n++;a.pass+=row.pass;a.units+=row.units;a.routing+=row.routingUnits??0;a.fallback+=row.fallback;a.excluded+=row.excluded??0;a.considered+=row.considered??0;a.budget+=row.status==='budget';a.searchTokens+=row.searchTokens??0;
      if(row.direct){a.direct++;row.pass?a.directPass++:a.directWrong++;}
    }}
  for(const a of Object.values(agg)){a.coverage=a.pass/a.n;a.meanUnits=a.units/a.n;a.meanRouting=a.routing/a.n;}
  // excluded-relevant: tokens used in `all` answers but excluded by this policy on the same task
  const byTask=new Map(rows.filter(r=>!r.policy.startsWith('junk')).map(r=>[r.seed+'|'+r.arm+'|'+r.set+'|'+r.id+'|'+r.policy,r]));
  const exclusion={};
  for(const policy of POLICIES.filter(p=>!['flat','all'].includes(p)))for(const g of ['all-arms']){
    let relevantExcluded=0,tasksWithExcludedRelevant=0,n=0;
    for(const [k,all] of byTask){if(!k.endsWith('|all'))continue;const other=byTask.get(k.slice(0,-3)+policy);if(!other)continue;n++;
      const rel=all.usedEntries??[];const hit=rel.length&&!(other.usedEntries??[]).some(e=>rel.includes(e));if(hit){relevantExcluded++;tasksWithExcludedRelevant++;}}
    exclusion[policy]={n,relevantExcluded,tasksWithExcludedRelevant};
  }
  const summary={source:spawnSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).stdout.trim(),K,EXPLORE,PROBE,policies:POLICIES,runs:runs.length,indexCost,agg,exclusion};
  fs.writeFileSync(path.join(out,'routing-raw.json.gz'),gzipSync(JSON.stringify(rows)));
  fs.writeFileSync(path.join(out,'routing-summary.json'),JSON.stringify(summary,null,1)+'\n');
  const view=Object.fromEntries(Object.entries(agg).filter(([k])=>k.startsWith('all-arms|')&&!k.includes('junk')).map(([k,a])=>[k,{n:a.n,coverage:+a.coverage.toFixed(4),units:+a.meanUnits.toFixed(0),routing:+a.meanRouting.toFixed(1),direct:a.direct,directPass:a.directPass,directWrong:a.directWrong,fallback:a.fallback,budget:a.budget,searchTokens:+(a.searchTokens/a.n).toFixed(1)}]));
  console.log(JSON.stringify({indexCost:indexCost.slice(0,4),view,junk:Object.fromEntries(Object.entries(agg).filter(([k])=>k.startsWith('all-arms|')&&k.includes('junk')&&k.includes('|held')).map(([k,a])=>[k,{n:a.n,coverage:+a.coverage.toFixed(4),units:+a.meanUnits.toFixed(0),direct:a.direct,directWrong:a.directWrong}]))},null,1));
}
main();
