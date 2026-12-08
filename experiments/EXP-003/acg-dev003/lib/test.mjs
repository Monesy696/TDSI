import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {z11,strings,table,sameTable} from './worlds.mjs';
import {oracle as frozenOracle,split} from '../acg-1/frozen-src/oracle.mjs';
import {search,Meter,expand,induce} from './engine.mjs';
import {adoptFrozen,makeObject,predict} from './contract.mjs';

test('domain 1 reproduces frozen oracle semantics for every legal word up to length 3',()=>{
  let n=0;
  for(const a of z11.atoms)for(const b of z11.atoms)for(const c of z11.atoms){
    const w=[a,b,c];assert.deepEqual(table(z11,w),frozenOracle(w));n++;
  }
  assert.equal(n,14**3);
  assert.equal(table(z11,[['A',0],['A',0],['A',0],['A',0],['A',0],['A',0],['A',0]]),null);
});
test('generalised search with adopted frozen R1 library reproduces archived final probes',()=>{
  const frozen=JSON.parse(fs.readFileSync(new URL('../acg-1/frozen-data/r1-720k-frozen.json',import.meta.url),'utf8'));
  for(const run of frozen.runs.filter(r=>[5200,5205].includes(r.seed))){
    const lib=run.library.map(e=>adoptFrozen(e,run.library));
    const data=split(run.seed);
    for(const [set,rows] of [['held',data.held],['development',data.development]]){
      rows.forEach((task,i)=>{
        const m=new Meter(65000);
        const r=search({id:task.id,examples:task.examples},lib,z11,m,()=>true,{limit:65000,policy:'all',seed:run.seed});
        const a=run.finalCheckpoint[set][i],b=r.results[0];
        assert.equal(Boolean(b),a.answer!==null,`${run.seed} ${set} ${i}`);
        if(b){assert.deepEqual(b.word,a.answer);assert.equal(m.used,a.units);}
      });
    }
  }
});
test('string world is finite, typed and non-injective',()=>{
  assert.equal(strings.domain.length,40);
  assert.equal(new Set(strings.domain.map(x=>x)).size,40);
  assert.equal(strings.step('ab',['X',0]),'b');assert.equal(strings.step('',['X',0]),'');
  assert.equal(strings.step('abc',['P',0]),'abc');assert.equal(strings.step('abc',['T',0]),'bca');
  const t=table(strings,[['X',0]]);assert.ok(new Set(t).size<40,'delete is non-injective');
  assert.notDeepEqual(table(strings,[['T',0],['X',0]]),table(strings,[['X',0],['T',0]]));
});
test('induction on positive mechanism control forms a level-2 abstraction with contract object',()=>{
  const meter=new Meter(2e6);
  const h=Array.from({length:6},(_,i)=>({id:'a'+i,paths:[{word:[['N',0],['A',i%3],['C',i%3],['D',0]]}]}));
  const a=induce(h,[],meter,'R1',0,null,34,z11);
  assert.ok(a.saved.length);
  const b=induce(Array.from({length:6},(_,i)=>({id:'b'+i,paths:[{word:[...h[i].paths[0].word,['M',(i+1)%3],['B',i%3]]}]})),a.saved,meter,'R1',1,null,87,z11);
  assert.ok(b.saved.some(x=>x.relations.parents.length));
  for(const s of b.saved)assert.ok(table(z11,expand([s.id,0,0],[...a.saved,...b.saved])));
});
test('contract predictors: P0 exact on table, P2 three-valued, type filter rejects illegal length',()=>{
  const lib=[];const meter=new Meter(1e6);
  const cand={id:'s0',body:[['A','v0'],['C',0],['B','v0']],arity:1,stage:0,parents:[],provenance:[],support:2,deltaBits:1};const obj=makeObject(cand,[cand],z11,meter);
  const t=obj.tables[JSON.stringify([1])];
  const good=z11.domain.map((_,i)=>[i,t[i]]).slice(0,5);
  assert.equal(predict(obj,[1],good,z11,'table').applicable,true);
  assert.equal(predict(obj,[1],good,z11,'type').applicable,true);
  const bad=good.map(([x],i)=>[x,(t[x]+1)%11]);
  assert.equal(predict(obj,[1],bad,z11,'table').applicable,false);
  const p2=predict(obj,[1],bad,z11,'contract');assert.ok(p2.applicable===false||p2.applicable===null);
});
