import {performance} from 'node:perf_hooks';
import {random} from './trust.mjs';

const ops=['L','R','I','J'], params=[0,1,2,3,4,5], depthLimit=4;
const atoms=ops.flatMap(op=>params.map(k=>[op,k]));
const exampleInputs=[['x','y','z'],['m','n','o','p']];
const types=['number','token'];
const mapValue=(k,type)=>type==='number'?k:'t'+k;
const canonical=(value,type)=>type==='number'?Number(value):Number(value.slice(1));
export const modes=['flat','exact','anti_unify','hierarchical','no_binding','no_second_level'];
export const mCaps=[3000,15000,60000];

export function execute(word,input,type,tally) {
  let a=input.slice();
  for(const [op,k] of word){
    if(tally) tally('primitive');
    const index=op==='L'?0:op==='R'?a.length:op==='I'?1:a.length-1;
    const b=a.slice(); b.splice(index,0,mapValue(k,type)); a=b;
  }
  return a;
}
export function oracle(word,input,type) {
  return word.reduce((a,[op,k])=>{
    const v=type==='number'?k:`t${k}`;
    if(op==='L') return [v,...a];
    if(op==='R') return [...a,v];
    if(op==='I') return [a[0],v,...a.slice(1)];
    return [...a.slice(0,-1),v,a.at(-1)];
  },Array.from(input));
}

const same=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
const expand=(item,schemas)=>item[0].startsWith('S')?schemas[Number(item[0].slice(1))].body.flatMap(([op,index])=>expand([op,item[index+1]],schemas)):[item];
const materialize=(body,values)=>body.map(([op,index])=>[op,values[index]]);
function antiUnify(words,tally){
  if(words.length<2||words.some(w=>w.length!==words[0].length)) return null;
  const columns=[],body=[];
  for(let i=0;i<words[0].length;i++){
    tally('induction',words.length);
    if(words.some(w=>w[i][0]!==words[0][i][0])) return null;
    const v=words.map(w=>w[i][1]);
    let slot=columns.findIndex(c=>same(c,v));
    if(slot===-1){slot=columns.length;columns.push(v);}
    body.push([words[0][i][0],slot]);
  }
  return {body,arity:columns.length,examples:words.length};
}
const short=(a,kind=0)=>kind===0?[['L',a],['R',a]]:[['I',a],['J',a]];
const nested=(a,b)=>[...short(a),...short(b,1)];
export function dataset(seed) {
  const rng=random(seed), shuffle=a=>a.map(v=>[rng(),v]).sort((x,y)=>x[0]-y[0]).map(v=>v[1]);
  const train=[...[0,1,2].map(k=>short(k)),...[0,1,2].map(k=>short(k,1)),
    nested(0,1),nested(1,2),nested(2,0)];
  const held=[];
  for(const type of types){
    const candidates=shuffle([3,4,5].flatMap(a=>[3,4,5].map(b=>[a,b])));
    for(const [a,b] of candidates.slice(0,6)){
      held.push({family:type==='number'?'nested_unseen_parameters':'nested_new_payload',type,word:nested(a,b)});
      held.push({family:'nonshared_control',type,word:[['L',a],['R',(a+1)%6],['I',b],['J',(b+2)%6]]});
    }
    for(const a of [3,4,5]) held.push({family:'single_unseen',type,word:short(a)});
  }
  const sig=(w,type)=>JSON.stringify(exampleInputs.map(x=>oracle(w,x,type)));
  const seen=new Set(types.flatMap(type=>train.map(w=>type+sig(w,type))));
  return {train,held:shuffle(held.filter(t=>{
    const s=t.type+sig(t.word,t.type);
    if(seen.has(s)) return false;
    seen.add(s); return true;
  }))};
}

export function flatSolve(pairs,type,tally,depth){
  // Invert each legal insertion on all examples, infer its binding from outputs.
  if(pairs.every(([input,output])=>same(input,output))) return [];
  if(!depth) return null;
  for(const op of ops){
    tally('search');
    let parameter, valid=true;
    const smaller=[];
    for(const [input,output] of pairs){
      tally('inverse_examples');
      if(output.length<=input.length){valid=false;break;}
      const i=op==='L'?0:op==='R'?output.length-1:op==='I'?1:output.length-2;
      const token=output[i];
      if(!params.some(k=>mapValue(k,type)===token)){valid=false;break;}
      const k=canonical(token,type);
      if(parameter!==undefined&&parameter!==k){valid=false;break;}
      parameter=k; smaller.push([input,output.slice(0,i).concat(output.slice(i+1))]);
    }
    if(valid){const rest=flatSolve(smaller,type,tally,depth-1);if(rest)return [...rest,[op,parameter]];}
  }
  return null;
}
function learn(traces,mode,tally){
  const schemas=[];
  if(['flat','exact'].includes(mode)) return schemas;
  for(const prefix of ['L','I']){
    const body=antiUnify(traces.filter(w=>w.length===2&&w[0][0]===prefix),tally);
    if(body) schemas.push(body);
  }
  if(mode!=='hierarchical'||schemas.length!==2) return schemas;
  const rewritten=[];
  for(const w of traces.filter(w=>w.length===4)){
    const halves=[w.slice(0,2),w.slice(2)];
    const encoded=[];
    for(const half of halves){
      let found;
      for(let i=0;i<schemas.length;i++){
        for(const k of params){
          tally('rewrite');
          if(JSON.stringify(materialize(schemas[i].body,[k]))===JSON.stringify(half)){
            found=['S'+i,k];break;
          }
        }
        if(found) break;
      }
      if(found) encoded.push(found);
    }
    if(encoded.length===2) rewritten.push(encoded);
  }
  const higher=antiUnify(rewritten,tally);
  return higher?[...schemas,higher]:schemas;
}
function libraryCandidates(train,schemas,mode,type,pairs,tally){
  if(mode==='flat') return [];
  const allowed=mode==='no_binding'?[0,1,2]:params;
  const scored=[],seen=new Set();
  function add(word,plan){
    tally('index');
    if(!word.length||word.length>depthLimit) return;
    const key=JSON.stringify(word);
    if(seen.has(key)) return;
    seen.add(key);
    // Same top-K evaluation over all learned symbol types. Label uses visible examples.
    const required=pairs[0][1].length-pairs[0][0].length;
    if(word.length!==required) return;
    const match=execute(word,pairs[0][0],type,tally);
    tally('rank');
    const score=match.reduce((n,k,i)=>n+Number(pairs[0][1][i]===k),0);
    scored.push({word,plan,score});
  }
  // Bind from visible examples only.
  const tokens=allowed.filter(k=>pairs[0][1].includes(mapValue(k,type)));
  for(const word of train) add(word,1);
  const single=mode==='exact'?train.filter(w=>w.length===2):[];
  for(let i=0;i<schemas.length;i++){
    const sc=schemas[i];
    for(const a of tokens) for(const b of (sc.arity>1?tokens:[a])){
      tally('binding');
      const w=materialize(sc.body,[a,b]).flatMap(x=>expand(x,schemas));
      if(w.length===2) single.push(w);
      add(w,1);
    }
  }
  for(const a of single) for(const b of single){tally('composition');add([...a,...b],2);}
  scored.sort((a,b)=>{tally('sort');return b.score-a.score||a.plan-b.plan;});
  return scored.slice(0,4);
}

export function mRun(seed,mode,source,cap) {
  const time=performance.now(), cpu=process.cpuUsage(), data=dataset(seed), counts={}, rows=[];
  let used=0;
  const tally=(k,n=1)=>{if(used+n>cap)throw new Error('budget');used+=n;counts[k]=(counts[k]??0)+n;};
  const pairsFor=(w,type)=>exampleInputs.map(x=>[x,oracle(w,x,type)]);
  const holdInputs=[['u','v','w'],['B','C','D','E'],['long','empty','symbol','tail','more']];
  let schemas=[], traces=[], built=false;
  try {
    for(const w of data.train){
      tally('training_read',w.length);
      const solved=source==='shared_trace'?w:flatSolve(pairsFor(w,'number'),'number',tally,depthLimit);
      if(solved&&mode!=='flat') traces.push(solved);
    }
    schemas=learn(traces,mode,tally);
    const checkpoint=JSON.stringify({traces,schemas});
    tally('persistence_bytes_64',Math.ceil(Buffer.byteLength(checkpoint)/64));
    ({traces,schemas}=JSON.parse(checkpoint));
    built=true;
  } catch(e){if(e.message!=='budget')throw e;}
  let oracleWork=0;
  for(const [i,t] of data.held.entries()){
    const pairs=pairsFor(t.word,t.type),start=used; let answer=null, plan=null, exact=false, status='unsolved';
    try{
      for(const c of libraryCandidates(traces,schemas,mode,t.type,pairs,tally)){
        tally('candidate');
        if(pairs.every(([x,y])=>same(execute(c.word,x,t.type,tally),y))){
          answer=c.word;plan=c.plan;break;
        }
      }
      if(!answer){answer=flatSolve(pairs,t.type,tally,depthLimit);plan=answer?.length??null;}
      if(answer){
        oracleWork+=(answer.length+t.word.length)*holdInputs.length;
        exact=holdInputs.every(x=>same(oracle(answer,x,t.type),oracle(t.word,x,t.type)));
        status=exact?'pass':'oracle_reject';
      }
    }catch(e){if(e.message!=='budget')throw e;status='budget';}
    rows.push({i,family:t.family,type:t.type,reference:t.word,observations:pairs,answer,plan,
      expanded:answer?.length??null,used:used-start,status,exact});
    if(status==='budget')break;
  }
  return {seed,mode,source,cap,used,counts,oracleWork,built,schemas,traces,total:data.held.length,rows,
    cpu:process.cpuUsage(cpu),wallMs:performance.now()-time,rss:process.memoryUsage().rss};
}
