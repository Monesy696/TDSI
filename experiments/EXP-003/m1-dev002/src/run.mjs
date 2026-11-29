import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {performance} from 'node:perf_hooks';
import {split,visible,check,oracle} from './oracle.mjs';
import {Meter,Limit,search,induce,exactSkills} from './engine.mjs';
import {domain,publicStep,signature,random} from './world.mjs';

const here=path.dirname(fileURLToPath(import.meta.url));
const config=JSON.parse(fs.readFileSync(path.join(here,'config.json')));
const hash=b=>createHash('sha256').update(b).digest('hex');
const mean=values=>values.reduce((a,b)=>a+b,0)/values.length;
const rowsOf=(data,n)=>[...data.trainA,...data.trainB].slice(0,n);
const frames=['development','held','retained'];
function validSchema(word){
 const external=oracle(word);
 return external!==null&&signature(external)===signature(domain.map(x=>word.reduce((y,[op,k])=>publicStep(y,op,k),x)));
}
function worker(seed,arm,cap,fixed){
 const started=performance.now(),cpu=process.cpuUsage(), data=split(seed),meter=new Meter(cap);
 const training=rowsOf(data,fixed?config.fixedTasks:20);
 let library=[],stage=0,exposed=0,stop='tasks_complete';
 const traces=[], candidates=[], checkpoints=[],probeCost={};
 const candidatesUsed={};
 function probe(rows){
  const results=[];
  let outer=0;
  for(const task of rows){
   const m=new Meter(config.probeBudget);
   // The held-out oracle never feeds back into search. Evaluate the first observation-consistent answer.
   const r=search(visible(task),library,m,()=>true,{limit:config.probeBudget});
   const answer=r.results[0]?.word??null;
   const pass=answer!==null&&check(task,answer);
   if(answer){
    outer+=domain.length*answer.length;
    if(pass)for(const t of r.results[0].plan)if(t[0].startsWith('s'))candidatesUsed[t[0]]=(candidatesUsed[t[0]]??0)+1;
   }
   results.push({id:task.id,kind:task.kind,answer,pass,status:r.status,units:m.used,counts:m.count,
    plan:r.results[0]?.plan??null,expanded:r.results[0]?.length??null});
  }
  probeCost.oracle=(probeCost.oracle??0)+outer;
  return results;
 }
 function checkpoint(label){
  const snapshot={stage,used:meter.used,library,exposed};
  // Cold start costs zero. Later snapshots charge copying and writing the library.
  if(label!=='cold'){
   try{meter.charge('checkpoint_bytes',Buffer.byteLength(JSON.stringify(snapshot)));}
   catch(e){if(!(e instanceof Limit))throw e;stop='checkpoint_budget';}
  }
  checkpoints.push({...snapshot,label,used:meter.used,
    development:probe(data.development),held:probe(data.held),retained:probe(data.trainA.slice(0,4))});
 }
 checkpoint('cold');
 for(const batch of [training.slice(0,10),training.slice(10)]){
  if(!batch.length)continue;
  for(const task of batch){
   if(meter.used>=cap){stop='budget';break;}
   exposed++;
   const r=search(visible(task),library,meter,word=>check(task,word),
     {k:['R0','R1','raw','random','frequency'].includes(arm)?3:1,canonical:arm!=='raw',limit:config.trainPerTask});
   traces.push({id:task.id,observation:visible(task),paths:r.results,status:r.status,
    rejected:r.rejected,candidates:r.candidates});
  }
  if(arm!=='F'){
   try{
    meter.local=meter.used+config.inductionCap;
    if(arm==='E'){
     const saved=exactSkills(traces,library,meter,stage);
     library=[...library,...saved];candidates.push(...saved);
    }else{
     const policy=['random','frequency','R1'].includes(arm)?arm:'R0';
     const h=induce(traces,library,meter,policy,stage,validSchema,seed+stage);
     library=[...library,...h.saved];candidates.push(...h.notes);
    }
   }catch(e){if(!(e instanceof Limit))throw e;candidates.push({stage,status:'induction_budget_no_commit'});}
   finally{meter.local=Infinity;}
  }
  checkpoint('batch'+stage);stage++;
  if(meter.used>=cap||stop==='checkpoint_budget')break;
 }
 if(exposed<training.length&&stop==='tasks_complete')stop='budget';
 const end=checkpoints.at(-1),old=checkpoints[0];
 const metrics={};
 for(const set of frames){
  const cold=new Set(old[set].filter(r=>r.pass).map(r=>r.id));
  const final=new Set(end[set].filter(r=>r.pass).map(r=>r.id));
  metrics[set]={coverage:final.size/end[set].length,gained:[...final].filter(x=>!cold.has(x)).length,
    lost:[...cold].filter(x=>!final.has(x)).length,retained:[...cold].filter(x=>final.has(x)).length};
 }
 const res=process.resourceUsage();
 return {seed,arm,cap,fixed,used:meter.used,left:cap-meter.used,counts:meter.count,exposed,stop,metrics,
  library,traces,candidates,checkpoints,candidatesUsed,probeCost,
  cpu:process.cpuUsage(cpu),wallMs:performance.now()-started,rss:res.maxRSS*1024,
  persistentBytes:Buffer.byteLength(JSON.stringify(library))};
}
function paired(a,b,field){
 const map=new Map(b.map(r=>[r.seed,field(r)]));
 const differences=a.filter(r=>map.has(r.seed)).map(r=>({seed:r.seed,d:field(r)-map.get(r.seed)}));
 if(!differences.length)return {differences};
 const rng=random(14513),values=differences.map(x=>x.d);
 const boot=Array.from({length:1000},()=>mean(values.map(()=>values[Math.floor(rng()*values.length)]))).sort((x,y)=>x-y);
 return {differences,mean:mean(values),ci95:[boot[24],boot[974]]};
}
function main(out){
 const save=(file,value)=>fs.writeFileSync(path.join(out,file),JSON.stringify(value,null,2)+'\n');
 const git=spawnSync('git',['rev-parse','HEAD'],{encoding:'utf8'});
 if(git.status!==0)throw Error('git source unavailable');
 save('manifest.json',{source:git.stdout.trim(),command:[process.execPath,...process.argv.slice(1)],
   node:process.version,platform:process.platform,arch:process.arch,config,
   sourceHashes:Object.fromEntries(fs.readdirSync(here).sort().map(f=>[f,hash(fs.readFileSync(path.join(here,f)))]))});
 const raw=[], records=[],errors=[];
 const fixtures=config.seeds.map(seed=>({seed,data:split(seed)}));
 const bySignature=new Map();
 for(const {seed,data} of fixtures)for(const row of Object.values(data).flat()){
  const sig=signature(row.truth),bucket=bySignature.get(sig)??[];
  bucket.push({seed,kind:row.kind,id:row.id});bySignature.set(sig,bucket);
 }
 save('overlap.json',[...bySignature].filter(([,rows])=>new Set(rows.map(r=>r.seed)).size>1));
 for(const seed of config.seeds){
  const order=[...config.arms];order.push(...order.splice(0,seed%order.length));
  const jobs=config.caps.map(cap=>[cap,false]);
  if(config.phase==='development')jobs.push([config.caps.at(-1),true]);
  for(const [cap,fixed] of jobs)for(const arm of order){
   const p=spawnSync(process.execPath,['--max-old-space-size='+config.workerMemoryMb,process.argv[1],'-worker',String(seed),arm,String(cap),String(fixed)],{
    encoding:'utf8',timeout:config.workerDeadlineMs,maxBuffer:5e6});
   if(p.status!==0){
    errors.push({seed,arm,cap,fixed,status:p.status,signal:p.signal,stdout:p.stdout,stderr:p.stderr,error:p.error?.message});
    continue;
   }
   const r=JSON.parse(p.stdout);
   if(r.used!==Object.values(r.counts).reduce((a,b)=>a+b,0)||r.used>cap)throw Error('ledger mismatch');
   raw.push(r);
   const {traces,candidates,checkpoints,library,...small}=r;
   const cold=checkpoints[0],end=checkpoints.at(-1);
   records.push({...small,learned:library.length,recursive:library.filter(x=>x.parents.length).length,
    multi:traces.filter(x=>x.paths.length>1).length,sourcePaths:traces.reduce((n,x)=>n+x.paths.length,0),
    cold:cold.held.filter(x=>x.pass).length/end.held.length,
    oracleReject:end.held.filter(q=>q.answer&&!q.pass).length,
    byFamily:Object.fromEntries([...new Set(end.held.map(q=>q.kind))].map(kind=>{
      const a=end.held.filter(q=>q.kind===kind);return [kind,a.filter(r=>r.pass).length/a.length];
    }))});
  }
 }
 const cells=[],contrasts=[];
 for(const [cap,fixed] of [...config.caps.map(c=>[c,false]),...(config.phase==='development'?[[config.caps.at(-1),true]]:[])]){
  const rows=records.filter(r=>r.cap===cap&&r.fixed===fixed);
  for(const arm of config.arms){
   const a=rows.filter(x=>x.arm===arm);if(!a.length)continue;
   cells.push({cap,fixed,arm,n:a.length,cold:mean(a.map(x=>x.cold)),coverage:mean(a.map(x=>x.metrics.held.coverage)),
    gains:mean(a.map(x=>x.metrics.held.gained)),losses:mean(a.map(x=>x.metrics.held.lost)),
    heldOracleReject:mean(a.map(x=>x.oracleReject)),oldRetention:mean(a.map(x=>x.metrics.retained.retained)),
    used:mean(a.map(x=>x.used)),exposed:mean(a.map(x=>x.exposed)),multi:mean(a.map(x=>x.multi)),
    learned:mean(a.map(x=>x.learned)),recursive:mean(a.map(x=>x.recursive)),cpuUs:mean(a.map(x=>x.cpu.user+x.cpu.system)),
    rss:mean(a.map(x=>x.rss)),wallMs:mean(a.map(x=>x.wallMs)),persistentBytes:mean(a.map(x=>x.persistentBytes))});
  }
  for(const [a,b] of [['R1','R0'],['R1','F'],['R1','A'],['R1','E'],['R0','K1'],['R0','random'],
                     ['R0','frequency'],['R0','raw']]){
   const p=rows.filter(r=>r.arm===a),q=rows.filter(r=>r.arm===b);
   contrasts.push({cap,fixed,a,b,coverage:paired(p,q,r=>r.metrics.held.coverage),
    net:paired(p,q,r=>r.metrics.held.gained-r.metrics.held.lost),work:paired(p,q,r=>r.used)});
  }
 }
 fs.writeFileSync(path.join(out,'original.jsonl.gz'),gzipSync([...fixtures.map(f=>({fixture:f})),...raw.map(run=>({run}))]
   .map(x=>JSON.stringify(x)).join('\n')+'\n'));
 save('summary.json',{phase:config.phase,records,cells,contrasts,attempted:records.length+errors.length,completed:records.length});
 save('failures.json',errors);
 save('hashes.json',Object.fromEntries(fs.readdirSync(out).filter(f=>!['execution.txt','hashes.json'].includes(f))
  .sort().map(f=>[f,hash(fs.readFileSync(path.join(out,f)))])));
 console.log(config.phase,records.length,'completed',errors.length,'failed',JSON.stringify(cells));
}
if(process.argv[2]==='-worker'){
 const [seed,arm,cap,fixed]=process.argv.slice(3);
 console.log(JSON.stringify(worker(+seed,arm,+cap,fixed==='true')));
}else main(process.argv[2]);
