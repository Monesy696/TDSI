// ACG-1b aggregation (separate from execution so the raw file can be re-aggregated without re-running).
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {random} from './frozen-src/world.mjs';
import {gunzipSync} from 'node:zlib';
const here=path.dirname(fileURLToPath(import.meta.url));
const out=process.argv[2]??path.join(here,'runs','acg1-learn');
const raw=JSON.parse(gunzipSync(fs.readFileSync(path.join(out,'learn-raw.json.gz'))));
const ARMS=[...new Set(raw.map(r=>r.arm))];
const errors=JSON.parse(fs.readFileSync(path.join(out,'failures.json'),'utf8'));
const rec=r=>{const end=r.checkpoints.at(-1),lib=r.library;const recIds=new Set(lib.filter(l=>l.parents.length).map(l=>l.id));
  return {seed:r.seed,arm:r.arm,used:r.used,usedAtBatch1:r.checkpointUsed[1],searchTotal:r.searchTotal,multi:r.traces.filter(x=>x.paths.length>1).length,paths:r.traces.reduce((n,x)=>n+x.paths.length,0),
   learned:lib.length,recursive:lib.filter(x=>x.parents.length).length,coldHeld:r.checkpoints[0].held.filter(x=>x.pass).length,b1Held:r.checkpoints[1].held.filter(x=>x.pass).length,finalHeld:end.held.filter(x=>x.pass).length,
   finalHeldIds:end.held.filter(x=>x.pass).map(x=>x.id),l2ProbeCalls:['development','held','retained'].reduce((n,s)=>n+end[s].filter(q=>q.pass&&(q.plan??[]).some(t=>recIds.has(t[0]))).length,0),
   byFamily:Object.fromEntries([...new Set(end.held.map(q=>q.kind))].map(k=>{const a=end.held.filter(q=>q.kind===k);return[k,[a.filter(x=>x.pass).length,a.length]];}))};};
const records=raw.map(rec);
const mean=v=>v.reduce((a,b)=>a+b,0)/v.length;
const cells=Object.fromEntries(ARMS.map(arm=>{const a=records.filter(r=>r.arm===arm);
  return[arm,{n:a.length,coldHeld:mean(a.map(x=>x.coldHeld)),b1Held:mean(a.map(x=>x.b1Held)),finalHeld:mean(a.map(x=>x.finalHeld)),used:mean(a.map(x=>x.used)),usedAtBatch1:mean(a.map(x=>x.usedAtBatch1)),
   searchTotal:mean(a.map(x=>x.searchTotal)),multi:mean(a.map(x=>x.multi)),paths:mean(a.map(x=>x.paths)),learned:mean(a.map(x=>x.learned)),recursive:mean(a.map(x=>x.recursive)),
   l2ProbeCalls:a.reduce((n,x)=>n+x.l2ProbeCalls,0),
   byFamily:Object.fromEntries([...new Set(a.flatMap(x=>Object.keys(x.byFamily)))].map(k=>[k,[a.reduce((n,x)=>n+x.byFamily[k][0],0),a.reduce((n,x)=>n+x.byFamily[k][1],0)]])),
   cpuMs:mean(raw.filter(r=>r.arm===arm).map(x=>(x.cpu.user+x.cpu.system)/1000)),wallMs:mean(raw.filter(r=>r.arm===arm).map(x=>x.wallMs)),rssMiB:mean(raw.filter(r=>r.arm===arm).map(x=>x.rss/1048576)),
   frontier:[0,1,2].map(i=>({used:mean(raw.filter(r=>r.arm===arm).map(x=>x.checkpointUsed[i])),held:mean(raw.filter(r=>r.arm===arm).map(x=>x.checkpoints[i].held.filter(q=>q.pass).length))}))}];}));
function paired(a,b,field){const map=new Map(b.map(r=>[r.seed,field(r)]));const d=a.filter(r=>map.has(r.seed)).map(r=>field(r)-map.get(r.seed));const m=mean(d);
  const rng=random(14513),boot=Array.from({length:1000},()=>mean(d.map(()=>d[Math.floor(rng()*d.length)]))).sort((x,y)=>x-y);return{mean:m,ci95:[boot[24],boot[974]],differences:d};}
const contrasts=[];
for(const [a,b] of [['R1','R0'],['R1','R1-first'],['R1','R1-random'],['R1-first','R1-random'],['R1','A'],['R1','F'],['R0','K1'],['R0','A']]){
  const p=records.filter(r=>r.arm===a),q=records.filter(r=>r.arm===b);
  contrasts.push({a,b,finalHeld:paired(p,q,r=>r.finalHeld),b1Held:paired(p,q,r=>r.b1Held),used:paired(p,q,r=>r.used),search:paired(p,q,r=>r.searchTotal),
    sameFinalSets:p.filter(r=>q.find(x=>x.seed===r.seed)?.finalHeldIds.join()===r.finalHeldIds.join()).length,
    gainedVsB:p.reduce((n,r)=>{const o=q.find(x=>x.seed===r.seed);return n+r.finalHeldIds.filter(id=>!o.finalHeldIds.includes(id)).length;},0),
    lostVsB:p.reduce((n,r)=>{const o=q.find(x=>x.seed===r.seed);return n+o.finalHeldIds.filter(id=>!r.finalHeldIds.includes(id)).length;},0)});
}
const summary={cells,contrasts,completed:raw.length,errors};
fs.writeFileSync(path.join(out,'learn-summary.json'),JSON.stringify(summary,null,1)+'\n');
for(const [arm,c] of Object.entries(cells))console.log(arm,JSON.stringify({final:c.finalHeld,b1:c.b1Held,used:c.used,fam:c.byFamily,frontier:c.frontier}));
for(const c of contrasts)console.log(c.a,'-',c.b,JSON.stringify({final:c.finalHeld.mean,ci:c.finalHeld.ci95.map(x=>+x.toFixed(2)),sameSets:c.sameFinalSets,gained:c.gainedVsB,lost:c.lostVsB,used:c.used.mean}));
