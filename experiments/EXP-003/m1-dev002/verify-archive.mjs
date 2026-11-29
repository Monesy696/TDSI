import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {createGunzip} from 'node:zlib';
import {createInterface} from 'node:readline';
import {check,oracle} from './src/oracle.mjs';
import {expand} from './src/engine.mjs';

const root=process.argv[2], read=(f)=>JSON.parse(fs.readFileSync(path.join(root,f)));
const digest=b=>createHash('sha256').update(b).digest('hex');
const hashes=read('hashes.json');
for(const [file,hash] of Object.entries(hashes))assert.equal(digest(fs.readFileSync(path.join(root,file))),hash,file);
const manifest=read('manifest.json');
for(const [file,hash] of Object.entries(manifest.sourceHashes)){
 assert.equal(digest(fs.readFileSync(new URL('./src/'+file,import.meta.url))),hash,file);
}
const summary=read('summary.json'),seen=new Set(), fixtures=new Map();
const byArm={},byCondition={},examples={};let inducedBudgetStops=0,actualMultiple=0;

let paths=0,probes=0,rejected=0,accepted=0,recursive=0,coldPass=0,coldTotal=0,stops={};
const lookup=new Map(),recursiveProbeEvents=[];
for await(const line of createInterface({input:fs.createReadStream(path.join(root,'original.jsonl.gz')).pipe(createGunzip())})){
 const x=JSON.parse(line);
 if(x.fixture){
  const {seed,data}=x.fixture;
  assert.ok(!fixtures.has(seed));
  const all=Object.values(data).flat();
  assert.equal(new Set(all.map(t=>t.id)).size,all.length);
  for (const task of all) {
   assert.deepEqual(oracle(task.witness),task.truth);
   assert.ok(task.examples.every(([input,output])=>task.truth[input]===output));
  }
  assert.equal(new Set(all.map(t=>JSON.stringify(t.truth))).size,all.length);
  fixtures.set(seed,new Map(all.map(t=>[t.id,t])));
  continue;
 }
 const r=x.run,tasks=fixtures.get(r.seed);
 const stats=byArm[r.arm]??={paths:0,recursive:0,stored:0,recursiveUses:0,aborts:0,probePlans:0,probePrimitives:0,probePasses:0};
 const statsKey=[r.cap,r.fixed,r.arm].join(':');
 const cost=byCondition[statsKey]??={runs:0,evaluation:0,probe:0,training:0,acceptedWithPositiveDelta:0,acceptedWithNonpositiveDelta:0,
  deltaBits:0,oldAvailable:0,oldPreserved:0,oldGained:0,oldLost:0};
 cost.runs++;cost.evaluation+=r.probeCost.oracle??0;cost.training+=r.used;
 cost.oldAvailable+=r.checkpoints[0].retained.filter(p=>p.pass).length;
 cost.oldPreserved+=r.metrics.retained.retained;cost.oldGained+=r.metrics.retained.gained;cost.oldLost+=r.metrics.retained.lost;
 const key=[r.seed,r.arm,r.cap,r.fixed].join(':');
 assert.ok(!seen.has(key));seen.add(key);
 assert.equal(Object.values(r.counts).reduce((a,b)=>a+b,0),r.used);
 assert.equal(r.cap-r.used,r.left);assert.ok(r.used<=r.cap);
 for(const t of r.traces){
  assert.deepEqual(Object.keys(t.observation).sort(),['examples','id']);
  if(t.paths.length>1)actualMultiple++;
  for(const p of t.paths){assert.ok(check(tasks.get(t.id),p.word));paths++;stats.paths++;}
  for(const q of t.rejected){assert.ok(!check(tasks.get(t.id),q));rejected++;}
 }
 let previous=-1;
 for(const cp of r.checkpoints){
  assert.ok(cp.used>=previous);previous=cp.used;
  assert.ok(cp.used<=r.used);
  for(const name of ['development','held','retained'])for(const p of cp[name]){
   assert.equal(Boolean(p.answer)&&check(tasks.get(p.id),p.answer),p.pass);
   assert.equal(Object.values(p.counts).reduce((a,b)=>a+b,0),p.units);
   if(cp.label==='cold'&&name==='held'){coldTotal++;coldPass+=Number(p.pass);}
   probes++;cost.probe+=p.units;
   if(name==='held'&&cp===r.checkpoints.at(-1)&&p.answer&&!p.pass&&!examples.sampleMismatch)
    examples.sampleMismatch={seed:r.seed,arm:r.arm,cap:r.cap,task:p.id,word:p.answer,
     observed:tasks.get(p.id).examples,counterexample:oracle(p.answer).map((output,input)=>({input,output,expected:tasks.get(p.id).truth[input]})).find(x=>x.output!==x.expected)};
  }
 }
 for(const s of r.library){
  accepted++;
  if(s.deltaBits!==undefined){cost.deltaBits+=s.deltaBits;if(s.deltaBits>0)cost.acceptedWithPositiveDelta++;else cost.acceptedWithNonpositiveDelta++;}
  if(s.parents.length&&!examples.recursive)examples.recursive={seed:r.seed,cap:r.cap,arm:r.arm,taskSources:s.provenance,
   schema:s.id,parents:s.parents,body:s.body,uses:r.candidatesUsed[s.id]??0};
  const i=r.library.indexOf(s);
  for(const p of s.parents)assert.ok(r.library.slice(0,i).some(l=>l.id===p&&l.stage<s.stage));
  if(s.parents.length)recursive++;
  stats.stored++;
  if(s.parents.length){stats.recursive++;stats.recursiveUses+=r.candidatesUsed[s.id]??0;}
  for(const item of s.provenance??[]){
   if(typeof item==='string'){assert.ok(r.traces.some(t=>t.id===item&&t.paths.length));continue;}
   const source=r.traces.find(t=>t.id===item.task)?.paths[item.path];
   assert.ok(source);
   const expanded=item.seq.flatMap(token=>expand(token,r.library.slice(0,i)));
   assert.ok(source.word.some((_,k)=>JSON.stringify(source.word.slice(k,k+expanded.length))===JSON.stringify(expanded)));
  }
  for(const b of s.witnesses??[]){
   assert.ok(oracle(expand([s.id,...b],r.library)));
  }
 }
 const aborts=r.candidates.filter(c=>c.status==='induction_budget_no_commit').length;
 stats.aborts+=aborts;inducedBudgetStops+=aborts;
 const recursiveIds=new Set(r.library.filter(s=>s.parents.length).map(s=>s.id));
 for(const cp of r.checkpoints){
  for(const name of ['development','held','retained'])for(const p of cp[name]){
   const called=(p.plan??[]).filter(([token])=>recursiveIds.has(token));
   if(called.length)recursiveProbeEvents.push({seed:r.seed,arm:r.arm,cap:r.cap,fixed:r.fixed,
    label:cp.label,name,id:p.id,kind:p.kind,called,pass:p.pass});
  }
 }
 for(const p of r.checkpoints.at(-1).held)if(p.pass){
  stats.probePlans+=p.plan.length;stats.probePrimitives+=p.expanded;stats.probePasses++;
 }
 stops[r.stop]=(stops[r.stop]??0)+1;
 lookup.set(key,r);
}
assert.equal(seen.size,summary.completed);
assert.equal(fixtures.size,manifest.config.seeds.length);
assert.equal(summary.completed+read('failures.json').length,summary.attempted);
assert.equal(summary.attempted,manifest.config.seeds.length*manifest.config.arms.length*(manifest.config.caps.length+1));
for(const entry of summary.records){
 const r=lookup.get([entry.seed,entry.arm,entry.cap,entry.fixed].join(':'));
 assert.deepEqual(entry.metrics,r.metrics);
}
const finalSet=r=>r.checkpoints.at(-1).held.filter(p=>p.pass).map(p=>p.id);
let equalCoverageSets=0;
for(const seed of manifest.config.seeds){
 const a=lookup.get([seed,'A',260000,false].join(':'));
 const b=lookup.get([seed,'R1',720000,false].join(':'));
 if(JSON.stringify(finalSet(a))===JSON.stringify(finalSet(b)))equalCoverageSets++;
}
const pairedRecursiveEvents=recursiveProbeEvents.map(event=>{
 const other=lookup.get([event.seed,'R0',event.cap,event.fixed].join(':'));
 const counterpart=other.checkpoints.find(cp=>cp.label===event.label)?.[event.name].find(p=>p.id===event.id);
 return {...event,r0Pass:counterpart?.pass??null};
});
console.log(JSON.stringify({runs:seen.size,paths,probes,rejected,accepted,recursive,coldPass,coldTotal,stops,byArm,byCondition,examples,pairedRecursiveEvents,equalCoverageSets,inducedBudgetStops,actualMultiple,hashedFiles:Object.keys(hashes).length},null,2));
