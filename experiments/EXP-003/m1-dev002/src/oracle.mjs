// Truth is owned by the harness. The learner only sees examples and a Boolean query.
import {createHash} from 'node:crypto';
import {N,MAX,domain,atoms,counts,random,signature} from './world.mjs';
const mod=x=>((x%N)+N)%N;
const rules={
 A:(x,k)=>mod(1+k+x), B:(x,k)=>mod(2*x+k*x),
 C:(x,k)=>x>=4+k?mod(2*x+k):x, M:(x,k)=>mod(x**2+k),
 N:x=>mod(-x), D:x=>(x-x%2)/2,
};
export function oracle(word){
 if(word.length>MAX||word.some(([op,k])=>!Number.isInteger(k)||k<0||!(k<counts[op])))return null;
 return domain.map(x=>word.reduce((y,[op,k])=>rules[op](y,k),x));
}
const ident=x=>createHash('sha256').update(x).digest('hex').slice(0,20);
const block=(p,q)=>[['A',p],['C',q],['B',p]];
const echo=(p,q)=>[['M',p],['A',q]];
export function split(seed){
 const rng=random(seed),pick=a=>a[Math.floor(rng()*a.length)], seen=new Set();
 const make=(kind,n,builder)=>{
  const rows=[];
  for(let attempt=0;rows.length<n&&attempt<20000;attempt++){
   const witness=builder(attempt);
   const truth=oracle(witness), sig=signature(truth);
   if(seen.has(sig)||new Set(truth).size<3)continue;
   seen.add(sig);
   const keys=[...domain].map(x=>[rng(),x]).sort((a,b)=>a[0]-b[0]).map(x=>x[1]).slice(0,5);
   rows.push({id:ident(sig),kind,witness,truth,examples:keys.map(x=>[x,truth[x]])});
  }
  if(rows.length!==n)throw Error('insufficient distinct '+kind);
  return rows;
 };
 const trainA=make('train_local',10,i=>i<4?block(i%2,(i>>1)%2):[...block(pick([0,1]),pick([0,1])),pick(atoms)]);
 const trainB=make('train_composition',10,()=>[...block(pick([0,1]),pick([0,1])),...echo(pick([0,1]),pick([0,1])),...(rng()<.5?[pick(atoms)]:[])]);
 const development=make('development',4,()=>[pick(atoms),...block(pick([0,1]),pick([0,1])),pick(atoms)]);
 const parameter=make('new_parameter',4,()=>[...block(2,pick([0,1,2])),pick(atoms)]);
 const composition=make('new_composition',5,()=>[...echo(pick([0,1,2]),pick([0,1,2])),...block(pick([0,1]),pick([0,1]))]);
 const structural=make('heldout_structure',5,()=>[['C',pick([0,1,2])],['D',0],['M',pick([0,1,2])],['C',pick([0,1,2])],['A',pick([0,1,2])]]);
 const negative=make('low_shared_control',5,()=>Array.from({length:5},()=>pick(atoms)));
 return {trainA,trainB,development,held:[...parameter,...composition,...structural,...negative]};
}
export function visible(task){return {id:task.id,examples:task.examples.map(a=>[...a])};}
export function check(task,word){const p=oracle(word);return p!==null&&signature(p)===signature(task.truth);}
