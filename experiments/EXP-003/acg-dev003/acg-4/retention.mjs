// ACG-4 · Abstraction value and retention (domain 1, frozen Z11 world, frozen task stream + a third batch).
// All retention policies draw from ONE paid, contract-validated candidate pool per batch (same propose(), same
// validation, same capacity, same solver). Only the acceptance rule differs. Policies may retain nothing.
// Costs are proxy units (ledger, never added to bits); description lengths are bits under the frozen prefix code.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {gzipSync} from 'node:zlib';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {z11} from '../lib/worlds.mjs';
import {Meter,Limit,search,propose,validateCandidate,rewrite,match,bits,rngLocal} from '../lib/engine.mjs';
import {split as splitOf,visible,check} from '../acg-1/frozen-src/oracle.mjs';

const here=path.dirname(fileURLToPath(import.meta.url));
export const ARMS=['F','K3-none','random','frequency','mdl','mdl-noexplore','lifecycle','lifecycle-noexplore','lau-structured','lau-random','lau-logcache'];
export const CAP=3000000,PROBE=65000,INDUCTION=140000,PER_TASK=26000,POOL=16,CAPACITY=8,PER_BATCH=4,H=2,MIN_SUPPORT=2;
const seeds=Array.from({length:12},(_,i)=>5200+i);
const THIRD=0x5bd1; // third batch = composition family of a different seed (same grammar, unseen tasks)
const mean=v=>v.length?v.reduce((a,b)=>a+b,0)/v.length:0;

// ---- description length under the frozen prefix code (greedy longest-match tokenisation over the whole library)
function tokenize(word,lib,charge=()=>{}){
  const out=[];const sorted=[...lib].sort((a,b)=>b.body.length-a.body.length);
  for(let i=0;i<word.length;){
    let hit=null;
    for(const s of sorted){charge('mdl_scan');if(i+s.body.length>word.length)continue;const a=match(s.body,word.slice(i,i+s.body.length),charge);if(a){hit=[s.id,...a];i+=s.body.length;break;}}
    if(!hit){out.push(word[i++]);continue;}out.push(hit);
  }
  return out;
}
export const libBits=lib=>lib.reduce((n,s)=>n+bits(s.body)+4,0);
export const dataBits=(history,lib,charge)=>history.reduce((n,h)=>n+h.paths.reduce((m,p)=>m+bits(tokenize(p.word,lib,charge)),0),0);

// ---- paid candidate pool: proposals with support>=2, ordered by (support, deltaBits), capped at POOL, all validated
function buildPool(history,library,meter,stage,seed){
  const {charge}=meter;
  const {ordered,proposalCount,bucketCount}=propose(history,library,meter,'R1',stage,seed); // frozen R1: history rewritten with L1 entries, so L2 candidates can be proposed
  const eligible=ordered.filter(c=>c.support>=MIN_SUPPORT);
  const pool=eligible.slice(0,POOL);
  const validated=[],failed=[];
  for(const c of pool){
    charge('retention');
    const item={...c,id:'s'+(library.length+validated.length)};
    const v=validateCandidate(item,[...library,...validated,item],z11,meter);
    if(v.counter||v.valid<2){failed.push({body:item.body,support:item.support,deltaBits:item.deltaBits,counter:v.counter,valid:v.valid});continue;}
    charge('library_store',Math.ceil(bits(item.body)/8));
    validated.push({...item,valid:v.valid,tables:v.tables,formationUnits:0});
  }
  return {validated,failed,proposalCount,eligibleCount:eligible.length,bucketCount};
}

// ---- realised / expected value bookkeeping (bits)
const savingPerUse=c=>bits(c.body)-bits([[0,...Array(c.arity).fill(0)]]);
function usesOf(entry,traces){let n=0;for(const t of traces)if(t.paths.some(p=>(p.plan??[]).some(tok=>tok[0]===entry.id)))n++;return n;}
function lifecycleScore(c,lib,stage,ctx,charge){
  // bits. Per-episode use rate = posterior mean given the candidate's own support in this batch (Beta(1,1), n tasks)
  // blended with the realised per-episode uses of already retained entries of the same level.
  // Horizon = remaining training batches + one evaluation episode of comparable size, decayed 0.8 per episode.
  const level=c.parents.length?2:1,su=savingPerUse(c);
  const hist=ctx.entries.filter(x=>x.level===level),histUses=hist.reduce((n,x)=>n+x.uses.train,0),histEpisodes=hist.reduce((n,x)=>n+(stage-x.formationStage),0);
  const rate=(c.support+1+histUses)/(ctx.batchSize+2+histEpisodes);
  let episodes=0;for(let h=0;h<=ctx.batchesLeft;h++)episodes+=Math.pow(0.8,h);
  charge('lifecycle_eval');
  return {score:rate*episodes*su-bits(c.body)-4-4*(ctx.batchesLeft+1),rate,episodes,su};
}

function induceWith(policy,history,library,meter,stage,seed,ctx){
  const {charge}=meter;
  const poolInfo=buildPool(history,library,meter,stage,seed);
  const pool=poolInfo.validated;
    const scored=pool.map(c=>({...c,level:c.parents.length?2:1,lifecycle:policy.startsWith('lifecycle')||policy.startsWith('lau')?lifecycleScore(c,library,stage,ctx,charge):null}));
  let chosen=[],rejected=[];
  const r=rngLocal(seed^stage*7919);
  if(policy==='random'){chosen=scored.slice().sort((a,b)=>r()-r()).slice(0,PER_BATCH);}
  else if(policy==='frequency'){chosen=scored.slice().sort((a,b)=>b.support-a.support||b.deltaBits-a.deltaBits).slice(0,PER_BATCH);}
  else if(policy==='mdl'||policy==='mdl-noexplore'){
    const pos=scored.filter(c=>c.deltaBits>0).sort((a,b)=>b.deltaBits-a.deltaBits),non=scored.filter(c=>c.deltaBits<=0);
    if(policy==='mdl')chosen=[...pos.slice(0,3),...non.slice(0,1),...pos.slice(3),...non.slice(1)].slice(0,PER_BATCH);
    else chosen=pos.slice(0,PER_BATCH);
  }else{ // lifecycle / lau-*: threshold rule, optional exploration slot
    const positive=scored.filter(c=>c.lifecycle.score>0).sort((a,b)=>b.lifecycle.score-a.lifecycle.score);
    const non=scored.filter(c=>c.lifecycle.score<=0);
    const explore=policy!=='lifecycle-noexplore';
    chosen=[...positive.slice(0,explore?3:4)];
    if(explore&&chosen.length<4&&non.length)chosen.push(non[Math.floor(r()*non.length)]);
    chosen=chosen.slice(0,PER_BATCH);rejected=scored.filter(c=>!chosen.includes(c));
  }
  chosen=chosen.slice(0,Math.max(0,CAPACITY-library.length));
  const saved=chosen.map((c,i)=>({...c,id:'s'+(library.length+i),accepted:true,status:'retained',policy,relations:{parents:(c.parents??[]).map(id=>({id,version:1}))},
    uses:{train:0,eval:0},formationBits:bits(c.body)+4,formationStage:stage}));
  return {saved,rejected:scored.filter(c=>!saved.includes(c)),failed:poolInfo.failed,poolSize:pool.length,proposalCount:poolInfo.proposalCount,eligibleCount:poolInfo.eligibleCount,bucketCount:poolInfo.bucketCount};
}

// ---- LAU latent store (byte-bounded, same bytes as the active library after selection)
function latentStore(kind,ctx,saved,rejected,library,meter,stage,seed){
  const {charge}=meter,bytes=library.reduce((n,s)=>n+Math.ceil(bits(s.body)/8),0);
  if(kind==='none')return {stored:[],bytes:0,kind};
  const r=rngLocal(seed^stage*104729);
  if(kind==='logcache'){ // raw trajectory words of the last batch, same byte budget
    const words=ctx.history.slice(-10).flatMap(h=>h.paths.map(p=>p.word));let used=0;const kept=[];
    for(const w of words.slice().sort(()=>r()-r())){const b=Math.ceil(bits(w)/8);if(used+b>bytes)continue;used+=b;kept.push(w);}
    charge('lau_store',used);return {stored:kept,bytes:used,kind};
  }
  const candidates=kind==='structured'?rejected.slice().sort((a,b)=>(b.support-a.support)||(b.lifecycle?.score-a.lifecycle?.score)||0):rejected.slice().sort(()=>r()-r());
  let used=0;const kept=[];
  for(const c of candidates){const b=Math.ceil(bits(c.body)/8);if(used+b>bytes)continue;used+=b;kept.push(c);}
  charge('lau_store',used);return {stored:kept,bytes:used,kind};
}
function wake(latent,history,library,meter,stage,seed,policy,ctx){
  // pre-registered triggers: (i) support of a latent candidate reaches >=3 over the new trajectories, or
  // (ii) a new active entry makes the latent body rewritable (it becomes an L2 candidate). Re-nominate through the same rule.
  const {charge}=meter,events=[];
  if(!latent||latent.kind==='none')return {events,admitted:[]};
  const admitted=[],newWords=history.slice(-10).flatMap(h=>h.paths.map((p,i)=>({task:h.id,path:i,seq:p.word})));
  if(latent.kind==='logcache'){ // baseline: re-run induction restricted to the cache words only
    const cached=latent.stored.map((w,i)=>({id:'cache-'+i,paths:[{word:w,plan:[]}]}));
    const poolInfo=buildPool([...cached,...history.slice(-10)],library,meter,stage,seed);
    const picked=poolInfo.validated.filter(c=>(lifecycleScore(c,library,stage,ctx,charge).score>0)).slice(0,1);
    for(const c of picked){admitted.push({...c,accepted:true,status:'woken',via:'logcache',relations:{parents:(c.parents??[]).map(id=>({id,version:1}))},uses:{train:0,eval:0},formationBits:bits(c.body)+4,formationStage:c.stage,wokenAt:stage});}
    return {events,admitted,poolSize:poolInfo.validated.length};
  }
  for(const c of latent.stored){
    charge('lau_scan');
    let support=0;const seen=new Set();
    for(const x of newWords){const args=match(c.body,x.seq,charge);if(args&&!seen.has(x.task)){seen.add(x.task);support++;}}
    const rewritable=library.some(s=>!s.relations?.parents?.length&&c.body.length>=s.body.length&&match(s.body,c.body,charge));
    if(support>=2||rewritable){
      charge('lau_revalidate');
      const cand={...c,support:support+c.support,id:'s'+(library.length+admitted.length)};
      const v=validateCandidate(cand,[...library,...admitted,cand],z11,meter);
      if(v.counter||v.valid<2){events.push({body:c.body,trigger:support>=2?'support':'rewritable',status:'failed_revalidation'});continue;}
      const sc=lifecycleScore(c,library,stage,ctx,charge);
      if(sc.score<=0){events.push({body:c.body,trigger:support>=2?'support':'rewritable',status:'renominated_rejected_score',score:sc.score});continue;}
      if(library.length+admitted.length>=CAPACITY){events.push({body:c.body,trigger:support>=2?'support':'rewritable',status:'capacity'});continue;}
      charge('library_store',Math.ceil(bits(c.body)/8));
      admitted.push({...cand,accepted:true,status:'woken',relations:{parents:(c.parents??[]).map(id=>({id,version:1}))},uses:{train:0,eval:0},formationBits:bits(c.body)+4,formationStage:c.stage,wokenAt:stage});
      events.push({body:c.body,trigger:support>=2?'support':'rewritable',status:'admitted',score:sc.score});
    }
  }
  return {events,admitted};
}

export function worker(seed,arm){
  const started=Date.now(),data=splitOf(seed),meter=new Meter(CAP),third=splitOf(seed^THIRD).trainB;
  const training=[[...data.trainA],[...data.trainB],third];
  let library=[],stage=0,latent=null,stop='tasks_complete';const traces=[],log=[],events=[],probes={},searchUnits={},poolLog=[];
  const history=[];const k=arm==='F'?1:3;const policy=(arm==='F'||arm==='K3-none')?'none':arm;
  function probe(rows){const out=[];for(const task of rows){const m=new Meter(PROBE);const r=search(visible(task),library,z11,m,()=>true,{limit:PROBE});const answer=r.results[0]?.word??null,pass=answer!==null&&check(task,answer);out.push({id:task.id,kind:task.kind,answer,pass,status:r.status,units:m.used,plan:r.results[0]?.plan??null});}return out;}
  function checkpoint(label){probes[label]={library:library.map(e=>({id:e.id,body:e.body,level:e.level})),development:probe(data.development),held:probe(data.held),retained:probe(data.trainA.slice(0,4))};}
  checkpoint('cold');
  for(const batch of training){
    for(const task of batch){
      const before=meter.used;
      const r=search(visible(task),library,z11,meter,word=>check(task,word),{k,limit:PER_TASK});
      searchUnits[task.id]=meter.used-before;const t={id:task.id,observation:visible(task),paths:r.results.map(x=>({word:x.word,plan:x.plan})),status:r.status,rejected:r.rejected,candidates:r.candidates};
      traces.push(t);history.push(t);
    }
    // usage of existing entries in this batch (distinct tasks whose returned paths use the entry)
    const batchTraces=history.slice(-batch.length);
    for(const e of library)e.uses.train+=usesOf(e,batchTraces);
    if(policy!=='none'){
      try{
        meter.local=meter.used+INDUCTION;
        const ctx={batchesLeft:training.length-1-stage,entries:library,history,batchSize:batch.length};
        const res=induceWith(policy,history,library,meter,stage,seed,ctx);
        // LAU wake before retention: latent candidates re-nominated first (same rule), then fresh selection
        let woken={events:[],admitted:[]};
        if(policy.startsWith('lau')){woken=wake(latent,history,library,meter,stage,seed,policy,ctx);}
        library=[...library,...woken.admitted,...res.saved];
        for(const c of res.saved)log.push({...c,stage});
        for(const c of woken.admitted)log.push({...c,stage});
        events.push(...woken.events.map(e=>({...e,stage})));
        latent=latentStore(policy.startsWith('lau')?(policy==='lau-structured'?'structured':policy==='lau-random'?'random':'logcache'):'none',ctx,res.saved,res.rejected,library,meter,stage,seed);
        poolLog.push({stage,pool:res.poolSize,eligible:res.eligibleCount,proposals:res.proposalCount,failed:res.failed.length,retained:res.saved.length,rejected:res.rejected.length,latentBytes:latent.bytes,woken:woken.admitted.length});
      }catch(e){if(!(e instanceof Limit))throw e;events.push({stage,status:'induction_budget_no_commit'});}
      finally{meter.local=Infinity;}
    }
    checkpoint('batch'+stage);stage++;
  }
  for(const set of ['development','held','retained'])for(const q of probes['batch'+(stage-1)][set])if(q.pass)for(const tok of q.plan??[])if(tok[0].startsWith('s')){const e=library.find(x=>x.id===tok[0]);if(e)e.uses.eval++;}
  // value accounting (bits)
  const charge=()=>{};
  const dl0=dataBits(history,[],charge),dlL=dataBits(history,library,charge);
  const value=library.map(e=>{const su=savingPerUse(e);const realized=e.uses.train*su-e.formationBits; // training uses only; evaluation uses reported separately
    const realizedInclEval=(e.uses.train+e.uses.eval)*su-e.formationBits;
    return {id:e.id,level:e.parents?.length?2:1,body:e.body,formationBits:e.formationBits,trainUses:e.uses.train,evalUses:e.uses.eval,savingPerUse:su,localDeltaBits:e.deltaBits,globalDeltaBits:0,realizedTrain:realized,paybackTrain:realized>0,realizedInclEval,paybackInclEval:realizedInclEval>0,status:e.status,wokenAt:e.wokenAt??null};});
  // global delta for each entry: DL(history | L \ {e}) - DL(history | L)
  const dlFull=dataBits(history,library,charge);
  for(const v of value){const rest=library.filter(x=>x.id!==v.id);v.globalDeltaBits=dataBits(history,rest,charge)-dlFull;}
  const totalRealized=value.reduce((n,v)=>n+v.realizedTrain,0);
  const final=probes['batch'+(stage-1)];
  const metrics=Object.fromEntries(['development','held','retained'].map(s=>{const cold=new Set(probes.cold[s].filter(r=>r.pass).map(r=>r.id)),fin=new Set(final[s].filter(r=>r.pass).map(r=>r.id));return[s,{coverage:fin.size/final[s].length,gained:[...fin].filter(x=>!cold.has(x)).length,lost:[...cold].filter(x=>!fin.has(x)).length}];}));
  const byFamily=Object.fromEntries([...new Set(final.held.map(q=>q.kind))].map(k=>[k,final.held.filter(q=>q.kind===k).filter(r=>r.pass).length+'/'+final.held.filter(q=>q.kind===k).length]));
  const woken=value.filter(v=>v.status==='woken');
  const finalUsed=meter.used;
  return {seed,arm,used:finalUsed,left:CAP-finalUsed,counts:meter.count,stop,metrics,byFamily,library:value,events,poolLog,probes,searchUnits,
    dl:{historyNoLibrary:dl0,historyWithLibrary:dlL,libraryBits:libBits(library),total:dlL+libBits(library),saved:dl0-(dlL+libBits(library))},
    value:{totalRealizedTrain:totalRealized,paybackTrain:value.filter(v=>v.paybackTrain).length,paybackInclEval:value.filter(v=>v.paybackInclEval).length,neverUsed:value.filter(v=>!v.trainUses&&!v.evalUses).length,
      localPositiveGlobalNonPositive:value.filter(v=>v.localDeltaBits>0&&v.globalDeltaBits<=0).length,entries:value.length,bytes:library.reduce((n,s)=>n+Math.ceil(bits(s.body)/8),0)},
    woken:{admitted:woken.length,usedInTraining:woken.filter(v=>v.trainUses>0).length,usedInEval:woken.filter(v=>v.evalUses>0).length,neverUsed:woken.filter(v=>!v.trainUses&&!v.evalUses).length,
      failedRevalidation:events.filter(e=>e.status==='failed_revalidation').length,rejectedScore:events.filter(e=>e.status==='renominated_rejected_score').length,latentBytes:poolLog.reduce((n,p)=>n+(p.latentBytes??0),0),revalidationUnits:meter.count.lau_revalidate??0},
    cpu:process.cpuUsage().user/1000,wallMs:Date.now()-started};
}

function paired(a,b,field){const map=new Map(b.map(r=>[r.seed,field(r)]));const d=a.filter(r=>map.has(r.seed)).map(r=>field(r)-map.get(r.seed));if(!d.length)return{differences:d};const rng=rngLocal(14513),boot=Array.from({length:1000},()=>mean(d.map(()=>d[Math.floor(rng()*d.length)]))).sort((x,y)=>x-y);return{differences:d,mean:mean(d),ci95:[boot[24],boot[974]]};}
function main(out){
  fs.mkdirSync(out,{recursive:true});
  const save=(f,v)=>fs.writeFileSync(path.join(out,f),JSON.stringify(v,null,1)+'\n');
  const git=spawnSync('git',['rev-parse','HEAD'],{encoding:'utf8'});
  save('manifest.json',{source:git.stdout.trim(),node:process.version,platform:process.platform,arch:process.arch,arms:ARMS,seeds,cap:CAP,probe:PROBE,induction:INDUCTION,perTask:PER_TASK,pool:POOL,capacity:CAPACITY,perBatch:PER_BATCH,horizon:H,minSupport:MIN_SUPPORT,thirdBatchSeedOffset:THIRD,
    libHashes:Object.fromEntries(['engine.mjs','worlds.mjs','contract.mjs'].map(f=>[f,createHash('sha256').update(fs.readFileSync(path.join(here,'..','lib',f))).digest('hex')]))});
  const raw=[],errors=[];
  for(const seed of seeds){const order=[...ARMS];order.push(...order.splice(0,seed%order.length));
    for(const arm of order){
      const p=spawnSync(process.execPath,['--max-old-space-size=300',fileURLToPath(import.meta.url),'-worker',String(seed),arm],{encoding:'utf8',timeout:120000,maxBuffer:20e6});
      if(p.status!==0){errors.push({seed,arm,status:p.status,stderr:p.stderr.slice(0,2000)});console.error('fail',seed,arm,p.stderr.slice(0,500));continue;}
      const r=JSON.parse(p.stdout);if(r.used!==Object.values(r.counts).reduce((a,b)=>a+b,0)||r.used>CAP)throw Error('ledger');
      raw.push(r);
    }
    console.error('seed',seed,'done',raw.length);
  }
  fs.writeFileSync(path.join(out,'retention-raw.json.gz'),gzipSync(JSON.stringify(raw)));save('failures.json',errors);
  const records=raw.map(r=>({seed:r.seed,arm:r.arm,heldPass:r.probes['batch2'].held.filter(x=>x.pass).length,heldB1:r.probes.batch1.held.filter(x=>x.pass).length,heldB0:r.probes.batch0.held.filter(x=>x.pass).length,cold:r.probes.cold.held.filter(x=>x.pass).length,
    dev:r.probes['batch2'].development.filter(x=>x.pass).length,retained:r.probes['batch2'].retained.filter(x=>x.pass).length,heldUnits:mean(r.probes.batch2.held.map(x=>x.units)),retUnits:mean(r.probes.batch2.retained.map(x=>x.units)),trainUnitsPerTask:mean(Object.values(r.searchUnits)),used:r.used,search:Object.values(r.searchUnits).reduce((a,b)=>a+b,0),entries:r.library.length,l2:r.library.filter(x=>x.level===2).length,bytes:r.value.bytes,
    dlSaved:r.dl.saved,totalRealized:r.value.totalRealizedTrain,payback:r.value.paybackTrain,paybackEval:r.value.paybackInclEval,neverUsed:r.value.neverUsed,localPosGlobalNonPos:r.value.localPositiveGlobalNonPositive,
    woken:r.woken.admitted,wokenUsed:r.woken.usedInTraining+r.woken.usedInEval,wokenNever:r.woken.neverUsed,latentBytes:r.woken.latentBytes,reval:r.woken.revalidationUnits,
    val:(r.counts.schema_contract??0)+(r.counts.library_store??0),induction:(r.counts.fragment??0)+(r.counts.pair??0)+(r.counts.anti_unify??0),expansion:r.counts.expansion??0,wallMs:r.wallMs}));
  const cells=Object.fromEntries(ARMS.map(arm=>{const a=records.filter(r=>r.arm===arm);const m=f=>mean(a.map(f));return[arm,{n:a.length,cold:m(x=>x.cold),heldB0:m(x=>x.heldB0),heldB1:m(x=>x.heldB1),held:m(x=>x.heldPass),dev:m(x=>x.dev),retained:m(x=>x.retained),used:m(x=>x.used),search:m(x=>x.search),induction:m(x=>x.induction),validationStore:m(x=>x.val),
    entries:m(x=>x.entries),l2:m(x=>x.l2),bytes:m(x=>x.bytes),dlSaved:m(x=>x.dlSaved),heldUnits:m(x=>x.heldUnits),retUnits:m(x=>x.retUnits),trainUnits:m(x=>x.trainUnitsPerTask),realized:m(x=>x.totalRealized),payback:m(x=>x.payback),paybackEval:m(x=>x.paybackEval),neverUsed:m(x=>x.neverUsed),localPosGlobalNonPos:m(x=>x.localPosGlobalNonPos),
    woken:m(x=>x.woken),wokenUsed:m(x=>x.wokenUsed),wokenNever:m(x=>x.wokenNever),latentBytes:m(x=>x.latentBytes),reval:m(x=>x.reval),wallMs:m(x=>x.wallMs),
    byFamily:Object.fromEntries([...new Set(raw.filter(x=>x.arm===arm).flatMap(x=>Object.keys(x.byFamily)))].map(k=>[k,raw.filter(x=>x.arm===arm).reduce((n,x)=>{const [p,t]=x.byFamily[k].split('/');return n+ +p;},0)+'/'+raw.filter(x=>x.arm===arm).reduce((n,x)=>{const [,t]=x.byFamily[k].split('/');return n+ +t;},0)]))}];}));
  const contrasts=[];
  const pairs=[['mdl','random'],['mdl','frequency'],['lifecycle','mdl'],['lifecycle','random'],['lifecycle-noexplore','lifecycle'],['mdl-noexplore','mdl'],['lau-structured','lifecycle'],['lau-random','lifecycle'],['lau-logcache','lifecycle'],['mdl','F'],['lifecycle','F'],['K3-none','F'],['mdl','K3-none']];
  for(const [a,b] of pairs){const p=raw.filter(r=>r.arm===a),q=raw.filter(r=>r.arm===b);if(!p.length||!q.length)continue;
    contrasts.push({a,b,held:paired(p,q,r=>r.probes.batch2.held.filter(x=>x.pass).length),used:paired(p,q,r=>r.used),realized:paired(p,q,r=>r.value.totalRealizedTrain),dlSaved:paired(p,q,r=>r.dl.saved)});}
  save('retention-summary.json',{cells,contrasts,completed:raw.length,errors});
  console.log(JSON.stringify({cells,contrasts:contrasts.map(c=>({a:c.a,b:c.b,held:c.held.mean,ci:c.held.ci95,used:c.used.mean,realized:c.realized.mean,dl:c.dlSaved.mean}))},null,1));
}
if(process.argv[2]==='-worker'){console.log(JSON.stringify(worker(+process.argv[3],process.argv[4])));}
else if(process.argv[1]===fileURLToPath(import.meta.url))main(process.argv[2]??path.join(here,'runs','acg4-retention'));
