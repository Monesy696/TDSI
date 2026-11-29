import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {gzipSync} from 'node:zlib';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {fixture,policies,scenarios,trustRun,random} from './trust.mjs';
import {modes,mRun} from './mra.mjs';

const here=path.dirname(fileURLToPath(import.meta.url));
const cfg=JSON.parse(fs.readFileSync(path.join(here,'config.json')));
const [out,track]=process.argv.slice(2);
const save=(name,value)=>fs.writeFileSync(path.join(out,name),JSON.stringify(value,null,2)+'\n');
const digest=p=>createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const mean=x=>x.length?x.reduce((a,b)=>a+b,0)/x.length:null;

function paired(a,b,key){
  const bySeed=new Map(b.map(r=>[r.seed,r]));
  const ds=a.filter(r=>bySeed.has(r.seed)).map(r=>({seed:r.seed,difference:r[key]-bySeed.get(r.seed)[key]}));
  const rng=random(8893); const values=ds.map(r=>r.difference);
  const boot=Array.from({length:1000},()=>mean(values.map(()=>values[Math.floor(rng()*values.length)]))).sort((x,y)=>x-y);
  return {mean:mean(values),ci95:[boot[24],boot[974]],seeds:ds};
}

function trust(){
  const summaries=[],raw=[],fixtures=[];
  for(const seed of cfg.trustSeeds) for(const scenario of scenarios){
    const events=fixture(seed,scenario);
    fixtures.push({seed,scenario,events});
    const order=[...policies]; order.push(...order.splice(0,seed%order.length));
    for(const policy of order) for(const cap of cfg.trustCaps){
      const {rows,...r}=trustRun(events,policy,cap);
      const metrics={...r,seed,scenario,validRate:r.successes/events.length,riskRate:r.invalidDirect/events.length,
        wrongDirectAmongCalled:rows.filter(x=>x.action==='direct').length?r.invalidDirect/rows.filter(x=>x.action==='direct').length:null,
        revocations:rows.reduce((n,x)=>n+x.revocations.length,0),
        grants:rows.filter(x=>x.issued).length, firstRevocation:rows.find(x=>x.revocations.length)?.i??null,
        firstGrantAfterVersion:rows.find(x=>x.i>=150&&x.issued)?.i??null};
      summaries.push(metrics);
      raw.push({...metrics,rows});
    }
  }
  const cells=[],contrasts=[];
  for(const scenario of scenarios)for(const cap of cfg.trustCaps){
    const rows=summaries.filter(r=>r.scenario===scenario&&r.cap===cap);
    for(const policy of policies){
      const arm=rows.filter(r=>r.policy===policy);
      cells.push({scenario,cap,policy,n:arm.length,...Object.fromEntries(
        ['used','loss','validRate','riskRate','brier','proposals','revocations','grants','validRejected','wallMs','rss'].map(k=>[k,mean(arm.map(r=>r[k]))])),
        meanCpuUs:mean(arm.map(r=>r.cpu.user+r.cpu.system))});
    }
    contrasts.push({scenario,cap,metrics:Object.fromEntries(['used','loss','validRate','riskRate','brier'].map(k=>
      [k,paired(rows.filter(r=>r.policy==='grant'),rows.filter(r=>r.policy==='risk'),k)]))});
  }
  return {raw,fixtures,summaries,cells,contrasts};
}

function mra(){
  const raw=[],summaries=[];
  for(const seed of cfg.mSeeds) for(const source of ['shared_trace','from_examples']) {
    const order=[...modes];order.push(...order.splice(0,seed%order.length));
    for(const mode of order) for(const cap of cfg.mCaps){
      const r=mRun(seed,mode,source,cap);
      const {rows,...s}=r;
      const tallies=Object.fromEntries(['nested_unseen_parameters','nested_new_payload','nonshared_control','single_unseen'].map(f=>
        [f,rows.filter(x=>x.family===f&&x.exact).length]));
      raw.push(r);summaries.push({...s,...tallies,coverage:rows.filter(x=>x.exact).length/r.total,
        solved:rows.filter(x=>x.exact).length,attempted:rows.length,
        avgPlan:mean(rows.filter(x=>x.exact).map(x=>x.plan)),avgExpanded:mean(rows.filter(x=>x.exact).map(x=>x.expanded))});
    }
  }
  const cells=[],contrasts=[];
  for(const source of ['shared_trace','from_examples'])for(const cap of cfg.mCaps){
    const rows=summaries.filter(r=>r.source===source&&r.cap===cap);
    for(const mode of modes){
      const arm=rows.filter(r=>r.mode===mode);
      cells.push({source,cap,mode,n:arm.length,...Object.fromEntries(['used','coverage','solved','attempted','oracleWork',
        'nested_unseen_parameters','nested_new_payload','nonshared_control','single_unseen','wallMs','rss'].map(k=>[k,mean(arm.map(r=>r[k]))])),
        avgPlan:mean(arm.map(r=>r.avgPlan).filter(x=>x!==null)),avgExpanded:mean(arm.map(r=>r.avgExpanded).filter(x=>x!==null)),
        meanCpuUs:mean(arm.map(r=>r.cpu.user+r.cpu.system)),learnedAboveOne:arm.filter(r=>r.schemas.some(s=>s.body.some(([op])=>op.startsWith('S')))).length});
    }
    contrasts.push({source,cap,metrics:Object.fromEntries(['used','coverage','solved'].map(k=>
      [k,paired(rows.filter(r=>r.mode==='hierarchical'),rows.filter(r=>r.mode==='anti_unify'),k)]))});
  }
  return {raw,summaries,cells,contrasts};
}

if(track){
  const {raw,fixtures,...report}=track==='trust'?trust():mra();
  const rows=[...raw.map(value=>({kind:'run',value})),...(fixtures??[]).map(value=>({kind:'fixture',value}))];
  fs.writeFileSync(path.join(out,track+'-raw.jsonl.gz'),gzipSync(rows.map(x=>JSON.stringify(x)).join('\n')+'\n'));
  save(track+'-summary.json',report);
  console.log(track,raw.length,'runs',JSON.stringify(process.resourceUsage()));
}else{
  const git=spawnSync('git',['rev-parse','HEAD'],{encoding:'utf8'});
  if(git.status!==0)throw Error('missing Git source');
  save('manifest.json',{commit:git.stdout.trim(),command:[process.execPath,...process.argv.slice(1)],node:process.version,
    platform:process.platform,arch:process.arch,config:cfg,
    inputHashes:Object.fromEntries(fs.readdirSync(here).sort().map(f=>[f,digest(path.join(here,f))]))});
  for(const name of ['trust','mra']){
    const p=spawnSync(process.execPath,[process.argv[1],out,name],{encoding:'utf8',timeout:240000});
    fs.writeFileSync(path.join(out,name+'-worker.txt'),(p.stdout??'')+(p.stderr??'')+(p.error?.message??''));
    if(p.status!==0)process.exitCode=1;
    else process.stdout.write(p.stdout);
  }
  save('hashes.json',Object.fromEntries(fs.readdirSync(out).filter(f=>!['hashes.json','execution.txt'].includes(f)).sort()
    .map(f=>[f,digest(path.join(out,f))])));
}
