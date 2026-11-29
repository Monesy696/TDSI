import test from 'node:test';
import assert from 'node:assert/strict';
import {atoms,domain,publicStep} from './world.mjs';
import {oracle,split,visible,check} from './oracle.mjs';
import {Meter,search,induce,expand} from './engine.mjs';
test('independent primitive semantics and legal depth',()=>{
 for(const [op,k] of atoms) assert.deepEqual(oracle([[op,k]]),domain.map(x=>publicStep(x,op,k)));
 assert.equal(oracle(Array(7).fill(['A',0])),null);
 assert.notDeepEqual(oracle([['C',0],['A',0]]),oracle([['A',0],['C',0]]));
});
test('private fields stay outside the learner and all witnesses check',()=>{
 const s=split(5091);
 const all=Object.values(s).flat();
 assert.equal(new Set(all.map(x=>x.id)).size,all.length);
 assert.deepEqual(Object.keys(visible(all[0])).sort(),['examples','id']);
 for(const t of all)assert.ok(check(t,t.witness));
 assert.ok(!check({truth:oracle([['A',0]])},[['B',0]]));
});
test('multi-solution budget, observed versus full-domain equivalence',()=>{
 const truth=oracle([['A',0]]);
 const t={id:'test',examples:[[0,truth[0]],[1,truth[1]]]};
 const meter=new Meter(35000);
 const r=search(t,[],meter,w=>check({truth},w),{k:3,limit:35000});
 assert.ok(r.results.length>=2);
 assert.equal(new Set(r.results.map(p=>JSON.stringify(p.word))).size,r.results.length);
 assert.ok(r.results.every(p=>check({truth},p.word)));
 assert.equal(meter.used,Object.values(meter.count).reduce((a,b)=>a+b,0));
});
test('generic boundary discovery and level two provenance on positive mechanism control',()=>{
 const meter=new Meter(1e6),validate=w=>oracle(w)!==null;
 const p=(id,word)=>({id,paths:[{word}]});
 const h=Array.from({length:6},(_,i)=>p('a'+i,[['N',0],['A',i%3],['C',i%3],['D',0]]));
 const a=induce(h,[],meter,'R1',0,validate,34);
 assert.ok(a.saved.length);
 const b=induce(Array.from({length:6},(_,i)=>p('b'+i,[...h[i].paths[0].word,['M',(i+1)%3],['B',i%3]])),
  a.saved,meter,'R1',1,validate,87);
 assert.ok(b.saved.some(x=>x.parents.length));
 for(const s of b.saved)assert.ok(oracle(expand([s.id,...Array(s.arity).fill(0)],[...a.saved,...b.saved])));
});
test('transaction abort cannot mutate the library',()=>{
 const source=[{id:'z',paths:[{word:[['A',1],['B',2]]}]}];
 const lib=[];const meter=new Meter(1);
 assert.throws(()=>induce(source,lib,meter,'R1',0,()=>true,1),/budget/);
 assert.deepEqual(lib,[]);assert.equal(meter.used,1);
});
