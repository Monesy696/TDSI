import assert from 'node:assert/strict';
import {test} from 'node:test';
import {fixture,observation,trustRun,policies,adjudicate} from './trust.mjs';
import {execute,oracle,dataset,mRun,modes,flatSolve} from './mra.mjs';

test('paired fixture is reproducible and visible state excludes latent outcomes',()=>{
 const f=fixture(3300,'missing'); assert.deepEqual(f,fixture(3300,'missing'));
 for(const key of ['q','fail','readFail','show','fallbackOK'])assert.ok(!(key in observation(f[0])));
});
test('certified stable reaches direct parity without redundant verification',()=>{
 const f=fixture(3301,'certified');
 for(const p of policies){const r=trustRun(f,p,720);assert.equal(r.successes,240);assert.equal(r.used,240);assert.ok(r.rows.every(x=>x.action==='direct'));}
});
test('audit can miss, fallback can fail and caps hold',()=>{
 const e={loss:22,auditCost:2,fail:true,readFail:false,fallbackOK:false};
 assert.equal(adjudicate(e,'audit').success,false);
 assert.equal(adjudicate(e,'fallback').loss,22);
 for(const p of policies){const r=trustRun(fixture(3301,'weak_audit'),p,180);assert.ok(r.used<=180);}
});
test('contextual grant uses evidence and stale grants are revoked',()=>{
 const f=fixture(3303,'abrupt').map(e=>({...e,show:true,readFail:false,fail:false,fallbackOK:true,ctx:0,loss:6}));
 const r=trustRun(f,'grant',1200);
 assert.ok(r.rows.some(x=>x.issued));
 assert.ok(r.rows.some(x=>x.i===150&&x.revocations.length));
 assert.ok(r.rows.filter(x=>x.action==='direct').every(x=>x.allowed));
});
test('M1 independent executors agree and inverse search respects depth',()=>{
 const w=[['I',2],['J',3],['L',4],['R',5]];
 const x=['a','b','c'];
 for(const type of ['number','token']){
  const y=oracle(w,x,type); assert.deepEqual(execute(w,x,type),y);
  assert.equal(flatSolve([[x,y]],type,()=>{},3),null);
  assert.deepEqual(execute(flatSolve([[x,y]],type,()=>{},4),x,type),y);
 }
});
test('M1 higher-order input is actually composed of learned schemas',()=>{
 const yes=mRun(3400,'hierarchical','shared_trace',60000);
 const no=mRun(3400,'no_second_level','shared_trace',60000);
 assert.ok(yes.schemas.some(s=>s.body.some(([op])=>op.startsWith('S'))));
 assert.ok(no.schemas.every(s=>s.body.every(([op])=>!op.startsWith('S'))));
 assert.ok(yes.rows.some(r=>r.exact&&r.plan===1&&r.expanded===4));
 for(const mode of modes){const r=mRun(3400,mode,'from_examples',3000);assert.ok(r.used<=3000);}
 assert.equal(dataset(3400).held.length,30);
});
