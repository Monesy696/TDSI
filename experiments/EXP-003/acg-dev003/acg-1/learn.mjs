// ACG-1b · Learning-period comparison with equal exposure and a shared paid candidate pool.
// Reuses the frozen engine unchanged (frozen-src/engine.mjs, SHA in ../acg-1/frozen-src). Only the
// driver differs: total cap raised so exposure is equal (20 tasks for every arm), checkpoints after
// each batch, and three induction arms that consume the *same* k=3 traces (first / random / all).
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {performance} from 'node:perf_hooks';
import {createHash} from 'node:crypto';
import {gzipSync,gunzipSync} from 'node:zlib';
import {split,visible,check,oracle} from './frozen-src/oracle.mjs';
import {Meter,Limit,search,induce,exactSkills} from './frozen-src/engine.mjs';
import {domain,publicStep,signature,random} from './frozen-src/world.mjs';

const here=path.dirname(fileURLToPath(import.meta.url));
export const ARMS=['F','E','A','K1','R0','R1','R1-first','R1-random'];
export const CAP=3000000, PROBE=65000, INDUCTION=70000, PER_TASK=26000;
const seeds=Array.from({length:12},(_,i)=>5200+i);
function validSchema(word){const e=oracle(word);return e!==null&&signature(e)===signature(domain.map(x=>word.reduce((y,[op,k])=>publicStep(y,op,k),x)));}

export function worker(seed,arm){
  const started=performance.now(),cpu=process.cpuUsage(),data=split(seed),meter=new Meter(CAP);
  const training=[...data.trainA,...data.trainB];
  let library=[],stage=0,exposed=0,stop='tasks_complete';
  const traces=[],candidates=[],checkpoints=[],probeCost={oracle:0},candidatesUsed={};
  const rng=random(seed^777);
  function probe(rows){
    const results=[];
    for(const task of rows){
      const m=new Meter(PROBE);const r=search(visible(task),library,m,()=>true,{limit:PROBE});
      const answer=r.results[0]?.word??null,pass=answer!==null&&check(task,answer);
      if(answer){probeCost.oracle+=domain.length*answer.length;if(pass)for(const t of r.results[0].plan)if(t[0].startsWith('s'))candidatesUsed[t[0]]=(candidatesUsed[t[0]]??0)+1;}
      results.push({id:task.id,kind:task.kind,answer,pass,status:r.status,units:m.used,plan:r.results[0]?.plan??null});
    }
    return results;
  }
  function checkpoint(label){if(label!=='cold')meter.charge('checkpoint_bytes',Buffer.byteLength(JSON.stringify({stage,used:meter.used,library,exposed})));checkpoints.push({label,stage,used:meter.used,library,exposed,development:probe(data.development),held:probe(data.held),retained:probe(data.trainA.slice(0,4))});}
  checkpoint('cold');
  const searchStart=meter.used,searchUnits={};
  for(const batch of [training.slice(0,10),training.slice(10)]){
    for(const task of batch){
      exposed++;const before=meter.used;
      const k=['R0','R1','R1-first','R1-random'].includes(arm)?3:1;
      const r=search(visible(task),library,meter,word=>check(task,word),{k,canonical:arm!=='raw',limit:PER_TASK});
      searchUnits[task.id]=meter.used-before;
      traces.push({id:task.id,observation:visible(task),paths:r.results,status:r.status,rejected:r.rejected,candidates:r.candidates});
    }
    if(arm!=='F'){
      try{
        meter.local=meter.used+INDUCTION;
        if(arm==='E'){const saved=exactSkills(traces,library,meter,stage);library=[...library,...saved];candidates.push(...saved);}
        else{
          let history=traces;
          if(arm==='R1-first')history=traces.map(t=>({...t,paths:t.paths.slice(0,1)}));
          if(arm==='R1-random')history=traces.map(t=>({...t,paths:t.paths.length?[t.paths[Math.floor(rng()*t.paths.length)]]:[]}));
          const policy=arm==='R1'||arm==='R1-first'||arm==='R1-random'?'R1':'R0';
          const h=induce(history,library,meter,policy,stage,validSchema,seed+stage);
          library=[...library,...h.saved];candidates.push(...h.notes);
        }
      }catch(e){if(!(e instanceof Limit))throw e;candidates.push({stage,status:'induction_budget_no_commit'});}
      finally{meter.local=Infinity;}
    }
    checkpoint('batch'+stage);stage++;
  }
  const end=checkpoints.at(-1),old=checkpoints[0],metrics={};
  for(const set of ['development','held','retained']){
    const cold=new Set(old[set].filter(r=>r.pass).map(r=>r.id)),final=new Set(end[set].filter(r=>r.pass).map(r=>r.id));
    metrics[set]={coverage:final.size/end[set].length,gained:[...final].filter(x=>!cold.has(x)).length,lost:[...cold].filter(x=>!final.has(x)).length};
  }
  const res=process.resourceUsage();
  const finalUsed=meter.used;
  return {seed,arm,used:finalUsed,left:CAP-finalUsed,counts:meter.count,exposed,stop,metrics,library,traces,candidates,checkpoints,candidatesUsed,probeCost,searchUnits,
    searchTotal:Object.values(searchUnits).reduce((a,b)=>a+b,0),cpu:process.cpuUsage(cpu),wallMs:performance.now()-started,rss:res.maxRSS*1024,
    checkpointUsed:checkpoints.map(c=>c.used)};
}
function paired(a,b,field){const map=new Map(b.map(r=>[r.seed,field(r)]));const d=a.filter(r=>map.has(r.seed)).map(r=>field(r)-map.get(r.seed));const mean=v=>v.reduce((x,y)=>x+y,0)/v.length;
  if(!d.length)return{differences:d};const rng=random(14513),boot=Array.from({length:1000},()=>mean(d.map(()=>d[Math.floor(rng()*d.length)]))).sort((x,y)=>x-y);return{differences:d,mean:mean(d),ci95:[boot[24],boot[974]]};}
function main(out){
  fs.mkdirSync(out,{recursive:true});
  const save=(f,v)=>fs.writeFileSync(path.join(out,f),JSON.stringify(v,null,1)+'\n');
  const git=spawnSync('git',['rev-parse','HEAD'],{encoding:'utf8'});
  save('manifest.json',{source:git.stdout.trim(),node:process.version,platform:process.platform,arch:process.arch,arms:ARMS,seeds,cap:CAP,probe:PROBE,induction:INDUCTION,perTask:PER_TASK,
    frozenSourceHashes:Object.fromEntries(['engine.mjs','oracle.mjs','world.mjs'].map(f=>[f,createHash('sha256').update(fs.readFileSync(path.join(here,'frozen-src',f))).digest('hex')]))});
  const raw=[],errors=[];
  for(const seed of seeds){const order=[...ARMS];order.push(...order.splice(0,seed%order.length));
    for(const arm of order){
      const p=spawnSync(process.execPath,['--max-old-space-size=160',fileURLToPath(import.meta.url),'-worker',String(seed),arm],{encoding:'utf8',timeout:20000,maxBuffer:5e6});
      if(p.status!==0){errors.push({seed,arm,status:p.status,stderr:p.stderr});continue;}
      const r=JSON.parse(p.stdout);if(r.used!==Object.values(r.counts).reduce((a,b)=>a+b,0)||r.used>CAP)throw Error('ledger');
      raw.push(r);
    }}
  fs.writeFileSync(path.join(out,'learn-raw.json.gz'),gzipSync(JSON.stringify(raw)));save('failures.json',errors);
  const records=raw.map(({traces,candidates,checkpoints,library,...s})=>({...s,learned:library.length,recursive:library.filter(x=>x.parents.length).length,multi:traces.filter(x=>x.paths.length>1).length,sourcePaths:traces.reduce((n,x)=>n+x.paths.length,0),
    finalHeld:checkpoints.at(-1).held.filter(x=>x.pass).length,batch1Held:checkpoints[1].held.filter(x=>x.pass).length,coldHeld:checkpoints[0].held.filter(x=>x.pass).length,
    l2ProbeCalls:['development','held','retained'].reduce((n,s)=>n+checkpoints.at(-1)[s].filter(q=>q.pass&&(q.plan??[]).some(t=>library.find(l=>l.id===t[0])?.parents.length)).length,0),
    byFamily:Object.fromEntries([...new Set(checkpoints.at(-1).held.map(q=>q.kind))].map(k=>{const a=checkpoints.at(-1).held.filter(q=>q.kind===k);return[k,a.filter(r=>r.pass).length,a.length];}))}));
  const cells=Object.fromEntries(ARMS.map(arm=>{const a=records.filter(r=>r.arm===arm);const mean=f=>a.reduce((n,x)=>n+f(x),0)/a.length;
    return[arm,{n:a.length,coldHeld:mean(x=>x.coldHeld),batch1Held:mean(x=>x.batch1Held),finalHeld:mean(x=>x.finalHeld),used:mean(x=>x.used),usedAtBatch1:mean(x=>x.checkpointUsed[1]),searchTotal:mean(x=>x.searchTotal),
      multi:mean(x=>x.multi),paths:mean(x=>x.sourcePaths),learned:mean(x=>x.learned),recursive:mean(x=>x.recursive),l2ProbeCalls:a.reduce((n,x)=>n+x.l2ProbeCalls,0),
      inductionAborts:a.reduce((n,x)=>n+x.candidates?.length??0,0),byFamily:Object.fromEntries([...new Set(a.flatMap(x=>Object.keys(x.byFamily)))].map(k=>[k,a.reduce((n,x)=>n+x.byFamily[k][0],0)+'/'+a.reduce((n,x)=>n+x.byFamily[k][1],0)])),
      cpuMs:mean(x=>(x.cpu.user+x.cpu.system)/1000),wallMs:mean(x=>x.wallMs),rssMiB:mean(x=>x.rss/1048576)}];}));
  const contrasts=[];
  for(const [a,b] of [['R1','R0'],['R1','R1-first'],['R1','R1-random'],['R1-first','R1-random'],['R1','A'],['R1','F'],['R0','K1']]){
    const p=raw.filter(r=>r.arm===a),q=raw.filter(r=>r.arm===b);
    contrasts.push({a,b,finalHeld:paired(p,q,r=>r.checkpoints.at(-1).held.filter(x=>x.pass).length),batch1Held:paired(p,q,r=>r.checkpoints[1].held.filter(x=>x.pass).length),used:paired(p,q,r=>r.used),search:paired(p,q,r=>r.searchTotal)});
  }
  save('learn-summary.json',{cells,contrasts,completed:raw.length,errors});
  console.log(JSON.stringify({cells,contrasts:contrasts.map(c=>({a:c.a,b:c.b,final:c.finalHeld.mean,ci:c.finalHeld.ci95,b1:c.batch1Held.mean,used:c.used.mean,search:c.search.mean}))},null,1));
}
if(process.argv[2]==='-worker'){const r=worker(+process.argv[3],process.argv[4]);console.log(JSON.stringify(r));}
else if(process.argv[1]===fileURLToPath(import.meta.url))main(process.argv[2]??path.join(here,'runs','acg1-learn'));
