// ACG-5 · Domain-2 task generator (strings over {a,b,c}, length <= 4). Harness-only truth; learner sees examples.
// Families deliberately mirror the roles of the frozen Z11 families (local / composition / development / new parameter /
// new composition / held-out structure / low-shared control) with a different primitive algebra (length-changing,
// non-injective, length-conditional).
import {strings,table} from '../lib/worlds.mjs';
import {rng} from '../lib/worlds.mjs';
const pick=(r,a)=>a[Math.floor(r()*a.length)];
export const EXAMPLES=10; // 10 of 121 states (Z11 uses 5 of 11): the string world has many near-coincident functions
export function split2(seed,variant=0){
  const r=rng(seed+variant*7919),seen=new Set(),idr=rng(seed^2677103);
  const make=(kind,n,builder)=>{
    const rows=[];
    for(let attempt=0;rows.length<n&&attempt<20000;attempt++){
      const witness=builder(attempt,r),truth=table(strings,witness);
      if(!truth||new Set(truth).size<3)continue;
      const sig=truth.join('|');if(seen.has(sig))continue;seen.add(sig);
      // examples are [state index, output] pairs, exactly as in the frozen Z11 oracle (x indexes the domain)
      const keys=strings.domain.map((_,i)=>[r(),i]).sort((a,b)=>a[0]-b[0]).map(x=>x[1]).slice(0,EXAMPLES);
      rows.push({id:'t2-'+Math.floor(idr()*4294967296).toString(36),kind,witness,truth,examples:keys.map(i=>[i,truth[i]]),domain:'strings'});
    }
    if(rows.length!==n)throw Error('insufficient distinct '+kind+' '+rows.length);
    return rows;
  };
  const core=r=>[['T',pick(r,[0,1])],['S',pick(r,[0,1])],['R',0]];
  const pre=r=>pick(r,[[],[['X',0]],[['D',0]],[['L',0]]]);
  const suf=r=>{const c=Math.floor(r()*4);return c===0?[]:c===1?[['X',0]]:c===2?[['P',pick(r,[0,1])]]:[['S',pick(r,[0,1])]];};
  const trainA=make('train_local',10,(i,r)=>[...pre(r),...core(r),...suf(r)]);
  const trainB=make('train_composition',10,(i,r)=>[[pick(r,['X','D']),0],...core(r),['L',0],...suf(r),...((i-Math.floor(i/3)*3===0)?[['D',0]]:[])]);
  const development=make('development',4,(i,r)=>[...pick(r,[[],[['L',0]],[['D',0]]]),...core(r),...suf(r)]);
  const parameter=make('new_parameter',4,(i,r)=>[['X',0],...core(r),['P',2]]);
  const composition=make('new_composition',5,(i,r)=>i%2?[['S',pick(r,[0,1])],['T',pick(r,[0,1])],['R',0],['L',0],['X',0]]:[...core(r).slice(0,2),['L',0],['D',0]]);
  const structural=make('heldout_structure',5,(i,r)=>[['D',0],['L',0],['X',0],['R',0],['L',0],pick(r,strings.atoms.filter(t=>['S','P','T'].includes(t[0])))]);
  const negative=make('low_shared_control',5,(i,r)=>Array.from({length:5},()=>pick(r,strings.atoms)));
  return {trainA,trainB,development,held:[...parameter,...composition,...structural,...negative]};
}
export const visible2=task=>({id:task.id,examples:task.examples.map(a=>[...a])});
export const check2=(task,word)=>{const t=table(strings,word);return t!==null&&t.every((v,i)=>v===task.truth[i]);};
