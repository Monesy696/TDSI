// ACG-2 · Abstraction understanding and applicability contracts.
// Objects are built from frozen M1-DEV-002 libraries (no new learning); the harness holds truth.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {z11,table,sameTable} from '../lib/worlds.mjs';
import {Meter,bindings,expand} from '../lib/engine.mjs';
import {adoptFrozen,makeObject,predict,contractTests,revalidate,features} from '../lib/contract.mjs';
import {oracle as frozenOracle,split} from '../acg-1/frozen-src/oracle.mjs';

const here=path.dirname(fileURLToPath(import.meta.url));
const frozenFile=process.argv[2]??path.join(here,'..','acg-1','frozen-data','r1-720k-frozen.json');
const out=process.argv[3]??path.join(here,'runs','acg2-contracts');
const frozen=JSON.parse(fs.readFileSync(frozenFile,'utf8'));
const extra=process.argv[4]?JSON.parse(fs.readFileSync(process.argv[4],'utf8')):null; // optional additional frozen runs {runs:[{seed,arm,cap,library,finalCheckpoint}]}
const runs=[...frozen.runs.map(r=>({...r,arm:r.arm??'R1',cap:r.cap??720000})),...(extra?.runs??[])];
fs.mkdirSync(out,{recursive:true});

// 1. Build objects (tables paid at the frozen schema_contract rate), harness-verify with the frozen oracle.
const objects=[],buildLog=[];const buildMeter=new Meter(1e12);
let harnessMismatch=0,checkedBindings=0;
for(const run of runs){
  const pool=[];
  for(const e of run.library){
    const cand={...e,provenance:e.provenance??[],support:e.support??2,deltaBits:e.deltaBits??0};
    const uid=[run.seed,run.arm,run.cap,e.id].join(':');const obj=makeObject(cand,pool,z11,buildMeter,{uid,seed:run.seed,arm:run.arm,cap:run.cap,status:'candidate'});
    // harness check: frozen oracle on the expanded word must equal learner table
    for(const b of bindings(obj.arity)){const w=expand([obj.id,...b],[...pool,obj],()=>{});const t=frozenOracle(w);checkedBindings++;if(!t||!sameTable(t,obj.tables[JSON.stringify(b)]??[]))harnessMismatch++;}
    if(Object.keys(obj.tables).length)obj.status='accepted';
    objects.push(obj);pool.push(obj);
    buildLog.push({seed:run.seed,arm:run.arm,id:obj.id,level:obj.relations.parents.length?2:1,arity:obj.arity,valid:Object.keys(obj.tables).length,status:obj.status,
      features:Object.values(obj.contract).map(f=>({inj:f.injective,regions:f.regionCount,overflow:f.overflow,bytes:JSON.stringify(f).length}))});
  }
}
// dedupe identical bodies across runs for the contract test set (keep first)
const seenBody=new Set(),unique=objects.filter(o=>{const k=JSON.stringify(o.body);if(seenBody.has(k))return false;seenBody.add(k);return true;});

// 2. Contract test instances (independent generator, seed fixed)
const instances=contractTests(z11,unique,20261129,{perObject:8,exampleCount:5});
const LEVELS=['type','table','contract'];
const results=[];const agg={};
for(const inst of instances){
  const obj=unique.find(o=>(o.uid??o.id)===inst.object);
  const rec={id:inst.id,kind:inst.kind,object:inst.object,level:obj.relations.parents.length?2:1,applicable:inst.applicable};
  for(const level of LEVELS){
    const p=predict(obj,inst.binding,inst.examples,z11,level);rec[level]={a:p.applicable,reason:p.reason,cost:p.cost};
    const k=[inst.kind,level].join(':');const a=agg[k]??={n:0,tp:0,fp:0,tn:0,fn:0,und:0,cost:0};
    a.n++;a.cost+=p.cost;
    if(p.applicable===true)inst.applicable?a.tp++:a.fp++;else if(p.applicable===false)inst.applicable?a.fn++:a.tn++;else a.und++;
  }
  results.push(rec);
}
const byLevel={};
for(const [k,a] of Object.entries(agg)){const [kind,level]=k.split(':');const L=byLevel[level]??={n:0,tp:0,fp:0,tn:0,fn:0,und:0,cost:0,byKind:{}};for(const f of ['n','tp','fp','tn','fn','und','cost'])L[f]+=a[f];L.byKind[kind]={...a};}
for(const L of Object.values(byLevel)){L.precision=L.tp+L.fp?L.tp/(L.tp+L.fp):null;L.recall=L.tp+L.fn+L.und?L.tp/(L.tp+L.fn+L.und):null;L.falseReject=(L.fn)/(L.tp+L.fn+L.und||1);L.falseRecommend=(L.fp)/(L.tp+L.fp||1);L.undetermined=L.und/L.n;L.meanCost=L.cost/L.n;}

// 3. Realism on the actual archived tasks: for every (object,binding) × task, is the prediction truthful?
const realism={};
const taskSets=new Map();
for(const run of runs){if(!taskSets.has(run.seed)){const d=split(run.seed);taskSets.set(run.seed,[...d.held,...d.development,...d.trainA.slice(0,4)]);}}
for(const level of LEVELS){realism[level]={tasks:0,predYes:0,predYesTrue:0,predYesFalse:0,predUnd:0,predNo:0,cost:0,firstYesWrong:0,firstYesRight:0,firstNoAnswer:0};}
for(const run of runs){
  const pool=[];const objs=objects.filter(o=>o.seed===run.seed&&o.arm===run.arm&&o.cap===run.cap);
  // rebuild in order to keep parent lookup (objects list is in build order per run)
  const lib=objs;const tasks=taskSets.get(run.seed);
  for(const task of tasks){
    const truth=task.truth;const ex=task.examples;
    for(const level of LEVELS){const R=realism[level];R.tasks++;let firstYes=null;
      for(const obj of lib)for(const b of bindings(obj.arity)){
        const p=predict(obj,b,ex,z11,level);R.cost+=p.cost;
        if(p.applicable===true){R.predYes++;if(sameTable(obj.tables[JSON.stringify(b)],truth)){R.predYesTrue++;if(firstYes===null)firstYes=true;}else{R.predYesFalse++;if(firstYes===null)firstYes=false;}}
        else if(p.applicable===false)R.predNo++;else R.predUnd++;
      }
      if(firstYes===true)R.firstYesRight++;else if(firstYes===false)R.firstYesWrong++;else R.firstNoAnswer++;
    }
  }
}
for(const R of Object.values(realism)){R.falseRecommendRate=R.predYes?R.predYesFalse/R.predYes:null;R.meanCostPerTask=R.cost/R.tasks;}

// 4. Storage: body-only vs table vs contract representation (bytes of JSON)
const storage={bodyOnly:0,table:0,contract:0,n:0,tableBits:0,contractBits:0,overflow:0};
for(const o of unique){storage.n++;storage.bodyOnly+=JSON.stringify({id:o.id,body:o.body,arity:o.arity}).length;
  const tb=JSON.stringify(o.tables),ct=JSON.stringify(o.contract);storage.table+=tb.length;storage.contract+=ct.length;
  storage.tableBits+=tb.length*8;storage.contractBits+=ct.length*8;if(Object.values(o.contract).some(f=>f.overflow))storage.overflow++;}
// 5. Drift: change C's threshold (world change); revalidate all objects; measure stale-trust errors on 'satisfy' instances.
const driftWorld={...z11,step:(x,[op,k])=>op==='C'?(x>=3+k?((2*x+k)%11+11)%11:x):z11.step(x,[op,k])};
const reMeter=new Meter(1e12);let driftChanged=0,driftObjects=0,staleWrong=0,staleTotal=0;
for(const o of unique){const pool=objects.filter(x=>x.seed===o.seed&&x.arm===o.arm&&x.cap===o.cap);const r=revalidate(o,driftWorld,reMeter,pool);driftObjects++;driftChanged+=r.changed>0?1:0;}
for(const inst of instances.filter(i=>i.kind==='satisfy')){const obj=unique.find(o=>(o.uid??o.id)===inst.object);const p=predict(obj,inst.binding,inst.examples,driftWorld,'table');staleTotal++;if(p.applicable===true)staleWrong++;}

const summary={source:spawnSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).stdout.trim(),runs:runs.length,objects:objects.length,uniqueObjects:unique.length,
  byLevel:unique.reduce((a,o)=>{const k=o.relations.parents.length?'L2':'L1';a[k]=(a[k]??0)+1;return a;},{}),checkedBindings,harnessMismatch,buildUnits:buildMeter.used,
  instances:instances.length,instanceKinds:instances.reduce((a,i)=>(a[i.kind]=(a[i.kind]??0)+1,a),{}),predictors:byLevel,realism,
  storage:{...storage,tableBytesPerObject:storage.table/storage.n,contractBytesPerObject:storage.contract/storage.n,bodyBytesPerObject:storage.bodyOnly/storage.n},
  drift:{objectsChanged:driftChanged,objects:driftObjects,revalidateUnits:reMeter.used,staleSatisfyPredictedApplicable:staleWrong,staleSatisfyTotal:staleTotal}};
fs.writeFileSync(path.join(out,'contract-instances.json.gz'),gzipSync(JSON.stringify({instances,results})));
fs.writeFileSync(path.join(out,'objects.json.gz'),gzipSync(JSON.stringify(objects.map(o=>({...o,seed:o.seed,arm:o.arm,cap:o.cap})))));
fs.writeFileSync(path.join(out,'build-log.json'),JSON.stringify(buildLog));
fs.writeFileSync(path.join(out,'contract-summary.json'),JSON.stringify(summary,null,1)+'\n');
console.log(JSON.stringify({...summary,realism:undefined,predictors:Object.fromEntries(Object.entries(byLevel).map(([k,v])=>[k,{n:v.n,precision:v.precision,recall:v.recall,falseRecommend:v.falseRecommend,falseReject:v.falseReject,undetermined:v.undetermined,meanCost:v.meanCost}]))},null,1));
console.log('realism',JSON.stringify(realism));
