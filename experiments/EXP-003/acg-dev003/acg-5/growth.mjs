// ACG-5 · Cross-domain recursive growth. Domain 1 = frozen Z11 stream; Domain 2 = strings (length <= 4, 121 states).
// Arms: strong flat (F), exact skill library (E), parameterised anti-unification with single-path search (A),
// multi-path R0, recursive R1 — each in domain 2 alone; plus two shared-library arms that alternate D1/D2 batches
// with one library of capacity 8 or 16 (old-capability retention and cross-domain candidate count).
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {z11,strings} from '../lib/worlds.mjs';
import {Meter,Limit,search,induce,exactSkills,rngLocal} from '../lib/engine.mjs';
import {split as split1,visible as visible1,check as check1} from '../acg-1/frozen-src/oracle.mjs';
import {split2,visible2,check2} from './tasks2.mjs';

const here=path.dirname(fileURLToPath(import.meta.url));
export const ARMS=['D2-F','D2-E','D2-A','D2-R0','D2-R1','shared-8','shared-16'];
const CAP=15000000,PER={z11:26000,strings:300000},PROBE={z11:65000,strings:300000},IND={z11:70000,strings:300000},THIRD=0x5bd1;
const seeds=Array.from({length:12},(_,i)=>5300+i);
const mean=v=>v.length?v.reduce((a,b)=>a+b,0)/v.length:0;
const W={z11,strings};
const visibleOf=(d,t)=>d==='z11'?visible1(t):visible2(t),checkOf=(d,t,w)=>d==='z11'?check1(t,w):check2(t,w);

export function worker(seed,arm){
  const started=Date.now(),meter=new Meter(CAP);
  const d1=split1(seed),d2=split2(seed),d2third=split2(seed^THIRD,1).trainB;
  const domain=arm.startsWith('D2')?'strings':null,policy=arm==='D2-F'?'none':arm.slice(3);
  const cap=arm==='shared-8'?8:arm==='shared-16'?16:8; // registered: 8 for single-domain arms
  let library=[],stage=0;const traces=[],events=[],probes={},searchUnits={},log={};
  const stream=domain?[['strings',d2.trainA],['strings',d2.trainB],['strings',d2third]]
    :[['z11',d1.trainA],['strings',d2.trainA],['z11',d1.trainB],['strings',d2.trainB]];
  function probe(d,rows){const out=[];for(const task of rows){const m=new Meter(PROBE[d]);const r=search(visibleOf(d,task),library,W[d],m,()=>true,{limit:PROBE[d]});const answer=r.results[0]?.word??null,pass=answer!==null&&checkOf(d,task,answer);out.push({id:task.id,kind:task.kind,answer,pass,status:r.status,units:m.used,plan:r.results[0]?.plan??null});}return out;}
  function checkpoint(label){probes[label]={library:library.map(e=>({id:e.id,body:e.body,arity:e.arity,parents:(e.parents??[]),domain:e.body.some(t=>['A','B','C','M','N'].includes(t[0]))?'z11':'strings'})),z11:{development:probe('z11',d1.development),held:probe('z11',d1.held),retained:probe('z11',d1.trainA.slice(0,4))},strings:{development:probe('strings',d2.development),held:probe('strings',d2.held),retained:probe('strings',d2.trainA.slice(0,4))}};}
  checkpoint('cold');
  const k=policy==='none'?1:(policy==='E'?1:policy==='A'?1:3);
  for(const [d,batch] of stream){
    for(const task of batch){
      const before=meter.used;
      const r=search(visibleOf(d,task),library,W[d],meter,word=>checkOf(d,task,word),{k,limit:PER[d]});
      searchUnits[task.id]={d,units:meter.used-before,status:r.status,pass:r.results.length>0};
      traces.push({id:task.id,domain:d,observation:visibleOf(d,task),paths:r.results.map(x=>({word:x.word,plan:x.plan})),status:r.status});
    }
    if(policy!=='none'){
      try{
        meter.local=meter.used+IND[d];
        if(policy==='E'){const saved=exactSkills(traces.filter(t=>t.domain===d),library,meter,stage,{capacity:cap});library=[...library,...saved];events.push(...saved.map(s=>({stage,status:'exact',domain:d,body:s.body})));}
        else{const h=induce(traces.filter(t=>t.domain===d),library,meter,policy==='R1'?'R1':'R0',stage,()=>true,seed+stage,W[d],{capacity:cap});library=[...library,...h.saved];events.push(...h.notes.map(n=>({stage,status:n.status,domain:d,body:n.body,support:n.support,level:(n.parents??[]).length?2:1})));}
      }catch(e){if(!(e instanceof Limit))throw e;events.push({stage,status:'induction_budget_no_commit',domain:d});}
      finally{meter.local=Infinity;}
    }
    checkpoint('batch'+stage);stage++;
  }
  // L2 calls in final probes; cross-domain candidates; per-domain library composition
  const final=probes['batch'+(stage-1)];
  const l2calls={};for(const d of ['z11','strings'])for(const s of ['development','held','retained'])l2calls[d+'-'+s]=final[d][s].filter(q=>q.pass&&(q.plan??[]).some(t=>library.find(l=>l.id===t[0])?.parents?.length)).length;
  const cross=events.filter(e=>e.body&&e.body.some(t=>['A','B','C','M','N'].includes(t[0]))&&e.body.some(t=>['T','S','R','P','X','L'].includes(t[0]))).length; // exclusive alphabets; D exists in both worlds
  const metrics={};
  for(const d of ['z11','strings'])for(const s of ['development','held','retained']){const cold=new Set(probes.cold[d][s].filter(r=>r.pass).map(r=>r.id)),fin=new Set(final[d][s].filter(r=>r.pass).map(r=>r.id));metrics[d+'-'+s]={coverage:fin.size/final[d][s].length,gained:[...fin].filter(x=>!cold.has(x)).length,lost:[...cold].filter(x=>!fin.has(x)).length};}
  const byFamily=Object.fromEntries(['z11','strings'].map(d=>[d,Object.fromEntries([...new Set(final[d].held.map(q=>q.kind))].map(k=>[k,final[d].held.filter(q=>q.kind===k).filter(r=>r.pass).length+'/'+final[d].held.filter(q=>q.kind===k).length]))]));
  const libDomain=e=>e.body.some(t=>['A','B','C','M','N'].includes(t[0]))?'z11':'strings'; // D ambiguous; z11-exclusive ops take precedence
  const composition={z11:library.filter(e=>libDomain(e)==='z11').length,strings:library.filter(e=>libDomain(e)==='strings').length,l2:library.filter(e=>e.parents?.length).length,exact:library.filter(e=>e.arity===0&&!e.support).length};
  return {seed,arm,used:meter.used,counts:meter.count,stop:'tasks_complete',metrics,byFamily,library:library.map(e=>({id:e.id,body:e.body,arity:e.arity,parents:e.parents??[],support:e.support??null,deltaBits:e.deltaBits??null,domain:libDomain(e)})),composition,l2calls,crossDomainCandidates:cross,events,probes,searchUnits,cpu:process.cpuUsage().user/1000,wallMs:Date.now()-started};
}
function paired(a,b,field){const map=new Map(b.map(r=>[r.seed,field(r)]));const d=a.filter(r=>map.has(r.seed)).map(r=>field(r)-map.get(r.seed));if(!d.length)return{differences:d};const rng=rngLocal(14513),boot=Array.from({length:1000},()=>mean(d.map(()=>d[Math.floor(rng()*d.length)]))).sort((x,y)=>x-y);return{differences:d,mean:mean(d),ci95:[boot[24],boot[974]]};}
function main(out){
  fs.mkdirSync(out,{recursive:true});const save=(f,v)=>fs.writeFileSync(path.join(out,f),JSON.stringify(v,null,1)+'\n');
  const git=spawnSync('git',['rev-parse','HEAD'],{encoding:'utf8'});
  save('manifest.json',{source:git.stdout.trim(),node:process.version,platform:process.platform,arms:ARMS,seeds,cap:CAP,per:PER,probe:PROBE,induction:IND,thirdBatchSeedOffset:THIRD,
    hashes:Object.fromEntries(['growth.mjs','../lib/engine.mjs','../lib/worlds.mjs','tasks2.mjs'].map(f=>[f,createHash('sha256').update(fs.readFileSync(path.join(here,f))).digest('hex')]))});
  const raw=[],errors=[];
  for(const seed of seeds){const order=[...ARMS];order.push(...order.splice(0,seed%order.length));
    for(const arm of order){const p=spawnSync(process.execPath,['--max-old-space-size=600',fileURLToPath(import.meta.url),'-worker',String(seed),arm],{encoding:'utf8',timeout:300000,maxBuffer:40e6});
      if(p.status!==0){errors.push({seed,arm,status:p.status,stderr:p.stderr.slice(0,2000)});console.error('fail',seed,arm,p.stderr.slice(0,300));continue;}
      const r=JSON.parse(p.stdout);if(r.used!==Object.values(r.counts).reduce((a,b)=>a+b,0)||r.used>CAP)throw Error('ledger');raw.push(r);}
    console.error('seed',seed,'done',raw.length);}
  fs.writeFileSync(path.join(out,'growth-raw.json.gz'),gzipSync(JSON.stringify(raw)));save('failures.json',errors);
  const heldOf=(r,d,b)=>r.probes[b][d].held.filter(x=>x.pass).length;
  const records=raw.map(r=>({seed:r.seed,arm:r.arm,used:r.used,wallMs:r.wallMs,composition:r.composition,cross:r.crossDomainCandidates,l2held:(r.l2calls['z11-held']??0)+(r.l2calls['strings-held']??0),
    s2b0:heldOf(r,'strings','batch0'),s2b1:heldOf(r,'strings','batch1'),s2b2:heldOf(r,'strings',r.arm.startsWith('shared')?'batch3':'batch2'),s2cold:heldOf(r,'strings','cold'),
    s1b0:heldOf(r,'z11','batch0'),s1b1:heldOf(r,'z11',r.arm.startsWith('shared')?'batch2':'batch1'),s1b2:heldOf(r,'z11',r.arm.startsWith('shared')?'batch3':'batch2'),s1cold:heldOf(r,'z11','cold'),
    s2heldUnits:mean(r.probes[r.arm.startsWith('shared')?'batch3':'batch2'].strings.held.map(x=>x.units)),s2retUnits:mean(r.probes[r.arm.startsWith('shared')?'batch3':'batch2'].strings.retained.map(x=>x.units)),
    trainPass2:Object.values(r.searchUnits).filter(u=>u.d==='strings'&&u.pass).length,trainUnits2:mean(Object.values(r.searchUnits).filter(u=>u.d==='strings').map(u=>u.units)),
    byFamily:r.byFamily.strings,s1Family:r.byFamily.z11,budgetStops:Object.values(r.searchUnits).filter(u=>u.status==='budget').length}));
  const cells=Object.fromEntries(ARMS.map(arm=>{const a=records.filter(r=>r.arm===arm);const m=f=>mean(a.map(f));return[arm,{n:a.length,s2cold:m(x=>x.s2cold),s2b0:m(x=>x.s2b0),s2b1:m(x=>x.s2b1),s2b2:m(x=>x.s2b2),s1cold:m(x=>x.s1cold),s1b0:m(x=>x.s1b0),s1b1:m(x=>x.s1b1),s1b2:m(x=>x.s1b2),
    used:m(x=>x.used),trainPass2:m(x=>x.trainPass2),trainUnits2:m(x=>x.trainUnits2),s2heldUnits:m(x=>x.s2heldUnits),s2retUnits:m(x=>x.s2retUnits),l2held:m(x=>x.l2held),cross:m(x=>x.cross),budgetStops:m(x=>x.budgetStops),
    comp:{z11:m(x=>x.composition.z11),strings:m(x=>x.composition.strings),l2:m(x=>x.composition.l2)},wallMs:m(x=>x.wallMs),
    byFamily:Object.fromEntries([...new Set(a.flatMap(x=>Object.keys(x.byFamily)))].map(k=>[k,a.reduce((n,x)=>n+ +x.byFamily[k].split('/')[0],0)+'/'+a.reduce((n,x)=>n+ +x.byFamily[k].split('/')[1],0)])),
    s1Family:Object.fromEntries([...new Set(a.flatMap(x=>Object.keys(x.s1Family)))].map(k=>[k,a.reduce((n,x)=>n+ +x.s1Family[k].split('/')[0],0)+'/'+a.reduce((n,x)=>n+ +x.s1Family[k].split('/')[1],0)]))}];}));
  const contrasts=[];
  for(const [a,b,f] of [['D2-R1','D2-F','s2b2'],['D2-R1','D2-E','s2b2'],['D2-R1','D2-R0','s2b2'],['D2-R0','D2-A','s2b2'],['D2-A','D2-E','s2b2'],['D2-E','D2-F','s2b2'],['shared-16','shared-8','s2b2'],['shared-16','shared-8','s1b2'],['D2-R1','D2-F','s2b1'],['D2-R1','D2-E','s2b1']]){const p=raw.filter(r=>r.arm===a),q=raw.filter(r=>r.arm===b);if(!p.length||!q.length)continue;
    const F=r=>f==='s2b2'?heldOf(r,'strings',r.arm.startsWith('shared')?'batch3':'batch2'):f==='s1b2'?heldOf(r,'z11',r.arm.startsWith('shared')?'batch3':'batch2'):heldOf(r,'strings','batch1');
    contrasts.push({a,b,field:f,held:paired(p,q,F),used:paired(p,q,r=>r.used)});}
  save('growth-summary.json',{cells,contrasts,completed:raw.length,errors});
  console.log(JSON.stringify({cells,contrasts:contrasts.map(c=>({a:c.a,b:c.b,field:c.field,held:c.held.mean,ci:c.held.ci95,used:c.used.mean}))},null,1));
}
if(process.argv[2]==='-worker'){console.log(JSON.stringify(worker(+process.argv[3],process.argv[4])));}
else if(process.argv[1]===fileURLToPath(import.meta.url))main(process.argv[2]??path.join(here,'runs','acg5-growth'));
