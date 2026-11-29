import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createReadStream,readFileSync} from 'node:fs';
import {createInterface} from 'node:readline';
import {createGunzip} from 'node:zlib';
import path from 'node:path';
import {adjudicate,fixture} from './dev/trust.mjs';
import {dataset,execute,oracle} from './dev/mra.mjs';

const out=process.argv[2];
const open=f=>JSON.parse(readFileSync(path.join(out,f)));
const digest=b=>createHash('sha256').update(b).digest('hex');
const hashes=open('hashes.json');
for(const [f,h] of Object.entries(hashes)) assert.equal(digest(readFileSync(path.join(out,f))),h,f);
const manifest=open('manifest.json');
for(const [f,h] of Object.entries(manifest.inputHashes)){
  assert.equal(digest(readFileSync(new URL('./dev/'+f,import.meta.url))),h,f);
}
const tKeys=new Set(),mKeys=new Set();
const evidence={trustRuns:0,mraRuns:0,trustDecisions:0,mraTasks:0,fixtureRecords:0,hashes:Object.keys(hashes).length};
const fixtures=new Map();
async function* records(f){
  const stream=createReadStream(path.join(out,f)).pipe(createGunzip());
  for await(const line of createInterface({input:stream,crlfDelay:Infinity}))yield JSON.parse(line);
}
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,[a,b].join(' vs '));
const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
for await(const {kind,value:v} of records('trust-raw.jsonl.gz')){
  const fk=v.seed+':'+v.scenario;
  if(kind==='fixture'){
    assert.deepEqual(v.events,fixtures.get(fk));
    evidence.fixtureRecords++; continue;
  }
  if(!fixtures.has(fk))fixtures.set(fk,fixture(v.seed,v.scenario));
  const events=fixtures.get(fk), k=fk+':'+v.cap+':'+v.policy;
  assert.ok(!tKeys.has(k)); tKeys.add(k);
  let used=0,loss=0,success=0,risk=0;
  for(const [i,r] of v.rows.entries()){
    assert.equal(r.i,i);
    const e=events[r.i], actual=adjudicate(e,r.action);
    assert.deepEqual(r.outcome,actual);
    used+=actual.cost+r.maintenance*.25;
    near(r.used,used);assert.ok(used<=v.cap);
    loss+=actual.loss;success+=Number(actual.success);risk+=Number(r.action==='direct'&&e.fail);
  }
  near(used,v.used);near(loss,v.loss);assert.equal(success,v.successes);
  assert.equal(risk,v.invalidDirect);assert.equal(v.proposals,v.rows.length);
  evidence.trustDecisions+=v.rows.length;evidence.trustRuns++;
}
for await(const {value:v} of records('mra-raw.jsonl.gz')){
  const k=[v.seed,v.source,v.mode,v.cap].join(':');
  assert.ok(!mKeys.has(k));mKeys.add(k);
  assert.equal(Object.values(v.counts).reduce((a,b)=>a+b,0),v.used);
  assert.ok(v.used<=v.cap);
  assert.ok(v.rows.reduce((a,r)=>a+r.used,0)<=v.used);
  const data=dataset(v.seed);
  for(const r of v.rows){
    const ref=data.held[r.i];
    assert.deepEqual(r.reference,ref.word);
    if(r.answer){
      assert.ok(r.answer.length<=4);
      const input=['u','v','w'];
      assert.equal(same(execute(r.answer,input,r.type),oracle(r.reference,input,r.type)),r.exact);
    }
  }
  evidence.mraTasks+=v.rows.length;evidence.mraRuns++;
}
assert.equal(evidence.trustRuns,7040);assert.equal(evidence.mraRuns,432);assert.equal(evidence.fixtureRecords,160);
console.log(JSON.stringify(evidence,null,2));
