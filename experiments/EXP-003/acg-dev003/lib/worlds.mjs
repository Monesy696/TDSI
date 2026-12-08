// ACG shared library · worlds. Domain 1 reproduces the frozen M1-DEV-002 11-state world exactly
// (verified against frozen oracle in tests). Domain 2 is a typed string world with length-changing,
// non-injective and length-conditional primitives.
export const rng=seed=>{let x=seed>>>0;return ()=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return x/4294967296;};};

// ---------- Domain 1: Z11 (frozen semantics) ----------
const mod=x=>((x%11)+11)%11;
const z11rules={
  A:(x,k)=>mod(1+k+x), B:(x,k)=>mod(2*x+k*x),
  C:(x,k)=>x>=4+k?mod(2*x+k):x, M:(x,k)=>mod(x**2+k),
  N:x=>mod(-x), D:x=>(x-x%2)/2,
};
const z11counts={A:3,B:3,C:3,M:3,N:1,D:1};
export const z11={
  name:'z11', defs:[['A',3],['B',3],['C',3],['M',3],['N',1],['D',1]],
  domain:Array.from({length:11},(_,i)=>i), MAX:6,
  counts:z11counts,
  atoms:Object.entries(z11counts).flatMap(([op,n])=>Array.from({length:n},(_,k)=>[op,k])),
  step:(x,[op,k])=>z11rules[op](x,k),
  signature:sig=>sig.join(','),
  describe:x=>String(x),
};
z11.publicStep=(x,t)=>z11.step(x,t);

// ---------- Domain 2: strings over {a,b,c}, length <= 4 (121 states) ----------
const L='abc';
export const strings={
  name:'strings', defs:[['R',1],['T',2],['P',3],['X',1],['S',2],['D',1],['L',1]], MAX:6,
  counts:{R:1,T:2,P:3,X:1,S:2,D:1,L:1},
  domain:[],
  signature:sig=>JSON.stringify(sig),
  describe:x=>JSON.stringify(x),
};
{ // build domain: all strings of length 0..4
  let prev=['']; strings.domain.push('');
  for(let n=1;n<=4;n++){const next=[];for(const s of prev)for(const c of L)next.push(s+c);strings.domain.push(...next);prev=next;}
  strings.atoms=strings.defs.flatMap(([op,n])=>Array.from({length:n},(_,k)=>[op,k]));
  strings.step=function(x,[op,k]){
    const cap=4;
    switch(op){
      case 'R':return [...x].reverse().join('');
      case 'T':{const n=k+1;if(x.length<=n)return x;return x.slice(n)+x.slice(0,n);}
      case 'P':return x.length>=cap?x:x+L[k];
      case 'X':return x.slice(1);
      case 'S':{const map=k===0?{a:'b',b:'c',c:'a'}:{a:'c',b:'a',c:'b'};return [...x].map(c=>map[c]).join('');}
      case 'D':return x.length===0||x.length>=cap?x:x[0]+x;
      case 'L':return x.length<=1?x:x[x.length-1]+x.slice(0,-1);
      default:throw Error('bad primitive '+op);
    }
  };
}

// table of a word over a world (harness/oracle semantics = same public step; learner pays for execution)
export function table(world,word){
  if(word.length>world.MAX)return null;
  return world.domain.map(x=>{let y=x;for(const t of word){if(!Number.isInteger(t[1])||t[1]<0||!(t[1]<world.counts[t[0]]))return null;y=world.step(y,t);}return y;});
}
export const sameTable=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i]);
